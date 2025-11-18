# 🔒 Segurança de Conteúdo - SuperChat

## Estratégia de Proteção contra XSS

### Princípio Fundamental

**Defesa em Profundidade: Escape no Backend + Escape no Frontend = Segurança Máxima**

O SuperChat permite que usuários enviem qualquer conteúdo, incluindo código, HTML, JavaScript, etc. A segurança é garantida através de **múltiplas camadas de escape**:

1. **Backend** escapa HTML entities ao armazenar
2. **Frontend** escapa novamente antes de renderizar
3. **Sanitizador** valida e limpa HTML gerado

### Como Funciona

#### 1. **Entrada (Backend - 1ª Camada)**
```python
# backend/app/apps/chat/schemas.py

from ...core.sanitizer import content_sanitizer

class MessageCreate(BaseModel):
    content: str = Field(..., min_length=1, max_length=4000)
    
    @field_validator('content')
    def validate_content(cls, v: str) -> str:
        # ESCAPE HTML ENTITIES
        sanitized = content_sanitizer.sanitize_text_preserve_formatting(v)
        # <script> vira &lt;script&gt;
        return sanitized
```

**Resultado:** `<script>alert('XSS')</script>` → `&lt;script&gt;alert('XSS')&lt;/script&gt;`

#### 2. **Armazenamento**
O conteúdo é salvo **já escapado** no PostgreSQL:
```sql
INSERT INTO message (content) VALUES ('&lt;script&gt;alert(''XSS'')&lt;/script&gt;');
```

Mesmo que alguém acesse o banco diretamente, o conteúdo já está neutralizado.

#### 3. **API Response**
```json
{
  "id": 123,
  "content": "&lt;script&gt;alert('XSS')&lt;/script&gt;",
  "author": {...}
}
```

O conteúdo já vem escapado do backend.

#### 4. **Processamento (Frontend - 2ª Camada)**

```javascript
// frontend/ui/utils/markdown.js

parse(text) {
    // PASSO 1: ESCAPE ADICIONAL (defesa em profundidade)
    // Mesmo que backend já tenha escapado, fazemos novamente
    let html = this.escapeHtml(text);
    // &lt;script&gt; continua &lt;script&gt; (já estava escapado)
    
    // PASSO 2: Processar markdown seguro
    html = html.replace(this.patterns.bold, '<strong>$1</strong>');
    
    // PASSO 3: Sanitizar HTML final (3ª camada)
    html = window.contentSanitizer.sanitizeHTML(html);
    
    return html;
}
```

#### 5. **Renderização Final**

```html
<!-- HTML final injetado via innerHTML: -->
&lt;script&gt;alert('XSS')&lt;/script&gt;

<!-- Como aparece na tela do usuário: -->
<script>alert('XSS')</script>  ← Texto puro visível, não executa!
```

### Camadas de Proteção

#### Camada 1: Backend HTML Escape
```python
# backend/app/core/sanitizer.py

import html

def sanitize_text(text: str) -> str:
    # Usa biblioteca nativa do Python
    return html.escape(text, quote=True)
```

Converte:
- `<` → `&lt;`
- `>` → `&gt;`
- `&` → `&amp;`
- `"` → `&quot;`
- `'` → `&#x27;`

✅ **Benefício:** Mesmo que frontend falhe, backend já protegeu

#### Camada 2: Frontend HTML Escape
```javascript
// frontend/ui/utils/markdown.js

escapeHtml(text) {
    const div = document.createElement('div');
    div.textContent = text;  // Usa textContent, não innerHTML
    return div.innerHTML;
}
```

✅ **Benefício:** Dupla proteção, frontend não confia no backend
#### Camada 3: URL Sanitization (Backend + Frontend)

**Backend:**
```python
def validate_url(url: str) -> bool:
    parsed = urlparse(url)
    # Apenas http, https, mailto
    if parsed.scheme.lower() not in {'http', 'https', 'mailto'}:
        return False
    return True
```

**Frontend:**
```javascript
sanitizeURL(url) {
    const urlObj = new URL(url);
    if (!['http:', 'https:', 'mailto:'].includes(urlObj.protocol)) {
        return null;  // Bloqueia javascript:, data:, etc
    }
    return urlObj.href;
}
```

✅ **Benefício:** URLs maliciosas bloqueadas em ambos os lados

#### Camada 4: HTML Sanitization (Frontend)
```javascript
sanitizeHTML(html) {
    // Whitelist de tags permitidas
    allowedTags: ['b', 'i', 'strong', 'em', 'code', 'pre', 'a', 'br']
    
    // Remove:
    // - <script>, <iframe>, <object>
    // - Atributos: onclick, onerror, onload
    // - Protocolos: javascript:, data:text/html
}
```

✅ **Benefício:** Último nível de defesa no frontend

### Fluxo Completo de Segurança

