
from django.utils import timezone


def calculate_sla_status(ticket, sla_type):
    """
    Calculate the SLA status for response or resolution.

    Possible statuses:
    ON_TRACK, AT_RISK, BREACHED, MET, NOT_CONFIGURED
    """

    if not ticket.sla_policy:
        return "NOT_CONFIGURED"

    now = timezone.now()

    # Select the correct SLA deadline and completion time
    if sla_type == "response":
        deadline = ticket.response_deadline
        completed_at = ticket.first_response_at
        allowed_minutes = ticket.sla_policy.response_time_minutes

    elif sla_type == "resolution":
        deadline = ticket.resolution_deadline
        completed_at = ticket.resolved_at
        allowed_minutes = ticket.sla_policy.resolution_time_minutes

    else:
        raise ValueError("Invalid SLA type")

    if not deadline:
        return "NOT_CONFIGURED"

    # Check whether the required action was completed
    if completed_at:
        if completed_at <= deadline:
            return "MET"
        return "BREACHED"

    # Check whether the deadline has passed
    if now >= deadline:
        return "BREACHED"

    # Calculate remaining time
    remaining_seconds = (deadline - now).total_seconds()

    # At risk when 25% or less of the original SLA time remains
    risk_threshold_seconds = allowed_minutes * 60 * 0.25

    if remaining_seconds <= risk_threshold_seconds:
        return "AT_RISK"

    return "ON_TRACK"


def get_ticket_sla_status(ticket):
    """
    Return both response and resolution SLA statuses.
    """

    return {
        "response_status": calculate_sla_status(
            ticket,
            "response"
        ),

        "resolution_status": calculate_sla_status(
            ticket,
            "resolution"
        ),
    }
