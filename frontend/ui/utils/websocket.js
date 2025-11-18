/**
 * WebSocket Manager Robusto
 * Gerencia conexão WebSocket com reconexão automática e exponential backoff
 */

class WebSocketManager {
    constructor() {
        this.ws = null;
        this.url = null;
        this.reconnectAttempts = 0;
        this.maxReconnectAttempts = 10;
        this.reconnectDelay = 1000; // 1 segundo inicial
        this.maxReconnectDelay = 30000; // 30 segundos máximo
        this.reconnectTimeout = null;
        this.heartbeatInterval = null;
        this.heartbeatTimeout = null;
        this.isIntentionallyClosed = false;
        this.messageQueue = [];
        this.eventHandlers = new Map();
        this.connectionState = 'disconnected'; // disconnected, connecting, connected, reconnecting
    }

    /**
     * Conecta ao WebSocket
     */
    connect(url) {
        if (this.ws && this.ws.readyState === WebSocket.OPEN) {
            console.log('WebSocket já conectado');
            return;
        }

        this.url = url;
        this.isIntentionallyClosed = false;
        this.connectionState = this.reconnectAttempts > 0 ? 'reconnecting' : 'connecting';
        
        this.updateConnectionStatus();

        try {
            console.log(`Conectando ao WebSocket: ${url}`);
            this.ws = new WebSocket(url);

            this.ws.onopen = () => this.handleOpen();
            this.ws.onmessage = (event) => this.handleMessage(event);
            this.ws.onerror = (error) => this.handleError(error);
            this.ws.onclose = (event) => this.handleClose(event);

        } catch (error) {
            console.error('Erro ao criar WebSocket:', error);
            this.scheduleReconnect();
        }
    }

    /**
     * Handler de abertura de conexão
     */
    handleOpen() {
        console.log('WebSocket conectado');
        const wasReconnecting = this.reconnectAttempts > 0;
        
        this.connectionState = 'connected';
        this.reconnectAttempts = 0;
        this.reconnectDelay = 1000;

        this.updateConnectionStatus();
        this.startHeartbeat();
        this.flushMessageQueue();

        // Trigger evento de conexão
        this.trigger('connected');

        // Apenas mostrar banner se foi reconexão após desconexão
        if (wasReconnecting) {
            window.showBanner?.('Reconectado com sucesso', 'success', 2000);
        }
        // NÃO mostrar banner na conexão inicial
    }

    /**
     * Handler de mensagens
     */
    handleMessage(event) {
        try {
            const data = JSON.parse(event.data);
            console.log('WebSocket mensagem recebida:', data);

            // Pong de heartbeat (resposta ao nosso ping)
            if (data.type === 'pong') {
                this.handlePong();
                return;
            }

            // Server ping - apenas ignorar (servidor enviando ping para manter conexão)
            if (data.type === 'server_ping') {
                return;
            }

            // Handler específico para mensagens editadas
            if (data.type === 'message.edited') {
                this.handleMessageEdited(data.payload);
            }

            // Trigger evento específico por tipo
            this.trigger(data.type, data);
            
            // Trigger evento genérico
            this.trigger('message', data);

        } catch (error) {
            console.error('Erro ao processar mensagem WebSocket:', error);
        }
    }

    /**
     * Handler para mensagens editadas
     */
    handleMessageEdited(messageData) {
        console.log('Mensagem editada recebida:', messageData);
        
        // Atualizar UI se o messageActionsManager estiver disponível
        if (window.messageActionsManager && typeof window.messageActionsManager.updateMessageUI === 'function') {
            window.messageActionsManager.updateMessageUI(messageData.id, messageData);
        } else {
            // Fallback: atualizar manualmente
            const message = document.querySelector(`[data-message-id="${messageData.id}"]`);
            if (message) {
                const textElement = message.querySelector('.message-text');
                if (textElement) {
                    textElement.textContent = messageData.content;
                }
                
                // Adicionar indicador de editado
                const timestamp = message.querySelector('.message-timestamp');
                if (timestamp && messageData.edited_at) {
                    let editedTag = timestamp.querySelector('.edited-tag');
                    if (!editedTag) {
                        editedTag = document.createElement('span');
                        editedTag.className = 'edited-tag';
                        editedTag.textContent = '(editada)';
                        timestamp.appendChild(editedTag);
                    }
                    editedTag.title = `Editado em ${new Date(messageData.edited_at).toLocaleString()}`;
                }
            }
        }
    }

