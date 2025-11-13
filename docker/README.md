# 🚀 Guia Rápido - Desenvolvimento Local

## 📁 Arquivos Docker Compose

Temos 3 versões do docker-compose:

1. **`docker-compose.yaml`** ⭐ (Padrão) - PostgreSQL + Ion SFU apenas
   - Use quando rodar backend localmente com `python -m backend.app`
   - **Sem conflito de porta 8000**

2. **`docker-compose.dev.yaml`** - Mesma coisa que o padrão
   - Backup/referência

3. **`docker-compose.full.yaml`** - PostgreSQL + Ion SFU + Backend
   - Tudo em containers
   - Use para produção ou testes completos

---

## 🎯 Desenvolvimento Local (Recomendado)

### **Passo 1: Iniciar Apenas PostgreSQL + Ion SFU**

```powershell
cd docker
docker-compose up -d

# Verificar
docker-compose ps
```

**Serviços rodando:**
- ✅ PostgreSQL na porta **5432**
- ✅ Ion SFU na porta **7000** e **50051**
- ❌ Backend NÃO roda no Docker (sem conflito na porta 8000)

### **Passo 2: Rodar Backend Localmente**

```powershell
# Em outro terminal, na raiz do projeto
python -m backend.app

# Backend roda em http://localhost:8000
```

### **Passo 3: Setup do Banco (Primeira vez apenas)**

```powershell
# Em outro terminal
python scripts/setup_indexes.py
```

### **Passo 4: Rodar Frontend**

```powershell
cd frontend
python main.py

# Frontend roda em http://localhost:5000
```

### **Passo 5: Acessar**

Abra: `http://localhost:5000`

Login: `admin@example.com` / `admin123`

---

## 🐳 Produção/Testes Completos (Tudo no Docker)

Se quiser rodar **tudo** em containers (incluindo backend):

```powershell
cd docker

# Usar versão completa
docker-compose -f docker-compose.full.yaml up -d

# Verificar
docker-compose -f docker-compose.full.yaml ps
```

**Serviços rodando:**
- ✅ PostgreSQL (5432)
- ✅ Ion SFU (7000, 50051)
- ✅ Backend (8000) - **CONTAINER**

Neste caso, **NÃO execute** `python -m backend.app` localmente (conflito de porta).

---

## 📊 Verificar Status

### **Docker Compose (Dev - Padrão)**

```powershell
cd docker
docker-compose ps
docker-compose logs -f
```

### **Backend Local**

```powershell
# Verificar se está rodando
curl http://localhost:8000/health

# Deve retornar:
# {
#   "status": "healthy",
#   "services": {...}
# }
```

### **PostgreSQL**

```powershell
# Testar conexão
docker exec -it chat-postgres psql -U postgres -c "SELECT version();"
```

---

## 🔧 Comandos Úteis

### **Parar Serviços**

```powershell
cd docker

# Parar (dev)
docker-compose down

# Parar (full)
docker-compose -f docker-compose.full.yaml down
```

### **Reiniciar um Serviço**

```powershell
docker-compose restart postgres
docker-compose restart ion-sfu
```

### **Ver Logs**

```powershell
# Todos os serviços
docker-compose logs -f

# Apenas PostgreSQL
docker-compose logs -f postgres

# Apenas Ion SFU
docker-compose logs -f ion-sfu
```

### **Limpar Tudo**

```powershell
# Para e remove containers + volumes
docker-compose down -v

# Recomeçar
docker-compose up -d
```

---

## ⚙️ Configuração

### **Variáveis de Ambiente**

Crie arquivo `.env` na pasta `docker/`:

```env
POSTGRES_USER=postgres
POSTGRES_PASSWORD=sua-senha-forte
POSTGRES_DB=chat_db
JWT_SECRET=seu-jwt-secret
ION_WEBHOOK_SECRET=webhook-secret
```

### **URLs Importantes**

Com desenvolvimento local:
- Backend: `http://localhost:8000`
- Frontend: `http://localhost:5000`
- PostgreSQL: `localhost:5432`
- Ion SFU gRPC: `localhost:50051`
- Ion SFU WebRTC: `localhost:7000`

---

## 🐛 Troubleshooting

### **Erro: "Port 8000 already in use"**

Se usar `docker-compose.full.yaml`:
```powershell
# Parar backend local primeiro
# Ctrl+C no terminal do backend

# Depois iniciar Docker
docker-compose -f docker-compose.full.yaml up -d
```

### **Erro: "Port 5432 already in use"**

PostgreSQL local rodando:
```powershell
# Windows - parar PostgreSQL
net stop postgresql-x64-16

# OU usar porta diferente no docker-compose.yaml
# ports:
#   - "5433:5432"
```

### **Ion SFU não conecta ao backend**

Verifique se backend está rodando:
```powershell
curl http://localhost:8000/healthz
```

Se backend está em container, verifique network:
```powershell
docker network inspect docker_app-network
```

---

## ✅ Workflow Recomendado

1. **Desenvolvimento Diário:**
   ```powershell
   # Terminal 1
   cd docker
   docker-compose up -d
   
   # Terminal 2 (raiz do projeto)
   python -m backend.app
   
   # Terminal 3
   cd frontend
   python main.py
   ```

2. **Testes de Integração:**
   ```powershell
   cd docker
   docker-compose -f docker-compose.full.yaml up -d
   # Aguardar health checks
   # Rodar apenas frontend
   ```

3. **Deploy/Produção:**
   ```powershell
   cd docker
   docker-compose -f docker-compose.full.yaml up -d
   ```

---

**Boa sorte! 🚀**
