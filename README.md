# Multi-User Key Rotation Manager

A tool that simulates what happens when a user joins/leaves an encrypted group, automatically re-encrypting the shared symmetric key to all active members.

## Features

- Create and manage encrypted groups
- Add/remove users from groups
- Automatic key rotation when users join or leave
- Simulate encryption/decryption operations
- Visual dashboard showing group state and key history

## Tech Stack

- **Backend**: Python (FastAPI)
- **Database**: SQLite
- **Frontend**: React with Mantine UI
- **Containerization**: Docker & Docker Compose

## Getting Started

### Prerequisites

- Docker and Docker Compose installed

### Running the Application

1. Start the services:
```bash
docker-compose up --build
```

2. Access the application:
   - Frontend: http://localhost:3000
   - Backend API: http://localhost:8000
   - API Docs: http://localhost:8000/docs

### Development

#### Backend
```bash
cd backend
python -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate
pip install -r requirements.txt
uvicorn app.main:app --reload
```

#### Frontend
```bash
cd frontend
npm install
npm start
```

## Project Structure

```
.
├── backend/
│   ├── app/
│   │   ├── __init__.py
│   │   ├── main.py
│   │   ├── models.py
│   │   ├── schemas.py
│   │   ├── database.py
│   │   └── routers/
│   │       ├── groups.py
│   │       └── users.py
│   ├── requirements.txt
│   └── Dockerfile
├── frontend/
│   ├── src/
│   │   ├── components/
│   │   ├── pages/
│   │   └── App.jsx
│   ├── package.json
│   └── Dockerfile
├── docker-compose.yml
└── README.md
```

## API Endpoints

- `GET /api/groups` - List all groups
- `POST /api/groups` - Create a new group
- `GET /api/groups/{group_id}` - Get group details
- `POST /api/groups/{group_id}/users` - Add user to group
- `DELETE /api/groups/{group_id}/users/{user_id}` - Remove user from group
- `POST /api/groups/{group_id}/rotate` - Manually trigger key rotation

## How It Works

1. When a group is created, a shared symmetric key is generated
2. The key is encrypted with each member's public key (simulated)
3. When a user joins:
   - A new key is generated
   - The old key is invalidated
   - The new key is encrypted for all active members
4. When a user leaves:
   - A new key is generated
   - The old key is invalidated
   - The new key is encrypted for remaining members only

