"""
Teste simples para validar funcionalidade de reply de mensagens.

Execução manual:
1. Inicie o backend
2. Execute: python scripts/test_message_reply.py
"""
import asyncio
import sys
from pathlib import Path

backend_path = Path(__file__).parent.parent / "backend"
sys.path.insert(0, str(backend_path))

from app.core.database import async_session_factory
from app.apps.auth.models import User
from app.apps.chat.models import Message
from app.apps.guilds.models import Channel
from sqlalchemy import select


async def test_message_reply():
    """Testa a criação de mensagens com reply."""
    async with async_session_factory() as session:
        # Busca primeiro usuário disponível
        user_result = await session.execute(select(User).limit(1))
        user = user_result.scalar_one_or_none()
        
        if not user:
            print("❌ Nenhum usuário encontrado. Crie um usuário primeiro.")
            return
        
        # Busca primeiro canal disponível
        channel_result = await session.execute(select(Channel).limit(1))
        channel = channel_result.scalar_one_or_none()
        
        if not channel:
            print("❌ Nenhum canal encontrado. Crie um canal primeiro.")
            return
        
        print(f"✓ Usando usuário: {user.username}")
        print(f"✓ Usando canal: {channel.name}")
        
        # Cria mensagem original
        original_msg = Message(
            channel_id=channel.id,
            author_id=user.id,
            content="Esta é a mensagem original"
        )
        session.add(original_msg)
        await session.flush()
        await session.refresh(original_msg)
        
        print(f"✓ Mensagem original criada: ID {original_msg.id}")
        
        # Cria mensagem de resposta
        reply_msg = Message(
            channel_id=channel.id,
            author_id=user.id,
            content="Esta é uma resposta!",
            reply_to_id=original_msg.id
        )
        session.add(reply_msg)
        await session.flush()
        await session.refresh(reply_msg, attribute_names=["replied_message"])
        
        print(f"✓ Mensagem de resposta criada: ID {reply_msg.id}")
        
        # Verifica o relacionamento
        if reply_msg.replied_message:
            print(f"✓ Relacionamento funcionando!")
            print(f"  - Reply ID: {reply_msg.id}")
            print(f"  - Reply content: {reply_msg.content}")
            print(f"  - Replied to ID: {reply_msg.replied_message.id}")
            print(f"  - Replied to content: {reply_msg.replied_message.content}")
        else:
            print("❌ Relacionamento não funcionou")
        
        await session.rollback()  # Não salva no banco, apenas teste
        print("\n✓ Teste concluído com sucesso! (rollback executado)")


if __name__ == "__main__":
    asyncio.run(test_message_reply())
