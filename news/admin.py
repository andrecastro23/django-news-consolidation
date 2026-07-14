from django.contrib import admin

from .models import ApiToken, Article, Newsletter, Publisher, UserProfile

admin.site.register([UserProfile, Publisher, Newsletter, Article, ApiToken])
