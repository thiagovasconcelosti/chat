/**
 * Message Actions Component
 * Gerencia ações em mensagens: reply, react, edit, delete
 */

class MessageActionsManager {
    constructor() {
        this.activeMessage = null;
        this.emojiPicker = null;
    }

    /**
     * Cria HTML para botões de ação da mensagem
     */
    createMessageActions(messageId) {
        return `
            <div class="message-actions" data-message-id="${messageId}" role="toolbar" aria-label="Ações da mensagem">
                <button class="message-action-btn" 
                        data-action="react" 
                        title="Adicionar reação"
                        aria-label="Adicionar reação">
                    <svg width="20" height="20" viewBox="0 0 24 24" fill="currentColor">
                        <path d="M12 2C6.486 2 2 6.486 2 12s4.486 10 10 10 10-4.486 10-10S17.514 2 12 2zm0 18c-4.411 0-8-3.589-8-8s3.589-8 8-8 8 3.589 8 8-3.589 8-8 8z"/>
                        <path d="M8.5 10a1.5 1.5 0 1 0 0-3 1.5 1.5 0 0 0 0 3zm7 0a1.5 1.5 0 1 0 0-3 1.5 1.5 0 0 0 0 3zm.5 4H8c-.276 0-.5.224-.5.5s.224.5.5.5h8c.276 0 .5-.224.5-.5s-.224-.5-.5-.5z"/>
                    </svg>
                </button>
                <button class="message-action-btn" 
                        data-action="reply" 
                        title="Responder"
                        aria-label="Responder à mensagem">
                    <svg width="20" height="20" viewBox="0 0 24 24" fill="currentColor">
                        <path d="M10 9V5l-7 7 7 7v-4.1c5 0 8.5 1.6 11 5.1-1-5-4-10-11-11z"/>
                    </svg>
                </button>
                <button class="message-action-btn" 
                        data-action="edit" 
                        title="Editar"
                        aria-label="Editar mensagem">
                    <svg width="20" height="20" viewBox="0 0 24 24" fill="currentColor">
                        <path d="M3 17.25V21h3.75L17.81 9.94l-3.75-3.75L3 17.25zM20.71 7.04c.39-.39.39-1.02 0-1.41l-2.34-2.34c-.39-.39-1.02-.39-1.41 0l-1.83 1.83 3.75 3.75 1.83-1.83z"/>
                    </svg>
                </button>
                <button class="message-action-btn message-action-danger" 
                        data-action="delete" 
                        title="Deletar"
                        aria-label="Deletar mensagem">
                    <svg width="20" height="20" viewBox="0 0 24 24" fill="currentColor">
                        <path d="M6 19c0 1.1.9 2 2 2h8c1.1 0 2-.9 2-2V7H6v12zM19 4h-3.5l-1-1h-5l-1 1H5v2h14V4z"/>
                    </svg>
                </button>
            </div>
        `;
    }

    /**
     * Adiciona event listeners para ações
     */
    attachActionListeners() {
        document.addEventListener('click', (e) => {
            if (!e.target) return;
            
            const actionBtn = e.target.closest('.message-action-btn');
            if (actionBtn) {
                e.stopPropagation();
                const action = actionBtn.dataset.action;
                const actionsContainer = actionBtn.closest('.message-actions');
                if (actionsContainer) {
                    const messageId = actionsContainer.dataset.messageId;
                    this.handleAction(action, messageId);
                }
            }
        });

        // Mostrar ações ao passar o mouse (usando mouseover que faz bubble)
        document.addEventListener('mouseover', (e) => {
            if (!e.target || typeof e.target.closest !== 'function') return;
            
            const message = e.target.closest('.message');
            if (message && !e.target.closest('.message-actions')) {
                this.showActions(message);
            }
        });

        // Esconder ações ao sair (usando mouseout que faz bubble)
        document.addEventListener('mouseout', (e) => {
            if (!e.target || typeof e.target.closest !== 'function') return;
            if (!e.relatedTarget) return;
            
            const message = e.target.closest('.message');
            const relatedMessage = e.relatedTarget.closest && e.relatedTarget.closest('.message');
            
            // Só esconde se realmente saiu da mensagem
            if (message && message !== relatedMessage) {
                this.hideActions(message);
            }
        });
    }

