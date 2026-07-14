# News Application Requirements

## Functional requirements

- Users can register as Reader, Journalist, or Editor.
- Readers can view approved articles and subscribe to newsletters.
- Journalists can create, update, and delete their own articles.
- Editors can view an approval queue and approve articles for assigned
  publishers.
- Articles belong to a publisher and can be attached to newsletters.
- Subscribers receive an email notification when an article becomes approved.
- REST-style JSON endpoints expose article listing, creation, update, deletion,
  login token generation, and subscribed-article retrieval.

## Non-functional requirements

- Code is modular, readable, and split by responsibility.
- Views enforce role-based permissions.
- Django signals handle subscriber notifications after approval.
- Automated tests cover web permissions, signals, and API behavior.
- SQLite is used for local submission; the project uses Django migrations and
  can be moved to MariaDB by changing `DATABASES`.
