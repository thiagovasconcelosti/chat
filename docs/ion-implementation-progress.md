# Implementação da Arquitetura Ion SFU - Progresso

## ✅ Implementado até agora

### 1. Models de Banco de Dados (COMPLETO)
- ✅ `Message` - Adicionados campos `deleted_at` e `signature_verified`
- ✅ `MessageSignature` - Assinaturas Ed25519 de mensagens
- ✅ `UserPublicKey` - Chaves públicas dos usuários
- ✅ `OfflineMessage` - Fila de mensagens offline
- ✅ Relacionamentos configurados corretamente

### 2. Serviço de Criptografia (COMPLETO)
**Arquivo**: `backend/app/apps/chat/crypto.py`

Funcionalidades:
- ✅ `hash_message()` - Hash determinístico SHA-256
- ✅ `verify_signature()` - Verificação Ed25519
- ✅ `verify_message_signature()` - Verificação completa com banco
- ✅ `register_public_key()` - Registro de chaves públicas
- ✅ `get_active_public_key()` - Busca chave ativa do usuário

### 3. Webhooks do Ion SFU (COMPLETO)
**Arquivo**: `backend/app/apps/chat/api/webhooks.py`

Endpoints:
- ✅ `POST /webhooks/ion/message` - Nova mensagem
- ✅ `PATCH /webhooks/ion/message/{id}` - Edição
- ✅ `DELETE /webhooks/ion/message/{id}` - Exclusão

Fluxo:
1. Ion SFU recebe via Data Channel
2. Ion SFU faz broadcast (< 50ms)
3. Ion SFU chama webhook
4. Backend verifica assinatura
5. Backend persiste no PostgreSQL
6. Backend enfileira para usuários offline

### 4. Serviço de Mensagens Offline (COMPLETO)
**Arquivo**: `backend/app/apps/chat/offline.py`

Funcionalidades:
- ✅ `get_pending_messages()` - Busca mensagens pendentes
- ✅ `mark_as_delivered()` - Marca como entregues
- ✅ `cleanup_old_delivered()` - Limpeza automática
- ✅ `get_pending_count()` - Contador de pendentes

**Endpoints adicionados em routes.py**:
- ✅ `GET /messages/offline` - Buscar mensagens offline
- ✅ `GET /messages/offline/count` - Contador

### 5. Repository Updates (COMPLETO)
- ✅ `list_guild_members()` adicionado em guilds/repository.py

---

## 🚧 Próximas Etapas

### 6. Atualizar Ion SFU Client ⏳
**Arquivo**: `backend/app/apps/media/sfu_client.py`

Precisa adicionar:
```python
async def create_session_deterministic(channel_id: int) -> dict:
    """
    Cria sessão no Ion com ID determinística.
    session_id = f"channel-{channel_id}"
    Garante que canal sempre usa mesma sessão.
    """

async def configure_data_channel(session_id: str) -> dict:
    """Configura Data Channel para chat."""

async def set_webhook_url(webhook_url: str) -> dict:
    """Configura URL do webhook."""
```

### 7. Implementar Busca de Mensagens ⏳
**Novo arquivo**: `backend/app/apps/chat/search.py`

Funcionalidades:
- Busca full-text com `pg_trgm`
- Filtros: canal, autor, data
- Paginação

**Endpoint**: `GET /messages/search?q=termo&channel_id=1&limit=50`

### 8. Refatorar WebSocket ⏳
**Arquivo**: `backend/app/apps/chat/api/websocket.py`

Mudanças:
- ❌ Remover lógica de broadcast de mensagens
- ✅ Manter apenas eventos de sistema:
  - Presence updates
  - Typing indicators
  - Notificações de edição/exclusão

### 9. Frontend - WebRTC Data Channels ⏳
**Novo arquivo**: `frontend/ui/utils/ion_client.js`

Implementar:
- Conexão WebRTC com Ion SFU
- Data Channel para chat
- Geração de chaves Ed25519 (usar `tweetnacl`)
- Assinatura de mensagens

### 10. Frontend - Assinatura de Mensagens ⏳
**Novo arquivo**: `frontend/ui/utils/crypto.js`

Implementar:
- Geração de par de chaves Ed25519
- Armazenamento de chave privada (localStorage criptografado)
- Assinatura de mensagens antes de envio
- Envio de public key para backend no primeiro acesso

### 11. Sistema de Salas Persistentes ⏳
**Backend**: Adicionar serviço de gerenciamento de sessões

Funcionalidades:
- Mapear `channel_id` → `session_id` deterministicamente
- Canal "general" sempre usa `session_id = "channel-1"`
- Criar sessões sob demanda quando usuário clica
- Frontend sempre mostra canais do banco, não do Ion

