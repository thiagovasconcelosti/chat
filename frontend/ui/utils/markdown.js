/**
 * Markdown Parser
 * Parser simples para formatação básica de markdown
 */

class MarkdownParser {
    constructor() {
        this.patterns = {
            // **bold**
            bold: /\*\*(.+?)\*\*/g,
            // *italic* ou _italic_
            italic: /(?:\*|_)(.+?)(?:\*|_)/g,
            // `code`
            inlineCode: /`(.+?)`/g,
            // ```code block```
            codeBlock: /```([\s\S]+?)```/g,
            // [link text](url)
            link: /\[([^\]]+)\]\(([^\)]+)\)/g,
            // > quote
            quote: /^>\s(.+)$/gm,
            // ~~strikethrough~~
            strikethrough: /~~(.+?)~~/g,
            // @mention
            mention: /@(\w+)/g,
            // #channel
            channel: /#([\w-]+)/g
        };
    }

    /**
     * Parseia texto markdown para HTML
     * 
     * SEGURANÇA: Todo o conteúdo é escapado PRIMEIRO para prevenir XSS.
     * Mesmo que o usuário envie <script>, ele será exibido como texto.
     */
    parse(text) {
        if (!text) return '';

        // Validar tamanho (não bloqueamos conteúdo)
        if (window.contentSanitizer) {
            const validation = window.contentSanitizer.validateTextInput(text);
            if (!validation.valid) {
                console.error('Invalid content length:', validation.errors);
                return this.escapeHtml('⚠️ Mensagem inválida');
            }
        }

        // PASSO 1: ESCAPAR TODO O CONTEÚDO primeiro (isso é CRÍTICO para segurança)
        // Qualquer HTML/JS será convertido em texto puro
        let html = this.escapeHtml(text);

        // PASSO 2: Processar markdown APÓS o escape
        // Code blocks primeiro (para não processar markdown dentro deles)
        html = html.replace(this.patterns.codeBlock, (match, code) => {
            // Code já está escapado, apenas envolver em tags
            return `<pre><code class="code-block">${code.trim()}</code></pre>`;
        });

        // Inline code
        html = html.replace(this.patterns.inlineCode, (match, code) => {
            // Code já está escapado
            return `<code class="inline-code">${code}</code>`;
        });

        // Bold - usar entidades HTML já escapadas
        html = html.replace(this.patterns.bold, '<strong>$1</strong>');

        // Italic
        html = html.replace(this.patterns.italic, '<em>$1</em>');

        // Strikethrough
        html = html.replace(this.patterns.strikethrough, '<del>$1</del>');

        // Links - CUIDADO ESPECIAL: URLs precisam ser validadas
        html = html.replace(this.patterns.link, (match, text, url) => {
            // URL já está escapado, mas precisamos decodificar para validar
            const decodedUrl = this.decodeHtmlEntities(url);
            const sanitizedUrl = window.contentSanitizer 
                ? window.contentSanitizer.sanitizeURL(decodedUrl)
                : null;
            
            if (!sanitizedUrl) {
                // Se URL inválida, exibir como texto
                return `[${text}](URL inválida)`;
            }
            
            // URL válida - criar link seguro
            return `<a href="${this.escapeHtml(sanitizedUrl)}" class="message-link" target="_blank" rel="noopener noreferrer">${text}</a>`;
        });

        // Auto-link URLs - com validação
        html = html.replace(/(https?:\/\/[^\s&lt;&gt;]+)/g, (encodedUrl) => {
            // Decodificar URL escapada
            const url = this.decodeHtmlEntities(encodedUrl);
            const sanitizedUrl = window.contentSanitizer 
                ? window.contentSanitizer.sanitizeURL(url)
                : url;
            
            if (!sanitizedUrl) {
                return '[URL inválida]';
            }
            
            return `<a href="${this.escapeHtml(sanitizedUrl)}" class="message-link" target="_blank" rel="noopener noreferrer">${encodedUrl}</a>`;
        });

        // Quotes
        html = html.replace(this.patterns.quote, '<blockquote class="message-quote">$1</blockquote>');

        // Mentions - já estão escapados
        html = html.replace(this.patterns.mention, (match, username) => {
            return `<span class="mention" data-username="${username}">@${username}</span>`;
        });

        // Channel references - já estão escapados
        html = html.replace(this.patterns.channel, (match, channel) => {
            return `<span class="channel-ref" data-channel="${channel}">#${channel}</span>`;
        });

        // Quebras de linha
        html = html.replace(/\n/g, '<br>');

        // PASSO 3: Sanitização final do HTML gerado (dupla verificação)
        if (window.contentSanitizer) {
            html = window.contentSanitizer.sanitizeHTML(html);
        }

        return html;
    }

    /**
     * Decodifica entidades HTML (necessário para processar URLs após escape)
     */
    decodeHtmlEntities(text) {
        const textarea = document.createElement('textarea');
        textarea.innerHTML = text;
        return textarea.value;
    }

    /**
     * Parseia apenas para preview (sem HTML)
     */
    parsePreview(text, maxLength = 100) {
        if (!text) return '';

        // Remove markdown syntax para preview limpo
        let preview = text
            .replace(this.patterns.codeBlock, '$1')
            .replace(this.patterns.inlineCode, '$1')
            .replace(this.patterns.bold, '$1')
            .replace(this.patterns.italic, '$1')
            .replace(this.patterns.strikethrough, '$1')
            .replace(this.patterns.link, '$1')
            .replace(this.patterns.quote, '$1')
            .replace(/\n/g, ' ');

        if (preview.length > maxLength) {
            preview = preview.substring(0, maxLength) + '...';
        }

        return preview;
    }

    /**
     * Escapa HTML para evitar XSS
     */
    escapeHtml(text) {
        const div = document.createElement('div');
        div.textContent = text;
        return div.innerHTML;
    }

    /**
     * Extrai menções do texto
     */
    extractMentions(text) {
        const mentions = [];
        let match;
        
        const regex = new RegExp(this.patterns.mention);
        while ((match = regex.exec(text)) !== null) {
            mentions.push(match[1]);
        }
        
        return mentions;
    }

    /**
     * Adiciona toolbar de formatação ao input
     */
    createFormattingToolbar() {
        return `
            <div class="formatting-toolbar" role="toolbar" aria-label="Formatação de texto">
                <button type="button" 
                        class="format-btn" 
                        data-format="bold"
                        title="Negrito (Ctrl+B)"
                        aria-label="Negrito">
                    <svg width="16" height="16" viewBox="0 0 24 24" fill="currentColor">
                        <path d="M15.6 10.79c.97-.67 1.65-1.77 1.65-2.79 0-2.26-1.75-4-4-4H7v14h7.04c2.09 0 3.71-1.7 3.71-3.79 0-1.52-.86-2.82-2.15-3.42zM10 6.5h3c.83 0 1.5.67 1.5 1.5s-.67 1.5-1.5 1.5h-3v-3zm3.5 9H10v-3h3.5c.83 0 1.5.67 1.5 1.5s-.67 1.5-1.5 1.5z"/>
                    </svg>
                </button>
                <button type="button" 
                        class="format-btn" 
                        data-format="italic"
                        title="Itálico (Ctrl+I)"
                        aria-label="Itálico">
                    <svg width="16" height="16" viewBox="0 0 24 24" fill="currentColor">
                        <path d="M10 4v3h2.21l-3.42 8H6v3h8v-3h-2.21l3.42-8H18V4z"/>
                    </svg>
                </button>
                <button type="button" 
                        class="format-btn" 
                        data-format="strikethrough"
                        title="Tachado"
                        aria-label="Tachado">
                    <svg width="16" height="16" viewBox="0 0 24 24" fill="currentColor">
                        <path d="M10 19h4v-3h-4v3zM5 4v3h5v3h4V7h5V4H5zM3 14h18v-2H3v2z"/>
                    </svg>
                </button>
                <button type="button" 
                        class="format-btn" 
                        data-format="code"
                        title="Código (Ctrl+E)"
                        aria-label="Código">
                    <svg width="16" height="16" viewBox="0 0 24 24" fill="currentColor">
                        <path d="M9.4 16.6L4.8 12l4.6-4.6L8 6l-6 6 6 6 1.4-1.4zm5.2 0l4.6-4.6-4.6-4.6L16 6l6 6-6 6-1.4-1.4z"/>
                    </svg>
                </button>
                <button type="button" 
                        class="format-btn" 
                        data-format="link"
                        title="Link (Ctrl+K)"
                        aria-label="Inserir link">
                    <svg width="16" height="16" viewBox="0 0 24 24" fill="currentColor">
                        <path d="M3.9 12c0-1.71 1.39-3.1 3.1-3.1h4V7H7c-2.76 0-5 2.24-5 5s2.24 5 5 5h4v-1.9H7c-1.71 0-3.1-1.39-3.1-3.1zM8 13h8v-2H8v2zm9-6h-4v1.9h4c1.71 0 3.1 1.39 3.1 3.1s-1.39 3.1-3.1 3.1h-4V17h4c2.76 0 5-2.24 5-5s-2.24-5-5-5z"/>
                    </svg>
                </button>
                <button type="button" 
                        class="format-btn" 
                        data-format="emoji"
                        title="Emoji"
                        aria-label="Inserir emoji">
                    <svg width="16" height="16" viewBox="0 0 24 24" fill="currentColor">
                        <path d="M11.99 2C6.47 2 2 6.48 2 12s4.47 10 9.99 10C17.52 22 22 17.52 22 12S17.52 2 11.99 2zM12 20c-4.42 0-8-3.58-8-8s3.58-8 8-8 8 3.58 8 8-3.58 8-8 8zm3.5-9c.83 0 1.5-.67 1.5-1.5S16.33 8 15.5 8 14 8.67 14 9.5s.67 1.5 1.5 1.5zm-7 0c.83 0 1.5-.67 1.5-1.5S9.33 8 8.5 8 7 8.67 7 9.5 7.67 11 8.5 11zm3.5 6.5c2.33 0 4.31-1.46 5.11-3.5H6.89c.8 2.04 2.78 3.5 5.11 3.5z"/>
                    </svg>
                </button>
            </div>
        `;
    }

    /**
     * Aplica formatação ao texto selecionado
     */
    applyFormatting(textarea, format) {
        const start = textarea.selectionStart;
        const end = textarea.selectionEnd;
        const selectedText = textarea.value.substring(start, end);
        let formattedText = '';
        let cursorOffset = 0;

        switch (format) {
            case 'bold':
                formattedText = `**${selectedText}**`;
                cursorOffset = 2;
                break;
            case 'italic':
                formattedText = `*${selectedText}*`;
                cursorOffset = 1;
                break;
            case 'strikethrough':
                formattedText = `~~${selectedText}~~`;
                cursorOffset = 2;
                break;
            case 'code':
                formattedText = `\`${selectedText}\``;
                cursorOffset = 1;
                break;
            case 'link':
                const url = prompt('URL do link:');
                if (url) {
                    formattedText = `[${selectedText || 'Link'}](${url})`;
                    cursorOffset = 1;
                } else {
                    return;
                }
                break;
        }

        textarea.value = 
            textarea.value.substring(0, start) +
            formattedText +
            textarea.value.substring(end);

        // Reposicionar cursor
        const newPosition = start + (selectedText ? formattedText.length : cursorOffset);
        textarea.setSelectionRange(newPosition, newPosition);
        textarea.focus();
    }
}

