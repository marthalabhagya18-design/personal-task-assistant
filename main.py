

from fastapi import FastAPI, Depends, HTTPException, Request
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
from fastapi.responses import HTMLResponse

from sqlalchemy.orm import Session
from pydantic import BaseModel
from typing import Optional
from datetime import datetime

import models
from database import engine, get_db, create_tables


# Initialize Database
create_tables()

# Initialize FastAPI
app = FastAPI(
    title="Personal Task Assistant",
    description="AI-powered Personal Task Management System",
    version="1.0"
)

# Static Files
app.mount("/static", StaticFiles(directory="static"), name="static")

# Templates
templates = Jinja2Templates(directory="templates")


# -------------------------------
# Pydantic Schemas
# -------------------------------

class TaskCreate(BaseModel):
    title: str
    description: Optional[str] = None
    priority: str = "Medium"
    deadline: Optional[datetime] = None


class TaskUpdate(BaseModel):
    title: Optional[str] = None
    description: Optional[str] = None
    priority: Optional[str] = None
    deadline: Optional[datetime] = None
    completed: Optional[bool] = None


class EventCreate(BaseModel):
    title: str
    event_date: datetime
    description: Optional[str] = None


# -------------------------------
# Homepage
# -------------------------------

@app.get("/", response_class=HTMLResponse)
def home(request: Request):
    return templates.TemplateResponse(
        request=request,
        name="index.html"
    )


# -------------------------------
# Dashboard
# -------------------------------

@app.get("/dashboard", response_class=HTMLResponse)
def dashboard(request: Request):
    return templates.TemplateResponse(
        request=request,
        name="dashboard.html"
    )


# -------------------------------
# Calendar Page
# -------------------------------

@app.get("/calendar", response_class=HTMLResponse)
def calendar(request: Request):
    return templates.TemplateResponse(
        request=request,
        name="calendar.html"
    )


# -------------------------------
# Add New Task
# -------------------------------

@app.post("/api/tasks")
def add_task(
    task: TaskCreate,
    db: Session = Depends(get_db)
):
    if not task.title.strip():
        raise HTTPException(
            status_code=400,
            detail="Task title cannot be empty"
        )

    if task.priority not in ["High", "Medium", "Low"]:
        raise HTTPException(
            status_code=400,
            detail="Invalid priority"
        )

    new_task = models.Task(**task.model_dump())

    db.add(new_task)
    db.commit()
    db.refresh(new_task)

    return {
        "message": "Task added successfully",
        "task": {
            "id": new_task.id,
            "title": new_task.title,
            "priority": new_task.priority,
            "completed": new_task.completed
        }
    }


# -------------------------------
# Get All Tasks
# -------------------------------

@app.get("/api/tasks")
def get_tasks(db: Session = Depends(get_db)):
    tasks = db.query(models.Task).order_by(
        models.Task.id.desc()
    ).all()

    return tasks


# -------------------------------
# Get Single Task
# -------------------------------

@app.get("/api/tasks/{task_id}")
def get_task(
    task_id: int,
    db: Session = Depends(get_db)
):
    task = db.query(models.Task).filter(
        models.Task.id == task_id
    ).first()

    if not task:
        raise HTTPException(
            status_code=404,
            detail="Task not found"
        )

    return task


# -------------------------------
# Update Task
# -------------------------------

@app.put("/api/tasks/{task_id}")
def update_task(
    task_id: int,
    updated_data: TaskUpdate,
    db: Session = Depends(get_db)
):
    task = db.query(models.Task).filter(
        models.Task.id == task_id
    ).first()

    if not task:
        raise HTTPException(
            status_code=404,
            detail="Task not found"
        )

    data = updated_data.model_dump(exclude_unset=True)

    if "title" in data and (
        data["title"] is None or not data["title"].strip()
    ):
        raise HTTPException(
            status_code=400,
            detail="Task title cannot be empty"
        )

    if "priority" in data and data["priority"] not in [
        "High", "Medium", "Low"
    ]:
        raise HTTPException(
            status_code=400,
            detail="Invalid priority"
        )

    for key, value in data.items():
        setattr(task, key, value)

    db.commit()
    db.refresh(task)

    return {
        "message": "Task updated successfully",
        "task": task
    }


# -------------------------------
# Delete Task
# -------------------------------

@app.delete("/api/tasks/{task_id}")
def delete_task(
    task_id: int,
    db: Session = Depends(get_db)
):
    task = db.query(models.Task).filter(
        models.Task.id == task_id
    ).first()

    if not task:
        raise HTTPException(
            status_code=404,
            detail="Task not found"
        )

    db.delete(task)
    db.commit()

    return {"message": "Task deleted successfully"}


# -------------------------------
# Complete Task
# -------------------------------

@app.patch("/api/tasks/{task_id}/complete")
def complete_task(
    task_id: int,
    db: Session = Depends(get_db)
):
    task = db.query(models.Task).filter(
        models.Task.id == task_id
    ).first()

    if not task:
        raise HTTPException(
            status_code=404,
            detail="Task not found"
        )

    task.completed = not task.completed

    db.commit()

    return {
        "message": "Task status updated",
        "completed": task.completed
    }


# -------------------------------
# Create Calendar Event Proposal
# -------------------------------

@app.post("/api/events")
def create_event_proposal(
    event: EventCreate,
    db: Session = Depends(get_db)
):
    new_event = models.CalendarEvent(
        title=event.title,
        event_date=event.event_date,
        description=event.description,
        status="Pending",
        confirmed=False
    )

    db.add(new_event)
    db.commit()
    db.refresh(new_event)

    return {
        "message": "Event proposal created. User confirmation required.",
        "event": new_event
    }


# -------------------------------
# Get Calendar Events
# -------------------------------

@app.get("/api/events")
def get_events(db: Session = Depends(get_db)):
    events = db.query(models.CalendarEvent).order_by(
        models.CalendarEvent.event_date
    ).all()

    return events


# -------------------------------
# Approve Calendar Event
# -------------------------------

@app.post("/api/events/{event_id}/approve")
def approve_event(
    event_id: int,
    db: Session = Depends(get_db)
):
    event = db.query(models.CalendarEvent).filter(
        models.CalendarEvent.id == event_id
    ).first()

    if not event:
        raise HTTPException(
            status_code=404,
            detail="Event not found"
        )

    if event.confirmed:
        raise HTTPException(
            status_code=400,
            detail="Event already approved"
        )

    event.confirmed = True
    event.status = "Approved"

    db.commit()

    return {
        "message": "Event approved successfully",
        "event_id": event.id
    }


# -------------------------------
# Reject Calendar Event
# -------------------------------

@app.post("/api/events/{event_id}/reject")
def reject_event(
    event_id: int,
    db: Session = Depends(get_db)
):
    event = db.query(models.CalendarEvent).filter(
        models.CalendarEvent.id == event_id
    ).first()

    if not event:
        raise HTTPException(
            status_code=404,
            detail="Event not found"
        )

    event.status = "Rejected"
    event.confirmed = False

    db.commit()

    return {
        "message": "Event rejected successfully"
    }


# -------------------------------
# Root API
# -------------------------------

@app.get("/api")
def api_home():
    return {
        "project": "Personal Task Assistant",
        "status": "Running",
        "message": "Welcome to Personal Task Assistant API"
    }