    /**
     * Mostra ações da mensagem
     */
    showActions(messageElement) {
        const messageId = messageElement.dataset.messageId;
        let actions = messageElement.querySelector('.message-actions');
        
        if (!actions) {
            const header = messageElement.querySelector('.message-header');
            if (header) {
                header.insertAdjacentHTML('beforeend', this.createMessageActions(messageId));
                actions = messageElement.querySelector('.message-actions');
            }
        }
        
        if (actions) {
            actions.classList.add('visible');
        }
    }

    /**
     * Esconde ações da mensagem
     */
    hideActions(messageElement) {
        const actions = messageElement.querySelector('.message-actions');
        if (actions) {
            actions.classList.remove('visible');
        }
    }

    /**
     * Processa ação clicada
     */
    async handleAction(action, messageId) {
        switch (action) {
            case 'react':
                this.showEmojiPicker(messageId);
                break;
            case 'reply':
                this.startReply(messageId);
                break;
            case 'edit':
                this.startEdit(messageId);
                break;
            case 'delete':
                await this.deleteMessage(messageId);
                break;
        }
    }

    /**
     * Mostra seletor de emojis
     */
    showEmojiPicker(messageId) {
        const quickEmojis = ['👍', '❤️', '😂', '😮', '😢', '🎉', '🚀', '👀'];
        
        const picker = document.createElement('div');
        picker.className = 'emoji-picker';
        picker.innerHTML = `
            <div class="emoji-picker-content">
                ${quickEmojis.map(emoji => `
                    <button class="emoji-btn" 
                            data-emoji="${emoji}"
                            aria-label="Reagir com ${emoji}">
                        ${emoji}
                    </button>
                `).join('')}
            </div>
        `;

        // Posicionar próximo ao botão
        const message = document.querySelector(`[data-message-id="${messageId}"]`);
        if (!message) return;

        const reactBtn = message.querySelector('[data-action="react"]');
        if (reactBtn) {
            const rect = reactBtn.getBoundingClientRect();
            picker.style.position = 'fixed';
            picker.style.top = `${rect.top - 50}px`;
            picker.style.left = `${rect.left}px`;
        }

        document.body.appendChild(picker);

        // Event listener para seleção
        picker.addEventListener('click', async (e) => {
            const emojiBtn = e.target.closest('.emoji-btn');
            if (emojiBtn) {
                const emoji = emojiBtn.dataset.emoji;
                await this.addReaction(messageId, emoji);
                picker.remove();
            }
        });

        // Fechar ao clicar fora
        setTimeout(() => {
            const closeHandler = (e) => {
                if (!picker.contains(e.target)) {
                    picker.remove();
                    document.removeEventListener('click', closeHandler);
                }
            };
            document.addEventListener('click', closeHandler);
        }, 100);
    }

    /**
     * Adiciona reação à mensagem
     */
    async addReaction(messageId, emoji) {
        try {
            const token = window.localStorage.getItem('access_token');
            const response = await fetch(`${window.API_BASE}/messages/${messageId}/reactions`, {
                method: 'POST',
                headers: {
                    'Content-Type': 'application/json',
                    'Authorization': `Bearer ${token}`
                },
                body: JSON.stringify({ emoji })
            });

            if (!response.ok) {
                throw new Error('Failed to add reaction');
            }

            const data = await response.json();
            this.renderReactions(messageId, data.reactions);
            
        } catch (error) {
            console.error('Error adding reaction:', error);
            window.showBanner?.('Erro ao adicionar reação', 'error');
        }
    }

