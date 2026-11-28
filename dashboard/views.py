
from django.shortcuts import render
from django.contrib.auth.decorators import login_required
from django.http import Http404

from tickets.models import Ticket


@login_required
def employee_dashboard(request, user_uuid):

    # Prevent employees from accessing another employee's dashboard
    if request.user.id != user_uuid:
        raise Http404("Dashboard not found")

    employee_tickets = Ticket.objects.filter(
        created_by=request.user
    )

    context = {
        "username": request.user.username,

        "total_tickets": employee_tickets.count(),

        "open_tickets": employee_tickets.filter(
            status=Ticket.Status.OPEN
        ).count(),

        "in_progress_tickets": employee_tickets.filter(
            status=Ticket.Status.IN_PROGRESS
        ).count(),

        "resolved_tickets": employee_tickets.filter(
            status=Ticket.Status.RESOLVED
        ).count(),
    }

    return render(
        request,
        "dashboard/employee_dashboard.html",
        context
    )


@login_required
def agent_dashboard(request):

    # Restrict dashboard access to IT Agents
    if request.user.role != "IT_AGENT":
        raise Http404("Dashboard not found")

    # Tickets assigned to the logged-in agent
    assigned_tickets = Ticket.objects.filter(
        assigned_to=request.user
    )

    # Tickets waiting for an agent
    unassigned_tickets = Ticket.objects.filter(
        assigned_to__isnull=True,
        status__in=[
            Ticket.Status.OPEN,
            Ticket.Status.IN_PROGRESS
        ]
    )

    # Recent tickets assigned to this agent
    recent_assigned_tickets = assigned_tickets.select_related(
        "created_by"
    ).order_by("-updated_at")[:5]

    # Recent unassigned tickets
    recent_unassigned_tickets = unassigned_tickets.select_related(
        "created_by"
    ).order_by("-created_at")[:5]

    context = {
        "username": request.user.username,

        # Assigned ticket statistics
        "total_assigned_tickets": assigned_tickets.count(),

        "assigned_open_tickets": assigned_tickets.filter(
            status=Ticket.Status.OPEN
        ).count(),

        "assigned_in_progress_tickets": assigned_tickets.filter(
            status=Ticket.Status.IN_PROGRESS
        ).count(),

        "assigned_resolved_tickets": assigned_tickets.filter(
            status=Ticket.Status.RESOLVED
        ).count(),

        # Unassigned ticket queue
        "unassigned_tickets_count": unassigned_tickets.count(),

        # Recent ticket lists
        "recent_assigned_tickets": recent_assigned_tickets,

        "recent_unassigned_tickets": recent_unassigned_tickets,
    }

    return render(
        request,
        "dashboard/agent_dashboard.html",
        context
    )
