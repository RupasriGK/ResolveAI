from django import template

register = template.Library()


@register.filter
def minutes_to_readable(minutes):
    if minutes is None:
        return "Not configured"

    try:
        minutes = int(minutes)
    except (TypeError, ValueError):
        return "Not configured"

    if minutes >= 1440 and minutes % 1440 == 0:
        days = minutes // 1440
        return f"{days} day{'s' if days != 1 else ''}"

    if minutes >= 60 and minutes % 60 == 0:
        hours = minutes // 60
        return f"{hours} hour{'s' if hours != 1 else ''}"

    return f"{minutes} minutes"