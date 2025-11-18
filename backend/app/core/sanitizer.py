"""
Content Sanitizer - Backend
Sanitização e validação de conteúdo para proteção contra XSS e injection.

ESTRATÉGIA:
1. Validar tamanho e formato
2. Escapar HTML entities usando MarkupSafe (defesa em profundidade)
3. Armazenar como texto puro
4. Frontend fará escape adicional antes da renderização

MarkupSafe vs html.escape():
- MarkupSafe é mais rápido (implementado em C)
- Context-aware (previne double-escaping)
- Usado por Flask, Jinja2, Django em produção
- API mais robusta e segura
"""

from markupsafe import escape, Markup
import re
from typing import Optional
from urllib.parse import urlparse


class ContentSanitizer:
    """Sanitizador de conteúdo do usuário."""

    # Limite de tamanho de conteúdo
    MAX_CONTENT_LENGTH = 15000
    MAX_URL_LENGTH = 2048

    # Protocolos permitidos em URLs
    ALLOWED_PROTOCOLS = {'http', 'https', 'mailto'}

    @staticmethod
    def sanitize_text(text: str, max_length: Optional[int] = None) -> str:
        """
        Sanitiza texto do usuário usando MarkupSafe.
        
        Args:
            text: Texto a ser sanitizado
            max_length: Tamanho máximo (usa padrão se None)
            
        Returns:
            Texto sanitizado (como string, não Markup)
            
        Raises:
            ValueError: Se texto inválido
        """
        if not text or not isinstance(text, str):
            raise ValueError("Texto inválido")

        # Remove espaços extras
        text = text.strip()

        if not text:
            raise ValueError("Texto não pode estar vazio")

        # Validar tamanho
        max_len = max_length or ContentSanitizer.MAX_CONTENT_LENGTH
        if len(text) > max_len:
            raise ValueError(f"Texto muito longo (máximo: {max_len} caracteres)")

        # Escapar usando MarkupSafe (mais seguro e rápido que html.escape)
        # escape() retorna um objeto Markup, convertemos para str
        escaped = str(escape(text))

        return escaped

    @staticmethod
    def sanitize_text_preserve_formatting(text: str, max_length: Optional[int] = None) -> str:
        """
        Sanitiza texto preservando quebras de linha e espaços usando MarkupSafe.
        
        Similar ao sanitize_text, mas mantém formatação básica.
        
        Args:
            text: Texto a ser sanitizado
            max_length: Tamanho máximo
            
        Returns:
            Texto sanitizado com formatação preservada (como string)
        """
        if not text or not isinstance(text, str):
            raise ValueError("Texto inválido")

        # Remove espaços apenas nas pontas
        text = text.strip()

        if not text:
            raise ValueError("Texto não pode estar vazio")

        # Validar tamanho
        max_len = max_length or ContentSanitizer.MAX_CONTENT_LENGTH
        if len(text) > max_len:
            raise ValueError(f"Texto muito longo (máximo: {max_len} caracteres)")

        # Escapar usando MarkupSafe preservando quebras de linha
        # MarkupSafe preserva automaticamente whitespace
        escaped = str(escape(text))

        return escaped

    @staticmethod
    def validate_url(url: str) -> bool:
        """
        Valida se URL é segura.
        
        Args:
            url: URL a ser validada
            
        Returns:
            True se URL é válida e segura
        """
        if not url or not isinstance(url, str):
            return False

        url = url.strip()

        # Verificar tamanho
        if len(url) > ContentSanitizer.MAX_URL_LENGTH:
            return False

        try:
            parsed = urlparse(url)
            
            # Validar protocolo
            if parsed.scheme.lower() not in ContentSanitizer.ALLOWED_PROTOCOLS:
                return False

            # Validar que tem domínio (exceto mailto)
            if parsed.scheme.lower() != 'mailto' and not parsed.netloc:
                return False

            return True

        except Exception:
            return False

    @staticmethod
    def extract_urls(text: str) -> list[str]:
        """
        Extrai URLs do texto.
        
        Args:
            text: Texto contendo URLs
            
        Returns:
            Lista de URLs encontradas
        """
        if not text:
            return []

        # Regex simples para URLs
        url_pattern = r'https?://[^\s<>"{}|\\^`\[\]]+'
        urls = re.findall(url_pattern, text, re.IGNORECASE)

        # Validar cada URL
        valid_urls = [url for url in urls if ContentSanitizer.validate_url(url)]

        return valid_urls

    @staticmethod
    def remove_html_tags(text: str) -> str:
        """
        Remove todas as tags HTML de um texto.
        
        Args:
            text: Texto com possíveis tags HTML
            
        Returns:
            Texto sem tags HTML
        """
        if not text:
            return ""

        # Remove tags HTML
        clean = re.sub(r'<[^>]+>', '', text)
        
        # Se o texto estava escapado, MarkupSafe pode ajudar a decodificar
        # Mas para compatibilidade, usamos a abordagem simples
        try:
            # Tenta criar um Markup e pegar o texto
            from markupsafe import Markup
            clean = Markup(clean).unescape()
        except Exception:
            # Fallback para o comportamento anterior
            pass

        return clean.strip()

    @staticmethod
    def truncate_text(text: str, max_length: int, suffix: str = "...") -> str:
        """
        Trunca texto mantendo-o dentro do tamanho máximo.
        
        Args:
            text: Texto a truncar
            max_length: Tamanho máximo
            suffix: Sufixo a adicionar se truncado
            
        Returns:
            Texto truncado
        """
        if not text or len(text) <= max_length:
            return text

        return text[:max_length - len(suffix)] + suffix

    @staticmethod
    def contains_suspicious_patterns(text: str) -> bool:
        """
        Verifica se texto contém padrões suspeitos.
        
        Nota: Usamos isso apenas para logging/alertas, NÃO para bloquear.
        
        Args:
            text: Texto a verificar
            
        Returns:
            True se contém padrões suspeitos
        """
        if not text:
            return False

        # Padrões suspeitos (para monitoramento, não bloqueio)
        suspicious_patterns = [
            r'<script[^>]*>',
            r'javascript:',
            r'on\w+\s*=',
            r'<iframe',
            r'<object',
            r'<embed',
            r'vbscript:',
            r'data:text/html',
        ]

        for pattern in suspicious_patterns:
            if re.search(pattern, text, re.IGNORECASE):
                return True

        return False


# Singleton
content_sanitizer = ContentSanitizer()
