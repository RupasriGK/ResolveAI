
from datetime import date
from django.core.paginator import Paginator
from django.contrib.auth.decorators import login_required
from django.shortcuts import render, redirect, get_object_or_404
from django.utils import timezone
from django.db.models import Q, Count, Avg
from django.contrib import messages
from accounts.models import User
from tickets.models import Ticket, TicketMessage, TicketFeedback
from django.http import JsonResponse
from django.views.decorators.http import require_POST
from django.urls import reverse
from knowledge.models import KnowledgeArticle, KnowledgeCategory
from tickets.services.sla_monitor import get_ticket_sla_status

from .models import ActivityLog
from .services import log_activity

@login_required
def admin_dashboard(request):
    if request.user.role != User.Role.ADMIN and not request.user.is_superuser:
        return redirect("login")

    # User Statistics
    total_users = User.objects.count()
    total_employees = User.objects.filter(role=User.Role.EMPLOYEE).count()
    total_agents = User.objects.filter(role=User.Role.IT_AGENT).count()
    total_admins = User.objects.filter(role=User.Role.ADMIN).count()

    # Ticket Statistics
    total_tickets = Ticket.objects.count()

    open_tickets = Ticket.objects.filter(
        status=Ticket.Status.OPEN
    ).count()

    in_progress_tickets = Ticket.objects.filter(
        status=Ticket.Status.IN_PROGRESS
    ).count()

    resolved_tickets = Ticket.objects.filter(
        status=Ticket.Status.RESOLVED
    ).count()

    # Recent Tickets
    recent_tickets = Ticket.objects.select_related(
        "created_by",
        "assigned_to"
    ).order_by("-created_at")[:5]

    # Recent Activity
    activities = []

    recent_created_tickets = Ticket.objects.select_related(
        "created_by"
    ).order_by("-created_at")[:10]

    for ticket in recent_created_tickets:
        activities.append({
            "type": "ticket_created",
            "title": "New ticket created",
            "description": ticket.title,
            "user": ticket.created_by,
            "timestamp": ticket.created_at,
            "ticket_uuid": ticket.uuid,
        })

    recent_resolved_tickets = Ticket.objects.filter(
        resolved_at__isnull=False
    ).select_related(
        "created_by",
        "assigned_to"
    ).order_by("-resolved_at")[:10]

    for ticket in recent_resolved_tickets:
        activities.append({
            "type": "ticket_resolved",
            "title": "Ticket resolved",
            "description": ticket.title,
            "user": ticket.assigned_to or ticket.created_by,
            "timestamp": ticket.resolved_at,
            "ticket_uuid": ticket.uuid,
        })

    recent_messages = TicketMessage.objects.select_related(
        "sender",
        "ticket"
    ).order_by("-created_at")[:10]

    for message in recent_messages:
        activities.append({
            "type": "message",
            "title": "New ticket message",
            "description": message.message,
            "user": message.sender,
            "timestamp": message.created_at,
            "ticket_uuid": message.ticket.uuid,
        })

    activities.sort(
        key=lambda activity: activity["timestamp"],
        reverse=True
    )

    recent_activities = activities[:8]

    # =========================
    # TICKET FEEDBACK ANALYTICS
    # =========================

    total_feedback = TicketFeedback.objects.count()

    average_rating = TicketFeedback.objects.aggregate(
        average=Avg("rating")
    )["average"] or 0

    average_rating = round(average_rating, 1)

    excellent_feedback = TicketFeedback.objects.filter(rating=5).count()
    good_feedback = TicketFeedback.objects.filter(rating=4).count()
    average_feedback = TicketFeedback.objects.filter(rating=3).count()
    poor_feedback = TicketFeedback.objects.filter(rating=2).count()
    very_poor_feedback = TicketFeedback.objects.filter(rating=1).count()

    positive_feedback = good_feedback + excellent_feedback

    negative_feedback = poor_feedback + very_poor_feedback

    positive_percentage = (
        round((positive_feedback / total_feedback) * 100)
        if total_feedback else 0
    )

    negative_percentage = (
        round((negative_feedback / total_feedback) * 100)
        if total_feedback else 0
    )


    # Individual rating percentages

    excellent_percentage = (
        round((excellent_feedback / total_feedback) * 100)
        if total_feedback else 0
    )

    good_percentage = (
        round((good_feedback / total_feedback) * 100)
        if total_feedback else 0
    )

    average_percentage = (
        round((average_feedback / total_feedback) * 100)
        if total_feedback else 0
    )

    poor_percentage = (
        round((poor_feedback / total_feedback) * 100)
        if total_feedback else 0
    )

    very_poor_percentage = (
        round((very_poor_feedback / total_feedback) * 100)
        if total_feedback else 0
    )


    recent_feedback = TicketFeedback.objects.select_related(
        "ticket",
        "employee",
        "ticket__assigned_to"
    ).order_by("-created_at")[:5]


    # =========================
    # SLA PERFORMANCE ANALYTICS
    # =========================

    sla_tickets = Ticket.objects.select_related(
        "sla_policy"
    ).all()

    total_sla_configured = 0
    response_sla_met = 0
    resolution_sla_met = 0
    sla_breached_tickets = 0
    sla_at_risk_tickets = 0

    resolved_sla_tickets = 0
    resolved_within_sla = 0

    for ticket in sla_tickets:

        if not ticket.sla_policy:
            continue

        total_sla_configured += 1

        ticket_sla = get_ticket_sla_status(ticket)

        response_status = ticket_sla["response_status"]
        resolution_status = ticket_sla["resolution_status"]

        # Response SLA
        if response_status == "MET":
            response_sla_met += 1

        # Resolution SLA
        if resolution_status == "MET":
            resolution_sla_met += 1

        # Count a ticket only once if either SLA is breached
        if (
            response_status == "BREACHED"
            or resolution_status == "BREACHED"
        ):
            sla_breached_tickets += 1

        # Count a ticket only once if either SLA is at risk
        elif (
            response_status == "AT_RISK"
            or resolution_status == "AT_RISK"
        ):
            sla_at_risk_tickets += 1

        # Resolved ticket compliance
        if ticket.status == Ticket.Status.RESOLVED:
            resolved_sla_tickets += 1

            if resolution_status == "MET":
                resolved_within_sla += 1

    sla_compliance_percentage = (
        round(
            (resolved_within_sla / resolved_sla_tickets) * 100,
            1
        )
        if resolved_sla_tickets else 0
    )


    # Dashboard Context
    context = {
        "total_users": total_users,
        "total_employees": total_employees,
        "total_agents": total_agents,
        "total_admins": total_admins,

        "total_tickets": total_tickets,
        "open_tickets": open_tickets,
        "in_progress_tickets": in_progress_tickets,
        "resolved_tickets": resolved_tickets,

        "recent_tickets": recent_tickets,
        "recent_activities": recent_activities,

                # Feedback Analytics
        "total_feedback": total_feedback,
        "average_rating": average_rating,

        "excellent_feedback": excellent_feedback,
        "good_feedback": good_feedback,
        "average_feedback": average_feedback,
        "poor_feedback": poor_feedback,
        "very_poor_feedback": very_poor_feedback,

        "positive_feedback": positive_feedback,
        "negative_feedback": negative_feedback,

        "positive_percentage": positive_percentage,
        "negative_percentage": negative_percentage,

        "recent_feedback": recent_feedback,

        "excellent_percentage": excellent_percentage,
        "good_percentage": good_percentage,
        "average_percentage": average_percentage,
        "poor_percentage": poor_percentage,
        "very_poor_percentage": very_poor_percentage,


        # SLA Performance Analytics
        "total_sla_configured": total_sla_configured,
        "response_sla_met": response_sla_met,
        "resolution_sla_met": resolution_sla_met,
        "sla_breached_tickets": sla_breached_tickets,
        "sla_at_risk_tickets": sla_at_risk_tickets,
        "resolved_sla_tickets": resolved_sla_tickets,
        "resolved_within_sla": resolved_within_sla,
        "sla_compliance_percentage": sla_compliance_percentage,

    }

    return render(
        request,
        "admin_dashboard/dashboard.html",
        context
    )