    /**
     * Handler de erros
     */
    handleError(error) {
        console.error('WebSocket erro:', error);
        this.trigger('error', error);
    }

    /**
     * Handler de fechamento de conexão
     */
    handleClose(event) {
        console.log('WebSocket fechado:', event.code, event.reason);
        
        this.stopHeartbeat();
        this.connectionState = 'disconnected';
        this.updateConnectionStatus();

        // Trigger evento de desconexão
        this.trigger('disconnected', event);

        // Tentar reconectar se não foi fechamento intencional
        if (!this.isIntentionallyClosed) {
            if (event.code === 1000 || event.code === 1001) {
                // Fechamento normal, reconectar imediatamente
                this.scheduleReconnect(0);
            } else {
                // Fechamento anormal, usar backoff
                this.scheduleReconnect();
            }
        }
    }

    /**
     * Agenda reconexão com exponential backoff
     */
    scheduleReconnect(delay = null) {
        if (this.isIntentionallyClosed) {
            return;
        }

        if (this.reconnectAttempts >= this.maxReconnectAttempts) {
            console.error('Máximo de tentativas de reconexão atingido');
            window.showBanner?.('Não foi possível reconectar. Recarregue a página.', 'error', 0);
            return;
        }

        // Limpar timeout anterior
        if (this.reconnectTimeout) {
            clearTimeout(this.reconnectTimeout);
        }

        // Calcular delay com exponential backoff
        if (delay === null) {
            delay = Math.min(
                this.reconnectDelay * Math.pow(1.5, this.reconnectAttempts), // Reduzido de 2 para 1.5
                this.maxReconnectDelay
            );
        }

        console.log(`Reconectando em ${delay}ms (tentativa ${this.reconnectAttempts + 1}/${this.maxReconnectAttempts})`);
        
        // Mostrar banner de tentativa de reconexão apenas se não for a primeira tentativa
        if (this.reconnectAttempts === 0) {
            window.showBanner?.('Conexão perdida, tentando reconectar...', 'warning', 3000);
        }
        
        this.connectionState = 'reconnecting';
        this.updateConnectionStatus();

        this.reconnectTimeout = setTimeout(() => {
            this.reconnectAttempts++;
            this.connect(this.url);
        }, delay);
    }

    /**
     * Inicia heartbeat
     */
    startHeartbeat() {
        this.stopHeartbeat();

        // Enviar ping a cada 45 segundos (aumentado de 30s)
        this.heartbeatInterval = setInterval(() => {
            if (this.ws && this.ws.readyState === WebSocket.OPEN) {
                this.send({ type: 'ping' });

                // Timeout de 10 segundos para pong (aumentado de 5s)
                this.heartbeatTimeout = setTimeout(() => {
                    console.warn('Heartbeat timeout - fechando conexão');
                    this.ws.close();
                }, 10000);
            }
        }, 45000);
    }

    /**
     * Para heartbeat
     */
    stopHeartbeat() {
        if (this.heartbeatInterval) {
            clearInterval(this.heartbeatInterval);
            this.heartbeatInterval = null;
        }
        if (this.heartbeatTimeout) {
            clearTimeout(this.heartbeatTimeout);
            this.heartbeatTimeout = null;
        }
    }

    /**
     * Handler de pong
     */
    handlePong() {
        if (this.heartbeatTimeout) {
            clearTimeout(this.heartbeatTimeout);
            this.heartbeatTimeout = null;
        }
    }

    /**
     * Envia mensagem
     */
    send(data) {
        if (this.ws && this.ws.readyState === WebSocket.OPEN) {
            try {
                const message = typeof data === 'string' ? data : JSON.stringify(data);
                this.ws.send(message);
                return true;
            } catch (error) {
                console.error('Erro ao enviar mensagem:', error);
                return false;
            }
        } else {
            // Adicionar à fila se não conectado
            console.log('WebSocket não conectado, adicionando mensagem à fila');
            this.messageQueue.push(data);
            return false;
        }
    }

