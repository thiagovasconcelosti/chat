/**
 * Notification Manager
 * Gerencia notificações desktop para novas mensagens
 */

class NotificationManager {
    constructor() {
        this.permission = 'default';
        this.enabled = false;
        this.soundEnabled = true;
        this.notificationSound = null;
    }

    /**
     * Inicializa o gerenciador de notificações
     */
    async initialize() {
        // Verificar suporte
        if (!('Notification' in window)) {
            console.warn('Este navegador não suporta notificações desktop');
            return false;
        }

        this.permission = Notification.permission;

        // Se já tem permissão, habilitar
        if (this.permission === 'granted') {
            this.enabled = true;
        }

        // Carregar preferências
        this.loadPreferences();

        // Criar som de notificação
        this.createNotificationSound();

        return this.enabled;
    }

    /**
     * Solicita permissão para notificações
     */
    async requestPermission() {
        if (!('Notification' in window)) {
            return false;
        }

        if (this.permission === 'granted') {
            this.enabled = true;
            return true;
        }

        try {
            const permission = await Notification.requestPermission();
            this.permission = permission;
            this.enabled = permission === 'granted';
            
            if (this.enabled) {
                this.savePreferences();
                this.showTestNotification();
            }

            return this.enabled;
        } catch (error) {
            console.error('Erro ao solicitar permissão de notificação:', error);
            return false;
        }
    }

    /**
     * Mostra notificação de teste
     */
    showTestNotification() {
        this.show({
            title: 'Notificações Ativadas',
            body: 'Você receberá notificações de novas mensagens',
            icon: '/favicon.ico'
        });
    }

    /**
     * Mostra notificação
     */
    show(options) {
        if (!this.enabled || this.permission !== 'granted') {
            return null;
        }

        // Não notificar se janela está focada
        if (document.hasFocus()) {
            return null;
        }

        const {
            title = 'Corporate Chat',
            body,
            icon = '/favicon.ico',
            tag,
            data = {},
            onClick
        } = options;

        try {
            const notification = new Notification(title, {
                body,
                icon,
                tag,
                badge: icon,
                data,
                requireInteraction: false,
                silent: !this.soundEnabled
            });

            // Play sound se habilitado
            if (this.soundEnabled && this.notificationSound) {
                this.playNotificationSound();
            }

            // Event listeners
            notification.onclick = (event) => {
                window.focus();
                notification.close();
                
                if (onClick) {
                    onClick(event);
                }

                // Navegar para canal se especificado
                if (data.channelId) {
                    this.navigateToChannel(data.channelId);
                }
            };

            notification.onclose = () => {
                console.log('Notificação fechada');
            };

            notification.onerror = (error) => {
                console.error('Erro na notificação:', error);
            };

            // Auto-fechar após 5 segundos
            setTimeout(() => {
                notification.close();
            }, 5000);

            return notification;

        } catch (error) {
            console.error('Erro ao criar notificação:', error);
            return null;
        }
    }

    /**
     * Notifica nova mensagem
     */
    notifyNewMessage(message, channel) {
        if (!message || !channel) return;

        // Não notificar mensagens próprias
        const currentUser = window.currentUser;
        if (currentUser && message.author?.id === currentUser.id) {
            return;
        }

        const options = {
            title: `#${channel.name}`,
            body: `${message.author?.username || 'Alguém'}: ${this.truncateText(message.content, 100)}`,
            tag: `message-${message.id}`,
            data: {
                messageId: message.id,
                channelId: channel.id,
                guildId: channel.guild_id
            }
        };

        return this.show(options);
    }

    /**
     * Notifica menção
     */
    notifyMention(message, channel) {
        if (!message || !channel) return;

        const options = {
            title: `💬 Você foi mencionado em #${channel.name}`,
            body: `${message.author?.username}: ${this.truncateText(message.content, 100)}`,
            tag: `mention-${message.id}`,
            data: {
                messageId: message.id,
                channelId: channel.id,
                guildId: channel.guild_id,
                isMention: true
            }
        };

        // Som diferente para menções
        if (this.soundEnabled) {
            this.playMentionSound();
        }

        return this.show(options);
    }

    /**
     * Cria som de notificação
     */
    createNotificationSound() {
        // Criar AudioContext para gerar tom de notificação
        try {
            const AudioContext = window.AudioContext || window.webkitAudioContext;
            this.audioContext = new AudioContext();
        } catch (error) {
            console.warn('AudioContext não suportado');
        }
    }

    /**
     * Toca som de notificação
     */
    playNotificationSound() {
        if (!this.audioContext) return;

        try {
            const oscillator = this.audioContext.createOscillator();
            const gainNode = this.audioContext.createGain();

            oscillator.connect(gainNode);
            gainNode.connect(this.audioContext.destination);

            oscillator.frequency.value = 600;
            oscillator.type = 'sine';

            gainNode.gain.setValueAtTime(0.3, this.audioContext.currentTime);
            gainNode.gain.exponentialRampToValueAtTime(0.01, this.audioContext.currentTime + 0.3);

            oscillator.start(this.audioContext.currentTime);
            oscillator.stop(this.audioContext.currentTime + 0.3);
        } catch (error) {
            console.error('Erro ao tocar som:', error);
        }
    }

