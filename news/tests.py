import json

from django.contrib.auth.models import User
from django.core import mail
from django.test import TestCase
from django.urls import reverse

from .models import Article, Newsletter, Publisher, UserProfile


class NewsTestCase(TestCase):
    """Base test case with users, publisher, and newsletter fixtures."""

    def create_user(self, username, role):
        """Create a user and assign the requested newsroom role."""
        user = User.objects.create_user(
            username=username,
            email=f"{username}@example.com",
            password="StrongPassword123!",
        )
        user.profile.role = role
        user.profile.save()
        return user

    def setUp(self):
        """Create standard users and publishing data for tests."""
        self.reader = self.create_user("reader", UserProfile.READER)
        self.journalist = self.create_user("journo", UserProfile.JOURNALIST)
        self.editor = self.create_user("editor", UserProfile.EDITOR)
        self.publisher = Publisher.objects.create(name="Daily Planet")
        self.publisher.journalists.add(self.journalist)
        self.publisher.editors.add(self.editor)
        self.newsletter = Newsletter.objects.create(
            title="Morning Briefing",
            description="Daily approved stories.",
            publisher=self.publisher,
        )
        self.newsletter.subscribers.add(self.reader)


class WebWorkflowTests(NewsTestCase):
    """Covers browser-based newsroom workflows."""

    def test_public_list_shows_only_approved_articles(self):
        """Approved articles appear publicly while drafts stay hidden."""
        Article.objects.create(
            title="Published",
            content="Visible story",
            author=self.journalist,
            publisher=self.publisher,
            approved=True,
        )
        Article.objects.create(
            title="Draft",
            content="Hidden story",
            author=self.journalist,
            publisher=self.publisher,
            approved=False,
        )

        response = self.client.get(reverse("article-list"))

        self.assertContains(response, "Published")
        self.assertNotContains(response, "Draft")

    def test_journalist_can_create_article_pending_approval(self):
        """Publisher articles created by journalists require editor approval."""
        self.client.force_login(self.journalist)

        response = self.client.post(
            reverse("article-create"),
            {
                "title": "New Story",
                "content": "Story body",
                "publisher": self.publisher.pk,
                "newsletters": [self.newsletter.pk],
            },
        )

        article = Article.objects.get(title="New Story")
        self.assertRedirects(response, reverse("my-articles"))
        self.assertFalse(article.approved)
        self.assertEqual(article.author, self.journalist)

    def test_journalist_independent_article_still_needs_approval(self):
        """Independent journalist articles are pending until editor approval."""
        self.client.force_login(self.journalist)

        response = self.client.post(
            reverse("article-create"),
            {
                "title": "Independent Web Story",
                "content": "Story body",
            },
        )

        article = Article.objects.get(title="Independent Web Story")
        self.assertRedirects(response, reverse("my-articles"))
        self.assertFalse(article.approved)
        self.assertIsNone(article.publisher)
        list_response = self.client.get(reverse("article-list"))
        self.assertNotContains(list_response, "Independent Web Story")

    def test_editor_can_approve_independent_article(self):
        """Editors can approve independent articles with no publisher."""
        article = Article.objects.create(
            title="Independent Review",
            content="Needs editor approval",
            author=self.journalist,
        )
        self.client.force_login(self.editor)

        response = self.client.post(
            reverse("article-approve", args=[article.pk]),
            {"approved": "on"},
        )

        article.refresh_from_db()
        self.assertRedirects(response, reverse("approval-queue"))
        self.assertTrue(article.approved)

    def test_reader_cannot_create_article(self):
        """Readers are redirected away from journalist-only article creation."""
        self.client.force_login(self.reader)

        response = self.client.get(reverse("article-create"))

        self.assertRedirects(response, reverse("article-list"))

    def test_editor_can_approve_article_and_signal_emails_subscribers(self):
        """Approving newsletter articles emails subscribed readers."""
        article = Article.objects.create(
            title="Needs Approval",
            content="Important news",
            author=self.journalist,
            publisher=self.publisher,
        )
        article.newsletters.add(self.newsletter)
        self.client.force_login(self.editor)

        response = self.client.post(
            reverse("article-approve", args=[article.pk]),
            {"approved": "on"},
        )

        article.refresh_from_db()
        self.assertRedirects(response, reverse("approval-queue"))
        self.assertTrue(article.approved)
        self.assertEqual(len(mail.outbox), 1)
        self.assertIn("Needs Approval", mail.outbox[0].subject)

    def test_reader_can_subscribe_and_view_subscribed_articles(self):
        """Readers can view approved articles from subscribed newsletters."""
        article = Article.objects.create(
            title="Subscriber Story",
            content="For subscribers",
            author=self.journalist,
            publisher=self.publisher,
            approved=True,
        )
        article.newsletters.add(self.newsletter)
        self.client.force_login(self.reader)

        response = self.client.get(reverse("subscribed-articles"))

        self.assertContains(response, "Subscriber Story")

    def test_journalist_can_create_edit_and_delete_newsletter(self):
        """Journalists can manage newsletters for their assigned publishers."""
        self.client.force_login(self.journalist)

        create_response = self.client.post(
            reverse("newsletter-create"),
            {
                "title": "Reporter Notes",
                "description": "Updates from the reporter.",
                "publisher": self.publisher.pk,
            },
        )

        newsletter = Newsletter.objects.get(title="Reporter Notes")
        self.assertRedirects(create_response, reverse("newsletter-list"))
        self.assertEqual(newsletter.created_by, self.journalist)

        edit_response = self.client.post(
            reverse("newsletter-update", args=[newsletter.pk]),
            {
                "title": "Reporter Notes Updated",
                "description": "Updated notes.",
                "publisher": self.publisher.pk,
            },
        )
        newsletter.refresh_from_db()
        self.assertRedirects(edit_response, reverse("newsletter-list"))
        self.assertEqual(newsletter.title, "Reporter Notes Updated")

        delete_response = self.client.post(
            reverse("newsletter-delete", args=[newsletter.pk])
        )
        self.assertRedirects(delete_response, reverse("newsletter-list"))
        self.assertFalse(Newsletter.objects.filter(pk=newsletter.pk).exists())

    def test_editor_can_edit_and_delete_article_and_newsletter(self):
        """Editors can edit/delete articles and newsletters."""
        article = Article.objects.create(
            title="Editor Managed",
            content="Original body",
            author=self.journalist,
            publisher=self.publisher,
        )
        newsletter = Newsletter.objects.create(
            title="Editor Newsletter",
            description="Original description.",
            publisher=self.publisher,
            created_by=self.journalist,
        )
        self.client.force_login(self.editor)

        article_response = self.client.post(
            reverse("editor-article-update", args=[article.pk]),
            {
                "title": "Editor Managed Updated",
                "content": "Updated body",
                "publisher": self.publisher.pk,
            },
        )
        article.refresh_from_db()
        self.assertRedirects(article_response, reverse("approval-queue"))
        self.assertEqual(article.title, "Editor Managed Updated")

        newsletter_response = self.client.post(
            reverse("newsletter-update", args=[newsletter.pk]),
            {
                "title": "Editor Newsletter Updated",
                "description": "Updated description.",
                "publisher": self.publisher.pk,
            },
        )
        newsletter.refresh_from_db()
        self.assertRedirects(newsletter_response, reverse("newsletter-list"))
        self.assertEqual(newsletter.title, "Editor Newsletter Updated")

        delete_article_response = self.client.post(
            reverse("editor-article-delete", args=[article.pk])
        )
        delete_newsletter_response = self.client.post(
            reverse("newsletter-delete", args=[newsletter.pk])
        )
        self.assertRedirects(delete_article_response, reverse("approval-queue"))
        self.assertRedirects(delete_newsletter_response, reverse("newsletter-list"))
        self.assertFalse(Article.objects.filter(pk=article.pk).exists())
        self.assertFalse(Newsletter.objects.filter(pk=newsletter.pk).exists())

    def test_reader_can_subscribe_to_publisher_and_journalist(self):
        """Readers can subscribe directly to publishers and journalists."""
        self.client.force_login(self.reader)

        publisher_response = self.client.get(
            reverse("publisher-subscribe", args=[self.publisher.pk])
        )
        journalist_response = self.client.get(
            reverse("journalist-subscribe", args=[self.journalist.pk])
        )

        self.publisher.refresh_from_db()
        self.reader.profile.refresh_from_db()
        self.assertRedirects(publisher_response, reverse("subscription-list"))
        self.assertRedirects(journalist_response, reverse("subscription-list"))
        self.assertTrue(self.publisher.subscribers.filter(pk=self.reader.pk).exists())
        self.assertTrue(
            self.reader.profile.subscribed_journalists.filter(
                pk=self.journalist.pk
            ).exists()
        )

    def test_approval_emails_publisher_and_journalist_subscribers(self):
        """Approving an article emails direct publisher/journalist subscribers."""
        self.publisher.subscribers.add(self.reader)
        self.reader.profile.subscribed_journalists.add(self.journalist)
        article = Article.objects.create(
            title="Subscription Email Story",
            content="Subscriber email body",
            author=self.journalist,
            publisher=self.publisher,
        )
        self.client.force_login(self.editor)

        response = self.client.post(
            reverse("article-approve", args=[article.pk]),
            {"approved": "on"},
        )

        self.assertRedirects(response, reverse("approval-queue"))
        self.assertEqual(len(mail.outbox), 1)
        self.assertIn("Subscription Email Story", mail.outbox[0].subject)
        self.assertIn(self.reader.email, mail.outbox[0].to)

    def test_editor_can_create_publisher(self):
        """Editors can create publishers inside the web application."""
        self.client.force_login(self.editor)

        response = self.client.post(
            reverse("publisher-create"),
            {
                "name": "City Desk",
                "description": "Local reporting team.",
                "editors": [self.editor.pk],
                "journalists": [self.journalist.pk],
            },
        )

        publisher = Publisher.objects.get(name="City Desk")
        self.assertRedirects(response, reverse("approval-queue"))
        self.assertTrue(publisher.editors.filter(pk=self.editor.pk).exists())

    def test_publisher_form_excludes_reader_accounts(self):
        """Reader accounts are not listed in publisher role assignment fields."""
        self.client.force_login(self.editor)

        response = self.client.get(reverse("publisher-create"))
        form = response.context["form"]

        self.assertNotIn(self.reader, form.fields["editors"].queryset)
        self.assertNotIn(self.reader, form.fields["journalists"].queryset)
        self.assertIn(self.editor, form.fields["editors"].queryset)
        self.assertIn(self.journalist, form.fields["journalists"].queryset)


