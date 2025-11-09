from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from sqlalchemy import func
import secrets
import base64
from datetime import datetime
from .. import models, schemas
from ..database import get_db

router = APIRouter(prefix="/api/groups", tags=["groups"])


def generate_symmetric_key() -> str:
    """Generate a random symmetric key (simulated)"""
    key = secrets.token_bytes(32)  # 256-bit key
    return base64.b64encode(key).decode('utf-8')


def simulate_encrypt_key(key: str, public_key: str) -> str:
    """Simulate encrypting a key with a user's public key"""
    # In a real implementation, this would use the public key to encrypt
    # For simulation, we'll just encode it with a prefix
    return f"encrypted_{base64.b64encode(key.encode()).decode()}"


def rotate_group_key(
    db: Session,
    group: models.Group,
    reason: str,
    triggered_by_user_id: int = None
) -> models.KeyRotation:
    """Rotate the group's symmetric key and re-encrypt for all active members"""
    old_key = group.current_key
    new_key = generate_symmetric_key()

    # Create key rotation record
    key_rotation = models.KeyRotation(
        group_id=group.id,
        old_key=old_key,
        new_key=new_key,
        reason=reason,
        triggered_by_user_id=triggered_by_user_id
    )
    db.add(key_rotation)
    db.flush()

    # Deactivate old encrypted keys
    db.query(models.EncryptedKey).filter(
        models.EncryptedKey.group_id == group.id,
        models.EncryptedKey.is_active == True
    ).update({"is_active": False})

    # Get all active members
    active_members = db.query(models.GroupMember).filter(
        models.GroupMember.group_id == group.id,
        models.GroupMember.is_active == True
    ).all()

    # Encrypt new key for each active member
    for member in active_members:
        user = db.query(models.User).filter(models.User.id == member.user_id).first()
        if user:
            encrypted_key = simulate_encrypt_key(new_key, user.public_key)
            db_encrypted_key = models.EncryptedKey(
                group_id=group.id,
                user_id=user.id,
                encrypted_key=encrypted_key,
                key_rotation_id=key_rotation.id,
                is_active=True
            )
            db.add(db_encrypted_key)

    # Update group's current key
    group.current_key = new_key
    group.updated_at = datetime.utcnow()
    db.commit()
    db.refresh(key_rotation)

    return key_rotation


@router.post("/", response_model=schemas.Group)
def create_group(group: schemas.GroupCreate, db: Session = Depends(get_db)):
    """Create a new encrypted group"""
    # Generate initial symmetric key
    initial_key = generate_symmetric_key()

    db_group = models.Group(
        name=group.name,
        description=group.description,
        current_key=initial_key
    )
    db.add(db_group)
    db.commit()
    db.refresh(db_group)

    return db_group


@router.get("/", response_model=list[schemas.Group])
def list_groups(skip: int = 0, limit: int = 100, db: Session = Depends(get_db)):
    """List all groups"""
    groups = db.query(models.Group).offset(skip).limit(limit).all()
    result = []
    for group in groups:
        member_count = db.query(func.count(models.GroupMember.id)).filter(
            models.GroupMember.group_id == group.id,
            models.GroupMember.is_active == True
        ).scalar()
        
        members = db.query(models.GroupMember, models.User).join(
            models.User, models.GroupMember.user_id == models.User.id
        ).filter(
            models.GroupMember.group_id == group.id,
            models.GroupMember.is_active == True
        ).all()

        group_dict = {
            "id": group.id,
            "name": group.name,
            "description": group.description,
            "created_at": group.created_at,
            "updated_at": group.updated_at,
            "member_count": member_count,
            "members": [
                schemas.GroupMemberInfo(
                    id=user.id,
                    username=user.username,
                    email=user.email,
                    joined_at=member.joined_at,
                    is_active=member.is_active
                )
                for member, user in members
            ]
        }
        result.append(group_dict)
    return result


@router.get("/{group_id}", response_model=schemas.GroupDetail)
def get_group(group_id: int, db: Session = Depends(get_db)):
    """Get detailed information about a group"""
    group = db.query(models.Group).filter(models.Group.id == group_id).first()
    if not group:
        raise HTTPException(status_code=404, detail="Group not found")

    # Get member count and members
    member_count = db.query(func.count(models.GroupMember.id)).filter(
        models.GroupMember.group_id == group.id,
        models.GroupMember.is_active == True
    ).scalar()

    members = db.query(models.GroupMember, models.User).join(
        models.User, models.GroupMember.user_id == models.User.id
    ).filter(
        models.GroupMember.group_id == group.id,
        models.GroupMember.is_active == True
    ).all()

    # Get key rotation history
    rotations = db.query(models.KeyRotation, models.User).outerjoin(
        models.User, models.KeyRotation.triggered_by_user_id == models.User.id
    ).filter(
        models.KeyRotation.group_id == group.id
    ).order_by(models.KeyRotation.created_at.desc()).all()

    return {
        "id": group.id,
        "name": group.name,
        "description": group.description,
        "created_at": group.created_at,
        "updated_at": group.updated_at,
        "member_count": member_count,
        "members": [
            schemas.GroupMemberInfo(
                id=user.id,
                username=user.username,
                email=user.email,
                joined_at=member.joined_at,
                is_active=member.is_active
            )
            for member, user in members
        ],
        "key_rotations": [
            schemas.KeyRotationInfo(
                id=rotation.id,
                reason=rotation.reason,
                created_at=rotation.created_at,
                triggered_by_username=user.username if user else None
            )
            for rotation, user in rotations
        ]
    }


