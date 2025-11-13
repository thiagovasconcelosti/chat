"""
Script para corrigir todas as colunas DateTime nos modelos para usar timezone=True
e trocar datetime.utcnow por datetime.now(timezone.utc).
"""
import re
from pathlib import Path


def fix_datetime_imports(content: str) -> str:
    """Adiciona timezone aos imports de datetime."""
    if "from datetime import datetime" in content and "timezone" not in content:
        content = content.replace(
            "from datetime import datetime",
            "from datetime import datetime, timezone"
        )
    return content


def fix_datetime_columns(content: str) -> str:
    """Substitui DateTime por DateTime(timezone=True)."""
    # Substitui mapped_column(DateTime, ...) por mapped_column(DateTime(timezone=True), ...)
    content = re.sub(
        r'mapped_column\(DateTime,',
        'mapped_column(DateTime(timezone=True),',
        content
    )
    # Substitui mapped_column(DateTime) no final de linha
    content = re.sub(
        r'mapped_column\(DateTime\)',
        'mapped_column(DateTime(timezone=True))',
        content
    )
    return content


def fix_datetime_defaults(content: str) -> str:
    """Substitui datetime.utcnow por lambda: datetime.now(timezone.utc)."""
    content = content.replace(
        "default=datetime.utcnow",
        "default=lambda: datetime.now(timezone.utc)"
    )
    return content


def process_file(file_path: Path) -> None:
    """Processa um arquivo de modelo."""
    print(f"Processando {file_path}")
    content = file_path.read_text(encoding="utf-8")
    
    original_content = content
    
    content = fix_datetime_imports(content)
    content = fix_datetime_columns(content)
    content = fix_datetime_defaults(content)
    
    if content != original_content:
        file_path.write_text(content, encoding="utf-8")
        print(f"✅ {file_path.name} atualizado")
    else:
        print(f"⏭️  {file_path.name} sem alterações")


def main():
    """Processa todos os arquivos models.py."""
    base_path = Path(__file__).parent.parent / "backend" / "app" / "apps"
    
    # Encontra todos os arquivos models.py
    model_files = list(base_path.rglob("models.py"))
    
    print(f"Encontrados {len(model_files)} arquivos models.py\n")
    
    for model_file in model_files:
        process_file(model_file)
    
    print("\n✅ Processamento concluído!")


if __name__ == "__main__":
    main()
