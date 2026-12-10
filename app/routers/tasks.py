"""Task CRUD. Users see and change only their own tasks; admins can see and delete any."""
from fastapi import APIRouter, Depends, HTTPException, Query, Response, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import Role, Task, TaskStatus, User
from app.schemas import TaskCreate, TaskOut, TaskUpdate
from app.security import get_current_user

router = APIRouter(prefix="/tasks", tags=["tasks"])


def get_task_or_404(task_id: int, user: User, db: Session, *, admin_allowed: bool) -> Task:
    """Load a task the user may access.

    Returns 404 (not 403) for someone else's task, so users can't discover
    which task ids exist.
    """
    task = db.get(Task, task_id)
    if task is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Task not found")
    is_owner = task.owner_id == user.id
    if not is_owner and not (admin_allowed and user.role == Role.ADMIN):
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Task not found")
    return task


@router.post("", response_model=TaskOut, status_code=status.HTTP_201_CREATED)
def create_task(body: TaskCreate, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    task = Task(**body.model_dump(), owner_id=user.id)
    db.add(task)
    db.commit()
    db.refresh(task)
    return task


@router.get("", response_model=list[TaskOut])
def list_tasks(
    status_filter: TaskStatus | None = Query(default=None, alias="status"),
    all_users: bool = Query(default=False, description="Admins only: include every user's tasks"),
    limit: int = Query(default=50, ge=1, le=100),
    offset: int = Query(default=0, ge=0),
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    if all_users and user.role != Role.ADMIN:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Admin access required")
    query = select(Task)
    if not all_users:
        query = query.where(Task.owner_id == user.id)
    if status_filter is not None:
        query = query.where(Task.status == status_filter)
    query = query.order_by(Task.id).limit(limit).offset(offset)
    return db.scalars(query).all()


@router.get("/{task_id}", response_model=TaskOut)
def get_task(task_id: int, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    return get_task_or_404(task_id, user, db, admin_allowed=True)


@router.patch("/{task_id}", response_model=TaskOut)
def update_task(
    task_id: int, body: TaskUpdate, user: User = Depends(get_current_user), db: Session = Depends(get_db)
):
    # Only the owner edits a task; admins can view and delete but not rewrite it.
    task = get_task_or_404(task_id, user, db, admin_allowed=False)
    for field, value in body.model_dump(exclude_unset=True).items():
        if value is None and field != "description":
            raise HTTPException(status_code=422, detail=f"'{field}' cannot be null")
        setattr(task, field, value)
    db.commit()
    db.refresh(task)
    return task


@router.delete("/{task_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_task(task_id: int, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    task = get_task_or_404(task_id, user, db, admin_allowed=True)
    db.delete(task)
    db.commit()
    return Response(status_code=status.HTTP_204_NO_CONTENT)
