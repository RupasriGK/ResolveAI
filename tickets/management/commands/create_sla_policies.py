from django.core.management.base import BaseCommand
from tickets.models import SLAPolicy


class Command(BaseCommand):
    help = "Create default SLA policies"

    def handle(self, *args, **kwargs):
        policies = [
            {
                "priority": "CRITICAL",
                "response_time_minutes": 15,
                "resolution_time_minutes": 240,
            },
            {
                "priority": "HIGH",
                "response_time_minutes": 30,
                "resolution_time_minutes": 480,
            },
            {
                "priority": "MEDIUM",
                "response_time_minutes": 120,
                "resolution_time_minutes": 1440,
            },
            {
                "priority": "LOW",
                "response_time_minutes": 240,
                "resolution_time_minutes": 2880,
            },
        ]

        for policy in policies:
            SLAPolicy.objects.update_or_create(
                priority=policy["priority"],
                defaults={
                    "response_time_minutes": policy["response_time_minutes"],
                    "resolution_time_minutes": policy["resolution_time_minutes"],
                    "is_active": True,
                },
            )

        self.stdout.write(
            self.style.SUCCESS("Default SLA policies created successfully!")
        )