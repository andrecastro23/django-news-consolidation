"""DRF serializers for the news application API."""

from django.urls import reverse
from rest_framework import serializers

from .models import Article, Newsletter, Publisher, UserProfile


class PublisherSerializer(serializers.ModelSerializer):
    """Serializes publishers for editor-created publisher records."""

    class Meta:
        """Model mapping for publisher API data."""

        model = Publisher
        fields = ["id", "name", "description", "editors", "journalists"]

    def validate_editors(self, editors):
        """Ensure only editor accounts can be assigned as editors."""
        invalid = [
            user.username for user in editors if user.profile.role != UserProfile.EDITOR
        ]
        if invalid:
            raise serializers.ValidationError("Only editor accounts can be selected.")
        return editors

    def validate_journalists(self, journalists):
        """Ensure only journalist accounts can be assigned as journalists."""
        invalid = [
            user.username
            for user in journalists
            if user.profile.role != UserProfile.JOURNALIST
        ]
        if invalid:
            raise serializers.ValidationError(
                "Only journalist accounts can be selected."
            )
        return journalists


class ArticleSerializer(serializers.ModelSerializer):
    """Serializes article reads and writes for the REST API."""

    author = serializers.CharField(source="author.username", read_only=True)
    publisher = serializers.CharField(source="publisher.name", read_only=True)
    publisher_id = serializers.PrimaryKeyRelatedField(
        allow_null=True,
        queryset=Publisher.objects.all(),
        required=False,
        source="publisher",
        write_only=True,
    )
    newsletter_ids = serializers.PrimaryKeyRelatedField(
        many=True,
        queryset=Newsletter.objects.all(),
        required=False,
        source="newsletters",
        write_only=True,
    )
    url = serializers.SerializerMethodField()
    independent = serializers.SerializerMethodField()

    class Meta:
        """Model mapping for article API data."""

        model = Article
        fields = [
            "id",
            "title",
            "content",
            "author",
            "publisher",
            "publisher_id",
            "newsletter_ids",
            "approved",
            "independent",
            "url",
        ]
        read_only_fields = ["author", "publisher", "independent", "url"]

    def get_url(self, article):
        """Return the web detail URL for an article."""
        return reverse("article-detail", args=[article.pk])

    def get_independent(self, article):
        """Return whether the article is independent of any publisher."""
        return article.publisher_id is None

    def validate(self, attrs):
        """Ensure newsletter links match the selected publisher."""
        publisher = attrs.get("publisher")
        if publisher is None and self.instance is not None:
            publisher = self.instance.publisher
        newsletters = attrs.get("newsletters", [])
        if newsletters and publisher is None:
            raise serializers.ValidationError(
                "Independent articles cannot be attached to newsletters."
            )
        if publisher is not None:
            mismatched = [
                item.pk for item in newsletters if item.publisher_id != publisher.pk
            ]
            if mismatched:
                raise serializers.ValidationError(
                    "Newsletter IDs must belong to the selected publisher."
                )
        return attrs

    def create(self, validated_data):
        """Create an article for the authenticated journalist or editor."""
        newsletters = validated_data.pop("newsletters", [])
        request = self.context["request"]
        article = Article.objects.create(
            author=request.user,
            approved=False,
            **validated_data,
        )
        if newsletters:
            article.newsletters.set(newsletters)
        return article

    def update(self, instance, validated_data):
        """Update article content while preserving approval rules."""
        newsletters = validated_data.pop("newsletters", None)
        request = self.context["request"]
        for field, value in validated_data.items():
            setattr(instance, field, value)
        if request.user.profile.role == UserProfile.JOURNALIST:
            instance.approved = False
        instance.save()
        if newsletters is not None:
            instance.newsletters.set(newsletters)
        return instance