// Estilos CSS
const markdownStyles = `
.message-text strong {
    font-weight: var(--font-weight-bold);
    color: var(--text-primary);
}

.message-text em {
    font-style: italic;
}

.message-text del {
    text-decoration: line-through;
    opacity: 0.7;
}

.inline-code {
    background: var(--bg-tertiary);
    color: var(--text-link);
    padding: 2px 4px;
    border-radius: var(--border-radius-sm);
    font-family: var(--font-family-mono);
    font-size: 0.9em;
}

.code-block {
    display: block;
    background: var(--bg-tertiary);
    color: var(--text-secondary);
    padding: var(--space-md);
    border-radius: var(--border-radius-md);
    font-family: var(--font-family-mono);
    font-size: var(--font-size-sm);
    overflow-x: auto;
    white-space: pre;
    margin: var(--space-sm) 0;
}

.message-link {
    color: var(--text-link);
    text-decoration: none;
    transition: color var(--transition-fast);
}

.message-link:hover {
    color: var(--text-link-hover);
    text-decoration: underline;
}

.message-quote {
    border-left: 4px solid var(--text-muted);
    padding-left: var(--space-md);
    margin: var(--space-sm) 0;
    color: var(--text-muted);
    font-style: italic;
}

.mention {
    background: var(--color-primary);
    color: var(--text-primary);
    padding: 2px 6px;
    border-radius: var(--border-radius-sm);
    font-weight: var(--font-weight-medium);
    cursor: pointer;
    transition: background var(--transition-fast);
}

.mention:hover {
    background: var(--color-primary-hover);
}

.channel-ref {
    background: var(--bg-hover);
    color: var(--text-link);
    padding: 2px 6px;
    border-radius: var(--border-radius-sm);
    font-weight: var(--font-weight-medium);
    cursor: pointer;
    transition: background var(--transition-fast);
}

.channel-ref:hover {
    background: var(--bg-active);
    color: var(--text-link-hover);
}

.formatting-toolbar {
    display: flex;
    gap: var(--space-xs);
    padding: var(--space-sm);
    background: var(--bg-secondary);
    border-bottom: var(--border-width) solid var(--border-color);
}

.format-btn {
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

.format-btn:hover {
    background: var(--bg-hover);
    color: var(--text-primary);
}

.format-btn:focus-visible {
    outline: none;
    box-shadow: var(--focus-ring);
}

.format-btn:active {
    background: var(--bg-active);
}
`;

// Injetar estilos
if (typeof document !== 'undefined') {
    const styleTag = document.createElement('style');
    styleTag.textContent = markdownStyles;
    document.head.appendChild(styleTag);
}

// Exportar singleton
const markdownParser = new MarkdownParser();

// Tornar disponível globalmente
if (typeof window !== 'undefined') {
    window.markdownParser = markdownParser;
}
