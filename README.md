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

## Run locally with venv

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
python manage.py migrate
python manage.py runserver
```

Open `http://127.0.0.1:8000/`.

The project defaults to MariaDB/MySQL settings. Set these environment variables
before running against MariaDB:

```bash
export MYSQL_DATABASE=news_app_db
export MYSQL_USER=news_app_user
export MYSQL_PASSWORD=your_password_here
export MYSQL_HOST=127.0.0.1
export MYSQL_PORT=3306
```

For local development without MariaDB, use SQLite:

```bash
export DJANGO_USE_SQLITE=1
python manage.py migrate
python manage.py runserver
```

## Run with Docker

Build the image:

```bash
docker build -t newsroom-capstone .
```

Run the container:

```bash
docker run --rm -p 8000:8000 newsroom-capstone
```

Open `http://127.0.0.1:8000/`.

The Dockerfile sets `DJANGO_USE_SQLITE=1` so the container can run without
needing a separate database container.

## Documentation

Generated Sphinx documentation is included in:

```text
docs/_build/html/index.html
```

To rebuild it:

```bash
source .venv/bin/activate
cd docs
make clean
make html
```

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
- Do not commit real passwords, access tokens, or private `.env` files.
