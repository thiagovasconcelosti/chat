/**
 * Typing Indicator Component
 * Gerencia indicadores de "está digitando..." com debounce
 */

class TypingIndicatorManager {
    constructor() {
        this.typingUsers = new Map(); // channelId -> Set<{userId, username, timeout}>
        this.typingTimeout = 3000; // 3 segundos
        this.sendDebounceTime = 1000; // 1 segundo
        this.sendTimeouts = new Map(); // channelId -> timeout
    }

    /**
     * Notifica que o usuário começou a digitar
     */
    startTyping(channelId, wsConnection) {
        // Limpar timeout anterior se existir
        const existingTimeout = this.sendTimeouts.get(channelId);
        if (existingTimeout) {
            clearTimeout(existingTimeout);
        }

        // Enviar notificação de digitação
        this.sendTypingNotification(channelId, wsConnection, true);

        // Configurar debounce para parar de enviar se o usuário parar de digitar
        const timeout = setTimeout(() => {
            this.sendTypingNotification(channelId, wsConnection, false);
            this.sendTimeouts.delete(channelId);
        }, this.sendDebounceTime);

        this.sendTimeouts.set(channelId, timeout);
    }

    /**
     * Envia notificação de digitação via WebSocket
     */
    sendTypingNotification(channelId, wsConnection, isTyping) {
        if (!wsConnection || wsConnection.readyState !== WebSocket.OPEN) {
            return;
        }

        const message = {
            type: 'typing',
            channel_id: channelId,
            is_typing: isTyping
        };

        wsConnection.send(JSON.stringify(message));
    }

    /**
     * Processa evento de digitação recebido do WebSocket
     */
    handleTypingEvent(data) {
        const { channel_id, user_id, username, is_typing } = data;

        if (!this.typingUsers.has(channel_id)) {
            this.typingUsers.set(channel_id, new Map());
        }

        const channelTyping = this.typingUsers.get(channel_id);

        if (is_typing) {
            // Adicionar usuário à lista de digitando
            const existingTimeout = channelTyping.get(user_id);
            if (existingTimeout) {
                clearTimeout(existingTimeout.timeout);
            }

            // Auto-remover após timeout
            const timeout = setTimeout(() => {
                channelTyping.delete(user_id);
                this.renderTypingIndicator(channel_id);
            }, this.typingTimeout);

            channelTyping.set(user_id, { username, timeout });
        } else {
            // Remover usuário da lista
            const user = channelTyping.get(user_id);
            if (user && user.timeout) {
                clearTimeout(user.timeout);
            }
            channelTyping.delete(user_id);
        }

        this.renderTypingIndicator(channel_id);
    }

    /**
     * Renderiza o indicador de digitação
     */
    renderTypingIndicator(channelId) {
        const container = document.getElementById('typing-indicator');
        if (!container) return;

        const channelTyping = this.typingUsers.get(channelId);
        
        if (!channelTyping || channelTyping.size === 0) {
            container.innerHTML = '';
            container.classList.add('hidden');
            return;
        }

        const usernames = Array.from(channelTyping.values()).map(u => u.username);
        const text = this.formatTypingText(usernames);

        container.innerHTML = `
            <div class="typing-indicator-content">
                <div class="typing-dots">
                    <span class="typing-dot"></span>
                    <span class="typing-dot"></span>
                    <span class="typing-dot"></span>
                </div>
                <span class="typing-text">${text}</span>
            </div>
        `;
        container.classList.remove('hidden');
    }

    /**
     * Formata o texto do indicador de digitação
     */
    formatTypingText(usernames) {
        const count = usernames.length;
        
        if (count === 0) return '';
        if (count === 1) return `${usernames[0]} está digitando...`;
        if (count === 2) return `${usernames[0]} e ${usernames[1]} estão digitando...`;
        if (count === 3) return `${usernames[0]}, ${usernames[1]} e ${usernames[2]} estão digitando...`;
        
        return `${count} pessoas estão digitando...`;
    }

    /**
     * Limpa todos os indicadores de um canal
     */
    clearChannel(channelId) {
        const channelTyping = this.typingUsers.get(channelId);
        if (channelTyping) {
            // Limpar todos os timeouts
            channelTyping.forEach(user => {
                if (user.timeout) {
                    clearTimeout(user.timeout);
                }
            });
            channelTyping.clear();
        }
        
        const sendTimeout = this.sendTimeouts.get(channelId);
        if (sendTimeout) {
            clearTimeout(sendTimeout);
            this.sendTimeouts.delete(channelId);
        }
        
        this.renderTypingIndicator(channelId);
    }

    /**
     * Limpa tudo ao sair do canal
     */
    cleanup() {
        this.typingUsers.forEach((channelTyping, channelId) => {
            this.clearChannel(channelId);
        });
        this.typingUsers.clear();
    }
}

// Estilos CSS para typing indicator
const typingIndicatorStyles = `
#typing-indicator {
    padding: 0 var(--space-lg);
    min-height: 24px;
    transition: opacity var(--transition-normal);
}

#typing-indicator.hidden {
    opacity: 0;
    pointer-events: none;
}

.typing-indicator-content {
    display: flex;
    align-items: center;
    gap: var(--space-sm);
}

.typing-dots {
    display: flex;
    align-items: center;
    gap: 4px;
}

.typing-dot {
    width: 6px;
    height: 6px;
    background-color: var(--text-muted);
    border-radius: var(--border-radius-full);
    animation: typing-bounce 1.4s infinite ease-in-out;
}

.typing-dot:nth-child(1) {
    animation-delay: 0s;
}

.typing-dot:nth-child(2) {
    animation-delay: 0.2s;
}

.typing-dot:nth-child(3) {
    animation-delay: 0.4s;
}

@keyframes typing-bounce {
    0%, 60%, 100% {
        transform: translateY(0);
    }
    30% {
        transform: translateY(-6px);
    }
}

.typing-text {
    font-size: var(--font-size-sm);
    color: var(--text-muted);
    font-style: italic;
}

/* Reduzir animação se necessário */
@media (prefers-reduced-motion: reduce) {
    .typing-dot {
        animation: none;
    }
}
`;

// Injetar estilos
if (typeof document !== 'undefined') {
    const styleTag = document.createElement('style');
    styleTag.textContent = typingIndicatorStyles;
    document.head.appendChild(styleTag);
}

// Exportar singleton
const typingIndicatorManager = new TypingIndicatorManager();

// Tornar disponível globalmente
if (typeof window !== 'undefined') {
    window.typingIndicatorManager = typingIndicatorManager;
}
