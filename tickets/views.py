
from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.db.models import Q
from django.http import Http404
from django.views.decorators.http import require_POST
from django.db import transaction
from django.utils import timezone

from .models import Ticket, TicketMessage
from .forms import (
    TicketCreateForm,
    TicketResolutionForm,
    TicketMessageForm,
)

from support.models import Conversation, Message
from datetime import timedelta
from tickets.models import Ticket, TicketFeedback, SLAPolicy


from admin_dashboard.models import ActivityLog
from admin_dashboard.services import log_activity

@login_required
def create_ticket(request, user_uuid):

    # Validate employee UUID
    if request.user.id != user_uuid:
        raise Http404("Page not found")

    if request.method == "POST":
        form = TicketCreateForm(request.POST)

        if form.is_valid():
            ticket = form.save(commit=False)
            ticket.created_by = request.user

            # Find the active SLA policy for the ticket priority
            sla_policy = SLAPolicy.objects.filter(
                priority=ticket.priority,
                is_active=True
            ).first()

            if sla_policy:
                current_time = timezone.now()

                # Assign SLA policy
                ticket.sla_policy = sla_policy

                # Calculate response deadline
                ticket.response_deadline = (
                    current_time +
                    timedelta(minutes=sla_policy.response_time_minutes)
                )

                # Calculate resolution deadline
                ticket.resolution_deadline = (
                    current_time +
                    timedelta(minutes=sla_policy.resolution_time_minutes)
                )

            ticket.save()

            # Record ticket creation activity
            log_activity(
                user=request.user,
                category=ActivityLog.Category.TICKET_MANAGEMENT,
                action="TICKET_CREATED",
                description=(
                    f"{request.user.username} created ticket "
                    f"'{ticket.title}' with {ticket.priority} priority."
                ),
                target_type="Ticket",
                target_id=ticket.uuid
            )

            messages.success(
                request,
                "Your support ticket has been created successfully!"
            )

            return redirect(
                "dashboard:employee_dashboard",
                user_uuid=request.user.id
            )

    else:
        form = TicketCreateForm()

    return render(
        request,
        "tickets/create_ticket.html",
        {"form": form}
    )

@login_required
def my_tickets(request, user_uuid):

    # Validate employee UUID
    if request.user.id != user_uuid:
        raise Http404("Page not found")

    # Fetch only tickets created by the logged-in employee
    tickets = Ticket.objects.filter(
        created_by=request.user
    ).order_by("-created_at")

    # Search by ticket title or category
    search_query = request.GET.get("search", "").strip()

    if search_query:
        tickets = tickets.filter(
            Q(title__icontains=search_query) |
            Q(category__icontains=search_query)
        )

    # Filter by ticket status
    selected_status = request.GET.get("status", "")

    valid_statuses = [
        choice[0] for choice in Ticket.Status.choices
    ]

    if selected_status in valid_statuses:
        tickets = tickets.filter(status=selected_status)
    else:
        selected_status = ""

    context = {
        "tickets": tickets,
        "search_query": search_query,
        "selected_status": selected_status,
    }

    return render(
        request,
        "tickets/my_tickets.html",
        context
    )

from tickets.services.sla_monitor import get_ticket_sla_status

@login_required
def ticket_detail(request, user_uuid, ticket_uuid):

    # Verify that the logged-in employee owns this URL
    if request.user.id != user_uuid:
        raise Http404("Page not found")

    # Retrieve only this employee's ticket
    ticket = get_object_or_404(
        Ticket.objects.select_related("sla_policy"),
        uuid=ticket_uuid,
        created_by=request.user
    )

    # Retrieve ticket communication messages
    ticket_messages = ticket.communication_messages.select_related(
        "sender"
    ).all()

    # Calculate SLA statuses
    sla_status = get_ticket_sla_status(ticket)

    context = {
        "ticket": ticket,
        "ticket_messages": ticket_messages,
        "message_form": TicketMessageForm(),

        # SLA information
        "sla_status": sla_status,
        "response_sla_status": sla_status["response_status"],
        "resolution_sla_status": sla_status["resolution_status"],
    }

    return render(
        request,
        "tickets/ticket_detail.html",
        context
    )


