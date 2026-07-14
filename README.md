# Capstone Project: News Application

This project implements the News Application capstone. It includes role-based
users, article publishing, newsletters, subscription email notifications,
Django REST Framework API endpoints, token authentication, and automated tests.

## Roles

- Reader: view approved articles, subscribe to newsletters, and subscribe to
  publishers or journalists.
- Journalist: create, update, and delete their own articles and newsletters.
  Articles remain pending until editor approval, including independent articles.
- Editor: approve, edit, and delete articles; create, edit, and delete
  newsletters; and create publishers.

## Run locally

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
python manage.py migrate
python manage.py runserver
```

Open `http://127.0.0.1:8000/`.

## Verify

```bash
DJANGO_USE_SQLITE=1 python manage.py check
DJANGO_USE_SQLITE=1 python manage.py test
```

## Notes

- Development email uses Django's console email backend.
- The default `DATABASES` setting uses Django's MySQL backend for MariaDB.
  Configure it with `MYSQL_DATABASE`, `MYSQL_USER`, `MYSQL_PASSWORD`,
  `MYSQL_HOST`, and `MYSQL_PORT`.
- `DJANGO_USE_SQLITE=1` switches to SQLite for local tests when a MariaDB
  server is not available.
- API usage is documented in `docs/api_usage.md`.