class ApiTests(NewsTestCase):
    """Covers token-authenticated REST API behavior."""

    def token(self, user):
        """Log in through the API and return a DRF token string."""
        response = self.client.post(
            reverse("api-login"),
            data=json.dumps(
                {"username": user.username, "password": "StrongPassword123!"}
            ),
            content_type="application/json",
        )
        return response.json()["token"]

    def test_api_login_returns_token(self):
        """Valid credentials return a reusable token."""
        token = self.token(self.reader)

        self.assertTrue(token)

    def test_api_login_rejects_invalid_json(self):
        """Malformed JSON returns 400 instead of crashing with a 500."""
        response = self.client.post(
            reverse("api-login"),
            data="not-json",
            content_type="application/json",
        )

        self.assertEqual(response.status_code, 400)

    def test_api_login_accepts_form_data(self):
        """Standard form data can be used without JSON decode errors."""
        response = self.client.post(
            reverse("api-login"),
            data={"username": self.reader.username, "password": "StrongPassword123!"},
        )

        self.assertEqual(response.status_code, 200)
        self.assertIn("token", response.json())

    def test_api_returns_only_approved_articles_publicly(self):
        """The public API list only includes approved articles."""
        Article.objects.create(
            title="API Published",
            content="Visible",
            author=self.journalist,
            publisher=self.publisher,
            approved=True,
        )
        Article.objects.create(
            title="API Draft",
            content="Hidden",
            author=self.journalist,
            publisher=self.publisher,
        )

        response = self.client.get(reverse("api-articles"))
        titles = [item["title"] for item in response.json()["articles"]]

        self.assertEqual(titles, ["API Published"])

    def test_journalist_api_can_create_article(self):
        """Journalists can create publisher articles through the API."""
        token = self.token(self.journalist)

        response = self.client.post(
            reverse("api-articles"),
            data=json.dumps(
                {
                    "title": "API Story",
                    "content": "Created through API",
                    "publisher_id": self.publisher.pk,
                    "newsletter_ids": [self.newsletter.pk],
                }
            ),
            content_type="application/json",
            HTTP_AUTHORIZATION=f"Token {token}",
        )

        self.assertEqual(response.status_code, 201)
        self.assertTrue(Article.objects.filter(title="API Story").exists())

    def test_journalist_api_independent_article_needs_approval(self):
        """Independent API articles are pending until editor approval."""
        token = self.token(self.journalist)

        response = self.client.post(
            reverse("api-articles"),
            data=json.dumps(
                {
                    "title": "Independent API Story",
                    "content": "Created without a publisher",
                }
            ),
            content_type="application/json",
            HTTP_AUTHORIZATION=f"Token {token}",
        )

        article = Article.objects.get(title="Independent API Story")
        self.assertEqual(response.status_code, 201)
        self.assertFalse(article.approved)
        self.assertIsNone(article.publisher)

        public_response = self.client.get(reverse("api-articles"))
        titles = [item["title"] for item in public_response.json()["articles"]]
        self.assertNotIn("Independent API Story", titles)

    def test_reader_api_cannot_create_article(self):
        """Readers cannot create articles through the API."""
        token = self.token(self.reader)

        response = self.client.post(
            reverse("api-articles"),
            data=json.dumps(
                {
                    "title": "Bad Story",
                    "content": "Should fail",
                    "publisher_id": self.publisher.pk,
                }
            ),
            content_type="application/json",
            HTTP_AUTHORIZATION=f"Token {token}",
        )

        self.assertEqual(response.status_code, 403)

    def test_reader_api_gets_subscribed_articles(self):
        """Readers can retrieve articles from their subscribed newsletters."""
        article = Article.objects.create(
            title="API Subscriber Story",
            content="Subscribed API content",
            author=self.journalist,
            publisher=self.publisher,
            approved=True,
        )
        article.newsletters.add(self.newsletter)
        token = self.token(self.reader)

        response = self.client.get(
            reverse("api-subscribed-articles"),
            HTTP_AUTHORIZATION=f"Token {token}",
        )

        self.assertEqual(response.json()["articles"][0]["title"], article.title)

    def test_editor_api_can_create_publisher(self):
        """Editors can create publishers through the REST API."""
        token = self.token(self.editor)

        response = self.client.post(
            reverse("api-publishers"),
            data=json.dumps(
                {
                    "name": "API Publisher",
                    "description": "Created through the API",
                    "journalists": [self.journalist.pk],
                }
            ),
            content_type="application/json",
            HTTP_AUTHORIZATION=f"Token {token}",
        )

        self.assertEqual(response.status_code, 201)
        self.assertTrue(Publisher.objects.filter(name="API Publisher").exists())