@login_required
def admin_analytics(request):
    if request.user.role != User.Role.ADMIN and not request.user.is_superuser:
        return redirect("login")

    # Ticket Status Analytics
    status_labels = ["Open", "In Progress", "Resolved"]

    status_data = [
        Ticket.objects.filter(status=Ticket.Status.OPEN).count(),
        Ticket.objects.filter(status=Ticket.Status.IN_PROGRESS).count(),
        Ticket.objects.filter(status=Ticket.Status.RESOLVED).count(),
    ]

    # Ticket Priority Analytics
    priority_labels = ["Low", "Medium", "High", "Critical"]

    priority_data = [
        Ticket.objects.filter(priority=Ticket.Priority.LOW).count(),
        Ticket.objects.filter(priority=Ticket.Priority.MEDIUM).count(),
        Ticket.objects.filter(priority=Ticket.Priority.HIGH).count(),
        Ticket.objects.filter(priority=Ticket.Priority.CRITICAL).count(),
    ]

    # Monthly Ticket Trend - Last 6 Months
    today = timezone.localdate()
    month_ranges = []

    for offset in range(5, -1, -1):
        month_number = today.month - offset
        year = today.year

        while month_number <= 0:
            month_number += 12
            year -= 1

        month_ranges.append((year, month_number))

    monthly_labels = []
    monthly_data = []

    for year, month in month_ranges:
        monthly_labels.append(
            date(year, month, 1).strftime("%b %Y")
        )

        monthly_count = Ticket.objects.filter(
            created_at__year=year,
            created_at__month=month
        ).count()

        monthly_data.append(monthly_count)

    # User Role Analytics
    user_labels = ["Employees", "IT Agents", "Administrators"]

    user_data = [
        User.objects.filter(role=User.Role.EMPLOYEE).count(),
        User.objects.filter(role=User.Role.IT_AGENT).count(),
        User.objects.filter(role=User.Role.ADMIN).count(),
    ]

    context = {
        "total_users": User.objects.count(),
        "total_tickets": Ticket.objects.count(),

        "open_tickets": status_data[0],
        "in_progress_tickets": status_data[1],
        "resolved_tickets": status_data[2],

        "status_labels": status_labels,
        "status_data": status_data,

        "priority_labels": priority_labels,
        "priority_data": priority_data,

        "monthly_labels": monthly_labels,
        "monthly_data": monthly_data,

        "user_labels": user_labels,
        "user_data": user_data,
    }

    return render(
        request,
        "admin_dashboard/analytics.html",
        context
    )


