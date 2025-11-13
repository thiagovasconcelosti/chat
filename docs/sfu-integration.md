# ion-sfu Integration

The media integration uses the [ion-sfu](https://github.com/ionorg/ion-sfu) project. The backend exposes a thin wrapper that forwards join and publish/subscribe requests to the SFU.

## Runtime Ports
- `50051` – gRPC control plane (mapped from `gaddr` in the compose file)
- `7000` / UDP range `5000-5200` – media traffic (mapped from `jaddr`)

No HTTP server is bound to port 8000 in the Docker stack; the FastAPI backend should continue to listen on `localhost:8000` outside the compose environment.

## Components
- `backend/app/apps/media/sfu_client.py`: asynchronous HTTP client for ion-sfu REST endpoints.
- `backend/app/apps/media/services.py`: validates guild membership and channel type before delegating to the SFU.
- `backend/app/apps/media/api/routes.py`: REST endpoints for clients to join a voice session.

## Future Work
- Implement full signalling (publish/subscribe) flows.
- Persist session details to support reconnection and monitoring.
- Add metrics collection for bitrate and quality events.