@router.post("/{group_id}/users", response_model=schemas.KeyRotationResponse)
def add_user_to_group(
    group_id: int,
    request: schemas.AddMemberRequest,
    db: Session = Depends(get_db)
):
    """Add a user to a group and trigger key rotation"""
    group = db.query(models.Group).filter(models.Group.id == group_id).first()
    if not group:
        raise HTTPException(status_code=404, detail="Group not found")

    user = db.query(models.User).filter(models.User.id == request.user_id).first()
    if not user:
        raise HTTPException(status_code=404, detail="User not found")

    # Check if user is already a member
    existing_member = db.query(models.GroupMember).filter(
        models.GroupMember.group_id == group_id,
        models.GroupMember.user_id == request.user_id,
        models.GroupMember.is_active == True
    ).first()

    if existing_member:
        raise HTTPException(status_code=400, detail="User is already a member of this group")

    # Add user to group
    member = models.GroupMember(
        group_id=group_id,
        user_id=request.user_id,
        is_active=True
    )
    db.add(member)
    db.flush()

    # Rotate key
    key_rotation = rotate_group_key(db, group, "user_joined", triggered_by_user_id=request.user_id)

    # Get affected users
    affected_users = [
        member.user_id for member in db.query(models.GroupMember).filter(
            models.GroupMember.group_id == group_id,
            models.GroupMember.is_active == True
        ).all()
    ]

    return {
        "id": key_rotation.id,
        "group_id": key_rotation.group_id,
        "reason": key_rotation.reason,
        "created_at": key_rotation.created_at,
        "triggered_by_username": user.username,
        "affected_users": affected_users
    }


@router.delete("/{group_id}/users/{user_id}", response_model=schemas.KeyRotationResponse)
def remove_user_from_group(
    group_id: int,
    user_id: int,
    db: Session = Depends(get_db)
):
    """Remove a user from a group and trigger key rotation"""
    group = db.query(models.Group).filter(models.Group.id == group_id).first()
    if not group:
        raise HTTPException(status_code=404, detail="Group not found")

    member = db.query(models.GroupMember).filter(
        models.GroupMember.group_id == group_id,
        models.GroupMember.user_id == user_id,
        models.GroupMember.is_active == True
    ).first()

    if not member:
        raise HTTPException(status_code=404, detail="User is not an active member of this group")

    # Deactivate membership
    member.is_active = False
    db.flush()

    # Rotate key
    key_rotation = rotate_group_key(db, group, "user_left", triggered_by_user_id=user_id)

    # Get affected users (remaining active members)
    affected_users = [
        member.user_id for member in db.query(models.GroupMember).filter(
            models.GroupMember.group_id == group_id,
            models.GroupMember.is_active == True
        ).all()
    ]

    user = db.query(models.User).filter(models.User.id == user_id).first()

    return {
        "id": key_rotation.id,
        "group_id": key_rotation.group_id,
        "reason": key_rotation.reason,
        "created_at": key_rotation.created_at,
        "triggered_by_username": user.username if user else None,
        "affected_users": affected_users
    }


@router.post("/{group_id}/rotate", response_model=schemas.KeyRotationResponse)
def manually_rotate_key(
    group_id: int,
    db: Session = Depends(get_db)
):
    """Manually trigger key rotation for a group"""
    group = db.query(models.Group).filter(models.Group.id == group_id).first()
    if not group:
        raise HTTPException(status_code=404, detail="Group not found")

    # Rotate key
    key_rotation = rotate_group_key(db, group, "manual")

    # Get affected users
    affected_users = [
        member.user_id for member in db.query(models.GroupMember).filter(
            models.GroupMember.group_id == group_id,
            models.GroupMember.is_active == True
        ).all()
    ]

    return {
        "id": key_rotation.id,
        "group_id": key_rotation.group_id,
        "reason": key_rotation.reason,
        "created_at": key_rotation.created_at,
        "triggered_by_username": None,
        "affected_users": affected_users
    }