@login_required
@require_POST
def send_ticket_message(request, ticket_uuid):
    """
    Allow the ticket owner, assigned IT agent, or Admin
    to communicate through an active support ticket.
    """

    ticket = get_object_or_404(
        Ticket.objects.select_related("created_by", "assigned_to"),
        uuid=ticket_uuid
    )

    # Employee can communicate only on their own ticket.
    if request.user.role == "EMPLOYEE":
        if ticket.created_by != request.user:
            raise Http404("Page not found")

    # IT agent can communicate only on tickets assigned to them.
    elif request.user.role == "IT_AGENT":
        if ticket.assigned_to != request.user:
            raise Http404("Page not found")

    # Admin can access any ticket.
    elif request.user.role != "ADMIN":
        raise Http404("Page not found")

    # Resolved tickets are read-only.
    if ticket.status == Ticket.Status.RESOLVED:
        messages.warning(
            request,
            "This ticket is resolved. New messages cannot be sent."
        )

    else:
        form = TicketMessageForm(request.POST)

        if form.is_valid():

            # Save the ticket message.
            TicketMessage.objects.create(
                ticket=ticket,
                sender=request.user,
                message=form.cleaned_data["message"]
            )

            # Record ticket message activity
            log_activity(
                user=request.user,
                category=ActivityLog.Category.TICKET_MANAGEMENT,
                action="TICKET_MESSAGE_SENT",
                description=(
                    f"{request.user.username} sent a message "
                    f"on ticket '{ticket.title}'."
                ),
                target_type="Ticket",
                target_id=ticket.uuid
            )

            # Record the first response from an IT Agent or Admin.
            if (
                request.user.role in ["IT_AGENT", "ADMIN"]
                and ticket.first_response_at is None
            ):
                ticket.first_response_at = timezone.now()
                ticket.save(update_fields=["first_response_at"])

            messages.success(
                request,
                "Message sent successfully!"
            )

        else:
            messages.error(
                request,
                "Please enter a valid message."
            )

    # Redirect employee to their ticket details.
    if request.user.role == "EMPLOYEE":
        return redirect(
            "dashboard:ticket_detail",
            user_uuid=request.user.id,
            ticket_uuid=ticket.uuid
        )

    # Redirect IT Agent/Admin to agent ticket details.
    return redirect(
        "tickets:agent_ticket_detail",
        ticket_uuid=ticket.uuid
    )

@login_required
@require_POST
def escalate_conversation(request, conversation_id):

    if request.user.role != "EMPLOYEE":
        raise Http404("Page not found")

    try:
        with transaction.atomic():

            conversation = get_object_or_404(
                Conversation.objects.select_for_update(),
                id=conversation_id,
                employee=request.user
            )

            # Prevent duplicate ticket creation.
            if conversation.ticket_id:
                ticket = conversation.ticket

            else:
                # Only active conversations can be escalated.
                if conversation.status != Conversation.Status.ACTIVE:
                    raise Http404("Conversation cannot be escalated.")

                employee_messages = conversation.messages.filter(
                    role=Message.Role.EMPLOYEE
                ).order_by("created_at")

                first_message = employee_messages.first()

                if not first_message:
                    raise ValueError("No employee message found.")

                # Build the conversation transcript.
                transcript = []

                for message in conversation.messages.order_by("created_at"):
                    role = (
                        "Employee"
                        if message.role == Message.Role.EMPLOYEE
                        else "ITResolve AI"
                    )

                    transcript.append(
                        f"{role}:\n{message.content}"
                    )

                description = (
                    "This ticket was created through AI Assistant escalation.\n\n"
                    "Conversation transcript:\n\n"
                    + "\n\n".join(transcript)
                )

                # Create ticket only after employee confirmation.
                ticket = Ticket.objects.create(
                    title=conversation.title[:200],
                    description=description,
                    category="AI Escalation",
                    priority=Ticket.Priority.MEDIUM,
                    created_by=request.user
                )

                # Link ticket and update conversation status.
                conversation.ticket = ticket
                conversation.status = Conversation.Status.ESCALATED

                conversation.save(
                    update_fields=["ticket", "status", "updated_at"]
                )

                # Record AI conversation escalation activity
                log_activity(
                    user=request.user,
                    category=ActivityLog.Category.TICKET_MANAGEMENT,
                    action="AI_CONVERSATION_ESCALATED",
                    description=(
                        f"{request.user.username} escalated AI conversation "
                        f"'{conversation.title}' into ticket '{ticket.title}'."
                    ),
                    target_type="Ticket",
                    target_id=ticket.uuid
                )

        messages.success(
            request,
            f"Support ticket {ticket.uuid} created successfully!"
        )

        return redirect(
            "dashboard:ticket_detail",
            user_uuid=request.user.id,
            ticket_uuid=ticket.uuid
        )

    except ValueError as error:
        messages.error(request, str(error))
        return redirect("knowledge:ai_assistant")


