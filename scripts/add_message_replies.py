#!/usr/bin/env python
"""
Script para adicionar suporte a respostas de mensagens (replies).

Adiciona a coluna reply_to_id na tabela message.
"""
import asyncio
import sys
from pathlib import Path

# Adiciona o diretório backend ao path
backend_path = Path(__file__).parent.parent / "backend"
sys.path.insert(0, str(backend_path))

from sqlalchemy import text
from app.core.database import async_session_factory


async def add_reply_column():
    """Adiciona a coluna reply_to_id à tabela message."""
    async with async_session_factory() as session:
        try:
            # Verifica se a coluna já existe
            check_query = text("""
                SELECT column_name 
                FROM information_schema.columns 
                WHERE table_name = 'message' 
                AND column_name = 'reply_to_id'
            """)
            result = await session.execute(check_query)
            existing = result.scalar_one_or_none()
            
            if existing:
                print("✓ Coluna reply_to_id já existe na tabela message")
                return
            
            # Adiciona a coluna reply_to_id
            alter_query = text("""
                ALTER TABLE message 
                ADD COLUMN reply_to_id INTEGER NULL 
                REFERENCES message(id) ON DELETE SET NULL
            """)
            await session.execute(alter_query)
            
            # Cria índice para melhor performance
            index_query = text("""
                CREATE INDEX IF NOT EXISTS ix_message_reply_to_id 
                ON message(reply_to_id)
            """)
            await session.execute(index_query)
            
            await session.commit()
            print("✓ Coluna reply_to_id adicionada com sucesso")
            print("✓ Índice ix_message_reply_to_id criado")
            
        except Exception as e:
            await session.rollback()
            print(f"✗ Erro ao adicionar coluna: {e}")
            raise


async def main():
    """Executa a migração."""
    print("Iniciando migração para suporte a replies...")
    await add_reply_column()
    print("\nMigração concluída com sucesso!")


if __name__ == "__main__":
    asyncio.run(main())