### 12. Remover Código Obsoleto ⏳
Arquivos a limpar:
- `backend/app/apps/chat/api/routes.py`:
  - ❌ Remover `POST /channels/{id}/messages`
  - ✅ Manter apenas `GET /channels/{id}/messages` (histórico)
- `backend/app/apps/chat/api/websocket.py`:
  - ❌ Remover lógica de envio de mensagens
  - ✅ Manter presence/typing

---

## 📋 Checklist de Implementação

### Backend
- [x] Models (Message, MessageSignature, UserPublicKey, OfflineMessage)
- [x] CryptoService (Ed25519 verification)
- [x] Ion Webhooks (create/edit/delete)
- [x] OfflineMessageService
- [x] Endpoints de mensagens offline
- [ ] Ion SFU Client updates (sessões determinísticas)
- [ ] Busca de mensagens (pg_trgm)
- [ ] Refatorar WebSocket (remover mensagens, manter eventos)
- [ ] Endpoint de registro de public key
- [ ] Sistema de salas persistentes
- [ ] Remover código obsoleto

### Frontend
- [ ] WebRTC connection manager
- [ ] Data Channel para chat
- [ ] Crypto service (Ed25519 com tweetnacl)
- [ ] Assinatura de mensagens
- [ ] Registro de public key no backend
- [ ] UI para mostrar canais (mesmo inativos)
- [ ] Ativação de canal ao clicar
- [ ] Carregamento de histórico ao entrar
- [ ] Indicador de mensagens offline

### Infraestrutura
- [ ] Ion SFU docker-compose config
- [ ] Webhook URL configuration
- [ ] Data Channel enable
- [ ] PostgreSQL extensions (pg_trgm)
- [ ] Índices de busca full-text

---

## 🔧 Configurações Necessárias

### Ion SFU (docker-compose.yml)
```yaml
services:
  ion-sfu:
    image: ionorg/ion-sfu:latest
    environment:
      - ENABLE_DATA_CHANNELS=true
      - WEBHOOK_URL=http://host.docker.internal:8000/webhooks/ion/message
      - WEBHOOK_SECRET=${ION_WEBHOOK_SECRET}
    ports:
      - "7000:7000/udp"
      - "5000-5200:5000-5200/udp"
      - "50051:50051"
```

### PostgreSQL Extensions
```sql
-- Habilitar busca full-text
CREATE EXTENSION IF NOT EXISTS pg_trgm;

-- Criar índice
CREATE INDEX idx_messages_content_trgm 
ON messages USING gin(content gin_trgm_ops);
```

### Frontend Dependencies
```json
{
  "dependencies": {
    "tweetnacl": "^1.0.3",
    "tweetnacl-util": "^0.15.1"
  }
}
```

---

## 🎯 Decisões Arquiteturais

### IDs Determinísticas
- **User ID**: Usar `user.id` do PostgreSQL como `user_id` no Ion
- **Session ID**: Usar `f"channel-{channel.id}"` como `session_id` no Ion
- **Benefício**: Mesma sala sempre mesma ID, fácil de gerenciar

### Salas Persistentes
1. Frontend sempre mostra canais do banco de dados
2. Ao clicar, frontend verifica se sessão existe no Ion
3. Se não existe, cria com `session_id = f"channel-{channel_id}"`
4. Backend carrega histórico via API REST
5. Mensagens novas vêm via Data Channel

### Assinatura de Mensagens
- **Algoritmo**: Ed25519 (rápido, seguro, 32 bytes)
- **Chave Privada**: Armazenada apenas no cliente (localStorage)
- **Chave Pública**: Enviada para backend no primeiro acesso
- **Irretratabilidade**: Assinatura + public key = prova de autoria

### Mensagens Offline
- Enfileiradas automaticamente pelo webhook
- Entregues ao reconectar via `GET /messages/offline`
- Limpeza automática após 30 dias

---

## 📊 Métricas Esperadas

- **Latência de entrega**: < 150ms total
  - Data Channel: < 50ms
  - Webhook → Backend: < 100ms
- **Usuários por canal**: 25 simultâneos ✅
- **Taxa de perda**: < 0.1% (WebRTC reliability)
- **Persistência**: 100% (PostgreSQL)

---

## 🔒 Segurança

✅ **Implementado**:
- Verificação de assinatura Ed25519
- Public key validation
- Author verification (só autor pode editar/deletar)
- Soft delete (mensagens não são realmente apagadas)

⏳ **Pendente**:
- Rate limiting no webhook
- Webhook authentication (HMAC)
- Public key rotation
- Key revocation

---

**Última atualização**: 13 de Novembro de 2025  
**Status**: 40% completo  
**Próximo passo**: Atualizar Ion SFU Client