@login_required
def agent_ticket_queue(request):
    """
    Display active, unassigned tickets for IT agents and admins.
    """

    if request.user.role not in ["IT_AGENT", "ADMIN"]:
        raise Http404("Page not found")

    # Only active, unassigned tickets belong in the queue
    tickets = Ticket.objects.filter(
        assigned_to__isnull=True,
        status__in=[
            Ticket.Status.OPEN,
            Ticket.Status.IN_PROGRESS,
        ],
    ).select_related("created_by").order_by("-created_at")

    # Search
    search_query = request.GET.get("search", "").strip()

    if search_query:
        tickets = tickets.filter(
            Q(title__icontains=search_query) |
            Q(description__icontains=search_query) |
            Q(category__icontains=search_query) |
            Q(created_by__username__icontains=search_query)
        )

    # Status filter
    selected_status = request.GET.get("status", "")

    valid_statuses = [
        Ticket.Status.OPEN,
        Ticket.Status.IN_PROGRESS,
    ]

    if selected_status in valid_statuses:
        tickets = tickets.filter(status=selected_status)
    else:
        selected_status = ""

    # Priority filter
    selected_priority = request.GET.get("priority", "")

    valid_priorities = [
        choice[0] for choice in Ticket.Priority.choices
    ]

    if selected_priority in valid_priorities:
        tickets = tickets.filter(priority=selected_priority)
    else:
        selected_priority = ""

    # Total active unassigned tickets
    total_unassigned = Ticket.objects.filter(
        assigned_to__isnull=True,
        status__in=[
            Ticket.Status.OPEN,
            Ticket.Status.IN_PROGRESS,
        ],
    ).count()

    context = {
        "tickets": tickets,
        "search_query": search_query,
        "selected_status": selected_status,
        "selected_priority": selected_priority,
        "total_unassigned": total_unassigned,
    }

    return render(
        request,
        "tickets/agent_ticket_queue.html",
        context
    )


