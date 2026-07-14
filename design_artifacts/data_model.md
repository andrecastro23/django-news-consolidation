# Data Model

```mermaid
classDiagram
    User "1" -- "1" UserProfile
    User "*" -- "*" Publisher : editors
    User "*" -- "*" Publisher : journalists
    Publisher "1" -- "*" Article
    Publisher "1" -- "*" Newsletter
    User "1" -- "*" Article : author
    Newsletter "*" -- "*" User : subscribers
    Article "*" -- "*" Newsletter
    User "1" -- "1" ApiToken
```
