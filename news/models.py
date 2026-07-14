"""Database models for the role-based news publishing application."""

import secrets

from django.contrib.auth.models import Group, User
from django.db import models


class UserProfile(models.Model):
    """Stores the application role attached to a Django user."""

    READER = "reader"
    JOURNALIST = "journalist"
    EDITOR = "editor"
    ROLE_CHOICES = [
        (READER, "Reader"),
        (JOURNALIST, "Journalist"),
        (EDITOR, "Editor"),
    ]

    user = models.OneToOneField(
        User,
        on_delete=models.CASCADE,
        related_name="profile",
    )
    role = models.CharField(max_length=20, choices=ROLE_CHOICES, default=READER)
    subscribed_journalists = models.ManyToManyField(
        User,
        blank=True,
        related_name="reader_subscriptions",
    )

    def __str__(self):
        """Return a readable profile label for admin pages and debugging."""
        return f"{self.user.username} ({self.get_role_display()})"


class Publisher(models.Model):
    """Represents a publisher that can employ editors and journalists."""

    name = models.CharField(max_length=140)
    description = models.TextField(blank=True)
    editors = models.ManyToManyField(
        User,
        blank=True,
        related_name="edited_publishers",
    )
    journalists = models.ManyToManyField(
        User,
        blank=True,
        related_name="publisher_assignments",
    )
    subscribers = models.ManyToManyField(
        User,
        blank=True,
        related_name="publisher_subscriptions",
    )

    def __str__(self):
        """Return the publisher name."""
        return self.name


class Newsletter(models.Model):
    """Groups approved articles for subscribers of a publisher newsletter."""

    title = models.CharField(max_length=140)
    description = models.TextField()
    publisher = models.ForeignKey(
        Publisher,
        on_delete=models.CASCADE,
        related_name="newsletters",
    )
    created_by = models.ForeignKey(
        User,
        on_delete=models.CASCADE,
        related_name="created_newsletters",
        null=True,
        blank=True,
    )
    subscribers = models.ManyToManyField(
        User,
        blank=True,
        related_name="newsletter_subscriptions",
    )
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        """Return the newsletter title."""
        return self.title


class Article(models.Model):
    """Represents a news article written independently or for a publisher."""

    title = models.CharField(max_length=180)
    content = models.TextField()
    author = models.ForeignKey(
        User,
        on_delete=models.CASCADE,
        related_name="articles",
    )
    publisher = models.ForeignKey(
        Publisher,
        on_delete=models.CASCADE,
        related_name="articles",
        null=True,
        blank=True,
    )
    newsletters = models.ManyToManyField(
        Newsletter,
        blank=True,
        related_name="articles",
    )
    approved = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self):
        """Return the article title."""
        return self.title


class ApiToken(models.Model):
    """Legacy token model retained for backwards-compatible admin records."""

    user = models.OneToOneField(
        User,
        on_delete=models.CASCADE,
        related_name="api_token",
    )
    key = models.CharField(max_length=64, unique=True)
    created_at = models.DateTimeField(auto_now_add=True)

    @classmethod
    def issue_for_user(cls, user):
        """Return an existing API token or create a new one for the user."""
        token, _ = cls.objects.get_or_create(
            user=user,
            defaults={"key": secrets.token_hex(32)},
        )
        return token

    def __str__(self):
        """Return a readable token owner label."""
        return f"Token for {self.user.username}"


def sync_user_group(user, role):
    """Synchronise the user's Django group with their selected role."""
    group, _ = Group.objects.get_or_create(name=role.title())
    user.groups.clear()
    user.groups.add(group)
