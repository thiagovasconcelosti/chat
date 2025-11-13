# Security Notes

- JWT access tokens default to a 15-minute lifetime with refresh tokens stored server-side.
- OAuth flows can be integrated later; the structure already separates token issuance logic from HTTP routes.
- Sensitive configuration (secret key, SFU credentials) should be stored in environment variables or a secrets manager.
- Audit logs capture critical events; extend `audit.services` to record channel updates, role changes, and moderation actions.
- Input validation is enforced via Pydantic schemas; additional sanitation should be considered for message content.
