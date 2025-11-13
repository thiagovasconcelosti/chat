"""Script to check database contents."""
import asyncio
import sys
from pathlib import Path

# Add project root to path
sys.path.insert(0, str(Path(__file__).parent.parent))

from sqlalchemy import select, text
from backend.app.core.database import async_session_factory
from backend.app.apps.auth.models import User
from backend.app.apps.guilds.models import Guild, GuildMembership, Channel


async def check_database():
    async with async_session_factory() as session:
        print("=" * 60)
        print("DATABASE INSPECTION")
        print("=" * 60)
        
        # Check users
        result = await session.execute(select(User))
        users = result.scalars().all()
        print(f"\n📋 USERS ({len(users)} total):")
        for user in users:
            print(f"  - ID: {user.id}, Email: {user.email}, Username: {user.username}, Active: {user.is_active}")
        
        # Check guilds
        result = await session.execute(select(Guild))
        guilds = result.scalars().all()
        print(f"\n🏰 GUILDS ({len(guilds)} total):")
        for guild in guilds:
            print(f"  - ID: {guild.id}, Name: {guild.name}, Owner ID: {guild.owner_id}")
        
        # Check memberships
        result = await session.execute(select(GuildMembership))
        memberships = result.scalars().all()
        print(f"\n👥 GUILD MEMBERSHIPS ({len(memberships)} total):")
        for membership in memberships:
            print(f"  - Guild ID: {membership.guild_id}, User ID: {membership.user_id}, Role: {membership.role}")
        
        # Check channels
        result = await session.execute(select(Channel))
        channels = result.scalars().all()
        print(f"\n📺 CHANNELS ({len(channels)} total):")
        for channel in channels:
            print(f"  - ID: {channel.id}, Name: {channel.name}, Guild ID: {channel.guild_id}, Type: {channel.type}")
        
        # Check specific user guilds
        if users:
            user = users[0]
            print(f"\n🔍 GUILDS FOR USER {user.email} (ID: {user.id}):")
            stmt = (
                select(Guild)
                .join(GuildMembership)
                .where(GuildMembership.user_id == user.id)
            )
            result = await session.execute(stmt)
            user_guilds = result.scalars().all()
            print(f"  Found {len(user_guilds)} guild(s):")
            for guild in user_guilds:
                print(f"    - {guild.name}")
        
        print("\n" + "=" * 60)


if __name__ == "__main__":
    asyncio.run(check_database())
