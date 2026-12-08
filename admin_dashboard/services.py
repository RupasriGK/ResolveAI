
from .models import ActivityLog


def log_activity(
    user,
    category,
    action,
    description,
    target_type="",
    target_id=""
):
    """
    Create an activity log entry.
    """

    return ActivityLog.objects.create(
        user=user,
        category=category,
        action=action,
        description=description,
        target_type=str(target_type),
        target_id=str(target_id)
    )