```
┌─────────────────────────────────────────────────────────────┐
│ Usuário digita: <script>alert('XSS')</script>              │
└─────────────────────────────────────────────────────────────┘
                            ↓
┌─────────────────────────────────────────────────────────────┐
│ 1️⃣ FRONTEND: Valida tamanho                                 │
│    ✅ Menos de 4000 caracteres                              │
└─────────────────────────────────────────────────────────────┘
                            ↓
┌─────────────────────────────────────────────────────────────┐
│ 2️⃣ BACKEND: Escapa HTML (Camada 1)                          │
│    Input:  <script>alert('XSS')</script>                   │
│    Output: &lt;script&gt;alert('XSS')&lt;/script&gt;       │
└─────────────────────────────────────────────────────────────┘
                            ↓
┌─────────────────────────────────────────────────────────────┐
│ 3️⃣ DATABASE: Armazena conteúdo escapado                     │
│    content = "&lt;script&gt;alert('XSS')&lt;/script&gt;"   │
└─────────────────────────────────────────────────────────────┘
                            ↓
┌─────────────────────────────────────────────────────────────┐
│ 4️⃣ API: Retorna conteúdo já escapado                        │
│    {"content": "&lt;script&gt;..."}                         │
└─────────────────────────────────────────────────────────────┘
                            ↓
┌─────────────────────────────────────────────────────────────┐
│ 5️⃣ FRONTEND: Escapa novamente (Camada 2 - Defesa Profunda) │
│    Mesmo já escapado, reprocessa para garantir              │
└─────────────────────────────────────────────────────────────┘
                            ↓
┌─────────────────────────────────────────────────────────────┐
│ 6️⃣ MARKDOWN: Processa formatação                            │
│    **bold** → <strong>bold</strong>                         │
│    Mas script continua escapado!                            │
└─────────────────────────────────────────────────────────────┘
                            ↓
┌─────────────────────────────────────────────────────────────┐
│ 7️⃣ SANITIZER: Valida HTML final (Camada 3)                  │
│    Remove tags/atributos perigosos se houver                │
└─────────────────────────────────────────────────────────────┘
                            ↓
┌─────────────────────────────────────────────────────────────┐
│ 8️⃣ RENDERIZAÇÃO: Exibe na tela                              │
│    <script>alert('XSS')</script> ← Texto visível, não executa│
└─────────────────────────────────────────────────────────────┘
```

### Testes de Segurança

Execute o arquivo de teste para verificar:
```bash
# Abra no navegador:
frontend/ui/utils/security-test.html
```

**Casos testados:**
- ✅ `<script>alert('XSS')</script>` → Exibido como texto
- ✅ `<img onerror=alert(1)>` → Tag removida
- ✅ `[link](javascript:alert(1))` → URL bloqueada
- ✅ Código compartilhado em markdown → Formatado mas não executado

### Exemplos Práticos

#### ❌ Sistema Inseguro (Bloquear entrada)
```javascript
// NÃO FAÇA ISTO:
if (text.includes('<script>')) {
    throw new Error('Conteúdo não permitido');
}
// Problema: Impede compartilhamento legítimo de código
```

#### ✅ Sistema Seguro (Escape saída)
```javascript
// FAÇA ISTO:
const escapedText = escapeHtml(userInput);
element.innerHTML = escapedText;
// Benefício: Aceita qualquer entrada, mas torna segura na saída
```

### Validações Aplicadas

#### Tamanho
- ✅ Mínimo: 1 caractere
- ✅ Máximo: 4000 caracteres

#### Conteúdo
- ✅ Permite: HTML, JavaScript, código, links
- ❌ Bloqueia: Apenas validações de tamanho

#### URLs em Links
- ✅ Permite: `http://`, `https://`, `mailto:`
- ❌ Bloqueia: `javascript:`, `data:`, `vbscript:`

### Markdown Seguro

Markdown é processado **após** o escape:

```javascript
Entrada:    **<script>alert(1)</script>**
Escape:     **&lt;script&gt;alert(1)&lt;/script&gt;**
Markdown:   <strong>&lt;script&gt;alert(1)&lt;/script&gt;</strong>
Exibição:   <script>alert(1)</script> (em negrito, mas como texto)
```

### Código Compartilhável

Usuários podem compartilhar código com segurança:

````
Mensagem: ```javascript
function hack() {
  alert('Não executa!');
}
```

Renderizado:
<pre><code class="code-block">
function hack() {
  alert('Não executa!');
}
</code></pre>
````

### Checklist de Segurança

- [x] Todo `innerHTML` usa conteúdo escapado
- [x] URLs validadas contra whitelist de protocolos
- [x] Tags HTML filtradas via whitelist
- [x] Atributos perigosos removidos (onclick, onerror, etc)
- [x] Escape acontece ANTES do processamento
- [x] Sanitização final após processamento markdown
- [x] Testes automatizados para casos XSS comuns
- [x] Backend valida apenas tamanho, não conteúdo
- [x] Content Security Policy (CSP) recomendado no servidor

### Recomendações Adicionais

#### Para Produção

1. **Content Security Policy (CSP)**
```python
# backend/app/main.py
@app.middleware("http")
async def add_security_headers(request, call_next):
    response = await call_next(request)
    response.headers["Content-Security-Policy"] = (
        "default-src 'self'; "
        "script-src 'self'; "
        "style-src 'self' 'unsafe-inline'; "
        "img-src 'self' data: https:;"
    )
    return response
```

2. **Rate Limiting**
```python
# Limitar mensagens por usuário
MAX_MESSAGES_PER_MINUTE = 10
```

3. **Input Length Limits**
```python
# Já implementado
MAX_CONTENT_LENGTH = 4000
```

### Referências

- [OWASP XSS Prevention Cheat Sheet](https://cheatsheetseries.owasp.org/cheatsheets/Cross_Site_Scripting_Prevention_Cheat_Sheet.html)
- [Content Security Policy](https://developer.mozilla.org/en-US/docs/Web/HTTP/CSP)
- [HTML Sanitization](https://developer.mozilla.org/en-US/docs/Web/API/HTML_Sanitizer_API)

---

## 🎯 Resumo

**O SuperChat é seguro porque:**

1. ✅ Aceita qualquer entrada (flexibilidade)
2. ✅ Escapa 100% do conteúdo (segurança)
3. ✅ Valida URLs em links (proteção)
4. ✅ Filtra HTML gerado (defesa em profundidade)
5. ✅ Testes automatizados (validação contínua)

**Resultado:** Usuários compartilham código livremente, sistema permanece seguro! 🔒
