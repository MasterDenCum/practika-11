from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from sqlalchemy import func

from app.database import get_db
from app.dependencies import CurrentUser, verify_project_owner
from app.models import User, Project, Task
from app.schemas import ProjectCreate, ProjectResponse, ProjectListResponse, ProjectUpdate, TaskBrief

router = APIRouter(prefix="/projects", tags=["Projects"])


@router.get("/", response_model=list[ProjectListResponse])
def get_projects(
    current_user: CurrentUser,
    db: Session = Depends(get_db),
    skip: int = 0,
    limit: int = 100
):
    """Get all projects owned by the current user."""
    projects = (
        db.query(Project)
        .filter(Project.owner_id == current_user.id)
        .order_by(Project.created_at.desc())
        .offset(skip)
        .limit(limit)
        .all()
    )

    # Build response with task count
    result = []
    for project in projects:
        task_count = db.query(func.count(Task.id)).filter(Task.project_id == project.id).scalar()
        result.append(ProjectListResponse(
            id=project.id,
            name=project.name,
            description=project.description,
            owner_id=project.owner_id,
            created_at=project.created_at,
            task_count=task_count
        ))

    return result


@router.post("/", response_model=ProjectResponse, status_code=status.HTTP_201_CREATED)
def create_project(
    project_data: ProjectCreate,
    current_user: CurrentUser,
    db: Session = Depends(get_db)
):
    """Create a new project."""
    db_project = Project(
        name=project_data.name,
        description=project_data.description,
        owner_id=current_user.id
    )

    db.add(db_project)
    db.commit()
    db.refresh(db_project)

    return ProjectResponse(
        id=db_project.id,
        name=db_project.name,
        description=db_project.description,
        owner_id=db_project.owner_id,
        created_at=db_project.created_at,
        updated_at=db_project.updated_at,
        task_count=0
    )


@router.get("/{project_id}", response_model=ProjectResponse)
def get_project(
    project_id: int,
    current_user: CurrentUser,
    db: Session = Depends(get_db)
):
    """Get detailed information about a specific project."""
    project = verify_project_owner(project_id, db, current_user)
    
    # Get task count
    task_count = db.query(func.count(Task.id)).filter(Task.project_id == project.id).scalar()

    # Get tasks with assignee usernames
    tasks = db.query(Task).filter(Task.project_id == project.id).all()
    task_list = []
    for task in tasks:
        assignee_username = None
        if task.assignee_id:
            assignee = db.query(User).filter(User.id == task.assignee_id).first()
            if assignee:
                assignee_username = assignee.username

        task_list.append(TaskBrief(
            id=task.id,
            title=task.title,
            status=task.status,
            assignee_id=task.assignee_id,
            assignee_username=assignee_username,
            created_at=task.created_at,
            updated_at=task.updated_at
        ))

    return ProjectResponse(
        id=project.id,
        name=project.name,
        description=project.description,
        owner_id=project.owner_id,
        created_at=project.created_at,
        updated_at=project.updated_at,
        task_count=task_count,
        tasks=task_list
    )


@router.patch("/{project_id}", response_model=ProjectResponse)
def update_project(
    project_id: int,
    project_data: ProjectUpdate,
    current_user: CurrentUser,
    db: Session = Depends(get_db)
):
    """Update a project."""
    project = verify_project_owner(project_id, db, current_user)
    
    update_data = project_data.model_dump(exclude_unset=True)

    for field, value in update_data.items():
        setattr(project, field, value)

    db.commit()
    db.refresh(project)

    # Get task count
    task_count = db.query(func.count(Task.id)).filter(Task.project_id == project.id).scalar()

    return ProjectResponse(
        id=project.id,
        name=project.name,
        description=project.description,
        owner_id=project.owner_id,
        created_at=project.created_at,
        updated_at=project.updated_at,
        task_count=task_count
    )


@router.delete("/{project_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_project(
    project_id: int,
    current_user: CurrentUser,
    db: Session = Depends(get_db)
):
    """Delete a project and all its tasks (cascade)."""
    project = verify_project_owner(project_id, db, current_user)
    db.delete(project)
    db.commit()
    return None
