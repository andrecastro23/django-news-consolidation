from django.urls import path

from . import views

urlpatterns = [
    path("", views.article_list, name="article-list"),
    path("register/", views.register, name="register"),
    path("articles/<int:pk>/", views.article_detail, name="article-detail"),
    path("articles/new/", views.article_create, name="article-create"),
    path("articles/mine/", views.my_articles, name="my-articles"),
    path("articles/<int:pk>/edit/", views.article_update, name="article-update"),
    path("articles/<int:pk>/delete/", views.article_delete, name="article-delete"),
    path("editor/queue/", views.approval_queue, name="approval-queue"),
    path(
        "editor/articles/<int:pk>/approve/",
        views.article_approve,
        name="article-approve",
    ),
    path(
        "editor/articles/<int:pk>/edit/",
        views.editor_article_update,
        name="editor-article-update",
    ),
    path(
        "editor/articles/<int:pk>/delete/",
        views.editor_article_delete,
        name="editor-article-delete",
    ),
    path("editor/publishers/new/", views.publisher_create, name="publisher-create"),
    path("newsletters/", views.newsletter_list, name="newsletter-list"),
    path("newsletters/new/", views.newsletter_create, name="newsletter-create"),
    path(
        "newsletters/<int:pk>/edit/",
        views.newsletter_update,
        name="newsletter-update",
    ),
    path(
        "newsletters/<int:pk>/delete/",
        views.newsletter_delete,
        name="newsletter-delete",
    ),
    path(
        "newsletters/<int:pk>/subscribe/",
        views.newsletter_subscribe,
        name="newsletter-subscribe",
    ),
    path(
        "newsletters/<int:pk>/unsubscribe/",
        views.newsletter_unsubscribe,
        name="newsletter-unsubscribe",
    ),
    path(
        "subscriptions/articles/", views.subscribed_articles, name="subscribed-articles"
    ),
    path("subscriptions/", views.subscription_list, name="subscription-list"),
    path(
        "subscriptions/journalists/<int:pk>/subscribe/",
        views.journalist_subscribe,
        name="journalist-subscribe",
    ),
    path(
        "subscriptions/journalists/<int:pk>/unsubscribe/",
        views.journalist_unsubscribe,
        name="journalist-unsubscribe",
    ),
    path(
        "subscriptions/publishers/<int:pk>/subscribe/",
        views.publisher_subscribe,
        name="publisher-subscribe",
    ),
    path(
        "subscriptions/publishers/<int:pk>/unsubscribe/",
        views.publisher_unsubscribe,
        name="publisher-unsubscribe",
    ),
    path("api/login/", views.api_login, name="api-login"),
    path("api/articles/", views.api_articles, name="api-articles"),
    path("api/articles/<int:pk>/", views.api_article_detail, name="api-article-detail"),
    path(
        "api/articles/subscribed/",
        views.api_subscribed_articles,
        name="api-subscribed-articles",
    ),
    path("api/publishers/", views.api_publishers, name="api-publishers"),
]
