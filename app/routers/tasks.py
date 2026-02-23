from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.database import get_db
from app.dependencies import CurrentUser, verify_project_owner, verify_task_owner
from app.models import User, Task
from app.schemas import TaskCreate, TaskResponse, TaskUpdate

router = APIRouter(tags=["Tasks"])


@router.get("/projects/{project_id}/tasks/", response_model=list[TaskResponse])
def get_tasks(
    project_id: int,
    current_user: CurrentUser,
    db: Session = Depends(get_db)
):
    """Get all tasks in a specific project."""
    # Verify project ownership
    verify_project_owner(project_id, db, current_user)
    
    tasks = db.query(Task).filter(Task.project_id == project_id).all()

    result = []
    for task in tasks:
        assignee_username = None
        if task.assignee_id:
            assignee = db.query(User).filter(User.id == task.assignee_id).first()
            if assignee:
                assignee_username = assignee.username

        result.append(TaskResponse(
            id=task.id,
            title=task.title,
            description=task.description,
            status=task.status,
            project_id=task.project_id,
            assignee_id=task.assignee_id,
            assignee_username=assignee_username,
            created_at=task.created_at,
            updated_at=task.updated_at
        ))

    return result


@router.post("/projects/{project_id}/tasks/", response_model=TaskResponse, status_code=status.HTTP_201_CREATED)
def create_task(
    project_id: int,
    task_data: TaskCreate,
    current_user: CurrentUser,
    db: Session = Depends(get_db)
):
    """Create a new task in a project."""
    # Verify project ownership
    verify_project_owner(project_id, db, current_user)
    
    # Validate assignee_id if provided
    if task_data.assignee_id is not None:
        assignee = db.query(User).filter(User.id == task_data.assignee_id).first()
        if not assignee:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Assignee not found"
            )

    db_task = Task(
        title=task_data.title,
        description=task_data.description,
        status="todo",
        project_id=project_id,
        assignee_id=task_data.assignee_id
    )

    db.add(db_task)
    db.commit()
    db.refresh(db_task)

    assignee_username = None
    if db_task.assignee_id:
        assignee = db.query(User).filter(User.id == db_task.assignee_id).first()
        if assignee:
            assignee_username = assignee.username

    return TaskResponse(
        id=db_task.id,
        title=db_task.title,
        description=db_task.description,
        status=db_task.status,
        project_id=db_task.project_id,
        assignee_id=db_task.assignee_id,
        assignee_username=assignee_username,
        created_at=db_task.created_at,
        updated_at=db_task.updated_at
    )


@router.patch("/tasks/{task_id}", response_model=TaskResponse)
def update_task(
    task_id: int,
    task_data: TaskUpdate,
    current_user: CurrentUser,
    db: Session = Depends(get_db)
):
    """Update a task."""
    task = verify_task_owner(task_id, db, current_user)
    
    update_data = task_data.model_dump(exclude_unset=True)

    # Validate assignee_id if provided
    if "assignee_id" in update_data and update_data["assignee_id"] is not None:
        assignee = db.query(User).filter(User.id == update_data["assignee_id"]).first()
        if not assignee:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Assignee not found"
            )

    for field, value in update_data.items():
        setattr(task, field, value)

    db.commit()
    db.refresh(task)

    assignee_username = None
    if task.assignee_id:
        assignee = db.query(User).filter(User.id == task.assignee_id).first()
        if assignee:
            assignee_username = assignee.username

    return TaskResponse(
        id=task.id,
        title=task.title,
        description=task.description,
        status=task.status,
        project_id=task.project_id,
        assignee_id=task.assignee_id,
        assignee_username=assignee_username,
        created_at=task.created_at,
        updated_at=task.updated_at
    )


@router.delete("/tasks/{task_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_task(
    task_id: int,
    current_user: CurrentUser,
    db: Session = Depends(get_db)
):
    """Delete a task."""
    task = verify_task_owner(task_id, db, current_user)
    db.delete(task)
    db.commit()
    return None
