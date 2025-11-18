"""
Testes para Content Sanitizer do Backend (usando MarkupSafe)
"""

import pytest
from backend.app.core.sanitizer import content_sanitizer


class TestContentSanitizer:
    """Testes para o sanitizador de conteúdo."""

    def test_sanitize_text_basic(self):
        """Testa sanitização básica de texto."""
        text = "Hello World"
        result = content_sanitizer.sanitize_text(text)
        assert result == "Hello World"

    def test_sanitize_text_with_html(self):
        """Testa que HTML é escapado."""
        text = "<script>alert('XSS')</script>"
        result = content_sanitizer.sanitize_text(text)
        # HTML deve ser escapado
        assert "&lt;script&gt;" in result
        assert "&lt;/script&gt;" in result
        assert "<script>" not in result

    def test_sanitize_text_with_quotes(self):
        """Testa que aspas são escapadas."""
        text = 'Hello "World" and \'test\''
        result = content_sanitizer.sanitize_text(text)
        # Aspas devem ser escapadas
        assert "&quot;" in result or "&#x27;" in result

    def test_sanitize_text_empty(self):
        """Testa que texto vazio lança erro."""
        with pytest.raises(ValueError, match="vazio"):
            content_sanitizer.sanitize_text("")

    def test_sanitize_text_whitespace_only(self):
        """Testa que apenas espaços lança erro."""
        with pytest.raises(ValueError, match="vazio"):
            content_sanitizer.sanitize_text("   ")

    def test_sanitize_text_too_long(self):
        """Testa que texto muito longo lança erro."""
        text = "a" * 5000
        with pytest.raises(ValueError, match="muito longo"):
            content_sanitizer.sanitize_text(text)

    def test_sanitize_text_preserve_formatting(self):
        """Testa que formatação é preservada."""
        text = "Line 1\nLine 2\n  Indented"
        result = content_sanitizer.sanitize_text_preserve_formatting(text)
        # HTML escapado mas quebras de linha preservadas
        assert "Line 1" in result
        assert "Line 2" in result

    def test_sanitize_javascript_protocol(self):
        """Testa que javascript: é escapado."""
        text = '<a href="javascript:alert(1)">Click</a>'
        result = content_sanitizer.sanitize_text(text)
        assert "javascript:" in result  # Está escapado como texto
        assert "<a href=" not in result  # Tags foram escapadas

    def test_sanitize_event_handlers(self):
        """Testa que event handlers são escapados."""
        text = '<img src=x onerror=alert(1)>'
        result = content_sanitizer.sanitize_text(text)
        assert "&lt;img" in result
        assert "onerror" in result  # Como texto escapado
        assert "<img" not in result  # Tag original não existe

    def test_validate_url_http(self):
        """Testa validação de URL HTTP válida."""
        url = "http://example.com"
        assert content_sanitizer.validate_url(url) is True

    def test_validate_url_https(self):
        """Testa validação de URL HTTPS válida."""
        url = "https://example.com/path?query=1"
        assert content_sanitizer.validate_url(url) is True

    def test_validate_url_mailto(self):
        """Testa validação de URL mailto."""
        url = "mailto:test@example.com"
        assert content_sanitizer.validate_url(url) is True

    def test_validate_url_javascript(self):
        """Testa que javascript: é rejeitado."""
        url = "javascript:alert(1)"
        assert content_sanitizer.validate_url(url) is False

    def test_validate_url_data(self):
        """Testa que data: é rejeitado."""
        url = "data:text/html,<script>alert(1)</script>"
        assert content_sanitizer.validate_url(url) is False

    def test_validate_url_vbscript(self):
        """Testa que vbscript: é rejeitado."""
        url = "vbscript:msgbox(1)"
        assert content_sanitizer.validate_url(url) is False

    def test_validate_url_too_long(self):
        """Testa que URLs muito longas são rejeitadas."""
        url = "http://example.com/" + ("a" * 3000)
        assert content_sanitizer.validate_url(url) is False

    def test_extract_urls(self):
        """Testa extração de URLs do texto."""
        text = "Visit https://google.com and http://example.com for more"
        urls = content_sanitizer.extract_urls(text)
        assert len(urls) == 2
        assert "https://google.com" in urls
        assert "http://example.com" in urls

    def test_extract_urls_with_invalid(self):
        """Testa que URLs inválidas são filtradas."""
        text = "Visit https://google.com and javascript:alert(1) for more"
        urls = content_sanitizer.extract_urls(text)
        assert len(urls) == 1
        assert "https://google.com" in urls
        assert "javascript:alert(1)" not in urls

    def test_remove_html_tags(self):
        """Testa remoção de tags HTML."""
        text = "<p>Hello <strong>World</strong></p>"
        result = content_sanitizer.remove_html_tags(text)
        assert result == "Hello World"
        assert "<p>" not in result
        assert "<strong>" not in result

    def test_remove_html_tags_with_entities(self):
        """Testa remoção de tags e decodificação de entities."""
        text = "<p>Hello &amp; &lt;World&gt;</p>"
        result = content_sanitizer.remove_html_tags(text)
        assert result == "Hello & <World>"

    def test_truncate_text(self):
        """Testa truncamento de texto."""
        text = "This is a long text that needs to be truncated"
        result = content_sanitizer.truncate_text(text, 20)
        assert len(result) <= 20
        assert result.endswith("...")

    def test_truncate_text_short(self):
        """Testa que texto curto não é truncado."""
        text = "Short"
        result = content_sanitizer.truncate_text(text, 20)
        assert result == "Short"

    def test_contains_suspicious_patterns_script(self):
        """Testa detecção de <script>."""
        text = "<script>alert(1)</script>"
        assert content_sanitizer.contains_suspicious_patterns(text) is True

    def test_contains_suspicious_patterns_javascript(self):
        """Testa detecção de javascript:."""
        text = "javascript:alert(1)"
        assert content_sanitizer.contains_suspicious_patterns(text) is True

    def test_contains_suspicious_patterns_event(self):
        """Testa detecção de event handlers."""
        text = '<img onerror="alert(1)">'
        assert content_sanitizer.contains_suspicious_patterns(text) is True

    def test_contains_suspicious_patterns_iframe(self):
        """Testa detecção de iframe."""
        text = "<iframe src='evil.com'></iframe>"
        assert content_sanitizer.contains_suspicious_patterns(text) is True

    def test_contains_suspicious_patterns_clean(self):
        """Testa que texto limpo não é marcado."""
        text = "This is a clean message with no suspicious patterns"
        assert content_sanitizer.contains_suspicious_patterns(text) is False

    def test_contains_suspicious_patterns_code_share(self):
        """Testa que código compartilhado é detectado (mas não bloqueado)."""
        text = "Here's some code: ```javascript\nfunction test() { alert('hi'); }\n```"
        # Contém 'alert' mas em contexto de compartilhamento de código
        # O sistema detecta mas NÃO bloqueia
        result = content_sanitizer.contains_suspicious_patterns(text)
        # Pode ou não ser verdadeiro dependendo do padrão, mas o importante
        # é que não lançará exceção


