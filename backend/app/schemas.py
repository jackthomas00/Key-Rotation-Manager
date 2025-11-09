from pydantic import BaseModel, EmailStr
from datetime import datetime
from typing import List, Optional


# User Schemas
class UserBase(BaseModel):
    username: str
    email: EmailStr


class UserCreate(UserBase):
    pass


class User(UserBase):
    id: int
    created_at: datetime

    class Config:
        from_attributes = True


# Group Schemas
class GroupBase(BaseModel):
    name: str
    description: Optional[str] = None


class GroupCreate(GroupBase):
    pass


class GroupMemberInfo(BaseModel):
    id: int
    username: str
    email: str
    joined_at: datetime
    is_active: bool

    class Config:
        from_attributes = True


class KeyRotationInfo(BaseModel):
    id: int
    reason: str
    created_at: datetime
    triggered_by_username: Optional[str] = None

    class Config:
        from_attributes = True


class Group(GroupBase):
    id: int
    created_at: datetime
    updated_at: Optional[datetime] = None
    member_count: int = 0
    members: List[GroupMemberInfo] = []

    class Config:
        from_attributes = True


class GroupDetail(Group):
    key_rotations: List[KeyRotationInfo] = []


# Group Member Schemas
class AddMemberRequest(BaseModel):
    user_id: int


class RemoveMemberRequest(BaseModel):
    user_id: int


# Key Rotation Schemas
class KeyRotationResponse(BaseModel):
    id: int
    group_id: int
    reason: str
    created_at: datetime
    triggered_by_username: Optional[str] = None
    affected_users: List[int] = []

    class Config:
        from_attributes = True


# Encrypted Key Schemas
class EncryptedKeyInfo(BaseModel):
    id: int
    group_id: int
    group_name: str
    encrypted_key: str  # Base64-encoded RSA-encrypted symmetric key
    key_rotation_id: int
    created_at: datetime
    is_active: bool

    class Config:
        from_attributes = True


class GroupEncryptedKey(BaseModel):
    user_id: int
    username: str
    encrypted_key: str  # The symmetric key encrypted with this user's public key
    key_rotation_id: int
    created_at: datetime
    is_active: bool

    class Config:
        from_attributes = True