    /**
     * Renderiza reações da mensagem
     */
    renderReactions(messageId, reactions) {
        const message = document.querySelector(`[data-message-id="${messageId}"]`);
        if (!message) return;

        let reactionsContainer = message.querySelector('.message-reactions');
        
        if (!reactionsContainer) {
            const content = message.querySelector('.message-content');
            reactionsContainer = document.createElement('div');
            reactionsContainer.className = 'message-reactions';
            content.appendChild(reactionsContainer);
        }

        reactionsContainer.innerHTML = reactions.map(reaction => `
            <button class="reaction-item" 
                    data-emoji="${reaction.emoji}"
                    title="${reaction.users.map(u => u.username).join(', ')}">
                <span class="reaction-emoji">${reaction.emoji}</span>
                <span class="reaction-count">${reaction.count}</span>
            </button>
        `).join('');
    }

    /**
     * Inicia resposta à mensagem
     */
    startReply(messageId) {
        const message = document.querySelector(`[data-message-id="${messageId}"]`);
        if (!message) return;

        const author = message.querySelector('.message-author')?.textContent;
        const content = message.querySelector('.message-text')?.textContent;

        const chatInput = document.getElementById('chat-input');
        const chatForm = document.getElementById('chat-form');
        
        if (!chatInput || !chatForm) return;

        // Criar preview de resposta
        let replyPreview = document.querySelector('.reply-preview');
        if (!replyPreview) {
            replyPreview = document.createElement('div');
            replyPreview.className = 'reply-preview';
            chatForm.insertBefore(replyPreview, chatInput);
        }

        replyPreview.innerHTML = `
            <div class="reply-preview-content">
                <svg width="16" height="16" viewBox="0 0 24 24" fill="currentColor">
                    <path d="M10 9V5l-7 7 7 7v-4.1c5 0 8.5 1.6 11 5.1-1-5-4-10-11-11z"/>
                </svg>
                <div class="reply-info">
                    <span class="reply-author">Respondendo a ${author}</span>
                    <span class="reply-text">${content.substring(0, 50)}${content.length > 50 ? '...' : ''}</span>
                </div>
                <button class="reply-close" aria-label="Cancelar resposta">
                    <svg width="20" height="20" viewBox="0 0 24 24" fill="currentColor">
                        <path d="M19 6.41L17.59 5 12 10.59 6.41 5 5 6.41 10.59 12 5 17.59 6.41 19 12 13.41 17.59 19 19 17.59 13.41 12z"/>
                    </svg>
                </button>
            </div>
        `;

        // Armazenar ID da mensagem para envio
        chatForm.dataset.replyTo = messageId;

        // Event listener para fechar
        replyPreview.querySelector('.reply-close').addEventListener('click', () => {
            replyPreview.remove();
            delete chatForm.dataset.replyTo;
        });

        chatInput.focus();
    }

    /**
     * Inicia edição de mensagem
     */
    startEdit(messageId) {
        const message = document.querySelector(`[data-message-id="${messageId}"]`);
        if (!message) return;

        const textElement = message.querySelector('.message-text');
        const currentText = textElement.textContent;

        textElement.innerHTML = `
            <form class="edit-form" data-message-id="${messageId}">
                <input type="text" 
                       class="edit-input" 
                       value="${escapeHtml(currentText)}"
                       maxlength="2000"
                       aria-label="Editar mensagem">
                <div class="edit-actions">
                    <button type="submit" class="edit-save">Salvar</button>
                    <button type="button" class="edit-cancel">Cancelar</button>
                    <span class="edit-hint">Pressione ESC para cancelar</span>
                </div>
            </form>
        `;

        const form = textElement.querySelector('.edit-form');
        const input = form.querySelector('.edit-input');
        
        input.focus();
        input.select();

        // Event listeners
        form.addEventListener('submit', async (e) => {
            e.preventDefault();
            await this.saveEdit(messageId, input.value);
        });

        form.querySelector('.edit-cancel').addEventListener('click', () => {
            textElement.textContent = currentText;
        });

        input.addEventListener('keydown', (e) => {
            if (e.key === 'Escape') {
                textElement.textContent = currentText;
            }
        });
    }

