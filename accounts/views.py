from django.contrib.auth import authenticate, login, logout
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.contrib.auth.password_validation import validate_password
from django.core.exceptions import ValidationError
from django.core.validators import validate_email
from django.shortcuts import redirect, render
from django.views.decorators.http import require_POST


from admin_dashboard.models import ActivityLog
from admin_dashboard.services import log_activity
from .forms import EmployeeProfileForm
from .models import User, EmployeeNotificationPreference
from .models import EmployeeNotificationPreference
from .forms import EmployeeNotificationPreferenceForm

def register_view(request):
    if request.method == "POST":
        username = request.POST.get("username", "").strip()
        email = request.POST.get("email", "").strip()
        department = request.POST.get("department", "").strip()
        password = request.POST.get("password", "")
        confirm_password = request.POST.get("confirm_password", "")
        errors = []

        if not username or len(username) < 3 or len(username) > 150:
            errors.append("Username must be between 3 and 150 characters.")
        elif User.objects.filter(username__iexact=username).exists():
            errors.append("Username already exists.")

        try:
            validate_email(email)
        except ValidationError:
            errors.append("Enter a valid email address.")

        if email and User.objects.filter(email__iexact=email).exists():
            errors.append("An account with this email already exists.")

        allowed_departments = {"IT", "HR", "Finance", "Marketing", "Sales", "Operations", "Other"}
        if department not in allowed_departments:
            errors.append("Select a valid department.")

        if password != confirm_password:
            errors.append("Passwords do not match.")

        candidate = User(username=username, email=email, department=department)
        try:
            validate_password(password, candidate)
        except ValidationError as exc:
            errors.extend(exc.messages)

        if errors:
            for error in errors:
                messages.error(request, error)
            return render(request, "accounts/register.html", {
                "form_data": {
                    "username": username,
                    "email": email,
                    "department": department,
                }
            })

        new_user = User.objects.create_user(
            username=username,
            email=email,
            password=password,
            department=department,
            role=User.Role.EMPLOYEE
        )

        # Record user registration activity
        log_activity(
            user=new_user,
            category=ActivityLog.Category.AUTHENTICATION,
            action="USER_REGISTERED",
            description=(
                f"{new_user.username} registered a new "
                f"employee account."
            ),
            target_type="User",
            target_id=new_user.id
        )

        messages.success(request, "Account created successfully. Please sign in.")
        return redirect("login")

    return render(request, "accounts/register.html")




def login_view(request):
    if request.method == "POST":
        username = request.POST.get("username", "").strip()
        password = request.POST.get("password", "")

        user = authenticate(
            request,
            username=username,
            password=password
        )

        if user is not None:
            if not user.is_active:
                messages.error(request, "Your account is inactive.")
                return render(request, "accounts/login.html")

            login(request, user)

            # Record successful login
            log_activity(
                user=user,
                category=ActivityLog.Category.AUTHENTICATION,
                action="USER_LOGIN",
                description=f"{user.username} logged into ITResolve AI.",
                target_type="User",
                target_id=user.id
            )

            if user.role == User.Role.EMPLOYEE:
                return redirect(
                    "dashboard:employee_dashboard",
                    user_uuid=user.id
                )

            elif user.role == User.Role.IT_AGENT:
                return redirect("dashboard:agent_dashboard")

            elif user.role == User.Role.ADMIN:
                return redirect("admin_dashboard:admin_dashboard")

            logout(request)
            messages.error(request, "Your account has an invalid role.")

        else:
            messages.error(request, "Invalid username or password.")

    return render(request, "accounts/login.html")



@login_required
@require_POST
def logout_view(request):

    # Capture the user before logout
    user = request.user

    # Record logout activity
    log_activity(
        user=user,
        category=ActivityLog.Category.AUTHENTICATION,
        action="USER_LOGOUT",
        description=f"{user.username} logged out of ITResolve AI.",
        target_type="User",
        target_id=user.id
    )

    logout(request)

    messages.success(request, "You have logged out successfully.")

    return redirect("login")



def forgot_password(request):
    return render(request, 'accounts/forgot_password.html')


@login_required
def employee_profile(request):

    if request.user.role not in ["EMPLOYEE", "IT_AGENT"]:
        return redirect("login")

    if request.method == "POST":
        form = EmployeeProfileForm(
            request.POST,
            instance=request.user
        )

        if form.is_valid():
            form.save()
            return redirect("employee_profile")

    else:
        form = EmployeeProfileForm(instance=request.user)

    template_name = (
        "accounts/employee_profile.html"
        if request.user.role == "EMPLOYEE"
        else "accounts/agent_profile.html"
    )

    return render(
        request,
        template_name,
        {"form": form}
    )


@login_required
def employee_settings(request):

    if request.user.role != "EMPLOYEE":
        return redirect("login")

    preferences, created = EmployeeNotificationPreference.objects.get_or_create(
        user=request.user
    )

    if request.method == "POST":
        form = EmployeeNotificationPreferenceForm(
            request.POST,
            instance=preferences
        )

        if form.is_valid():
            form.save()
            messages.success(
                request,
                "Notification preferences updated successfully."
            )
            return redirect("employee_settings")

    else:
        form = EmployeeNotificationPreferenceForm(
            instance=preferences
        )

    return render(
        request,
        "accounts/employee_settings.html",
        {"notification_form": form}
    )