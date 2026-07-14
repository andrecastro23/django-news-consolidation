# Django REST Framework API Usage

This project implements Django REST Framework endpoints with DRF token
authentication, serializers, role checks, and JSON responses.

## Login

`POST /api/login/`

```json
{
  "username": "reader",
  "password": "StrongPassword123!"
}
```

Response:

```json
{
  "token": "generated-token",
  "role": "reader"
}
```

Use the token in later requests:

```text
Authorization: Token generated-token
```

## Endpoints

- `GET /api/articles/`: returns approved articles.
- `POST /api/articles/`: creates an article for authenticated journalists or
  editors. Leave `publisher_id` empty or omit it to create an independent
  journalist article. New articles remain pending until an editor approves them.
- `GET /api/articles/<id>/`: returns one approved article, or a private article
  if the requesting user is allowed to see it.
- `PUT /api/articles/<id>/`: updates an article for the author or editor.
- `DELETE /api/articles/<id>/`: deletes an article for the author or editor.
- `GET /api/articles/subscribed/`: returns approved articles from newsletters
  subscribed to by an authenticated reader.
- `POST /api/publishers/`: allows authenticated editors to create publishers.

## Example Independent Article

`POST /api/articles/`

```json
{
  "title": "Independent Story",
  "content": "Published directly by a journalist."
}
```
