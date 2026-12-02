from django.contrib import messages
from django.contrib.auth import get_user_model, login
from django.contrib.auth.decorators import login_required
from django.contrib.auth.views import redirect_to_login
from django.contrib.auth.views import LoginView
from django.shortcuts import get_object_or_404, redirect, render

from books.models import Book

from .forms import LoginForm, ProfileUpdateForm, SignupForm, UserUpdateForm

User = get_user_model()


def signup(request):
    if request.user.is_authenticated:
        return redirect("core:dashboard")
    if request.method == "POST":
        form = SignupForm(request.POST, request.FILES)
        if form.is_valid():
            user = form.save()
            login(request, user, backend="accounts.backends.EmailOrUsernameBackend")
            messages.success(request, f"Welcome, {user.first_name}! Your account is ready.")
            return redirect("core:dashboard")
        messages.error(request, "Please fix the highlighted fields and try again.")
    else:
        form = SignupForm()
    return render(request, "accounts/signup.html", {"form": form})


class SignInView(LoginView):
    template_name = "accounts/login.html"
    authentication_form = LoginForm
    redirect_authenticated_user = True

    def form_valid(self, form):
        messages.success(self.request, f"Welcome back, {form.get_user().first_name or form.get_user().username}!")
        return super().form_valid(form)

    def form_invalid(self, form):
        messages.error(self.request, "Sign in failed. Please check the details below.")
        return super().form_invalid(form)


def profile(request, username=None):
    """Own profile (no username) or any member's public profile."""
    if username is None:
        if not request.user.is_authenticated:
            return redirect_to_login(request.get_full_path())
        owner = request.user
    else:
        owner = get_object_or_404(User, username=username, is_active=True)
    listings = Book.objects.filter(owner=owner).select_related("category").order_by("-created_at")
    return render(
        request,
        "accounts/profile.html",
        {"owner": owner, "listings": listings[:6], "listing_count": listings.count(),
         "is_own": request.user == owner},
    )


@login_required
def profile_edit(request):
    if request.method == "POST":
        user_form = UserUpdateForm(request.POST, instance=request.user)
        profile_form = ProfileUpdateForm(request.POST, request.FILES, instance=request.user.profile)
        if user_form.is_valid() and profile_form.is_valid():
            user_form.save()
            profile_form.save()
            messages.success(request, "Your profile has been updated.")
            return redirect("accounts:profile")
        messages.error(request, "Please fix the highlighted fields and try again.")
    else:
        user_form = UserUpdateForm(instance=request.user)
        profile_form = ProfileUpdateForm(instance=request.user.profile)
    return render(request, "accounts/profile_edit.html",
                  {"user_form": user_form, "profile_form": profile_form})
