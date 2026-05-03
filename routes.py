from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
import models, schemas
from database import SessionLocal
from auth import create_token, require_role, verify_token, fake_users_db
from pydantic import BaseModel

router = APIRouter()

# ========================
# DB Dependency
# ========================
def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


# ========================
# VALIDATIONS
# ========================
VALID_STATUS_TRANSITIONS = {
    "Open": ["In Progress"],
    "In Progress": ["Resolved"],
    "Resolved": ["Closed", "Reopened"],
    "Closed": ["Reopened"],
    "Reopened": ["In Progress"]
}

VALID_PRIORITIES = ["Low", "Medium", "High", "Critical"]


# ========================
# LOGIN (FIXED - JSON INPUT)
# ========================
class LoginRequest(BaseModel):
    username: str


@router.post("/login")
def login(data: LoginRequest):
    user = fake_users_db.get(data.username)

    if not user:
        raise HTTPException(status_code=404, detail="User not found")

    token = create_token(user["username"], user["role"])

    return {
        "access_token": token,
        "token_type": "bearer",
        "role": user["role"]
    }


# ========================
# CREATE TICKET (USER ONLY)
# ========================
@router.post("/tickets", response_model=schemas.TicketResponse)
def create_ticket(
    ticket: schemas.TicketCreate,
    db: Session = Depends(get_db),
    user=Depends(require_role("user"))
):
    # Clean priority input
    priority_clean = ticket.priority.strip().capitalize()

    if priority_clean not in VALID_PRIORITIES:
        raise HTTPException(status_code=400, detail="Invalid priority value")

    new_ticket = models.Ticket(
        customer_name=ticket.customer_name,
        issue_description=ticket.issue_description,
        category=ticket.category,
        priority=priority_clean,
        status="Open"
    )

    db.add(new_ticket)
    db.commit()
    db.refresh(new_ticket)

    # History log
    history = models.TicketHistory(
        ticket_id=new_ticket.id,
        action=f"Ticket created with priority {priority_clean}"
    )
    db.add(history)
    db.commit()

    return new_ticket


# ========================
# GET ALL TICKETS
# ========================
@router.get("/tickets", response_model=list[schemas.TicketResponse])
def get_tickets(
    status: str = None,
    priority: str = None,
    db: Session = Depends(get_db),
    user=Depends(verify_token)
):
    query = db.query(models.Ticket)

    if status:
        query = query.filter(models.Ticket.status == status)

    if priority:
        priority = priority.strip().capitalize()
        query = query.filter(models.Ticket.priority == priority)

    return query.all()


# ========================
# GET TICKET BY ID
# ========================
@router.get("/tickets/{ticket_id}", response_model=schemas.TicketResponse)
def get_ticket(
    ticket_id: int,
    db: Session = Depends(get_db),
    user=Depends(verify_token)
):
    ticket = db.query(models.Ticket).filter(models.Ticket.id == ticket_id).first()

    if not ticket:
        raise HTTPException(status_code=404, detail="Ticket not found")

    return ticket


# ========================
# UPDATE TICKET (ADMIN ONLY)
# ========================
@router.put("/tickets/{ticket_id}", response_model=schemas.TicketResponse)
def update_ticket(
    ticket_id: int,
    updated_data: schemas.TicketUpdate,
    db: Session = Depends(get_db),
    user=Depends(require_role("admin"))
):
    ticket = db.query(models.Ticket).filter(models.Ticket.id == ticket_id).first()

    if not ticket:
        raise HTTPException(status_code=404, detail="Ticket not found")

    changes = []

    # Update issue
    if updated_data.issue_description:
        ticket.issue_description = updated_data.issue_description
        changes.append("Issue updated")

    # Update category
    if updated_data.category:
        ticket.category = updated_data.category
        changes.append("Category updated")

    # Update priority
    if updated_data.priority:
        priority_clean = updated_data.priority.strip().capitalize()

        if priority_clean not in VALID_PRIORITIES:
            raise HTTPException(status_code=400, detail="Invalid priority value")

        ticket.priority = priority_clean
        changes.append(f"Priority changed to {priority_clean}")

    # Update status with validation
    if updated_data.status:
        new_status = updated_data.status.strip().title()
        current_status = ticket.status

        if new_status not in VALID_STATUS_TRANSITIONS.get(current_status, []):
            raise HTTPException(
                status_code=400,
                detail=f"Invalid status transition from {current_status} to {new_status}"
            )

        ticket.status = new_status
        changes.append(f"Status changed from {current_status} to {new_status}")

    db.commit()
    db.refresh(ticket)

    # Save history
    if changes:
        history = models.TicketHistory(
            ticket_id=ticket.id,
            action=", ".join(changes)
        )
        db.add(history)
        db.commit()

    return ticket


# ========================
# GET TICKET HISTORY
# ========================
@router.get("/tickets/{ticket_id}/history", response_model=list[schemas.TicketHistoryResponse])
def get_ticket_history(
    ticket_id: int,
    db: Session = Depends(get_db),
    user=Depends(verify_token)
):
    history = db.query(models.TicketHistory).filter(
        models.TicketHistory.ticket_id == ticket_id
    ).all()

    return history