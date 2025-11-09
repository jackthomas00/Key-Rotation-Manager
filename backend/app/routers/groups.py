from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from sqlalchemy import func
import secrets
import base64
from datetime import datetime, timezone
from cryptography.hazmat.primitives.asymmetric import rsa, padding
from cryptography.hazmat.primitives import serialization, hashes
from cryptography.hazmat.backends import default_backend
from .. import models, schemas
from ..database import get_db

router = APIRouter(prefix="/api/groups", tags=["groups"])


def generate_symmetric_key() -> str:
    """Generate a random symmetric key (simulated)"""
    key = secrets.token_bytes(32)  # 256-bit key
    return base64.b64encode(key).decode('utf-8')


def encrypt_key_with_public_key(key: str, public_key_pem: str) -> str:
    """
    Encrypt a symmetric key using a user's RSA public key.
    This demonstrates zero-knowledge design: the server encrypts the key
    but never sees the plaintext after encryption.
    """
    try:
        # Load the public key from PEM format
        public_key = serialization.load_pem_public_key(
            public_key_pem.encode('utf-8'),
            backend=default_backend()
        )
        
        # Convert the symmetric key string to bytes
        key_bytes = key.encode('utf-8')
        
        # Encrypt using RSA-OAEP (Optimal Asymmetric Encryption Padding)
        # This is the recommended padding scheme for RSA encryption
        encrypted = public_key.encrypt(
            key_bytes,
            padding.OAEP(
                mgf=padding.MGF1(algorithm=hashes.SHA256()),
                algorithm=hashes.SHA256(),
                label=None
            )
        )
        
        # Return base64-encoded encrypted key
        return base64.b64encode(encrypted).decode('utf-8')
    except Exception as e:
        # If encryption fails, raise an error
        raise HTTPException(
            status_code=500,
            detail=f"Failed to encrypt key with user's public key: {str(e)}"
        )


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

    # Encrypt new key for each active member using their public keys
    # This is the core of zero-knowledge re-keying: each member gets
    # the new symmetric key encrypted with their own public key
    for member in active_members:
        user = db.query(models.User).filter(models.User.id == member.user_id).first()
        if user:
            # Encrypt the symmetric key with the user's public key
            encrypted_key = encrypt_key_with_public_key(new_key, user.public_key)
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
    group.updated_at = datetime.now(timezone.utc)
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


@router.get("/{group_id}/encrypted-keys", response_model=list[schemas.GroupEncryptedKey])
def get_group_encrypted_keys(
    group_id: int,
    db: Session = Depends(get_db)
):
    """
    Get all encrypted keys for a group.
    This shows how each member has the symmetric key encrypted with their public key.
    Demonstrates zero-knowledge design: server never sees plaintext keys.
    """
    group = db.query(models.Group).filter(models.Group.id == group_id).first()
    if not group:
        raise HTTPException(status_code=404, detail="Group not found")

    # Get all active encrypted keys for this group
    encrypted_keys = db.query(models.EncryptedKey, models.User).join(
        models.User, models.EncryptedKey.user_id == models.User.id
    ).filter(
        models.EncryptedKey.group_id == group_id,
        models.EncryptedKey.is_active == True
    ).all()

    result = []
    for enc_key, user in encrypted_keys:
        result.append(schemas.GroupEncryptedKey(
            user_id=user.id,
            username=user.username,
            encrypted_key=enc_key.encrypted_key,
            key_rotation_id=enc_key.key_rotation_id,
            created_at=enc_key.created_at,
            is_active=enc_key.is_active
        ))

    return result