@login_required
def admin_users(request):
    if request.user.role != User.Role.ADMIN and not request.user.is_superuser:
        return redirect("login")

    # -------------------------
    # User Statistics
    # -------------------------
    total_users = User.objects.count()

    total_employees = User.objects.filter(
        role=User.Role.EMPLOYEE
    ).count()

    total_agents = User.objects.filter(
        role=User.Role.IT_AGENT
    ).count()

    total_admins = User.objects.filter(
        role=User.Role.ADMIN
    ).count()

    active_users = User.objects.filter(
        is_active=True
    ).count()

    inactive_users = User.objects.filter(
        is_active=False
    ).count()

    # -------------------------
    # Search
    # -------------------------
    search_query = request.GET.get("search", "").strip()

    users = User.objects.all()

    if search_query:
        users = users.filter(
            Q(username__icontains=search_query)
            | Q(email__icontains=search_query)
            | Q(first_name__icontains=search_query)
            | Q(last_name__icontains=search_query)
        )

    # -------------------------
    # Role Filter
    # -------------------------
    selected_role = request.GET.get("role", "").strip()

    valid_roles = [
        User.Role.EMPLOYEE,
        User.Role.IT_AGENT,
        User.Role.ADMIN,
    ]

    if selected_role in valid_roles:
        users = users.filter(role=selected_role)

    # -------------------------
    # User Ordering
    # -------------------------
    users = users.order_by("-date_joined")

    # -------------------------
    # Context
    # -------------------------
    context = {
        "users": users,

        "total_users": total_users,
        "total_employees": total_employees,
        "total_agents": total_agents,
        "total_admins": total_admins,

        "active_users": active_users,
        "inactive_users": inactive_users,

        "search_query": search_query,
        "selected_role": selected_role,
    }

    return render(
        request,
        "admin_dashboard/users.html",
        context
    )



@login_required
def admin_user_detail(request, user_id):
    if request.user.role != User.Role.ADMIN and not request.user.is_superuser:
        return redirect("login")

    user = get_object_or_404(User, id=user_id)

    context = {
        "user_detail": user,
    }

    return render(
        request,
        "admin_dashboard/user_detail.html",
        context
    )


