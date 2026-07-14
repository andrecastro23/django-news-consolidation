"""Forms used by the Newsroom browser interface."""

from django import forms
from django.contrib.auth.forms import UserCreationForm
from django.contrib.auth.models import User

from .models import Article, Newsletter, Publisher, UserProfile


class RegistrationForm(UserCreationForm):
    """Collects user registration details and the requested newsroom role."""

    email = forms.EmailField(required=True)
    role = forms.ChoiceField(choices=UserProfile.ROLE_CHOICES)

    class Meta:
        model = User
        fields = ["username", "email", "role", "password1", "password2"]

    def save(self, commit=True):
        """Create a user and apply the selected profile role."""
        user = super().save(commit=False)
        user.email = self.cleaned_data["email"]
        if commit:
            user.save()
            user.profile.role = self.cleaned_data["role"]
            user.profile.save(update_fields=["role"])
        return user


class PublisherForm(forms.ModelForm):
    """Allows editors to create and manage publishers."""

    class Meta:
        model = Publisher
        fields = ["name", "description", "editors", "journalists"]

    def __init__(self, *args, **kwargs):
        """Restrict editor and journalist choices to matching account roles."""
        super().__init__(*args, **kwargs)
        self.fields["editors"].queryset = User.objects.filter(
            profile__role=UserProfile.EDITOR
        )
        self.fields["journalists"].queryset = User.objects.filter(
            profile__role=UserProfile.JOURNALIST
        )


class NewsletterForm(forms.ModelForm):
    """Allows publisher newsletters to be created from model data."""

    class Meta:
        model = Newsletter
        fields = ["title", "description", "publisher"]

    def __init__(self, *args, user=None, **kwargs):
        """Limit publisher choices by the current user's role."""
        super().__init__(*args, **kwargs)
        if user is None or not hasattr(user, "profile"):
            return
        if user.profile.role == UserProfile.JOURNALIST:
            self.fields["publisher"].queryset = user.publisher_assignments.all()


class ArticleForm(forms.ModelForm):
    """Collects article content and optional publisher/newsletter links."""

    class Meta:
        model = Article
        fields = ["title", "content", "publisher", "newsletters"]

    def __init__(self, *args, user=None, **kwargs):
        """Limit publisher choices to the journalist's assignments."""
        super().__init__(*args, **kwargs)
        self.fields["publisher"].required = False
        if user is not None and hasattr(user, "profile"):
            if user.profile.role == UserProfile.JOURNALIST:
                self.fields["publisher"].queryset = user.publisher_assignments.all()
                self.fields["newsletters"].queryset = Newsletter.objects.filter(
                    publisher__journalists=user
                )
            elif user.profile.role == UserProfile.EDITOR:
                self.fields["newsletters"].queryset = Newsletter.objects.all()


class ArticleApprovalForm(forms.ModelForm):
    """Allows editors to approve or unapprove publisher articles."""

    class Meta:
        model = Article
        fields = ["approved"]