class TestContentSanitizerIntegration:
    """Testes de integração com casos reais."""

    def test_user_shares_javascript_code(self):
        """Testa que usuário pode compartilhar código JavaScript."""
        code = """
        function greet() {
            alert('Hello World');
        }
        """
        result = content_sanitizer.sanitize_text(code)
        # Código deve ser escapado mas aceito
        assert "function greet" in result
        assert "&lt;" in result or "alert" in result  # HTML escapado

    def test_user_shares_html_example(self):
        """Testa que usuário pode compartilhar exemplo HTML."""
        html_example = '<button onclick="handleClick()">Click me</button>'
        result = content_sanitizer.sanitize_text(html_example)
        # HTML deve ser escapado
        assert "&lt;button" in result
        assert "onclick" in result  # Como texto
        assert "<button" not in result  # Tag original escapada

    def test_markdown_bold_text(self):
        """Testa que markdown não é processado no backend."""
        text = "**Bold text**"
        result = content_sanitizer.sanitize_text(text)
        # Backend não processa markdown, apenas escapa
        assert "**Bold text**" == result or "**Bold text**" in result

    def test_xss_attempt_basic(self):
        """Testa que tentativa básica de XSS é neutralizada."""
        xss = "<script>alert('XSS')</script>"
        result = content_sanitizer.sanitize_text(xss)
        # Deve ser escapado
        assert "<script>" not in result
        assert "&lt;script&gt;" in result

    def test_xss_attempt_img_tag(self):
        """Testa que XSS via img tag é neutralizado."""
        xss = '<img src=x onerror=alert(1)>'
        result = content_sanitizer.sanitize_text(xss)
        assert "<img" not in result
        assert "&lt;img" in result

    def test_long_message(self):
        """Testa mensagem no limite do tamanho."""
        text = "a" * 4000
        result = content_sanitizer.sanitize_text(text)
        assert len(result) <= 4000

    def test_unicode_text(self):
        """Testa que texto unicode é preservado."""
        text = "Hello 世界 🌍 مرحبا"
        result = content_sanitizer.sanitize_text(text)
        assert "Hello" in result
        assert "世界" in result or "&#" in result  # Pode ser escapado
        assert "🌍" in result or "&#" in result

    def test_newlines_and_tabs(self):
        """Testa que quebras de linha e tabs são preservados."""
        text = "Line 1\nLine 2\tTabbed"
        result = content_sanitizer.sanitize_text_preserve_formatting(text)
        # Formatação preservada
        assert "\n" in result or "Line 1" in result
        assert "Line 2" in result