@login_required
def admin_edit_user(request, user_id):
    if request.user.role != User.Role.ADMIN and not request.user.is_superuser:
        return redirect("login")

    user = get_object_or_404(User, id=user_id)

    if request.method == "POST":
        first_name = request.POST.get("first_name", "").strip()
        last_name = request.POST.get("last_name", "").strip()
        email = request.POST.get("email", "").strip()
        role = request.POST.get("role", "").strip()

        valid_roles = [
            User.Role.EMPLOYEE,
            User.Role.IT_AGENT,
            User.Role.ADMIN,
        ]

        if role not in valid_roles:
            return render(
                request,
                "admin_dashboard/edit_user.html",
                {
                    "user_detail": user,
                    "error": "Please select a valid role.",
                }
            )

        # Check whether email is already used
        if User.objects.filter(email=email).exclude(id=user.id).exists():
            return render(
                request,
                "admin_dashboard/edit_user.html",
                {
                    "user_detail": user,
                    "error": "This email address is already registered.",
                }
            )

        # Store old values
        old_first_name = user.first_name
        old_last_name = user.last_name
        old_email = user.email
        old_role = user.role

        # Update user details
        user.first_name = first_name
        user.last_name = last_name
        user.email = email
        user.role = role

        user.save()

        # Identify changed fields
        changed_fields = []

        if old_first_name != first_name:
            changed_fields.append("First name")

        if old_last_name != last_name:
            changed_fields.append("Last name")

        if old_email != email:
            changed_fields.append("Email")

        if old_role != role:
            changed_fields.append("Role")

        # Record activity
        if changed_fields:
            log_activity(
                user=request.user,
                category=ActivityLog.Category.USER_MANAGEMENT,
                action="USER_UPDATED",
                description=(
                    f"Admin updated {user.username}'s account. "
                    f"Changed fields: {', '.join(changed_fields)}."
                ),
                target_type="User",
                target_id=user.id
            )

        messages.success(request, "User updated successfully.")

        return redirect(
            "admin_dashboard:user_detail",
            user_id=user.id
        )

    return render(
        request,
        "admin_dashboard/edit_user.html",
        {
            "user_detail": user,
        }
    )


@login_required
@require_POST
def toggle_user_status(request, user_id):
    if request.user.role != User.Role.ADMIN and not request.user.is_superuser:
        return redirect("login")

    user = get_object_or_404(User, id=user_id)

    # Prevent Admin from deactivating their own account
    if user.id == request.user.id:
        return redirect(
            "admin_dashboard:user_detail",
            user_id=user.id
        )

    # Prevent deactivating the last active Admin
    if user.role == User.Role.ADMIN and user.is_active:
        active_admins = User.objects.filter(
            role=User.Role.ADMIN,
            is_active=True
        ).exclude(id=user.id).count()

        if active_admins == 0:
            return redirect(
                "admin_dashboard:user_detail",
                user_id=user.id
            )

    # Toggle account status
    user.is_active = not user.is_active
    user.save(update_fields=["is_active"])

    # Record activity
    if user.is_active:
        action = "USER_ACTIVATED"
        description = (
            f"Admin activated the account of {user.username}."
        )
    else:
        action = "USER_DEACTIVATED"
        description = (
            f"Admin deactivated the account of {user.username}."
        )

    log_activity(
        user=request.user,
        category=ActivityLog.Category.USER_MANAGEMENT,
        action=action,
        description=description,
        target_type="User",
        target_id=user.id
    )

    messages.success(
        request,
        f"User account {'activated' if user.is_active else 'deactivated'} successfully."
    )

    return redirect(
        "admin_dashboard:user_detail",
        user_id=user.id
    )

@login_required
def admin_it_agents(request):
    # Admin permission check
    if request.user.role != User.Role.ADMIN and not request.user.is_superuser:
        return redirect("login")

    # Get all IT Agents
    agents = User.objects.filter(
        role=User.Role.IT_AGENT
    ).annotate(
        total_assigned_tickets=Count("assigned_tickets", distinct=True)
    ).order_by("-date_joined")

    # Agent statistics
    total_agents = User.objects.filter(
        role=User.Role.IT_AGENT
    ).count()

    active_agents = User.objects.filter(
        role=User.Role.IT_AGENT,
        is_active=True
    ).count()

    inactive_agents = User.objects.filter(
        role=User.Role.IT_AGENT,
        is_active=False
    ).count()

    # Total tickets assigned to IT Agents
    total_assigned_tickets = Ticket.objects.filter(
        assigned_to__role=User.Role.IT_AGENT
    ).count()

    context = {
        "agents": agents,
        "total_agents": total_agents,
        "active_agents": active_agents,
        "inactive_agents": inactive_agents,
        "total_assigned_tickets": total_assigned_tickets,
    }

    return render(
        request,
        "admin_dashboard/it_agents.html",
        context
    )

