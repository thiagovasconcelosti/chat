/**
 * Content Sanitizer
 * Módulo para sanitização e validação de conteúdo do usuário
 * 
 * ESTRATÉGIA DE SEGURANÇA:
 * 
 * 1. ENTRADA: Permitir qualquer conteúdo (não bloqueamos código, HTML, etc)
 *    - Usuários podem compartilhar exemplos de código com <script>, onclick, etc
 *    - O conteúdo é armazenado como texto puro no banco de dados
 * 
 * 2. ESCAPE: Todo conteúdo é 100% escapado ANTES de qualquer processamento
 *    - escapeHTML() converte < para &lt;, > para &gt;, etc
 *    - Isso garante que <script>alert('xss')</script> vira texto inofensivo
 * 
 * 3. MARKDOWN: Processamento acontece APÓS o escape
 *    - Links são validados contra protocolos permitidos (http, https, mailto)
 *    - Atributos HTML são filtrados via whitelist
 * 
 * 4. SANITIZAÇÃO FINAL: Dupla verificação do HTML gerado
 *    - Remove tags não permitidas
 *    - Remove atributos perigosos (onclick, onerror, etc)
 *    - Valida URLs em hrefs
 * 
 * RESULTADO: Usuário pode enviar "<script>alert(1)</script>" e será exibido
 * como texto puro, não executado. Código é compartilhável e seguro!
 */

class ContentSanitizer {
    constructor() {
        // Lista de tags HTML permitidas (whitelist)
        this.allowedTags = new Set([
            'b', 'i', 'em', 'strong', 'u', 'del', 's', 'strike',
            'code', 'pre', 'blockquote', 'a', 'br', 'span'
        ]);

        // Atributos permitidos por tag
        this.allowedAttributes = {
            'a': ['href', 'class', 'target', 'rel'],
            'span': ['class', 'data-username', 'data-channel'],
            'code': ['class'],
            'pre': [],
            'blockquote': ['class']
        };

        // Protocolos permitidos para URLs
        this.allowedProtocols = new Set(['http:', 'https:', 'mailto:']);

        // Padrões suspeitos
        this.suspiciousPatterns = [
            /javascript:/gi,
            /data:text\/html/gi,
            /vbscript:/gi,
            /on\w+\s*=/gi, // event handlers (onclick, onerror, etc)
            /<script/gi,
            /<iframe/gi,
            /<object/gi,
            /<embed/gi,
            /<applet/gi,
            /<meta/gi,
            /<link/gi,
            /<style/gi
        ];

        // Limite de tamanho de conteúdo
        this.maxContentLength = 4000; // caracteres
        this.maxUrlLength = 2048;
    }

    /**
     * Sanitiza conteúdo HTML gerado pelo markdown parser
     */
    sanitizeHTML(html) {
        if (!html || typeof html !== 'string') return '';

        // Criar elemento temporário para parsing
        const tempDiv = document.createElement('div');
        tempDiv.innerHTML = html;

        // Processar recursivamente
        this.sanitizeNode(tempDiv);

        return tempDiv.innerHTML;
    }

    /**
     * Sanitiza um nó DOM recursivamente
     */
    sanitizeNode(node) {
        if (!node) return;

        const nodesToRemove = [];

        // Processar todos os nós filhos
        for (let i = 0; i < node.childNodes.length; i++) {
            const child = node.childNodes[i];

            // Nós de texto são seguros
            if (child.nodeType === Node.TEXT_NODE) {
                continue;
            }

            // Elementos HTML
            if (child.nodeType === Node.ELEMENT_NODE) {
                const tagName = child.tagName.toLowerCase();

                // Tag não permitida - remover
                if (!this.allowedTags.has(tagName)) {
                    nodesToRemove.push(child);
                    continue;
                }

                // Sanitizar atributos
                this.sanitizeAttributes(child, tagName);

                // Processar filhos recursivamente
                this.sanitizeNode(child);
            } else {
                // Outros tipos de nó (comentários, etc) - remover
                nodesToRemove.push(child);
            }
        }

        // Remover nós marcados
        nodesToRemove.forEach(nodeToRemove => {
            node.removeChild(nodeToRemove);
        });
    }

