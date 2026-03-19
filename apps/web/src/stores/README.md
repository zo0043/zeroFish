# Client Stores

Client stores are only for UI-local and transient interaction state.

Do not store:

- backend system-of-record data
- audit logs
- projections
- credentials or sensitive payloads

Typical allowed state:

- selected branch
- current filter
- right-panel mode
- transient operation progress

