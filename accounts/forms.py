from django import forms
from .models import User
from .models import User, EmployeeNotificationPreference

class EmployeeProfileForm(forms.ModelForm):

    class Meta:
        model = User

        fields = [
            "first_name",
            "last_name",
            "email",
            "department",
            "phone_number",
        ]

        widgets = {
            "first_name": forms.TextInput(attrs={
                "class": "form-control",
                "placeholder": "Enter first name",
            }),
            "last_name": forms.TextInput(attrs={
                "class": "form-control",
                "placeholder": "Enter last name",
            }),
            "email": forms.EmailInput(attrs={
                "class": "form-control",
                "placeholder": "Enter email address",
            }),
            "department": forms.TextInput(attrs={
                "class": "form-control",
                "placeholder": "Enter department",
            }),
            "phone_number": forms.TextInput(attrs={
                "class": "form-control",
                "placeholder": "Enter phone number",
            }),
        }


class EmployeeNotificationPreferenceForm(forms.ModelForm):

    class Meta:
        model = EmployeeNotificationPreference
        fields = [
            "ticket_updates",
            "agent_replies",
            "ticket_resolutions",
        ]