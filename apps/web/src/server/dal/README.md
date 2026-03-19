# Server DAL

`server/dal/*` is the server-only data access layer for the frontend.

Rules:

- run on the server only
- verify session before calling backend APIs
- return safe DTOs rather than raw backend payloads
- centralize cache policy and error conversion

