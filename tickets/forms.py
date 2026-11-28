
from django import forms
from .models import Ticket, TicketMessage


class TicketCreateForm(forms.ModelForm):

    class Meta:
        model = Ticket

        fields = [
            "title",
            "description",
            "category",
            "priority",
        ]

        widgets = {
            "title": forms.TextInput(attrs={
                "placeholder": "Enter your issue title",
                "class": "form-control",
            }),

            "description": forms.Textarea(attrs={
                "placeholder": "Describe your technical issue in detail...",
                "class": "form-control",
                "rows": 5,
            }),

            "category": forms.TextInput(attrs={
                "placeholder": "Example: Hardware, Software, Network",
                "class": "form-control",
            }),

            "priority": forms.Select(attrs={
                "class": "form-control",
            }),
        }


class TicketResolutionForm(forms.ModelForm):

    resolution_notes = forms.CharField(
        required=True,
        widget=forms.Textarea(attrs={
            "placeholder": "Describe how you resolved the employee's issue...",
            "class": "form-control",
            "rows": 5,
        }),
        label="Resolution Notes"
    )

    class Meta:
        model = Ticket
        fields = ["resolution_notes"]

    def clean_resolution_notes(self):
        notes = self.cleaned_data.get("resolution_notes", "").strip()

        if not notes:
            raise forms.ValidationError(
                "Please enter resolution notes before resolving the ticket."
            )

        return notes


class TicketMessageForm(forms.ModelForm):

    message = forms.CharField(
        required=True,
        widget=forms.Textarea(attrs={
            "placeholder": "Type your message here...",
            "class": "form-control",
            "rows": 3,
        }),
        label="Message"
    )

    class Meta:
        model = TicketMessage
        fields = ["message"]

    def clean_message(self):
        message = self.cleaned_data.get("message", "").strip()

        if not message:
            raise forms.ValidationError(
                "Message cannot be empty."
            )

        return message
