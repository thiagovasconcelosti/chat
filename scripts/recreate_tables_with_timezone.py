"""
Script para recriar todas as tabelas no PostgreSQL com suporte a timezone.
ATENÇÃO: Isso irá DELETAR todos os dados existentes!
"""
import asyncio
import sys
from pathlib import Path

# Adiciona o caminho do backend ao PYTHONPATH
sys.path.insert(0, str(Path(__file__).parent.parent / "backend"))

from sqlalchemy import text
from app.core.database import async_engine
from app.core.models import Base

# Import all models to ensure they're registered with Base.metadata
from app.apps.auth.models import User, RefreshToken
from app.apps.guilds.models import Guild, GuildMembership, Channel
from app.apps.chat.models import Message, MessageSignature, UserPublicKey, OfflineMessage
from app.apps.permissions.models import Role, RolePermission
from app.apps.audit.models import AuditLog


async def recreate_tables():
    """Drop all tables and recreate them with timezone support."""
    async with async_engine.begin() as conn:
        print("🗑️  Removendo tabelas antigas...")
        await conn.run_sync(Base.metadata.drop_all)
        print("✅ Tabelas removidas")
        
        print("\n📝 Criando tabelas com timezone support...")
        await conn.run_sync(Base.metadata.create_all)
        print("✅ Tabelas criadas")
        
        # Verificar as definições das colunas
        result = await conn.execute(
            text("""
                SELECT table_name, column_name, data_type 
                FROM information_schema.columns 
                WHERE table_schema = 'public' 
                AND data_type LIKE '%timestamp%'
                ORDER BY table_name, ordinal_position
            """)
        )
        
        print("\n📊 Colunas com timestamp:")
        for row in result:
            print(f"  {row.table_name}.{row.column_name}: {row.data_type}")
    
    print("\n✅ Migração concluída! Todas as tabelas foram recriadas.")


async def main():
    """Main function."""
    print("⚠️  ATENÇÃO: Este script irá DELETAR TODOS OS DADOS!")
    print("Tabelas serão recriadas com suporte a timezone.\n")
    
    response = input("Deseja continuar? (sim/não): ")
    if response.lower() != "sim":
        print("Operação cancelada.")
        return
    
    await recreate_tables()
    await async_engine.dispose()


if __name__ == "__main__":
    asyncio.run(main())