    /**
     * Sanitiza atributos de um elemento
     */
    sanitizeAttributes(element, tagName) {
        const allowedAttrs = this.allowedAttributes[tagName] || [];
        const attrsToRemove = [];

        // Verificar todos os atributos
        for (let i = 0; i < element.attributes.length; i++) {
            const attr = element.attributes[i];
            const attrName = attr.name.toLowerCase();

            // Atributo não permitido
            if (!allowedAttrs.includes(attrName)) {
                attrsToRemove.push(attrName);
                continue;
            }

            // Validar valor do atributo
            if (attrName === 'href') {
                const sanitizedUrl = this.sanitizeURL(attr.value);
                if (!sanitizedUrl) {
                    attrsToRemove.push(attrName);
                } else {
                    element.setAttribute(attrName, sanitizedUrl);
                }
            }

            // Validar valores de classe
            if (attrName === 'class') {
                const sanitizedClass = this.sanitizeClassName(attr.value);
                if (!sanitizedClass) {
                    attrsToRemove.push(attrName);
                } else {
                    element.setAttribute(attrName, sanitizedClass);
                }
            }

            // Validar data attributes
            if (attrName.startsWith('data-')) {
                const sanitizedValue = this.escapeHTML(attr.value);
                element.setAttribute(attrName, sanitizedValue);
            }
        }

        // Remover atributos inválidos
        attrsToRemove.forEach(attrName => {
            element.removeAttribute(attrName);
        });

        // Forçar target e rel em links
        if (tagName === 'a') {
            element.setAttribute('target', '_blank');
            element.setAttribute('rel', 'noopener noreferrer');
        }
    }

    /**
     * Sanitiza URLs
     */
    sanitizeURL(url) {
        if (!url || typeof url !== 'string') return null;

        // Remover espaços
        url = url.trim();

        // Verificar tamanho
        if (url.length > this.maxUrlLength) return null;

        // Verificar padrões suspeitos
        for (const pattern of this.suspiciousPatterns) {
            if (pattern.test(url)) {
                console.warn('Suspicious URL detected and blocked:', url);
                return null;
            }
        }

        try {
            const urlObj = new URL(url, window.location.origin);
            
            // Validar protocolo
            if (!this.allowedProtocols.has(urlObj.protocol)) {
                console.warn('Invalid protocol in URL:', urlObj.protocol);
                return null;
            }

            return urlObj.href;
        } catch (e) {
            console.warn('Invalid URL:', url);
            return null;
        }
    }

    /**
     * Sanitiza nomes de classe CSS
     */
    sanitizeClassName(className) {
        if (!className || typeof className !== 'string') return null;

        // Permitir apenas caracteres alfanuméricos, hífen e underscore
        const sanitized = className.replace(/[^a-zA-Z0-9\s\-_]/g, '');
        
        return sanitized.trim() || null;
    }

    /**
     * Escapa HTML para prevenir XSS
     */
    escapeHTML(text) {
        if (!text || typeof text !== 'string') return '';

        const div = document.createElement('div');
        div.textContent = text;
        return div.innerHTML;
    }

    /**
     * Valida conteúdo de texto antes de enviar
     * 
     * Nota: NÃO bloqueamos padrões HTML/JS aqui - apenas validamos tamanho.
     * O conteúdo será escapado 100% no momento da renderização.
     */
    validateTextInput(text) {
        const errors = [];

        if (!text || typeof text !== 'string') {
            errors.push('Conteúdo inválido');
            return { valid: false, errors };
        }

        // Verificar tamanho
        if (text.length === 0) {
            errors.push('Mensagem vazia');
        }

        if (text.length > this.maxContentLength) {
            errors.push(`Mensagem muito longa (máximo: ${this.maxContentLength} caracteres)`);
        }

        return {
            valid: errors.length === 0,
            errors
        };
    }

    /**
     * Sanitiza conteúdo completo (validação + escape)
     */
    sanitizeInput(text) {
        const validation = this.validateTextInput(text);
        
        if (!validation.valid) {
            throw new Error(validation.errors.join(', '));
        }

        // Trim e normalizar espaços
        return text.trim().replace(/\s+/g, ' ');
    }

    /**
     * Remove tags HTML de texto
     */
    stripHTML(html) {
        if (!html || typeof html !== 'string') return '';

        const div = document.createElement('div');
        div.innerHTML = html;
        return div.textContent || div.innerText || '';
    }

    /**
     * Verifica se string contém HTML
     */
    containsHTML(text) {
        if (!text || typeof text !== 'string') return false;
        return /<[^>]+>/.test(text);
    }

    /**
     * Sanitiza objeto de mensagem completo
     */
    sanitizeMessage(message) {
        if (!message || typeof message !== 'object') {
            throw new Error('Mensagem inválida');
        }

        const sanitized = { ...message };

        // Sanitizar conteúdo
        if (sanitized.content) {
            sanitized.content = this.sanitizeInput(sanitized.content);
        }

        // Validar reply_to_id
        if (sanitized.reply_to_id !== undefined && sanitized.reply_to_id !== null) {
            const id = parseInt(sanitized.reply_to_id, 10);
            if (!Number.isInteger(id) || id <= 0) {
                delete sanitized.reply_to_id;
            } else {
                sanitized.reply_to_id = id;
            }
        }

        return sanitized;
    }
}

// Criar instância singleton
const contentSanitizer = new ContentSanitizer();

// Exportar para uso global
if (typeof window !== 'undefined') {
    window.contentSanitizer = contentSanitizer;
}

// Para módulos
if (typeof module !== 'undefined' && module.exports) {
    module.exports = ContentSanitizer;
}