@login_required
def admin_agent_detail(request, user_id):
    # Admin permission check
    if request.user.role != User.Role.ADMIN and not request.user.is_superuser:
        return redirect("login")

    agent = get_object_or_404(
        User,
        id=user_id,
        role=User.Role.IT_AGENT
    )

    # Tickets assigned to this agent
    assigned_tickets = Ticket.objects.filter(
        assigned_to=agent
    ).order_by("-created_at")

    # Workload statistics
    total_tickets = assigned_tickets.count()

    open_tickets = assigned_tickets.filter(
        status=Ticket.Status.OPEN
    ).count()

    in_progress_tickets = assigned_tickets.filter(
        status=Ticket.Status.IN_PROGRESS
    ).count()

    resolved_tickets = assigned_tickets.filter(
        status=Ticket.Status.RESOLVED
    ).count()

    context = {
        "agent": agent,
        "assigned_tickets": assigned_tickets,
        "total_tickets": total_tickets,
        "open_tickets": open_tickets,
        "in_progress_tickets": in_progress_tickets,
        "resolved_tickets": resolved_tickets,
    }

    return render(
        request,
        "admin_dashboard/agent_detail.html",
        context
    )


@login_required
def admin_all_tickets(request):
    # Admin access check
    if request.user.role != User.Role.ADMIN and not request.user.is_superuser:
        return redirect("login")

    tickets = Ticket.objects.all().order_by("-created_at")

    # Overall statistics (not affected by filters)
    total_tickets = Ticket.objects.count()
    open_tickets = Ticket.objects.filter(status=Ticket.Status.OPEN).count()
    in_progress_tickets = Ticket.objects.filter(status=Ticket.Status.IN_PROGRESS).count()
    resolved_tickets = Ticket.objects.filter(status=Ticket.Status.RESOLVED).count()

    # Search
    search_query = request.GET.get("search", "").strip()

    if search_query:
        tickets = tickets.filter(
            Q(title__icontains=search_query)
            | Q(created_by__username__icontains=search_query)
            | Q(created_by__email__icontains=search_query)
            | Q(assigned_to__username__icontains=search_query)
            | Q(assigned_to__email__icontains=search_query)
        )

        # Search using UUID if the input is a valid UUID
        try:
            from uuid import UUID

            ticket_uuid = UUID(search_query)
            tickets = Ticket.objects.filter(
                Q(uuid=ticket_uuid)
                | Q(title__icontains=search_query)
                | Q(created_by__username__icontains=search_query)
                | Q(created_by__email__icontains=search_query)
                | Q(assigned_to__username__icontains=search_query)
                | Q(assigned_to__email__icontains=search_query)
            ).order_by("-created_at")

        except ValueError:
            pass

    # Status filter
    selected_status = request.GET.get("status", "")

    valid_statuses = [
        choice[0] for choice in Ticket._meta.get_field("status").choices
    ]

    if selected_status in valid_statuses:
        tickets = tickets.filter(status=selected_status)
    else:
        selected_status = ""

    # Priority filter
    selected_priority = request.GET.get("priority", "")

    valid_priorities = [
        choice[0] for choice in Ticket._meta.get_field("priority").choices
    ]

    if selected_priority in valid_priorities:
        tickets = tickets.filter(priority=selected_priority)
    else:
        selected_priority = ""

    context = {
        "tickets": tickets,
        "total_tickets": total_tickets,
        "open_tickets": open_tickets,
        "in_progress_tickets": in_progress_tickets,
        "resolved_tickets": resolved_tickets,
        "search_query": search_query,
        "selected_status": selected_status,
        "selected_priority": selected_priority,
        "status_choices": Ticket._meta.get_field("status").choices,
        "priority_choices": Ticket._meta.get_field("priority").choices,
    }

    return render(request, "admin_dashboard/all_tickets.html", context)


@login_required
def admin_ticket_detail(request, ticket_id):

    # Admin access check
    if request.user.role != User.Role.ADMIN and not request.user.is_superuser:
        return redirect("login")

    # Get the selected ticket
    ticket = get_object_or_404(Ticket, id=ticket_id)

    # Get ticket conversation messages
    messages = TicketMessage.objects.filter(
        ticket=ticket
    ).order_by("created_at")

    agents = User.objects.filter(
        role=User.Role.IT_AGENT
    ).order_by("username")

    context = {
        "ticket": ticket,
        "messages": messages,
        "agents": agents,
    }

    return render(
        request,
        "admin_dashboard/ticket_detail.html",
        context
    )



