/**
 * Search Component
 * Busca de mensagens com filtros e resultados destacados
 */

class SearchManager {
    constructor() {
        this.isSearching = false;
        this.searchResults = [];
        this.currentResultIndex = -1;
    }

    /**
     * Cria HTML da barra de busca
     */
    createSearchBar() {
        return `
            <div class="search-container" id="search-container">
                <div class="search-input-wrapper">
                    <svg class="search-icon" width="20" height="20" viewBox="0 0 24 24" fill="currentColor">
                        <path d="M15.5 14h-.79l-.28-.27C15.41 12.59 16 11.11 16 9.5 16 5.91 13.09 3 9.5 3S3 5.91 3 9.5 5.91 16 9.5 16c1.61 0 3.09-.59 4.23-1.57l.27.28v.79l5 4.99L20.49 19l-4.99-5zm-6 0C7.01 14 5 11.99 5 9.5S7.01 5 9.5 5 14 7.01 14 9.5 11.99 14 9.5 14z"/>
                    </svg>
                    <input type="search" 
                           id="search-input" 
                           class="search-input" 
                           placeholder="Buscar mensagens..."
                           aria-label="Buscar mensagens"
                           autocomplete="off">
                    <button class="search-close hidden" 
                            id="search-close"
                            aria-label="Fechar busca">
                        <svg width="20" height="20" viewBox="0 0 24 24" fill="currentColor">
                            <path d="M19 6.41L17.59 5 12 10.59 6.41 5 5 6.41 10.59 12 5 17.59 6.41 19 12 13.41 17.59 19 19 17.59 13.41 12z"/>
                        </svg>
                    </button>
                </div>
                <div class="search-results hidden" id="search-results">
                    <div class="search-results-header">
                        <span class="search-results-count">0 resultados</span>
                        <div class="search-navigation">
                            <button class="search-nav-btn" id="search-prev" disabled aria-label="Resultado anterior">
                                <svg width="16" height="16" viewBox="0 0 24 24" fill="currentColor">
                                    <path d="M15.41 7.41L14 6l-6 6 6 6 1.41-1.41L10.83 12z"/>
                                </svg>
                            </button>
                            <button class="search-nav-btn" id="search-next" disabled aria-label="Próximo resultado">
                                <svg width="16" height="16" viewBox="0 0 24 24" fill="currentColor">
                                    <path d="M10 6L8.59 7.41 13.17 12l-4.58 4.59L10 18l6-6z"/>
                                </svg>
                            </button>
                        </div>
                    </div>
                    <div class="search-results-list" id="search-results-list"></div>
                </div>
            </div>
        `;
    }

    /**
     * Inicializa a busca
     */
    initialize() {
        const chatHeader = document.querySelector('.chat-header');
        if (!chatHeader) return;

        // Adicionar botão de busca ao header
        if (!chatHeader.querySelector('.search-toggle')) {
            chatHeader.insertAdjacentHTML('beforeend', `
                <button class="header-action-btn search-toggle" 
                        title="Buscar mensagens"
                        aria-label="Buscar mensagens">
                    <svg width="20" height="20" viewBox="0 0 24 24" fill="currentColor">
                        <path d="M15.5 14h-.79l-.28-.27C15.41 12.59 16 11.11 16 9.5 16 5.91 13.09 3 9.5 3S3 5.91 3 9.5 5.91 16 9.5 16c1.61 0 3.09-.59 4.23-1.57l.27.28v.79l5 4.99L20.49 19l-4.99-5zm-6 0C7.01 14 5 11.99 5 9.5S7.01 5 9.5 5 14 7.01 14 9.5 11.99 14 9.5 14z"/>
                    </svg>
                </button>
            `);
        }

        // Event listeners
        this.attachEventListeners();
    }

    /**
     * Anexa event listeners
     */
    attachEventListeners() {
        document.addEventListener('click', (e) => {
            if (!e.target) return;
            
            if (e.target.closest && e.target.closest('.search-toggle')) {
                this.toggleSearch();
            }
        });

        document.addEventListener('input', (e) => {
            if (e.target && e.target.id === 'search-input') {
                this.handleSearchInput(e.target.value);
            }
        });

        document.addEventListener('click', (e) => {
            if (!e.target) return;
            
            if (e.target.id === 'search-close') {
                this.closeSearch();
            } else if (e.target.id === 'search-prev') {
                this.navigateResults(-1);
            } else if (e.target.id === 'search-next') {
                this.navigateResults(1);
            }
        });

        // Atalho de teclado: Ctrl/Cmd + K
        document.addEventListener('keydown', (e) => {
            if ((e.ctrlKey || e.metaKey) && e.key === 'k') {
                e.preventDefault();
                this.toggleSearch();
            }
        });
    }