    /**
     * Envia mensagens da fila
     */
    flushMessageQueue() {
        if (this.messageQueue.length === 0) return;

        console.log(`Enviando ${this.messageQueue.length} mensagens da fila`);
        
        const queue = [...this.messageQueue];
        this.messageQueue = [];

        queue.forEach(data => {
            this.send(data);
        });
    }

    /**
     * Fecha conexão
     */
    close() {
        this.isIntentionallyClosed = true;
        this.stopHeartbeat();

        if (this.reconnectTimeout) {
            clearTimeout(this.reconnectTimeout);
            this.reconnectTimeout = null;
        }

        if (this.ws) {
            this.ws.close(1000, 'Client closing connection');
            this.ws = null;
        }

        this.connectionState = 'disconnected';
        this.updateConnectionStatus();
    }

    /**
     * Registra handler de evento
     */
    on(event, handler) {
        if (!this.eventHandlers.has(event)) {
            this.eventHandlers.set(event, []);
        }
        this.eventHandlers.get(event).push(handler);
    }

    /**
     * Remove handler de evento
     */
    off(event, handler) {
        if (!this.eventHandlers.has(event)) return;

        const handlers = this.eventHandlers.get(event);
        const index = handlers.indexOf(handler);
        if (index > -1) {
            handlers.splice(index, 1);
        }
    }

    /**
     * Trigger evento
     */
    trigger(event, data) {
        if (!this.eventHandlers.has(event)) return;

        const handlers = this.eventHandlers.get(event);
        handlers.forEach(handler => {
            try {
                handler(data);
            } catch (error) {
                console.error(`Erro ao executar handler de ${event}:`, error);
            }
        });
    }

    /**
     * Atualiza indicador de status de conexão
     */
    updateConnectionStatus() {
        const statusIndicator = document.getElementById('connection-status');
        if (!statusIndicator) return;

        const statusConfig = {
            connected: { text: 'Conectado', class: 'status-connected' },
            connecting: { text: 'Conectando...', class: 'status-connecting' },
            reconnecting: { text: 'Reconectando...', class: 'status-reconnecting' },
            disconnected: { text: 'Desconectado', class: 'status-disconnected' }
        };

        const config = statusConfig[this.connectionState] || statusConfig.disconnected;

        statusIndicator.textContent = config.text;
        statusIndicator.className = `connection-status ${config.class}`;
    }

    /**
     * Obtém estado da conexão
     */
    getState() {
        return this.connectionState;
    }

    /**
     * Verifica se está conectado
     */
    isConnected() {
        return this.ws && this.ws.readyState === WebSocket.OPEN;
    }
}

// Estilos CSS
const websocketStyles = `
.connection-status {
    position: fixed;
    bottom: var(--space-lg);
    right: var(--space-lg);
    padding: var(--space-sm) var(--space-lg);
    border-radius: var(--border-radius-md);
    font-size: var(--font-size-sm);
    font-weight: var(--font-weight-medium);
    box-shadow: var(--shadow-lg);
    z-index: var(--z-notification);
    transition: all var(--transition-normal);
}

.status-connecting,
.status-reconnecting {
    background: var(--color-warning);
    color: var(--bg-primary);
}

.status-disconnected {
    background: var(--color-danger);
    color: var(--text-primary);
}

/* Esconder indicador quando conectado - NÃO mostrar "Conectado" */
.status-connected,
.connection-status.status-connected {
    opacity: 0;
    pointer-events: none;
}

@keyframes pulse {
    0%, 100% { opacity: 1; }
    50% { opacity: 0.5; }
}

.status-connecting,
.status-reconnecting {
    animation: pulse 2s infinite;
}
`;

// Injetar estilos
if (typeof document !== 'undefined') {
    const styleTag = document.createElement('style');
    styleTag.textContent = websocketStyles;
    document.head.appendChild(styleTag);
}

// Exportar classe
if (typeof window !== 'undefined') {
    window.WebSocketManager = WebSocketManager;
}