    /**
     * Salva edição de mensagem
     */
    async saveEdit(messageId, newContent) {
        try {
            const token = window.localStorage.getItem('access_token');
            const response = await fetch(`${window.API_BASE}/messages/${messageId}`, {
                method: 'PATCH',
                headers: {
                    'Content-Type': 'application/json',
                    'Authorization': `Bearer ${token}`
                },
                body: JSON.stringify({ content: newContent })
            });

            if (!response.ok) {
                throw new Error('Failed to edit message');
            }

            const updated = await response.json();
            
            // Atualizar UI
            const message = document.querySelector(`[data-message-id="${messageId}"]`);
            const textElement = message?.querySelector('.message-text');
            if (textElement) {
                textElement.textContent = updated.content;
                
                // Adicionar indicador de editado
                const header = message.querySelector('.message-header');
                if (header && !header.querySelector('.edited-tag')) {
                    header.insertAdjacentHTML('beforeend', 
                        '<span class="edited-tag" title="Editado">(editado)</span>');
                }
            }

        } catch (error) {
            console.error('Error editing message:', error);
            window.showBanner?.('Erro ao editar mensagem', 'error');
        }
    }

    /**
     * Deleta mensagem
     */
    async deleteMessage(messageId) {
        const confirmed = confirm('Tem certeza que deseja deletar esta mensagem?');
        if (!confirmed) return;

        try {
            const token = window.localStorage.getItem('access_token');
            const response = await fetch(`${window.API_BASE}/messages/${messageId}`, {
                method: 'DELETE',
                headers: {
                    'Authorization': `Bearer ${token}`
                }
            });

            if (!response.ok) {
                throw new Error('Failed to delete message');
            }

            // Remover da UI
            const message = document.querySelector(`[data-message-id="${messageId}"]`);
            if (message) {
                message.style.opacity = '0';
                setTimeout(() => message.remove(), 200);
            }

        } catch (error) {
            console.error('Error deleting message:', error);
            window.showBanner?.('Erro ao deletar mensagem', 'error');
        }
    }
}

function escapeHtml(text) {
    const div = document.createElement('div');
    div.textContent = text;
    return div.innerHTML;
}