    /**
     * Toca som de menção (mais chamativo)
     */
    playMentionSound() {
        if (!this.audioContext) return;

        try {
            // Dois tons
            [600, 800].forEach((freq, index) => {
                const oscillator = this.audioContext.createOscillator();
                const gainNode = this.audioContext.createGain();

                oscillator.connect(gainNode);
                gainNode.connect(this.audioContext.destination);

                oscillator.frequency.value = freq;
                oscillator.type = 'sine';

                const startTime = this.audioContext.currentTime + (index * 0.15);
                gainNode.gain.setValueAtTime(0.3, startTime);
                gainNode.gain.exponentialRampToValueAtTime(0.01, startTime + 0.2);

                oscillator.start(startTime);
                oscillator.stop(startTime + 0.2);
            });
        } catch (error) {
            console.error('Erro ao tocar som:', error);
        }
    }

    /**
     * Alterna notificações
     */
    toggle() {
        if (this.permission !== 'granted') {
            return this.requestPermission();
        }

        this.enabled = !this.enabled;
        this.savePreferences();
        return this.enabled;
    }

    /**
     * Alterna som
     */
    toggleSound() {
        this.soundEnabled = !this.soundEnabled;
        this.savePreferences();
        return this.soundEnabled;
    }

    /**
     * Salva preferências
     */
    savePreferences() {
        localStorage.setItem('notifications_enabled', this.enabled);
        localStorage.setItem('notifications_sound', this.soundEnabled);
    }

    /**
     * Carrega preferências
     */
    loadPreferences() {
        const enabled = localStorage.getItem('notifications_enabled');
        const sound = localStorage.getItem('notifications_sound');

        if (enabled !== null) {
            this.enabled = enabled === 'true';
        }

        if (sound !== null) {
            this.soundEnabled = sound === 'true';
        }
    }

    /**
     * Trunca texto
     */
    truncateText(text, maxLength) {
        if (!text) return '';
        if (text.length <= maxLength) return text;
        return text.substring(0, maxLength) + '...';
    }

    /**
     * Navega para canal (callback)
     */
    navigateToChannel(channelId) {
        // Esta função será implementada no app.js
        if (window.selectChannelById) {
            window.selectChannelById(channelId);
        }
    }

    /**
     * Cria painel de configurações
     */
    createSettingsPanel() {
        return `
            <div class="notification-settings">
                <h3>Notificações</h3>
                <div class="setting-item">
                    <label class="setting-label">
                        <input type="checkbox" 
                               id="notif-enabled" 
                               ${this.enabled ? 'checked' : ''}
                               ${this.permission !== 'granted' ? 'disabled' : ''}>
                        <span>Notificações desktop</span>
                    </label>
                    ${this.permission !== 'granted' ? 
                        '<button id="request-notif-permission" class="btn-link">Permitir notificações</button>' : 
                        ''}
                </div>
                <div class="setting-item">
                    <label class="setting-label">
                        <input type="checkbox" 
                               id="notif-sound" 
                               ${this.soundEnabled ? 'checked' : ''}>
                        <span>Som de notificação</span>
                    </label>
                </div>
                <div class="setting-item">
                    <button id="test-notification" class="btn-secondary">
                        Testar notificação
                    </button>
                </div>
            </div>
        `;
    }
}

// Estilos CSS
const notificationStyles = `
.notification-settings {
    padding: var(--space-lg);
}

.notification-settings h3 {
    margin: 0 0 var(--space-lg) 0;
    font-size: var(--font-size-lg);
    color: var(--text-primary);
}

.setting-item {
    margin-bottom: var(--space-lg);
}

.setting-label {
    display: flex;
    align-items: center;
    gap: var(--space-md);
    cursor: pointer;
    color: var(--text-secondary);
    font-size: var(--font-size-base);
}

.setting-label input[type="checkbox"] {
    width: 20px;
    height: 20px;
    cursor: pointer;
}

.setting-label input[type="checkbox"]:disabled {
    opacity: 0.5;
    cursor: not-allowed;
}

.btn-link {
    background: transparent;
    border: none;
    color: var(--text-link);
    font-size: var(--font-size-sm);
    cursor: pointer;
    padding: var(--space-xs) 0;
    text-decoration: underline;
}

.btn-link:hover {
    color: var(--text-link-hover);
}

.btn-secondary {
    background: var(--bg-hover);
    border: none;
    color: var(--text-primary);
    padding: var(--space-sm) var(--space-lg);
    border-radius: var(--border-radius-sm);
    font-size: var(--font-size-base);
    font-weight: var(--font-weight-medium);
    cursor: pointer;
    transition: background var(--transition-fast);
}

.btn-secondary:hover {
    background: var(--bg-active);
}
`;

// Injetar estilos
if (typeof document !== 'undefined') {
    const styleTag = document.createElement('style');
    styleTag.textContent = notificationStyles;
    document.head.appendChild(styleTag);
}

// Exportar singleton
const notificationManager = new NotificationManager();

// Auto-inicializar
if (typeof document !== 'undefined') {
    document.addEventListener('DOMContentLoaded', () => {
        notificationManager.initialize();
    });
}

// Tornar disponível globalmente
if (typeof window !== 'undefined') {
    window.notificationManager = notificationManager;
}
