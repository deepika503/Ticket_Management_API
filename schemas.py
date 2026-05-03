from pydantic import BaseModel
from datetime import datetime
from typing import Optional

# ========================
# Ticket Creation Schema
# ========================
class TicketCreate(BaseModel):
    customer_name: str
    issue_description: str
    category: Optional[str] = None
    priority: Optional[str] = "Low"


# ========================
# Ticket Update Schema
# ========================
class TicketUpdate(BaseModel):
    issue_description: Optional[str] = None
    category: Optional[str] = None
    priority: Optional[str] = None
    status: Optional[str] = None


# ========================
# Ticket Response Schema
# ========================
class TicketResponse(BaseModel):
    id: int
    customer_name: str
    issue_description: str
    category: Optional[str]
    priority: str
    status: str
    created_at: datetime

    class Config:
        from_attributes = True


# ========================
# Ticket History Schema
# ========================
class TicketHistoryResponse(BaseModel):
    id: int
    ticket_id: int
    action: str
    timestamp: datetime

    class Config:
        from_attributes = True