    /**
     * Alterna exibição da busca
     */
    toggleSearch() {
        const container = document.getElementById('search-container');
        
        if (!container) {
            const chatPanel = document.getElementById('chat-panel');
            const header = chatPanel?.querySelector('.chat-header');
            if (header) {
                header.insertAdjacentHTML('afterend', this.createSearchBar());
                this.attachEventListeners();
            }
        }

        const input = document.getElementById('search-input');
        if (input) {
            input.focus();
        }
    }

    /**
     * Fecha a busca
     */
    closeSearch() {
        const container = document.getElementById('search-container');
        const input = document.getElementById('search-input');
        const closeBtn = document.getElementById('search-close');
        const results = document.getElementById('search-results');

        if (input) input.value = '';
        if (closeBtn) closeBtn.classList.add('hidden');
        if (results) results.classList.add('hidden');

        this.clearHighlights();
        this.searchResults = [];
        this.currentResultIndex = -1;
    }

    /**
     * Processa entrada de busca com debounce
     */
    handleSearchInput(query) {
        const closeBtn = document.getElementById('search-close');
        
        if (query.trim()) {
            closeBtn?.classList.remove('hidden');
            
            // Debounce
            clearTimeout(this.searchTimeout);
            this.searchTimeout = setTimeout(() => {
                this.performSearch(query.trim());
            }, 300);
        } else {
            closeBtn?.classList.add('hidden');
            this.closeSearch();
        }
    }

    /**
     * Executa a busca
     */
    async performSearch(query) {
        if (this.isSearching) return;
        
        this.isSearching = true;
        
        try {
            // Busca local primeiro
            const localResults = this.searchLocal(query);
            this.displayResults(localResults, query);

            // Busca no servidor para mensagens antigas
            if (window.currentChannel) {
                const serverResults = await this.searchServer(query, window.currentChannel.id);
                this.displayResults(serverResults, query);
            }

        } catch (error) {
            console.error('Search error:', error);
        } finally {
            this.isSearching = false;
        }
    }

    /**
     * Busca local nas mensagens carregadas
     */
    searchLocal(query) {
        const messages = document.querySelectorAll('.message');
        const results = [];
        const lowerQuery = query.toLowerCase();

        messages.forEach(message => {
            const text = message.querySelector('.message-text')?.textContent || '';
            const author = message.querySelector('.message-author')?.textContent || '';
            
            if (text.toLowerCase().includes(lowerQuery) || 
                author.toLowerCase().includes(lowerQuery)) {
                results.push({
                    id: message.dataset.messageId,
                    element: message,
                    text: text,
                    author: author,
                    timestamp: message.querySelector('.message-timestamp')?.textContent
                });
            }
        });

        return results;
    }

    /**
     * Busca no servidor
     */
    async searchServer(query, channelId) {
        try {
            const token = window.localStorage.getItem('access_token');
            const response = await fetch(
                `${window.API_BASE}/channels/${channelId}/messages/search?q=${encodeURIComponent(query)}`,
                { headers: { Authorization: `Bearer ${token}` } }
            );

            if (!response.ok) {
                throw new Error('Search failed');
            }

            return await response.json();
        } catch (error) {
            console.error('Server search error:', error);
            return [];
        }
    }

    /**
     * Exibe resultados da busca
     */
    displayResults(results, query) {
        this.searchResults = results;
        this.currentResultIndex = results.length > 0 ? 0 : -1;

        const resultsContainer = document.getElementById('search-results');
        const resultsList = document.getElementById('search-results-list');
        const resultsCount = resultsContainer?.querySelector('.search-results-count');
        const prevBtn = document.getElementById('search-prev');
        const nextBtn = document.getElementById('search-next');

        if (!resultsContainer || !resultsList) return;

        resultsContainer.classList.remove('hidden');
        
        if (resultsCount) {
            resultsCount.textContent = `${results.length} resultado${results.length !== 1 ? 's' : ''}`;
        }

        // Atualizar botões de navegação
        if (prevBtn) prevBtn.disabled = results.length === 0;
        if (nextBtn) nextBtn.disabled = results.length === 0;

        // Limpar highlights anteriores
        this.clearHighlights();

        // Destacar resultados
        results.forEach((result, index) => {
            if (result.element) {
                this.highlightText(result.element, query, index === 0);
            }
        });

        // Scroll para primeiro resultado
        if (results.length > 0 && results[0].element) {
            results[0].element.scrollIntoView({ behavior: 'smooth', block: 'center' });
        }
    }

