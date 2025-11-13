"""Wrapper around ion-sfu signalling endpoints."""
from typing import Any, Dict

import httpx

from ...core.config import get_settings


class IonSfuClient:
    def __init__(self) -> None:
        settings = get_settings()
        self._base_url = settings.ion_sfu_url.rstrip("/")
        self._api_key = settings.ion_sfu_api_key

    async def _request(self, method: str, path: str, json: Dict[str, Any]) -> Dict[str, Any]:
        headers = {}
        if self._api_key:
            headers["Authorization"] = f"Bearer {self._api_key}"
        url = f"{self._base_url}{path}"
        async with httpx.AsyncClient() as client:
            response = await client.request(method, url, json=json, headers=headers, timeout=10)
            response.raise_for_status()
            return response.json()

    def _get_session_id(self, channel_id: int) -> str:
        """
        Gera session_id determinística baseada no channel_id.
        Garante que o mesmo canal sempre usa a mesma sessão no Ion SFU.
        
        Args:
            channel_id: ID do canal no banco de dados
            
        Returns:
            session_id determinística (ex: "channel-1", "channel-2")
        """
        return f"channel-{channel_id}"

    async def create_or_get_session(self, channel_id: int) -> Dict[str, Any]:
        """
        Cria ou obtém uma sessão existente no Ion SFU para um canal.
        Usa session_id determinística para garantir consistência.
        
        Args:
            channel_id: ID do canal no banco de dados
            
        Returns:
            Informações da sessão criada/existente
        """
        session_id = self._get_session_id(channel_id)
        payload = {
            "sid": session_id,
            "config": {
                "enableDataChannels": True,
                "dataChannelConfig": {
                    "ordered": True,
                    "maxRetransmits": 5
                }
            }
        }
        return await self._request("POST", "/session", payload)

    async def join(self, channel_id: int, user_id: int) -> Dict[str, Any]:
        """
        Conecta um usuário a uma sessão do Ion SFU.
        
        Args:
            channel_id: ID do canal (usado para gerar session_id)
            user_id: ID do usuário (do banco de dados)
            
        Returns:
            Credenciais de conexão WebRTC
        """
        session_id = self._get_session_id(channel_id)
        payload = {"sid": session_id, "uid": str(user_id)}
        return await self._request("POST", "/join", payload)

    async def publish(self, channel_id: int, user_id: int, description: Dict[str, Any]) -> Dict[str, Any]:
        """
        Publica stream (áudio/vídeo/data) na sessão.
        
        Args:
            channel_id: ID do canal
            user_id: ID do usuário
            description: SDP offer para WebRTC
            
        Returns:
            SDP answer do Ion SFU
        """
        session_id = self._get_session_id(channel_id)
        payload = {"sid": session_id, "uid": str(user_id), "description": description}
        return await self._request("POST", "/publish", payload)

    async def subscribe(self, channel_id: int, user_id: int, description: Dict[str, Any]) -> Dict[str, Any]:
        """
        Inscreve-se para receber streams de outros participantes.
        
        Args:
            channel_id: ID do canal
            user_id: ID do usuário
            description: SDP offer para WebRTC
            
        Returns:
            SDP answer do Ion SFU
        """
        session_id = self._get_session_id(channel_id)
        payload = {"sid": session_id, "uid": str(user_id), "description": description}
        return await self._request("POST", "/subscribe", payload)

    async def configure_webhook(self, webhook_url: str, events: list[str] | None = None) -> Dict[str, Any]:
        """
        Configura webhook para receber eventos do Ion SFU.
        
        Args:
            webhook_url: URL completa do webhook (ex: http://backend:8000/webhooks/ion/message)
            events: Lista de eventos para notificar (default: ["data-channel-message"])
            
        Returns:
            Confirmação da configuração
        """
        if events is None:
            events = ["data-channel-message", "data-channel-edit", "data-channel-delete"]
        
        payload = {
            "url": webhook_url,
            "events": events
        }
        return await self._request("POST", "/webhook/configure", payload)

    async def get_session_participants(self, channel_id: int) -> Dict[str, Any]:
        """
        Lista participantes conectados em uma sessão.
        
        Args:
            channel_id: ID do canal
            
        Returns:
            Lista de participantes com seus user_ids
        """
        session_id = self._get_session_id(channel_id)
        return await self._request("GET", f"/session/{session_id}/participants", {})

    async def close_session(self, channel_id: int) -> Dict[str, Any]:
        """
        Fecha uma sessão no Ion SFU (remove todos participantes).
        
        Args:
            channel_id: ID do canal
            
        Returns:
            Confirmação de fechamento
        """
        session_id = self._get_session_id(channel_id)
        return await self._request("DELETE", f"/session/{session_id}", {})


ion_client = IonSfuClient()
