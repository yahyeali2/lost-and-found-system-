from django import forms
from django.contrib.auth.forms import AuthenticationForm, UserCreationForm
from django.contrib.auth.models import User


class RegistrationForm(UserCreationForm):
    """Registration form that matches the existing register.html fields."""

    full_name = forms.CharField(
        max_length=150,
        required=True,
        widget=forms.TextInput(attrs={
            "class": "form-control",
            "id": "reg-name",
            "placeholder": "e.g. Ayesha Rahman",
            "autocomplete": "name",
        }),
        label="Full Name",
    )
    email = forms.EmailField(
        required=True,
        widget=forms.EmailInput(attrs={
            "class": "form-control",
            "id": "reg-email",
            "placeholder": "e.g. ayesha.rahman@university.edu",
            "autocomplete": "email",
        }),
        label="University Email Address",
    )
    terms = forms.BooleanField(
        required=True,
        label="I agree to use FindIt responsibly and provide accurate information.",
        error_messages={"required": "You must accept the terms to create an account."},
        widget=forms.CheckboxInput(attrs={"id": "terms"}),
    )

    class Meta:
        model = User
        fields = ("full_name", "username", "email", "password1", "password2", "terms")
        widgets = {
            "username": forms.TextInput(attrs={
                "class": "form-control",
                "id": "reg-username",
                "placeholder": "Choose a username",
                "autocomplete": "username",
                "minlength": "4",
            }),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        # Style password fields to match existing design.
        self.fields["password1"].widget.attrs.update({
            "class": "form-control",
            "id": "reg-password",
            "placeholder": "Create a password",
            "autocomplete": "new-password",
            "minlength": "8",
        })
        self.fields["password1"].label = "Password"
        self.fields["password1"].help_text = "Use at least 8 characters. Django also checks that the password is not too common or too similar to your details."
        self.fields["password2"].widget.attrs.update({
            "class": "form-control",
            "id": "reg-confirm-password",
            "placeholder": "Type your password again",
            "autocomplete": "new-password",
            "minlength": "8",
        })
        self.fields["password2"].label = "Confirm Password"
        self.fields["username"].help_text = "Use 4 to 20 characters (letters, numbers, and @/./+/-/_ only)."

    def clean_email(self):
        email = (self.cleaned_data.get("email") or "").strip().lower()
        if User.objects.filter(email__iexact=email).exists():
            raise forms.ValidationError("An account with this email address already exists.")
        return email

    def clean_username(self):
        username = (self.cleaned_data.get("username") or "").strip()
        if User.objects.filter(username__iexact=username).exists():
            raise forms.ValidationError("This username is already taken. Please choose another one.")
        return username

    def save(self, commit=True):
        user = super().save(commit=False)
        full_name = self.cleaned_data["full_name"].strip()
        parts = full_name.split(None, 1)
        user.first_name = parts[0]
        user.last_name = parts[1] if len(parts) > 1 else ""
        user.email = self.cleaned_data["email"].lower()
        if commit:
            user.save()
        return user


class LoginForm(AuthenticationForm):
    """Login form keeping the existing 'identity' field name.

    The view resolves identity (username or email) to a username before auth.
    """

    # We name the field "username" internally for Django's AuthenticationForm,
    # but the template will render it with name="identity" to preserve the frontend.
    username = forms.CharField(
        max_length=150,
        widget=forms.TextInput(attrs={
            "class": "form-control",
            "id": "login-identity",
            "placeholder": "e.g. ayesha.rahman or ayesha@university.edu",
            "autocomplete": "username",
            "autofocus": True,
        }),
        label="Email or Username",
    )
    password = forms.CharField(
        widget=forms.PasswordInput(attrs={
            "class": "form-control",
            "id": "login-password",
            "placeholder": "Enter your password",
            "autocomplete": "current-password",
        }),
        label="Password",
    )
    remember = forms.BooleanField(required=False, label="Remember me")