    /**
     * Destaca texto da busca
     */
    highlightText(messageElement, query, isActive) {
        const textElement = messageElement.querySelector('.message-text');
        if (!textElement) return;

        const text = textElement.textContent;
        const lowerText = text.toLowerCase();
        const lowerQuery = query.toLowerCase();
        const index = lowerText.indexOf(lowerQuery);

        if (index !== -1) {
            const before = text.substring(0, index);
            const match = text.substring(index, index + query.length);
            const after = text.substring(index + query.length);

            textElement.innerHTML = `${this.escapeHtml(before)}<mark class="search-highlight ${isActive ? 'active' : ''}">${this.escapeHtml(match)}</mark>${this.escapeHtml(after)}`;
        }
    }

    /**
     * Limpa highlights
     */
    clearHighlights() {
        document.querySelectorAll('.search-highlight').forEach(mark => {
            const parent = mark.parentElement;
            if (parent) {
                parent.textContent = parent.textContent;
            }
        });
    }

    /**
     * Navega pelos resultados
     */
    navigateResults(direction) {
        if (this.searchResults.length === 0) return;

        this.currentResultIndex += direction;
        
        if (this.currentResultIndex < 0) {
            this.currentResultIndex = this.searchResults.length - 1;
        } else if (this.currentResultIndex >= this.searchResults.length) {
            this.currentResultIndex = 0;
        }

        const currentResult = this.searchResults[this.currentResultIndex];
        if (currentResult.element) {
            // Remover active de todos
            document.querySelectorAll('.search-highlight.active').forEach(el => {
                el.classList.remove('active');
            });

            // Adicionar active ao atual
            const highlight = currentResult.element.querySelector('.search-highlight');
            if (highlight) {
                highlight.classList.add('active');
            }

            currentResult.element.scrollIntoView({ behavior: 'smooth', block: 'center' });
        }
    }

    escapeHtml(text) {
        const div = document.createElement('div');
        div.textContent = text;
        return div.innerHTML;
    }
}

// Estilos CSS
const searchStyles = `
.search-container {
    background: var(--bg-secondary);
    border-bottom: var(--border-width) solid var(--border-color);
}

.search-input-wrapper {
    display: flex;
    align-items: center;
    gap: var(--space-sm);
    padding: var(--space-md) var(--space-lg);
}

.search-icon {
    color: var(--text-muted);
    flex-shrink: 0;
}

.search-input {
    flex: 1;
    background: var(--bg-input);
    border: none;
    border-radius: var(--border-radius-sm);
    padding: var(--space-sm) var(--space-md);
    color: var(--text-primary);
    font-size: var(--font-size-base);
    font-family: var(--font-family);
}

.search-input:focus {
    outline: none;
    background: var(--bg-input-focus);
    box-shadow: var(--focus-ring);
}

.search-close {
    background: transparent;
    border: none;
    color: var(--text-muted);
    padding: var(--space-xs);
    border-radius: var(--border-radius-sm);
    cursor: pointer;
    transition: all var(--transition-fast);
}

.search-close:hover {
    background: var(--bg-hover);
    color: var(--text-primary);
}

.search-results {
    border-top: var(--border-width) solid var(--border-color);
}

.search-results-header {
    display: flex;
    align-items: center;
    justify-content: space-between;
    padding: var(--space-sm) var(--space-lg);
    background: var(--bg-tertiary);
}

.search-results-count {
    font-size: var(--font-size-sm);
    color: var(--text-muted);
    font-weight: var(--font-weight-medium);
}

.search-navigation {
    display: flex;
    gap: var(--space-xs);
}

.search-nav-btn {
    background: transparent;
    border: none;
    color: var(--text-muted);
    padding: var(--space-xs);
    border-radius: var(--border-radius-sm);
    cursor: pointer;
    transition: all var(--transition-fast);
    display: flex;
    align-items: center;
    justify-content: center;
}

.search-nav-btn:hover:not(:disabled) {
    background: var(--bg-hover);
    color: var(--text-primary);
}

.search-nav-btn:disabled {
    opacity: 0.4;
    cursor: not-allowed;
}

.search-highlight {
    background: var(--color-warning);
    color: var(--bg-primary);
    padding: 2px 4px;
    border-radius: var(--border-radius-sm);
    font-weight: var(--font-weight-medium);
}

.search-highlight.active {
    background: var(--color-primary);
    color: var(--text-primary);
}

.header-action-btn {
    background: transparent;
    border: none;
    color: var(--text-muted);
    padding: var(--space-sm);
    border-radius: var(--border-radius-sm);
    cursor: pointer;
    margin-left: auto;
    transition: all var(--transition-fast);
}

.header-action-btn:hover {
    background: var(--bg-hover);
    color: var(--text-primary);
}
`;

// Injetar estilos
if (typeof document !== 'undefined') {
    const styleTag = document.createElement('style');
    styleTag.textContent = searchStyles;
    document.head.appendChild(styleTag);
}

// Exportar singleton
const searchManager = new SearchManager();

// Tornar disponível globalmente
if (typeof window !== 'undefined') {
    window.searchManager = searchManager;
}
