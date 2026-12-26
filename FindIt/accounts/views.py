from django.contrib import messages
from django.contrib.auth import login as auth_login, logout as auth_logout
from django.contrib.auth.models import User
from django.shortcuts import redirect, render
from django.utils.http import url_has_allowed_host_and_scheme
from django.views.decorators.http import require_POST

from .forms import LoginForm, RegistrationForm


def register_view(request):
    """Create a new user account."""
    if request.user.is_authenticated:
        return redirect("my_reports")

    if request.method == "POST":
        # Map existing frontend field names to Django's expected names.
        post = request.POST.copy()
        if "password" in post and "password1" not in post:
            post["password1"] = post.get("password")
        if "confirm_password" in post and "password2" not in post:
            post["password2"] = post.get("confirm_password")

        form = RegistrationForm(post)
        if form.is_valid():
            form.save()
            messages.success(request, "Your account was created successfully. Please log in.")
            return redirect("login")
        messages.error(request, "Please correct the errors below.")
    else:
        form = RegistrationForm()

    return render(request, "register.html", {"form": form, "nav_active": "register"})


def login_view(request):
    """Log in with username OR email (field name: identity)."""
    if request.user.is_authenticated:
        return redirect("my_reports")

    if request.method == "POST":
        # Copy POST so we can map 'identity' -> 'username' for Django's auth form.
        post = request.POST.copy()
        identity = (post.get("identity") or "").strip()
        # Keep the identity value in the expected field for AuthenticationForm.
        post["username"] = identity

        # If the user typed an email, resolve it to the matching username.
        if "@" in identity:
            match = User.objects.filter(email__iexact=identity).first()
            if match:
                post["username"] = match.username

        form = LoginForm(request, data=post)
        # Make the bound form show the original identity value.
        form.fields["username"].widget.attrs["name"] = "identity"

        if form.is_valid():
            user = form.get_user()
            auth_login(request, user)

            # Remember me: keep session for 2 weeks; otherwise expire on browser close.
            if form.cleaned_data.get("remember"):
                request.session.set_expiry(1209600)  # 2 weeks
            else:
                request.session.set_expiry(0)  # browser close

            messages.success(request, f"Welcome back, {user.first_name or user.username}!")
            next_url = request.POST.get("next") or request.GET.get("next") or ""
            if not url_has_allowed_host_and_scheme(
                next_url,
                allowed_hosts={request.get_host()},
                require_https=request.is_secure(),
            ):
                next_url = ""
            return redirect(next_url or "my_reports")

        messages.error(request, "Incorrect username/email or password. Please try again.")
    else:
        form = LoginForm(request)
        form.fields["username"].widget.attrs["name"] = "identity"

    return render(request, "login.html", {
        "form": form,
        "next": request.GET.get("next", ""),
    })


@require_POST
def logout_view(request):
    """Log out (POST only, with CSRF)."""
    auth_logout(request)
    messages.success(request, "You have been logged out successfully.")
    return redirect("home")