// Estilos CSS
const messageActionsStyles = `
/* Message Actions */
.message-actions {
    position: absolute;
    top: -16px;
    right: var(--space-lg);
    display: flex;
    gap: var(--space-xs);
    background: var(--bg-secondary);
    border: var(--border-width) solid var(--border-color);
    border-radius: var(--border-radius-md);
    padding: var(--space-xs);
    opacity: 0;
    pointer-events: none;
    transition: opacity var(--transition-fast);
    box-shadow: var(--shadow-md);
    z-index: 5;
}

.message:hover .message-actions.visible,
.message-actions.visible {
    opacity: 1;
    pointer-events: all;
}

.message-action-btn {
    background: transparent;
    border: none;
    color: var(--text-muted);
    padding: var(--space-xs);
    border-radius: var(--border-radius-sm);
    cursor: pointer;
    display: flex;
    align-items: center;
    justify-content: center;
    transition: all var(--transition-fast);
}

.message-action-btn:hover {
    background: var(--bg-hover);
    color: var(--text-primary);
}

.message-action-btn:focus-visible {
    outline: none;
    box-shadow: var(--focus-ring);
}

.message-action-danger:hover {
    background: var(--color-danger);
    color: var(--text-primary);
}

/* Emoji Picker */
.emoji-picker {
    z-index: var(--z-dropdown);
}

.emoji-picker-content {
    background: var(--bg-secondary);
    border-radius: var(--border-radius-md);
    padding: var(--space-sm);
    display: grid;
    grid-template-columns: repeat(4, 1fr);
    gap: var(--space-xs);
    box-shadow: var(--shadow-xl);
}

.emoji-btn {
    background: transparent;
    border: none;
    font-size: 24px;
    padding: var(--space-sm);
    border-radius: var(--border-radius-sm);
    cursor: pointer;
    transition: background var(--transition-fast);
}

.emoji-btn:hover {
    background: var(--bg-hover);
}

/* Reactions */
.message-reactions {
    display: flex;
    flex-wrap: wrap;
    gap: var(--space-xs);
    margin-top: var(--space-sm);
}

.reaction-item {
    display: flex;
    align-items: center;
    gap: var(--space-xs);
    background: var(--bg-tertiary);
    border: var(--border-width) solid var(--border-color);
    border-radius: var(--border-radius-lg);
    padding: 2px 8px;
    font-size: var(--font-size-sm);
    cursor: pointer;
    transition: all var(--transition-fast);
}

.reaction-item:hover {
    background: var(--bg-hover);
    border-color: var(--border-color-hover);
}

.reaction-emoji {
    font-size: 16px;
}

.reaction-count {
    color: var(--text-secondary);
    font-weight: var(--font-weight-medium);
}

/* Reply Preview */
.reply-preview {
    background: var(--bg-secondary);
    border-top: 2px solid var(--color-primary);
    padding: var(--space-md);
    margin-bottom: var(--space-sm);
}

.reply-preview-content {
    display: flex;
    align-items: center;
    gap: var(--space-md);
}

.reply-preview-content > svg {
    color: var(--text-muted);
    flex-shrink: 0;
}

.reply-info {
    flex: 1;
    display: flex;
    flex-direction: column;
    gap: var(--space-xs);
    min-width: 0;
}

.reply-author {
    font-size: var(--font-size-sm);
    font-weight: var(--font-weight-semibold);
    color: var(--text-primary);
}

.reply-text {
    font-size: var(--font-size-sm);
    color: var(--text-muted);
    overflow: hidden;
    text-overflow: ellipsis;
    white-space: nowrap;
}

.reply-close {
    background: transparent;
    border: none;
    color: var(--text-muted);
    padding: var(--space-xs);
    border-radius: var(--border-radius-sm);
    cursor: pointer;
    transition: all var(--transition-fast);
    flex-shrink: 0;
}

.reply-close:hover {
    background: var(--bg-hover);
    color: var(--text-primary);
}

/* Edit Form */
.edit-form {
    display: flex;
    flex-direction: column;
    gap: var(--space-sm);
}

.edit-input {
    background: var(--bg-input);
    border: var(--border-width) solid var(--color-primary);
    border-radius: var(--border-radius-sm);
    padding: var(--space-sm);
    color: var(--text-primary);
    font-size: var(--font-size-base);
    font-family: var(--font-family);
}

.edit-input:focus {
    outline: none;
    box-shadow: var(--focus-ring);
}

.edit-actions {
    display: flex;
    align-items: center;
    gap: var(--space-sm);
}

.edit-save,
.edit-cancel {
    padding: 4px var(--space-md);
    border-radius: var(--border-radius-sm);
    font-size: var(--font-size-sm);
    font-weight: var(--font-weight-medium);
    cursor: pointer;
    border: none;
    transition: all var(--transition-fast);
}

.edit-save {
    background: var(--color-primary);
    color: var(--text-primary);
}

.edit-save:hover {
    background: var(--color-primary-hover);
}

.edit-cancel {
    background: transparent;
    color: var(--text-secondary);
}

.edit-cancel:hover {
    color: var(--text-primary);
    text-decoration: underline;
}

.edit-hint {
    font-size: var(--font-size-xs);
    color: var(--text-muted);
    margin-left: auto;
}

.edited-tag {
    font-size: var(--font-size-xs);
    color: var(--text-muted);
    margin-left: var(--space-xs);
}

/* Posição relativa para mensagem */
.message {
    position: relative;
}
`;

// Injetar estilos
if (typeof document !== 'undefined') {
    const styleTag = document.createElement('style');
    styleTag.textContent = messageActionsStyles;
    document.head.appendChild(styleTag);
}

// Exportar singleton
const messageActionsManager = new MessageActionsManager();

// Tornar disponível globalmente
if (typeof window !== 'undefined') {
    window.messageActionsManager = messageActionsManager;
}
