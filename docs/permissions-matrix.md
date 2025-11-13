# Permissions Matrix

| Permission        | Description                         | Default Role |
|-------------------|-------------------------------------|--------------|
| `guild:admin`     | Manage guild settings and channels  | Owner        |
| `channel:manage`  | Create or delete channels           | Owner        |
| `message:write`   | Send messages in text channels       | Member       |
| `voice:connect`   | Join voice channels                  | Member       |

Extend the permission system by mapping roles to permissions in `backend/app/apps/permissions/models.py` and enforcing them via `permissions.services.ensure_user_has_permission`.
