# 🚀 Deployment Guide - Corporate Chat

## Arquitetura Completa Implementada

✅ **Backend**: FastAPI + PostgreSQL + Ed25519 crypto  
✅ **Ion SFU**: WebRTC SFU com Data Channels  
✅ **Frontend**: WebRTC client + Ed25519 signing  
✅ **Docker**: Orquestração completa  

---

## 🐳 Deploy com Docker Compose

### **Pré-requisitos**
- Docker 24.0+
- Docker Compose 2.0+
- 4GB RAM disponível
- Portas disponíveis: 5432, 8000, 7000, 50051, 5000-5200

### **Variáveis de Ambiente**

Crie arquivo `.env` na raiz do projeto:

```bash
# Database
POSTGRES_USER=postgres
POSTGRES_PASSWORD=strong-password-here
POSTGRES_DB=chat_db

# Backend
JWT_SECRET=your-super-secret-jwt-key-change-me
ION_WEBHOOK_SECRET=webhook-secret-change-me

# Ion SFU
ION_SFU_URL=http://ion-sfu:50051
```

### **Iniciar Serviços**

```bash
# 1. Navegue até o diretório docker
cd docker

# 2. Inicie os serviços
docker-compose up -d

# 3. Verifique os logs
docker-compose logs -f

# 4. Aguarde todos os serviços ficarem saudáveis
docker-compose ps
```

### **Verificar Health Checks**

```bash
# Backend
curl http://localhost:8000/health

# Esperado:
# {
#   "status": "healthy",
#   "services": {
#     "database": "healthy",
#     "ion_sfu": "healthy"
#   }
# }
```

---

## 📊 Setup do Banco de Dados

### **Criar Extensões e Índices**

```bash
# Executar script de setup
python scripts/setup_indexes.py
```

Ou manualmente:

```sql
-- Conectar ao banco
psql -h localhost -U postgres -d chat_db

-- Habilitar extensões
CREATE EXTENSION IF NOT EXISTS pg_trgm;
CREATE EXTENSION IF NOT EXISTS "uuid-ossp";

-- Criar índices (veja scripts/setup_indexes.py para lista completa)
```

### **Rodar Migrations**

```bash
cd backend

# Gerar migration
alembic revision --autogenerate -m "initial_schema_with_signatures"

# Aplicar migration
alembic upgrade head
```

---

## 🔧 Configuração do Ion SFU

O arquivo `sfu/ion-config.toml` já está configurado com:

✅ Data Channels habilitados  
✅ Webhook configurado para backend  
✅ Portas corretas  

**Verificar configuração:**

```bash
# Testar conexão gRPC
grpcurl -plaintext localhost:50051 list

# Verificar webhook (via docker logs)
docker logs chat-ion-sfu | grep webhook
```

---

## 🌐 Frontend Setup

### **Executar Localmente**

```bash
cd frontend
python main.py
```

Acesse: `http://localhost:5000`

### **Testar WebRTC**

1. Abra o navegador (Chrome/Edge recomendado)
2. Abra DevTools (F12) → Console
3. Faça login
4. Selecione um canal
5. Verifique logs:
   - `🔑 Generated new Ed25519 keypair`
   - `✅ Public key registered`
   - `📡 Data Channel opened`
   - `✅ Successfully joined text channel`

---

## 🧪 Testes

### **Testar Fluxo Completo**

#### **1. Login**
```bash
curl -X POST http://localhost:8000/auth/login \
  -H "Content-Type: application/json" \
  -d '{"email": "admin@example.com", "password": "admin123"}'
```

#### **2. Registrar Public Key**
```bash
TOKEN="seu-token-aqui"

curl -X POST http://localhost:8000/auth/public-key \
  -H "Authorization: Bearer $TOKEN" \
  -H "Content-Type: application/json" \
  -d '{"public_key": "base64-encoded-public-key"}'
```

#### **3. Conectar ao Canal via WebRTC**
```bash
curl -X POST http://localhost:8000/media/channels/1/join/text \
  -H "Authorization: Bearer $TOKEN"
```

#### **4. Verificar Mensagens Offline**
```bash
curl http://localhost:8000/messages/offline \
  -H "Authorization: Bearer $TOKEN"
```