@login_required
@require_POST
def admin_update_ticket(request, ticket_id):

    # Admin access check
    if request.user.role != User.Role.ADMIN and not request.user.is_superuser:
        return redirect("login")

    # Get the ticket
    ticket = get_object_or_404(Ticket, id=ticket_id)

    # Get submitted values
    new_status = request.POST.get("status")
    agent_id = request.POST.get("assigned_to")
    resolution_notes = request.POST.get("resolution_notes", "").strip()

    # Validate status
    valid_statuses = [
        choice[0] for choice in Ticket.Status.choices
    ]

    if new_status not in valid_statuses:
        messages.error(request, "Invalid ticket status.")
        return redirect(
            "admin_dashboard:ticket_detail",
            ticket_id=ticket.id
        )

    # Validate assigned IT Agent
    assigned_agent = None

    if agent_id:
        assigned_agent = get_object_or_404(
            User,
            id=agent_id,
            role=User.Role.IT_AGENT
        )

    # Store old values before updating
    old_status = ticket.status
    old_assigned_to_id = ticket.assigned_to_id

    # Update ticket
    ticket.status = new_status
    ticket.assigned_to = assigned_agent
    ticket.resolution_notes = resolution_notes

    # Handle resolution timestamp
    if new_status == Ticket.Status.RESOLVED:

        if old_status != Ticket.Status.RESOLVED:
            ticket.resolved_at = timezone.now()

    else:
        ticket.resolved_at = None

    # Save changes
    ticket.save()

    # --------------------------------
    # ACTIVITY LOG: TICKET ASSIGNMENT
    # --------------------------------

    if old_assigned_to_id != ticket.assigned_to_id:

        if assigned_agent:
            action = "TICKET_ASSIGNED"
            description = (
                f"Admin assigned ticket '{ticket.title}' "
                f"to IT Agent {assigned_agent.username}."
            )
        else:
            action = "TICKET_UNASSIGNED"
            description = (
                f"Admin removed the IT Agent assignment "
                f"from ticket '{ticket.title}'."
            )

        log_activity(
            user=request.user,
            category=ActivityLog.Category.TICKET_MANAGEMENT,
            action=action,
            description=description,
            target_type="Ticket",
            target_id=ticket.id
        )

    # --------------------------------
    # ACTIVITY LOG: TICKET STATUS
    # --------------------------------

    if old_status != new_status:

        if new_status == Ticket.Status.RESOLVED:
            action = "TICKET_RESOLVED"
            description = (
                f"Admin resolved ticket '{ticket.title}'."
            )

        else:
            action = "TICKET_STATUS_UPDATED"
            description = (
                f"Admin changed ticket '{ticket.title}' "
                f"status from {old_status} to {new_status}."
            )

        log_activity(
            user=request.user,
            category=ActivityLog.Category.TICKET_MANAGEMENT,
            action=action,
            description=description,
            target_type="Ticket",
            target_id=ticket.id
        )

    messages.success(request, "Ticket updated successfully!")

    return redirect(
        "admin_dashboard:ticket_detail",
        ticket_id=ticket.id
    )


