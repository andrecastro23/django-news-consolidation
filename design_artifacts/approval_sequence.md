# Article Approval Sequence

```mermaid
sequenceDiagram
    actor Journalist
    participant Browser
    participant View
    participant Database
    participant Editor
    participant Signal
    participant Email

    Journalist->>Browser: Submit article
    Browser->>View: POST /articles/new/
    View->>Database: Save article as approved=False
    Editor->>Browser: Open approval queue
    Browser->>View: POST /editor/articles/id/approve/
    View->>Database: Set approved=True
    Database-->>Signal: Article saved
    Signal->>Email: Notify newsletter subscribers
```