@login_required
@require_POST
def assign_ticket_to_self(request, ticket_uuid):
    """
    Allow an IT agent or admin to assign an unassigned ticket to themselves.
    """

    if request.user.role not in ["IT_AGENT", "ADMIN"]:
        raise Http404("Page not found")

    try:
        with transaction.atomic():

            ticket = Ticket.objects.select_for_update().get(
                uuid=ticket_uuid
            )

            # Prevent claiming already assigned tickets
            if ticket.assigned_to is not None:
                messages.warning(
                    request,
                    "This ticket has already been assigned to another agent."
                )
                return redirect("tickets:agent_ticket_queue")

            # Only active tickets can be claimed
            if ticket.status not in [
                Ticket.Status.OPEN,
                Ticket.Status.IN_PROGRESS,
            ]:
                messages.warning(
                    request,
                    "This ticket is no longer available for assignment."
                )
                return redirect("tickets:agent_ticket_queue")

            # Assign ticket to the logged-in agent
            ticket.assigned_to = request.user

            # Move the ticket into active work
            ticket.status = Ticket.Status.IN_PROGRESS

            ticket.save(
                update_fields=[
                    "assigned_to",
                    "status",
                    "updated_at",
                ]
            )

            # Record ticket assignment activity
            log_activity(
                user=request.user,
                category=ActivityLog.Category.TICKET_MANAGEMENT,
                action="TICKET_ASSIGNED",
                description=(
                    f"{request.user.username} claimed ticket "
                    f"'{ticket.title}' and assigned it to themselves."
                ),
                target_type="Ticket",
                target_id=ticket.uuid
            )

        messages.success(
            request,
            f'Ticket "{ticket.title}" has been assigned to you.'
        )

    except Ticket.DoesNotExist:
        messages.error(
            request,
            "Ticket not found."
        )

    return redirect("tickets:agent_ticket_queue")


@login_required
def my_assigned_tickets(request):
    if request.user.role not in ["IT_AGENT", "ADMIN"]:
        raise Http404("Page not found")

    tickets = Ticket.objects.filter(
        assigned_to=request.user
    ).select_related("created_by", "assigned_to").order_by("-updated_at")

    # Search
    search_query = request.GET.get("search", "").strip()

    if search_query:
        tickets = tickets.filter(
            Q(title__icontains=search_query) |
            Q(description__icontains=search_query) |
            Q(category__icontains=search_query) |
            Q(created_by__username__icontains=search_query)
        )

    # Status filter
    selected_status = request.GET.get("status", "")

    if selected_status:
        tickets = tickets.filter(status=selected_status)

    # Priority filter
    selected_priority = request.GET.get("priority", "")

    if selected_priority:
        tickets = tickets.filter(priority=selected_priority)

    context = {
        "tickets": tickets,
        "search_query": search_query,
        "selected_status": selected_status,
        "selected_priority": selected_priority,
        "total_assigned": Ticket.objects.filter(
            assigned_to=request.user
        ).count(),
    }

    return render(
        request,
        "tickets/my_assigned_tickets.html",
        context
    )



@login_required
def agent_ticket_detail(request, ticket_uuid):
    """
    Display ticket details for the assigned IT agent.
    Admins can view any ticket.
    """

    # Restrict access to agents and admins
    if request.user.role not in ["IT_AGENT", "ADMIN"]:
        raise Http404("Page not found")

    ticket = get_object_or_404(
        Ticket.objects.select_related(
            "created_by",
            "assigned_to",
            "sla_policy"
        ),
        uuid=ticket_uuid
    )

    # Agents can only view tickets assigned to themselves.
    # Admins can view all tickets.
    if request.user.role == "IT_AGENT":
        if ticket.assigned_to != request.user:
            raise Http404("Page not found")

    # Get the conversation linked to this ticket, if available
    conversation = Conversation.objects.filter(
        ticket=ticket
    ).first()

    conversation_messages = []

    if conversation:
        conversation_messages = conversation.messages.order_by(
            "created_at"
        )

    # Get ticket communication messages
    ticket_messages = ticket.communication_messages.select_related(
        "sender"
    ).all()

    # Calculate SLA statuses
    from tickets.services.sla_monitor import get_ticket_sla_status

    sla_status = get_ticket_sla_status(ticket)

    context = {
        "ticket": ticket,
        "conversation": conversation,
        "conversation_messages": conversation_messages,
        "ticket_messages": ticket_messages,
        "message_form": TicketMessageForm(),

        # SLA information
        "sla_status": sla_status,
        "response_sla_status": sla_status["response_status"],
        "resolution_sla_status": sla_status["resolution_status"],
    }

    return render(
        request,
        "tickets/agent_ticket_detail.html",
        context
    )

