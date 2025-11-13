"""Shared state exposed to the PyWebview JS bridge."""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional

import requests

API_BASE = "http://localhost:8000"


@dataclass
class AppState:
    access_token: Optional[str] = None
    refresh_token: Optional[str] = None
    guilds: List[dict[str, Any]] = field(default_factory=list)

    def _headers(self) -> dict[str, str]:
        if not self.access_token:
            return {}
        return {"Authorization": f"Bearer {self.access_token}"}

    def login(self, email: str, password: str) -> dict[str, Any]:
        try:
            response = requests.post(f"{API_BASE}/auth/login", json={"email": email, "password": password})
            response.raise_for_status()
            data = response.json()
            self.access_token = data["access_token"]
            self.refresh_token = data["refresh_token"]
            return data
        except requests.exceptions.HTTPError as e:
            error_detail = "Invalid credentials"
            try:
                error_data = e.response.json()
                error_detail = error_data.get("detail", error_detail)
            except Exception:
                pass
            raise Exception(error_detail)
        except Exception as e:
            raise Exception(f"Login failed: {str(e)}")

    def fetch_guilds(self) -> List[dict[str, Any]]:
        try:
            response = requests.get(f"{API_BASE}/guilds/", headers=self._headers())
            response.raise_for_status()
            self.guilds = response.json()
            return self.guilds
        except requests.exceptions.HTTPError as e:
            error_detail = "Failed to fetch guilds"
            try:
                error_data = e.response.json()
                error_detail = error_data.get("detail", error_detail)
            except Exception:
                pass
            raise Exception(error_detail)
        except Exception as e:
            raise Exception(f"Failed to load guilds: {str(e)}")

    def create_message(self, channel_id: int, content: str) -> dict[str, Any]:
        response = requests.post(
            f"{API_BASE}/channels/{channel_id}/messages",
            headers=self._headers(),
            json={"channel_id": channel_id, "content": content},
        )
        response.raise_for_status()
        return response.json()