@login_required
def admin_knowledge_base(request):

    # Admin access check
    if request.user.role != User.Role.ADMIN and not request.user.is_superuser:
        return redirect("login")

    # Get all articles
    articles = KnowledgeArticle.objects.select_related(
        "category",
        "created_by",
        "updated_by"
    ).all()

    # Search
    search_query = request.GET.get("search", "").strip()

    if search_query:
        articles = articles.filter(
            Q(title__icontains=search_query) |
            Q(summary__icontains=search_query) |
            Q(content__icontains=search_query)
        )

    # Status filter
    status_filter = request.GET.get("status", "")

    if status_filter in [
        choice[0] for choice in KnowledgeArticle.Status.choices
    ]:
        articles = articles.filter(status=status_filter)

    # Category filter
    category_filter = request.GET.get("category", "")

    if category_filter:
        articles = articles.filter(
            category__id=category_filter
        )

    # Statistics
    total_articles = KnowledgeArticle.objects.count()

    published_articles = KnowledgeArticle.objects.filter(
        status=KnowledgeArticle.Status.PUBLISHED
    ).count()

    draft_articles = KnowledgeArticle.objects.filter(
        status=KnowledgeArticle.Status.DRAFT
    ).count()

    archived_articles = KnowledgeArticle.objects.filter(
        status=KnowledgeArticle.Status.ARCHIVED
    ).count()

    # Categories
    categories = KnowledgeCategory.objects.all()

    # -----------------------------------------
    # AJAX PAGINATION
    # -----------------------------------------

    paginator = Paginator(articles, 10)

    page_number = request.GET.get("page", 1)

    page_obj = paginator.get_page(page_number)

    # Handle AJAX request
    if request.headers.get("x-requested-with") == "XMLHttpRequest":

        articles_data = []

        for article in page_obj:

            articles_data.append({
                "id": str(article.id),
                "title": article.title,
                "summary": article.summary or "",
                "category": article.category.name,
                "status": article.get_status_display(),
                "author": (
                    article.created_by.username
                    if article.created_by
                    else "Unknown"
                ),
                "updated_at": article.updated_at.strftime("%b %d, %Y"),

                "view_url": reverse(
                    "admin_dashboard:view_knowledge_article",
                    args=[article.id]
                ),

                "edit_url": reverse(
                    "admin_dashboard:edit_knowledge_article",
                    args=[article.id]
                ),

                "delete_url": reverse(
                    "admin_dashboard:delete_knowledge_article",
                    args=[article.id]
                ),
            })

        return JsonResponse({
            "articles": articles_data,

            "pagination": {
                "current_page": page_obj.number,
                "total_pages": paginator.num_pages,
                "has_previous": page_obj.has_previous(),
                "has_next": page_obj.has_next(),

                "previous_page": (
                    page_obj.previous_page_number()
                    if page_obj.has_previous()
                    else None
                ),

                "next_page": (
                    page_obj.next_page_number()
                    if page_obj.has_next()
                    else None
                ),

                "total_articles": paginator.count,
            }
        })

    # -----------------------------------------
    # NORMAL PAGE RENDERING
    # -----------------------------------------

    context = {
        "articles": page_obj,
        "page_obj": page_obj,

        "categories": categories,
        "search_query": search_query,
        "status_filter": status_filter,
        "category_filter": category_filter,

        "total_articles": total_articles,
        "published_articles": published_articles,
        "draft_articles": draft_articles,
        "archived_articles": archived_articles,
    }

    return render(
        request,
        "admin_dashboard/knowledge_base.html",
        context
    )

from django.utils.text import slugify

@login_required
def admin_create_knowledge_article(request):

    # Admin access check
    if request.user.role != User.Role.ADMIN and not request.user.is_superuser:
        return redirect("login")

    categories = KnowledgeCategory.objects.all()

    if request.method == "POST":

        title = request.POST.get("title", "").strip()
        category_id = request.POST.get("category")
        summary = request.POST.get("summary", "").strip()
        content = request.POST.get("content", "").strip()
        status = request.POST.get("status", "DRAFT")

        # Validate required fields
        if not title or not category_id or not content:
            messages.error(
                request,
                "Title, category, and article content are required."
            )
            return render(
                request,
                "admin_dashboard/create_knowledge_article.html",
                {"categories": categories}
            )

        # Validate status
        valid_statuses = [
            choice[0] for choice in KnowledgeArticle.Status.choices
        ]

        if status not in valid_statuses:
            messages.error(request, "Invalid article status.")
            return render(
                request,
                "admin_dashboard/create_knowledge_article.html",
                {"categories": categories}
            )

        # Validate category
        category = get_object_or_404(
            KnowledgeCategory,
            id=category_id
        )

        # Generate unique slug
        base_slug = slugify(title)
        unique_slug = base_slug
        counter = 1

        while KnowledgeArticle.objects.filter(slug=unique_slug).exists():
            unique_slug = f"{base_slug}-{counter}"
            counter += 1

        # Create article
        article = KnowledgeArticle(
            title=title,
            slug=unique_slug,
            category=category,
            summary=summary,
            content=content,
            status=status,
            created_by=request.user,
            updated_by=request.user,
        )

        # Set publication date
        if status == KnowledgeArticle.Status.PUBLISHED:
            article.published_at = timezone.now()

        article.save()

        messages.success(request, "Knowledge article created successfully!")

        return redirect("admin_dashboard:knowledge_base")

    context = {
        "categories": categories,
    }

    return render(
        request,
        "admin_dashboard/create_knowledge_article.html",
        context
    )


@login_required
def admin_view_knowledge_article(request, article_id):
    # Admin access check
    if request.user.role != User.Role.ADMIN and not request.user.is_superuser:
        return redirect("login")

    # Get the article
    article = get_object_or_404(
        KnowledgeArticle.objects.select_related(
            "category",
            "created_by",
            "updated_by"
        ),
        id=article_id
    )

    context = {
        "article": article,
    }

    return render(
        request,
        "admin_dashboard/view_knowledge_article.html",
        context
    )


