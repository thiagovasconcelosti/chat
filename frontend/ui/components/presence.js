/**
 * Presence Indicator Component
 * Gerencia e exibe o status de presença dos usuários (online, idle, dnd, offline)
 */

class PresenceManager {
    constructor() {
        this.userPresence = new Map(); // userId -> {status, lastSeen}
        this.statusEmojis = {
            online: '🟢',
            idle: '🟡',
            dnd: '🔴',
            offline: '⚫'
        };
    }

    /**
     * Atualiza o status de presença de um usuário
     */
    updatePresence(userId, status, lastSeen = new Date()) {
        this.userPresence.set(userId, {
            status: status || 'offline',
            lastSeen: lastSeen
        });
        this.renderPresenceIndicators(userId);
    }

    /**
     * Obtém o status de presença de um usuário
     */
    getPresence(userId) {
        return this.userPresence.get(userId) || { status: 'offline', lastSeen: null };
    }

    /**
     * Cria HTML para o indicador de presença
     */
    createPresenceIndicator(userId, size = 'md') {
        const presence = this.getPresence(userId);
        const statusClass = `presence-${presence.status}`;
        const sizeClass = `presence-${size}`;

        return ''; //TODO depois colocar de volta no avatar da lista de membros não no avatar da mensagem
        
        return `
            <div class="presence-indicator ${statusClass} ${sizeClass}" 
                 data-user-id="${userId}"
                 title="${this.getStatusText(presence)}"
                 role="status"
                 aria-label="${this.getStatusText(presence)}">
                <span class="presence-dot"></span>
            </div>
        `;
    }

    /**
     * Obtém texto descritivo do status
     */
    getStatusText(presence) {
        const statusTexts = {
            online: 'Online',
            idle: 'Ausente',
            dnd: 'Não perturbe',
            offline: 'Offline'
        };
        
        const text = statusTexts[presence.status] || 'Desconhecido';
        
        if (presence.status === 'offline' && presence.lastSeen) {
            const lastSeenText = this.formatLastSeen(presence.lastSeen);
            return `${text} - Visto por último ${lastSeenText}`;
        }
        
        return text;
    }

    /**
     * Formata timestamp de última visualização
     */
    formatLastSeen(lastSeen) {
        const now = new Date();
        const diff = now - new Date(lastSeen);
        const minutes = Math.floor(diff / 60000);
        const hours = Math.floor(diff / 3600000);
        const days = Math.floor(diff / 86400000);

        if (minutes < 1) return 'agora mesmo';
        if (minutes < 60) return `há ${minutes}m`;
        if (hours < 24) return `há ${hours}h`;
        if (days < 7) return `há ${days}d`;
        
        return new Date(lastSeen).toLocaleDateString('pt-BR');
    }

    /**
     * Re-renderiza todos os indicadores de presença para um usuário específico
     */
    renderPresenceIndicators(userId) {
        const indicators = document.querySelectorAll(`[data-user-id="${userId}"]`);
        const presence = this.getPresence(userId);
        
        indicators.forEach(indicator => {
            // Remover classes antigas
            indicator.classList.remove('presence-online', 'presence-idle', 'presence-dnd', 'presence-offline');
            
            // Adicionar nova classe
            indicator.classList.add(`presence-${presence.status}`);
            
            // Atualizar tooltip
            indicator.title = this.getStatusText(presence);
            indicator.setAttribute('aria-label', this.getStatusText(presence));
        });
    }

    /**
     * Define o próprio status do usuário
     */
    async setOwnStatus(status) {
        try {
            const token = window.localStorage.getItem('access_token');
            const response = await fetch(`${window.API_BASE}/presence/status`, {
                method: 'POST',
                headers: {
                    'Content-Type': 'application/json',
                    'Authorization': `Bearer ${token}`
                },
                body: JSON.stringify({ status })
            });

            if (!response.ok) {
                throw new Error('Failed to update status');
            }

            return await response.json();
        } catch (error) {
            console.error('Error updating presence status:', error);
            throw error;
        }
    }

    /**
     * Processa atualizações de presença do WebSocket
     */
    handleWebSocketPresence(data) {
        if (data.type === 'presence_update') {
            this.updatePresence(
                data.user_id,
                data.status,
                data.last_seen ? new Date(data.last_seen) : new Date()
            );
        } else if (data.type === 'presence_bulk') {
            // Atualização em lote (ex: ao entrar em um canal)
            data.presences.forEach(presence => {
                this.updatePresence(
                    presence.user_id,
                    presence.status,
                    presence.last_seen ? new Date(presence.last_seen) : new Date()
                );
            });
        }
    }

    /**
     * Cria dropdown de status para o usuário
     */
    createStatusDropdown() {
        return `
            <div class="status-dropdown">
                <button class="status-option" data-status="online">
                    <span class="presence-dot presence-online"></span>
                    Online
                </button>
                <button class="status-option" data-status="idle">
                    <span class="presence-dot presence-idle"></span>
                    Ausente
                </button>
                <button class="status-option" data-status="dnd">
                    <span class="presence-dot presence-dnd"></span>
                    Não perturbe
                </button>
                <button class="status-option" data-status="offline">
                    <span class="presence-dot presence-offline"></span>
                    Invisível
                </button>
            </div>
        `;
    }
}

// Adicionar estilos CSS para presence indicators
const presenceStyles = `
.presence-indicator {
    position: relative;
    display: inline-block;
}

.presence-dot {
    display: block;
    border-radius: var(--border-radius-full);
    border: 2px solid var(--bg-primary);
}

.presence-sm .presence-dot {
    width: 10px;
    height: 10px;
}

.presence-md .presence-dot {
    width: 12px;
    height: 12px;
}

.presence-lg .presence-dot {
    width: 16px;
    height: 16px;
}

.presence-online .presence-dot {
    background-color: var(--presence-online);
}

.presence-idle .presence-dot {
    background-color: var(--presence-idle);
}

.presence-dnd .presence-dot {
    background-color: var(--presence-dnd);
}

.presence-offline .presence-dot {
    background-color: var(--presence-offline);
}

/* Posicionamento absoluto para avatares */
.message-avatar,
.user-avatar {
    position: relative;
}

.message-avatar .presence-indicator,
.user-avatar .presence-indicator {
    position: absolute;
    bottom: -2px;
    right: -2px;
}

/* Status Dropdown */
.status-dropdown {
    position: absolute;
    bottom: 100%;
    left: 0;
    background: var(--bg-secondary);
    border-radius: var(--border-radius-md);
    box-shadow: var(--shadow-xl);
    padding: var(--space-sm);
    min-width: 180px;
    z-index: var(--z-dropdown);
    margin-bottom: var(--space-sm);
}

.status-option {
    width: 100%;
    display: flex;
    align-items: center;
    gap: var(--space-md);
    padding: var(--space-sm) var(--space-md);
    background: transparent;
    border: none;
    border-radius: var(--border-radius-sm);
    color: var(--text-secondary);
    font-size: var(--font-size-base);
    cursor: pointer;
    transition: background var(--transition-fast);
}

.status-option:hover {
    background: var(--bg-hover);
    color: var(--text-primary);
}

.status-option:focus-visible {
    outline: none;
    box-shadow: var(--focus-ring);
}
`;

// Injetar estilos
if (typeof document !== 'undefined') {
    const styleTag = document.createElement('style');
    styleTag.textContent = presenceStyles;
    document.head.appendChild(styleTag);
}

// Exportar singleton
const presenceManager = new PresenceManager();

// Tornar disponível globalmente
if (typeof window !== 'undefined') {
    window.presenceManager = presenceManager;
}
