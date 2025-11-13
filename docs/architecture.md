# Architecture Overview

This project follows a modular structure inspired by Django apps. Each domain lives inside `backend/app/apps/<domain>` and exposes models, schemas, services, and API routers.

## Backend
- **Core**: configuration and database utilities.
- **Auth**: user registration, token issuance, and authentication dependencies.
- **Guilds**: server management, channel creation, and membership handling.
- **Chat**: text channels, messaging services, and WebSocket delivery.
- **Media**: integration layer with ion-sfu for audio/video sessions.
- **Presence**: in-memory tracking of user availability for guilds.
- **Permissions**: placeholder for role-based authorization expansion.
- **Notifications/Audit**: event dispatch and audit trail scaffolding.

The FastAPI app wires routers, sets up the database schema on startup, and exposes a `/healthz` endpoint for monitoring.

## Frontend
A PyWebview shell loads a lightweight HTML/JS bundle. Python components provide simple render helpers, while the `AppState` class exposes methods to JavaScript for interacting with the backend API.

## Media Layer
The media layer encapsulates all calls to ion-sfu using a dedicated client. Future enhancements can replace the SFU without touching the rest of the stack.