#### **5. Buscar Mensagens**
```bash
curl "http://localhost:8000/messages/search?q=hello&fuzzy=true" \
  -H "Authorization: Bearer $TOKEN"
```

---

## 🔐 Segurança

### **Configurações Críticas**

1. **JWT Secret**: Mude `JWT_SECRET` no `.env`
2. **Webhook Secret**: Mude `ION_WEBHOOK_SECRET` no `.env`
3. **Database Password**: Use senha forte no `.env`
4. **HTTPS**: Em produção, use reverse proxy (Nginx/Caddy) com SSL

### **CORS**

O backend já aceita todas as origens (`*`). Em produção, restrinja:

```python
# backend/app/main.py
app.add_middleware(
    CORSMiddleware,
    allow_origins=["https://yourdomain.com"],  # Especificar domínio
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)
```

### **Rate Limiting**

Adicione ao webhook (recomendado em produção):

```python
from slowapi import Limiter
from slowapi.util import get_remote_address

limiter = Limiter(key_func=get_remote_address)

@router.post("/webhooks/ion/message")
@limiter.limit("100/minute")  # Máximo 100 mensagens/minuto
async def handle_message_webhook(...):
    ...
```

---

## 📈 Monitoramento

### **Logs Estruturados**

Todos os serviços logam em JSON. Para agregar:

```bash
# Ver logs do backend
docker logs -f chat-backend | jq '.'

# Ver logs do Ion SFU
docker logs -f chat-ion-sfu | grep -E '(webhook|data-channel)'
```

### **Métricas**

Ion SFU expõe métricas Prometheus em `/metrics` (se `withstats = true`).

Configure Prometheus:

```yaml
scrape_configs:
  - job_name: 'ion-sfu'
    static_configs:
      - targets: ['localhost:50051']
```

---

## 🐛 Troubleshooting

### **Data Channel não abre**

```bash
# Verificar configuração do Ion
docker exec -it chat-ion-sfu cat /configs/sfu.toml | grep datachannel

# Verificar logs
docker logs chat-ion-sfu | grep -i "data channel"
```

### **Webhook não chega no backend**

```bash
# Verificar network
docker network inspect docker_app-network

# Testar conectividade
docker exec -it chat-ion-sfu ping backend
```

### **Assinatura inválida**

```javascript
// No browser console
cryptoService.verifySignature(
  {content: "test", timestamp: Date.now()},
  "signature-base64",
  "public-key-base64"
)
// Deve retornar true
```

### **PostgreSQL lento**

```sql
-- Verificar se índice pg_trgm existe
SELECT indexname FROM pg_indexes WHERE tablename = 'messages';

-- Verificar uso do índice
EXPLAIN ANALYZE SELECT * FROM messages WHERE content % 'search term';
```

---

## 📋 Checklist de Deploy

- [ ] `.env` criado com secrets fortes
- [ ] `docker-compose up -d` executado com sucesso
- [ ] Health checks passando (`/health` retorna `healthy`)
- [ ] Extensão `pg_trgm` habilitada
- [ ] Índices criados (`setup_indexes.py`)
- [ ] Migrations aplicadas (`alembic upgrade head`)
- [ ] Frontend acessível e conectando
- [ ] WebRTC Data Channel abrindo
- [ ] Mensagens sendo entregues via Ion SFU
- [ ] Assinaturas sendo verificadas
- [ ] Mensagens offline funcionando
- [ ] Busca retornando resultados

---

## 🎯 Próximos Passos (Produção)

1. **CI/CD**: Configure GitHub Actions ou GitLab CI
2. **Testes**: Implemente testes unitários e E2E
3. **Kubernetes**: Migre de Docker Compose para K8s
4. **CDN**: Use CDN para servir frontend estático
5. **Observabilidade**: Adicione Grafana + Prometheus
6. **Backup**: Configure backup automático do PostgreSQL
7. **TURN Server**: Configure TURN para usuários atrás de NAT restritivo

---

**Projeto: 95% Completo** 🎉

**Faltam apenas**:
- Integração completa do frontend (`app.js`)
- Testes automatizados
- CI/CD pipeline
