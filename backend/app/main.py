from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from .database import engine, Base
from .routers import groups, users

# Create database tables
Base.metadata.create_all(bind=engine)

app = FastAPI(
    title="Multi-User Key Rotation Manager API",
    description="API for managing encrypted groups with automatic key rotation",
    version="1.0.0"
)

# Configure CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000"],  # React dev server
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Include routers
app.include_router(groups.router)
app.include_router(users.router)


@app.get("/")
def root():
    return {
        "message": "Multi-User Key Rotation Manager API",
        "docs": "/docs"
    }

