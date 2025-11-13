"""Pydantic schemas for guilds domain."""
from datetime import datetime
from typing import List

from pydantic import BaseModel

from .models import ChannelType


class ChannelBase(BaseModel):
    name: str
    type: ChannelType = ChannelType.TEXT


class ChannelCreate(ChannelBase):
    guild_id: int


class ChannelRead(ChannelBase):
    id: int
    guild_id: int
    created_at: datetime

    class Config:
        from_attributes = True


class GuildBase(BaseModel):
    name: str


class GuildCreate(GuildBase):
    pass


class GuildRead(GuildBase):
    id: int
    owner_id: int
    created_at: datetime
    channels: List[ChannelRead] = []

    class Config:
        from_attributes = True


class MembershipRead(BaseModel):
    guild_id: int
    user_id: int
    role: str
    joined_at: datetime

    class Config:
        from_attributes = True
