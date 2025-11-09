# Quick Start Guide

## Prerequisites

- Docker and Docker Compose installed
- Git (optional, for version control)

## Getting Started

1. **Start the application:**
   ```bash
   docker-compose up --build
   ```

2. **Access the application:**
   - Frontend: http://localhost:3000
   - Backend API: http://localhost:8000
   - API Documentation: http://localhost:8000/docs

## First Steps

1. **Create Users:**
   - Navigate to the Users page
   - Click "Create User"
   - Enter a username and email
   - Each user gets a simulated public key automatically

2. **Create a Group:**
   - Navigate to the Groups page
   - Click "Create Group"
   - Enter a name and optional description
   - A symmetric key is automatically generated

3. **Add Users to Group:**
   - Click on a group to view details
   - Select a user from the dropdown
   - Click "Add User"
   - The key is automatically rotated and re-encrypted for all members

4. **Remove Users:**
   - In the group details page
   - Click "Remove" next to a member
   - The key is automatically rotated for remaining members

5. **View Key Rotation History:**
   - In the group details page
   - Scroll down to see the key rotation history
   - Each rotation shows the reason (user joined, user left, or manual)

## Manual Key Rotation

- In any group details page, click "Rotate Key" to manually trigger a key rotation
- This will generate a new key and re-encrypt it for all active members

## Development

### Backend Development

```bash
cd backend
python -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate
pip install -r requirements.txt
uvicorn app.main:app --reload
```

### Frontend Development

```bash
cd frontend
npm install
npm start
```

## API Endpoints

- `GET /api/users` - List all users
- `POST /api/users` - Create a new user
- `GET /api/users/{id}` - Get user details
- `GET /api/groups` - List all groups
- `POST /api/groups` - Create a new group
- `GET /api/groups/{id}` - Get group details
- `POST /api/groups/{id}/users` - Add user to group (triggers key rotation)
- `DELETE /api/groups/{id}/users/{user_id}` - Remove user from group (triggers key rotation)
- `POST /api/groups/{id}/rotate` - Manually rotate key

## How Key Rotation Works

1. **When a user joins:**
   - A new symmetric key is generated
   - The old key is invalidated
   - The new key is encrypted with each active member's public key
   - A rotation record is created with reason "user_joined"

2. **When a user leaves:**
   - A new symmetric key is generated
   - The old key is invalidated
   - The new key is encrypted only for remaining active members
   - A rotation record is created with reason "user_left"

3. **Manual rotation:**
   - A new symmetric key is generated
   - The old key is invalidated
   - The new key is encrypted for all active members
   - A rotation record is created with reason "manual"

## Notes

- This is a simulation tool for educational purposes
- Encryption is simulated (not production-ready)
- Keys are stored in the database (in production, use secure key management)
- Public keys are generated using RSA for demonstration

