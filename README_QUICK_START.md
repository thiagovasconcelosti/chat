# 🚀 Guia Rápido de Inicialização

## ⚠️ Pré-requisitos

1. **Docker Desktop** instalado e **rodando**
2. **Python 3.11+** instalado
3. **Git** instalado (opcional)

---

## 📋 Passo a Passo para Rodar o Projeto

### **1. Verificar se Docker está rodando**

```powershell
# Verificar Docker
docker --version

# Verificar se containers estão rodando
docker ps

# Se nenhum container aparecer, Docker Desktop pode não estar iniciado
# Abra Docker Desktop e aguarde inicializar
```

### **2. Iniciar Serviços com Docker Compose**

```powershell
# Navegar para pasta docker
cd docker

# Iniciar serviços (PostgreSQL + Ion SFU + Backend)
docker-compose up -d

# Verificar se subiram
docker-compose ps

# Deve mostrar 3 serviços:
# - chat-postgres (healthy)
# - chat-ion-sfu (running)
# - chat-backend (healthy)
```

### **3. Aguardar Serviços Ficarem Prontos**

```powershell
# Ver logs em tempo real
docker-compose logs -f

# Aguardar mensagens:
# postgres: "database system is ready to accept connections"
# backend: "Application startup complete"
# ion-sfu: "Listening..."

# Pressione Ctrl+C para parar de ver os logs
```

### **4. Setup do Banco de Dados**

```powershell
# Voltar para raiz do projeto
cd ..

# Executar script de setup de índices
python scripts/setup_indexes.py

# Deve exibir:
# ✅ All indexes created successfully!
```

### **5. Rodar Frontend**

```powershell
# Navegar para pasta frontend
cd frontend

# Executar servidor web
python main.py

# Deve exibir:
# Serving HTTP on :: port 5000 (http://[::]:5000/) ...
```

### **6. Acessar Aplicação**

1. Abra navegador: `http://localhost:5000`
2. Login padrão: `admin@example.com` / `admin123`
3. Abra DevTools (F12) → Console para ver logs

---

## 🔧 Troubleshooting

### **Erro: "O computador remoto recusou a conexão"**

**Causa**: PostgreSQL não está rodando

**Solução**:
```powershell
cd docker
docker-compose up -d postgres
docker-compose logs postgres
```

### **Erro: "docker: command not found"**

**Causa**: Docker não instalado ou não está no PATH

**Solução**:
1. Instale Docker Desktop: https://www.docker.com/products/docker-desktop
2. Reinicie o terminal após instalação

### **Erro: "Cannot connect to Docker daemon"**

**Causa**: Docker Desktop não está rodando

**Solução**:
1. Abra Docker Desktop
2. Aguarde inicialização completa (ícone do Docker na bandeja do sistema)
3. Execute `docker ps` para confirmar

### **Erro: "Port 5432 already in use"**

**Causa**: PostgreSQL já rodando localmente

**Solução**:
```powershell
# Parar PostgreSQL local (Windows)
net stop postgresql-x64-16

# OU mudar porta no docker-compose.yaml
# postgres:
#   ports:
#     - "5433:5432"  # Usar porta 5433 no host
```

### **Erro: "Port 8000 already in use"**

**Causa**: Outro servidor rodando na porta 8000

**Solução**:
```powershell
# Windows - encontrar processo usando porta 8000
netstat -ano | findstr :8000

# Matar processo (substitua PID pelo número encontrado)
taskkill /PID <PID> /F
```

---

## 📊 Verificar Health dos Serviços

### **Backend**
```powershell
curl http://localhost:8000/health
```

**Resposta esperada**:
```json
{
  "status": "healthy",
  "services": {
    "database": "healthy",
    "ion_sfu": "healthy"
  }
}
```

### **PostgreSQL**
```powershell
docker exec -it chat-postgres psql -U postgres -c "SELECT version();"
```

### **Ion SFU**
```powershell
docker logs chat-ion-sfu | Select-String "Listening"
```

---

## 🗄️ Comandos Úteis do Docker

```powershell
# Ver status de todos os containers
docker-compose ps

# Ver logs de um serviço específico
docker-compose logs backend
docker-compose logs postgres
docker-compose logs ion-sfu

# Reiniciar um serviço
docker-compose restart backend

# Parar todos os serviços
docker-compose down

# Parar e remover volumes (CUIDADO: apaga dados!)
docker-compose down -v

# Reconstruir containers
docker-compose build --no-cache
docker-compose up -d
```

---

## 🧹 Limpar Tudo e Recomeçar

```powershell
cd docker

# Parar e remover tudo
docker-compose down -v

# Remover imagens (opcional)
docker-compose down --rmi all

# Iniciar novamente
docker-compose up -d

# Setup do banco
cd ..
python scripts/setup_indexes.py
```

---

## 📱 Testar a Aplicação

### **1. Login**
- Email: `admin@example.com`
- Senha: `admin123`

### **2. Verificar Logs (DevTools F12)**
```
🔑 Generated new Ed25519 keypair
✅ Public key registered with backend
🔌 Connecting to Ion SFU...
📡 Data Channel opened
✅ Connected to Ion SFU successfully
```

### **3. Enviar Mensagem**
1. Selecione um canal
2. Digite mensagem
3. Pressione Enter
4. Verifique badge ✓ (mensagem verificada)

### **4. Testar em Duas Abas**
1. Abra duas abas do navegador
2. Faça login em ambas
3. Entre no mesmo canal
4. Envie mensagem de uma aba
5. Veja aparecer em tempo real na outra

---

## 🎯 Próximos Passos

Após confirmar que tudo funciona:

1. ✅ Revisar documentação em `docs/DEPLOYMENT.md`
2. ✅ Ler `docs/FINAL_INTEGRATION.md` para entender fluxo
3. ✅ Configurar `.env` com secrets fortes (produção)
4. ✅ Adicionar testes (opcional)
5. ✅ Configurar CI/CD (opcional)

---

## 📞 Ajuda

Se algo não funcionar:
1. Verificar logs: `docker-compose logs -f`
2. Verificar health: `curl http://localhost:8000/health`
3. Verificar portas: `netstat -ano | findstr ":5432 :8000 :5000"`

**Boa sorte! 🚀**