@login_required
@require_POST
def resolve_ticket(request, ticket_uuid):
    """
    Allow the assigned IT agent or an Admin to resolve a ticket.
    Save resolution notes and resolution timestamp.
    """

    # Restrict access to IT agents and admins
    if request.user.role not in ["IT_AGENT", "ADMIN"]:
        raise Http404("Page not found")

    try:
        with transaction.atomic():

            ticket = Ticket.objects.select_for_update().get(
                uuid=ticket_uuid
            )

            # IT agents can resolve only tickets assigned to them.
            # Admins can resolve any ticket.
            if request.user.role == "IT_AGENT":
                if ticket.assigned_to != request.user:
                    raise Http404("Page not found")

            # Prevent resolving an already resolved ticket
            if ticket.status == Ticket.Status.RESOLVED:
                messages.warning(
                    request,
                    "This ticket has already been resolved."
                )
                return redirect(
                    "tickets:agent_ticket_detail",
                    ticket_uuid=ticket.uuid
                )

            form = TicketResolutionForm(request.POST)

            if form.is_valid():
                ticket.resolution_notes = form.cleaned_data[
                    "resolution_notes"
                ]
                ticket.status = Ticket.Status.RESOLVED
                ticket.resolved_at = timezone.now()

                ticket.save(
                    update_fields=[
                        "resolution_notes",
                        "status",
                        "resolved_at",
                        "updated_at",
                    ]
                )

                # Record ticket resolution activity
                log_activity(
                    user=request.user,
                    category=ActivityLog.Category.TICKET_MANAGEMENT,
                    action="TICKET_RESOLVED",
                    description=(
                        f"{request.user.username} resolved ticket "
                        f"'{ticket.title}'."
                    ),
                    target_type="Ticket",
                    target_id=ticket.uuid
                )

                messages.success(
                    request,
                    "Ticket resolved successfully."
                )

                return redirect(
                    "tickets:agent_ticket_detail",
                    ticket_uuid=ticket.uuid
                )

            # Form validation failed
            messages.error(
                request,
                "Please provide valid resolution notes."
            )

            return redirect(
                "tickets:agent_ticket_detail",
                ticket_uuid=ticket.uuid
            )

    except Ticket.DoesNotExist:
        raise Http404("Ticket not found")



@login_required
@require_POST
def submit_ticket_feedback(request, ticket_uuid):

    ticket = get_object_or_404(
        Ticket,
        uuid=ticket_uuid,
        created_by=request.user
    )

    if ticket.status != Ticket.Status.RESOLVED:
        messages.error(
            request,
            "Feedback can only be submitted for resolved tickets."
        )
        return redirect(request.META.get("HTTP_REFERER", "/"))

    if TicketFeedback.objects.filter(ticket=ticket).exists():
        messages.warning(
            request,
            "You have already submitted feedback for this ticket."
        )
        return redirect(request.META.get("HTTP_REFERER", "/"))

    rating = request.POST.get("rating")
    comments = request.POST.get("comments", "").strip()

    try:
        rating = int(rating)
    except (TypeError, ValueError):
        rating = 0

    if rating not in TicketFeedback.Rating.values:
        messages.error(request, "Please select a valid rating.")
        return redirect(request.META.get("HTTP_REFERER", "/"))

    # Create ticket feedback
    TicketFeedback.objects.create(
        ticket=ticket,
        employee=request.user,
        rating=rating,
        comments=comments
    )

    # Record ticket feedback activity
    log_activity(
        user=request.user,
        category=ActivityLog.Category.TICKET_MANAGEMENT,
        action="TICKET_FEEDBACK_SUBMITTED",
        description=(
            f"{request.user.username} submitted feedback "
            f"for ticket '{ticket.title}'."
        ),
        target_type="Ticket",
        target_id=ticket.uuid
    )

    messages.success(
        request,
        "Thank you! Your feedback has been submitted successfully."
    )

    return redirect(request.META.get("HTTP_REFERER", "/"))

