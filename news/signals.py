from django.contrib.auth.models import User
from django.core.mail import send_mail
from django.db.models.signals import post_save, pre_save
from django.dispatch import receiver

from .models import Article, UserProfile, sync_user_group


@receiver(post_save, sender=User)
def create_profile(sender, instance, created, **kwargs):
    if created:
        profile = UserProfile.objects.create(user=instance)
        sync_user_group(instance, profile.role)


@receiver(post_save, sender=UserProfile)
def sync_profile_group(sender, instance, **kwargs):
    sync_user_group(instance.user, instance.role)


@receiver(pre_save, sender=Article)
def remember_previous_approval_state(sender, instance, **kwargs):
    if not instance.pk:
        instance._was_approved = False
        return
    instance._was_approved = Article.objects.get(pk=instance.pk).approved


@receiver(post_save, sender=Article)
def notify_subscribers_when_approved(sender, instance, created, **kwargs):
    """Email newsletter, publisher, and journalist subscribers after approval."""
    if not instance.approved or getattr(instance, "_was_approved", False):
        return
    subscriber_emails = set()
    for newsletter in instance.newsletters.prefetch_related("subscribers"):
        subscriber_emails.update(
            email
            for email in newsletter.subscribers.values_list("email", flat=True)
            if email
        )
    if instance.publisher_id is not None:
        subscriber_emails.update(
            email
            for email in instance.publisher.subscribers.values_list("email", flat=True)
            if email
        )
    subscriber_emails.update(
        email
        for email in instance.author.reader_subscriptions.values_list(
            "user__email", flat=True
        )
        if email
    )
    if subscriber_emails:
        send_mail(
            f"New article approved: {instance.title}",
            instance.content[:500],
            None,
            list(subscriber_emails),
        )
