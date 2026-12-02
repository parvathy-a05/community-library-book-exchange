from django import forms
from django.contrib.auth import get_user_model
from django.contrib.auth.forms import AuthenticationForm, UserCreationForm
from django.core.files.storage import default_storage

from core.forms import BootstrapFormMixin

from .models import Profile

User = get_user_model()


def split_full_name(full_name):
    parts = full_name.strip().split(None, 1)
    first = parts[0] if parts else ""
    last = parts[1] if len(parts) > 1 else ""
    return first, last


class SignupForm(BootstrapFormMixin, UserCreationForm):
    full_name = forms.CharField(max_length=120, label="Full name")
    email = forms.EmailField(label="Email address")
    avatar = forms.ImageField(
        required=False,
        label="Profile avatar",
        widget=forms.FileInput(attrs={"accept": ".jpg,.jpeg,.png,.webp", "data-avatar-input": "1"}),
        help_text="JPG, JPEG, PNG or WEBP. Maximum 2 MB.",
    )

    class Meta:
        model = User
        fields = ("full_name", "username", "email", "password1", "password2", "avatar")

    field_order = ["full_name", "username", "email", "avatar", "password1", "password2"]

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["password1"].help_text = "At least 8 characters; not too common or all numbers."
        self.fields["password2"].widget.attrs["data-match"] = "id_password1"
        self.fields["password2"].help_text = ""
        self._style_fields()

    def clean_full_name(self):
        name = " ".join(self.cleaned_data["full_name"].split())
        if len(name) < 2:
            raise forms.ValidationError("Please enter your full name.")
        return name

    def clean_email(self):
        email = self.cleaned_data["email"].strip().lower()
        if User.objects.filter(email__iexact=email).exists():
            raise forms.ValidationError("An account with this email already exists.")
        return email

    def clean_avatar(self):
        avatar = self.cleaned_data.get("avatar")
        if avatar:
            from core.validators import validate_image_file

            validate_image_file(avatar)
        return avatar

    def save(self, commit=True):
        user = super().save(commit=False)
        user.first_name, user.last_name = split_full_name(self.cleaned_data["full_name"])
        user.email = self.cleaned_data["email"]
        if commit:
            user.save()
            avatar = self.cleaned_data.get("avatar")
            if avatar:
                profile = user.profile
                profile.avatar = avatar
                profile.save()
        return user


class LoginForm(BootstrapFormMixin, AuthenticationForm):
    username = forms.CharField(label="Username or email")
    error_messages = {
        "invalid_login": "We couldn't sign you in. Check your username/email and password, then try again.",
        "inactive": "This account is inactive.",
    }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["username"].widget.attrs.update({"autofocus": True, "autocomplete": "username"})
        self._style_fields()


class UserUpdateForm(BootstrapFormMixin, forms.ModelForm):
    full_name = forms.CharField(max_length=120, label="Full name")
    email = forms.EmailField(label="Email address")

    class Meta:
        model = User
        fields = ("full_name", "email")

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        if self.instance.pk:
            self.fields["full_name"].initial = self.instance.get_full_name()
        self._style_fields()

    def clean_email(self):
        email = self.cleaned_data["email"].strip().lower()
        if User.objects.filter(email__iexact=email).exclude(pk=self.instance.pk).exists():
            raise forms.ValidationError("Another account already uses this email.")
        return email

    def save(self, commit=True):
        user = super().save(commit=False)
        user.first_name, user.last_name = split_full_name(self.cleaned_data["full_name"])
        if commit:
            user.save()
        return user


class ProfileUpdateForm(BootstrapFormMixin, forms.ModelForm):
    avatar = forms.ImageField(
        required=False,
        label="Profile avatar",
        widget=forms.FileInput(attrs={"accept": ".jpg,.jpeg,.png,.webp", "data-avatar-input": "1"}),
        help_text="Upload a new image to replace the current one. JPG, JPEG, PNG or WEBP, max 2 MB.",
    )

    class Meta:
        model = Profile
        fields = ("avatar", "department", "bio")
        widgets = {"bio": forms.Textarea(attrs={"rows": 3})}

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self._old_avatar = self.instance.avatar.name if self.instance.pk and self.instance.avatar else None
        self._style_fields()

    def save(self, commit=True):
        profile = super().save(commit=commit)
        # Remove the replaced avatar file so old pictures do not pile up.
        if commit and self._old_avatar and profile.avatar.name != self._old_avatar:
            default_storage.delete(self._old_avatar)
        return profile
