"""Web and API views for the Newsroom application."""

from django.contrib import messages
from django.contrib.auth import authenticate, login
from django.contrib.auth.decorators import login_required
from django.contrib.auth.models import User
from django.db.models import Q
from django.shortcuts import get_object_or_404, redirect, render
from rest_framework import status
from rest_framework.authtoken.models import Token
from rest_framework.decorators import (
    api_view,
    authentication_classes,
    permission_classes,
)
from rest_framework.permissions import AllowAny
from rest_framework.response import Response

from .forms import (
    ArticleApprovalForm,
    ArticleForm,
    NewsletterForm,
    PublisherForm,
    RegistrationForm,
)
from .models import Article, Newsletter, Publisher, UserProfile
from .permissions import role_required, user_has_role
from .serializers import ArticleSerializer, PublisherSerializer


def register(request):
    """Create a user account and assign the selected application role."""
    if request.method == "POST":
        form = RegistrationForm(request.POST)
        if form.is_valid():
            user = form.save()
            login(request, user)
            messages.success(request, "Account created.")
            return redirect("article-list")
    else:
        form = RegistrationForm()
    return render(request, "news/register.html", {"form": form})


def article_list(request):
    """Render all approved articles for public readers."""
    articles = Article.objects.filter(approved=True).select_related(
        "author",
        "publisher",
    )
    return render(request, "news/article_list.html", {"articles": articles})


def article_detail(request, pk):
    """Render an article if it is published or visible to the current user."""
    article = get_object_or_404(Article, pk=pk)
    if not article.approved and not _can_view_unapproved(request.user, article):
        messages.error(request, "This article is not published yet.")
        return redirect("article-list")
    return render(request, "news/article_detail.html", {"article": article})


@role_required(UserProfile.JOURNALIST)
def article_create(request):
    """Allow journalists to create publisher or independent articles."""
    form = ArticleForm(request.POST or None, user=request.user)
    if request.method == "POST" and form.is_valid():
        article = form.save(commit=False)
        article.author = request.user
        article.approved = False
        article.save()
        form.save_m2m()
        messages.success(request, "Article submitted for editor approval.")
        return redirect("my-articles")
    return render(request, "news/form.html", {"form": form, "title": "Write article"})


@role_required(UserProfile.JOURNALIST)
def article_update(request, pk):
    """Allow journalists to edit their articles."""
    article = get_object_or_404(Article, pk=pk, author=request.user)
    form = ArticleForm(request.POST or None, instance=article, user=request.user)
    if request.method == "POST" and form.is_valid():
        article = form.save(commit=False)
        article.approved = False
        article.save()
        form.save_m2m()
        messages.success(request, "Article updated and returned to review.")
        return redirect("my-articles")
    return render(request, "news/form.html", {"form": form, "title": "Edit article"})


@role_required(UserProfile.JOURNALIST)
def article_delete(request, pk):
    """Allow journalists to delete their own articles."""
    article = get_object_or_404(Article, pk=pk, author=request.user)
    if request.method == "POST":
        article.delete()
        return redirect("my-articles")
    return render(request, "news/confirm_delete.html", {"object": article})


@role_required(UserProfile.JOURNALIST)
def my_articles(request):
    """Render articles written by the current journalist."""
    articles = Article.objects.filter(author=request.user)
    return render(request, "news/my_articles.html", {"articles": articles})


@role_required(UserProfile.EDITOR)
def approval_queue(request):
    """Render publisher articles awaiting approval by the current editor."""
    articles = (
        Article.objects.filter(approved=False)
        .filter(Q(publisher__editors=request.user) | Q(publisher__isnull=True))
        .select_related("author", "publisher")
        .distinct()
    )
    return render(request, "news/approval_queue.html", {"articles": articles})


@role_required(UserProfile.EDITOR)
def article_approve(request, pk):
    """Allow editors to approve publisher articles they manage."""
    article = get_object_or_404(
        Article.objects.filter(
            Q(publisher__editors=request.user) | Q(publisher__isnull=True)
        ),
        pk=pk,
    )
    form = ArticleApprovalForm(request.POST or None, instance=article)
    if request.method == "POST" and form.is_valid():
        form.save()
        messages.success(request, "Article approval status updated.")
        return redirect("approval-queue")
    return render(request, "news/form.html", {"form": form, "title": "Approve article"})


@role_required(UserProfile.EDITOR)
def editor_article_update(request, pk):
    """Allow editors to edit articles before or after approval."""
    article = get_object_or_404(Article, pk=pk)
    form = ArticleForm(request.POST or None, instance=article, user=request.user)
    if request.method == "POST" and form.is_valid():
        article = form.save()
        messages.success(request, "Article updated.")
        if article.approved:
            return redirect("article-detail", pk=article.pk)
        return redirect("approval-queue")
    return render(request, "news/form.html", {"form": form, "title": "Edit article"})