@login_required
def admin_edit_knowledge_article(request, article_id):

    # Admin access check
    if request.user.role != User.Role.ADMIN and not request.user.is_superuser:
        return redirect("login")

    # Fetch article
    article = get_object_or_404(
        KnowledgeArticle.objects.select_related("category"),
        id=article_id
    )

    categories = KnowledgeCategory.objects.all()

    if request.method == "POST":

        title = request.POST.get("title", "").strip()
        category_id = request.POST.get("category")
        summary = request.POST.get("summary", "").strip()
        content = request.POST.get("content", "").strip()
        status = request.POST.get("status", KnowledgeArticle.Status.DRAFT)

        # Validate required fields
        if not title or not category_id or not content:
            messages.error(request, "Title, category, and content are required.")

        elif status not in [
            choice[0] for choice in KnowledgeArticle.Status.choices
        ]:
            messages.error(request, "Invalid article status.")

        else:
            category = get_object_or_404(
                KnowledgeCategory,
                id=category_id
            )

            # Update article fields
            article.title = title
            article.category = category
            article.summary = summary
            article.content = content
            article.status = status
            article.updated_by = request.user

            # Set published date when publishing for the first time
            if status == KnowledgeArticle.Status.PUBLISHED:
                if not article.published_at:
                    article.published_at = timezone.now()

            article.save()

            messages.success(request, "Knowledge article updated successfully!")

            return redirect(
                "admin_dashboard:view_knowledge_article",
                article_id=article.id
            )

    context = {
        "article": article,
        "categories": categories,
    }

    return render(
        request,
        "admin_dashboard/edit_knowledge_article.html",
        context
    )


@login_required
@require_POST
def admin_delete_knowledge_article(request, article_id):
    if request.user.role != User.Role.ADMIN and not request.user.is_superuser:
        return redirect("login")

    article = get_object_or_404(
        KnowledgeArticle,
        id=article_id
    )

    article.delete()

    messages.success(request, "Knowledge article deleted successfully!")

    return redirect("admin_dashboard:knowledge_base")



@login_required
def admin_activity_logs(request):

    # Admin access check
    if request.user.role != User.Role.ADMIN and not request.user.is_superuser:
        return redirect("login")

    # Get all activity logs
    logs = ActivityLog.objects.select_related(
        "user"
    ).all()

    # Search filter
    search_query = request.GET.get("search", "").strip()

    if search_query:
        logs = logs.filter(
            Q(user__username__icontains=search_query)
            | Q(action__icontains=search_query)
            | Q(description__icontains=search_query)
            | Q(target_type__icontains=search_query)
            | Q(target_id__icontains=search_query)
        )

    # Category filter
    selected_category = request.GET.get("category", "").strip()

    valid_categories = [
        choice[0] for choice in ActivityLog.Category.choices
    ]

    if selected_category in valid_categories:
        logs = logs.filter(category=selected_category)
    else:
        selected_category = ""

    # Date filters
    start_date = request.GET.get("start_date", "").strip()
    end_date = request.GET.get("end_date", "").strip()

    if start_date:
        logs = logs.filter(created_at__date__gte=start_date)

    if end_date:
        logs = logs.filter(created_at__date__lte=end_date)

    # Statistics
    total_logs = ActivityLog.objects.count()

    user_management_logs = ActivityLog.objects.filter(
        category=ActivityLog.Category.USER_MANAGEMENT
    ).count()

    ticket_management_logs = ActivityLog.objects.filter(
        category=ActivityLog.Category.TICKET_MANAGEMENT
    ).count()

    authentication_logs = ActivityLog.objects.filter(
        category=ActivityLog.Category.AUTHENTICATION
    ).count()

    # Pagination
    paginator = Paginator(logs, 15)

    page_number = request.GET.get("page", 1)
    page_obj = paginator.get_page(page_number)

    context = {
        "logs": page_obj,
        "page_obj": page_obj,

        "total_logs": total_logs,
        "user_management_logs": user_management_logs,
        "ticket_management_logs": ticket_management_logs,
        "authentication_logs": authentication_logs,

        "search_query": search_query,
        "selected_category": selected_category,
        "category_choices": ActivityLog.Category.choices,

        "start_date": start_date,
        "end_date": end_date,
    }

    return render(
        request,
        "admin_dashboard/activity_logs.html",
        context
    )
