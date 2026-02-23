from fastapi import FastAPI

from app.database import engine, Base
from app.routers import auth, projects, tasks

# Create database tables (for development only - in production use Alembic)
# Base.metadata.create_all(bind=engine)

app = FastAPI(
    title="Task Manager API",
    description="Backend for a task management system with projects and tasks",
    version="1.0.0"
)

# Include routers
app.include_router(auth.router)
app.include_router(projects.router)
app.include_router(tasks.router)


@app.get("/")
def read_root():
    """Root endpoint - API information."""
    return {
        "message": "Welcome to Task Manager API",
        "docs": "/docs",
        "redoc": "/redoc"
    }


@app.get("/health")
def health_check():
    """Health check endpoint."""
    return {"status": "healthy"}