@role_required(UserProfile.EDITOR)
def editor_article_delete(request, pk):
    """Allow editors to delete articles."""
    article = get_object_or_404(Article, pk=pk)
    if request.method == "POST":
        article.delete()
        messages.success(request, "Article deleted.")
        return redirect("approval-queue")
    return render(request, "news/confirm_delete.html", {"object": article})


@role_required(UserProfile.EDITOR)
def publisher_create(request):
    """Allow editors to create publishers from the web application."""
    form = PublisherForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        publisher = form.save()
        publisher.editors.add(request.user)
        messages.success(request, "Publisher created.")
        return redirect("approval-queue")
    return render(
        request, "news/form.html", {"form": form, "title": "Create publisher"}
    )


@login_required
def newsletter_list(request):
    """Render available newsletters for authenticated users."""
    newsletters = Newsletter.objects.select_related("publisher")
    return render(request, "news/newsletter_list.html", {"newsletters": newsletters})


@role_required(UserProfile.JOURNALIST, UserProfile.EDITOR)
def newsletter_create(request):
    """Allow journalists and editors to create newsletters."""
    form = NewsletterForm(request.POST or None, user=request.user)
    if request.method == "POST" and form.is_valid():
        newsletter = form.save(commit=False)
        newsletter.created_by = request.user
        newsletter.save()
        messages.success(request, "Newsletter created.")
        return redirect("newsletter-list")
    return render(
        request,
        "news/form.html",
        {"form": form, "title": "Create newsletter"},
    )


@role_required(UserProfile.JOURNALIST, UserProfile.EDITOR)
def newsletter_update(request, pk):
    """Allow permitted journalists and editors to edit newsletters."""
    newsletter = get_object_or_404(Newsletter, pk=pk)
    if not _can_manage_newsletter(request.user, newsletter):
        messages.error(request, "You do not have permission to edit this newsletter.")
        return redirect("newsletter-list")
    form = NewsletterForm(request.POST or None, instance=newsletter, user=request.user)
    if request.method == "POST" and form.is_valid():
        form.save()
        messages.success(request, "Newsletter updated.")
        return redirect("newsletter-list")
    return render(
        request,
        "news/form.html",
        {"form": form, "title": "Edit newsletter"},
    )


@role_required(UserProfile.JOURNALIST, UserProfile.EDITOR)
def newsletter_delete(request, pk):
    """Allow permitted journalists and editors to delete newsletters."""
    newsletter = get_object_or_404(Newsletter, pk=pk)
    if not _can_manage_newsletter(request.user, newsletter):
        messages.error(request, "You do not have permission to delete this newsletter.")
        return redirect("newsletter-list")
    if request.method == "POST":
        newsletter.delete()
        messages.success(request, "Newsletter deleted.")
        return redirect("newsletter-list")
    return render(request, "news/confirm_delete.html", {"object": newsletter})


@role_required(UserProfile.READER)
def subscribed_articles(request):
    """Render approved articles from newsletters subscribed to by the reader."""
    articles = Article.objects.filter(
        approved=True,
        newsletters__subscribers=request.user,
    ).distinct()
    return render(request, "news/article_list.html", {"articles": articles})


@role_required(UserProfile.READER)
def newsletter_subscribe(request, pk):
    """Subscribe the current reader to a newsletter."""
    newsletter = get_object_or_404(Newsletter, pk=pk)
    newsletter.subscribers.add(request.user)
    return redirect("newsletter-list")


@role_required(UserProfile.READER)
def newsletter_unsubscribe(request, pk):
    """Unsubscribe the current reader from a newsletter."""
    newsletter = get_object_or_404(Newsletter, pk=pk)
    newsletter.subscribers.remove(request.user)
    return redirect("newsletter-list")


@role_required(UserProfile.READER)
def subscription_list(request):
    """Render journalists and publishers that readers can subscribe to."""
    journalists = User.objects.filter(profile__role=UserProfile.JOURNALIST)
    publishers = Publisher.objects.all()
    return render(
        request,
        "news/subscription_list.html",
        {"journalists": journalists, "publishers": publishers},
    )


@role_required(UserProfile.READER)
def journalist_subscribe(request, pk):
    """Subscribe the current reader to a journalist."""
    journalist = get_object_or_404(User, pk=pk, profile__role=UserProfile.JOURNALIST)
    request.user.profile.subscribed_journalists.add(journalist)
    return redirect("subscription-list")


@role_required(UserProfile.READER)
def journalist_unsubscribe(request, pk):
    """Unsubscribe the current reader from a journalist."""
    journalist = get_object_or_404(User, pk=pk, profile__role=UserProfile.JOURNALIST)
    request.user.profile.subscribed_journalists.remove(journalist)
    return redirect("subscription-list")


@role_required(UserProfile.READER)
def publisher_subscribe(request, pk):
    """Subscribe the current reader to a publisher."""
    publisher = get_object_or_404(Publisher, pk=pk)
    publisher.subscribers.add(request.user)
    return redirect("subscription-list")


@role_required(UserProfile.READER)
def publisher_unsubscribe(request, pk):
    """Unsubscribe the current reader from a publisher."""
    publisher = get_object_or_404(Publisher, pk=pk)
    publisher.subscribers.remove(request.user)
    return redirect("subscription-list")


@api_view(["POST"])
@authentication_classes([])
@permission_classes([AllowAny])
def api_login(request):
    """Return a DRF token for valid username and password credentials."""
    data = request.data
    user = authenticate(
        username=data.get("username"),
        password=data.get("password"),
    )
    if user is None:
        return Response({"error": "Invalid credentials"}, status=400)
    token, _ = Token.objects.get_or_create(user=user)
    return Response({"token": token.key, "role": user.profile.role})


@api_view(["GET", "POST"])
def api_articles(request):
    """List approved articles or create an article through the REST API."""
    if request.method == "GET":
        articles = Article.objects.filter(approved=True).select_related(
            "author",
            "publisher",
        )
        serializer = ArticleSerializer(
            articles, many=True, context={"request": request}
        )
        return Response({"articles": serializer.data})
    if not user_has_role(request.user, UserProfile.JOURNALIST, UserProfile.EDITOR):
        return Response({"error": "Authentication required"}, status=403)
    serializer = ArticleSerializer(data=request.data, context={"request": request})
    if serializer.is_valid():
        article = serializer.save()
        return Response(
            ArticleSerializer(article, context={"request": request}).data,
            status=status.HTTP_201_CREATED,
        )
    return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)


@api_view(["GET", "PUT", "DELETE"])
def api_article_detail(request, pk):
    """Retrieve, update, or delete one article through the REST API."""
    article = get_object_or_404(
        Article.objects.select_related("author", "publisher"),
        pk=pk,
    )
    if request.method == "GET":
        if not article.approved and not _can_api_view_unapproved(request.user, article):
            return Response({"error": "Not found"}, status=404)
        return Response(ArticleSerializer(article, context={"request": request}).data)
    if request.method == "DELETE":
        if not user_has_role(request.user, UserProfile.JOURNALIST, UserProfile.EDITOR):
            return Response({"error": "Forbidden"}, status=403)
        if (
            request.user.profile.role == UserProfile.JOURNALIST
            and article.author != request.user
        ):
            return Response({"error": "Forbidden"}, status=403)
        article.delete()
        return Response(status=status.HTTP_204_NO_CONTENT)
    if not user_has_role(request.user, UserProfile.JOURNALIST, UserProfile.EDITOR):
        return Response({"error": "Forbidden"}, status=403)
    if (
        request.user.profile.role == UserProfile.JOURNALIST
        and article.author != request.user
    ):
        return Response({"error": "Forbidden"}, status=403)
    serializer = ArticleSerializer(
        article,
        data=request.data,
        partial=True,
        context={"request": request},
    )
    if serializer.is_valid():
        article = serializer.save()
        if (
            request.user.profile.role == UserProfile.EDITOR
            and "approved" in request.data
        ):
            article.approved = bool(request.data["approved"])
            article.save(update_fields=["approved"])
        return Response(ArticleSerializer(article, context={"request": request}).data)
    return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)


@api_view(["GET"])
def api_subscribed_articles(request):
    """List approved articles in newsletters subscribed to by a reader."""
    if not user_has_role(request.user, UserProfile.READER):
        return Response({"error": "Forbidden"}, status=403)
    articles = (
        Article.objects.filter(
            approved=True,
            newsletters__subscribers=request.user,
        )
        .distinct()
        .select_related("author", "publisher")
    )
    serializer = ArticleSerializer(articles, many=True, context={"request": request})
    return Response({"articles": serializer.data})


@api_view(["POST"])
def api_publishers(request):
    """Create publishers through the REST API for editor users."""
    if not user_has_role(request.user, UserProfile.EDITOR):
        return Response({"error": "Forbidden"}, status=403)
    serializer = PublisherSerializer(data=request.data)
    if serializer.is_valid():
        publisher = serializer.save()
        publisher.editors.add(request.user)
        return Response(
            PublisherSerializer(publisher).data,
            status=status.HTTP_201_CREATED,
        )
    return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)


def _can_view_unapproved(user, article):
    """Return whether a web user can see an unpublished article."""
    if not user.is_authenticated:
        return False
    if not hasattr(user, "profile"):
        return False
    return (
        user.profile.role == UserProfile.EDITOR
        or article.author == user
        or (
            article.publisher_id is not None
            and user.profile.role == UserProfile.EDITOR
            and article.publisher.editors.filter(pk=user.pk).exists()
        )
    )


def _can_api_view_unapproved(user, article):
    """Return whether an API user can see an unpublished article."""
    if not user.is_authenticated:
        return False
    return (
        user.profile.role == UserProfile.EDITOR
        or article.author == user
        or (
            article.publisher_id is not None
            and user.profile.role == UserProfile.EDITOR
            and article.publisher.editors.filter(pk=user.pk).exists()
        )
    )


def _can_manage_newsletter(user, newsletter):
    """Return whether a user can edit or delete a newsletter."""
    if user.profile.role == UserProfile.EDITOR:
        return True
    return newsletter.created_by_id == user.pk
