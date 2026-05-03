from sqlalchemy import Column, Integer, String, DateTime, ForeignKey
from sqlalchemy.sql import func
from database import Base

# Ticket Table
class Ticket(Base):
    __tablename__ = "tickets"

    id = Column(Integer, primary_key=True, index=True)
    customer_name = Column(String, nullable=False)
    issue_description = Column(String, nullable=False)
    category = Column(String)
    priority = Column(String, default="Low")
    status = Column(String, default="Open")
    created_at = Column(DateTime(timezone=True), server_default=func.now())


# Ticket History Table
class TicketHistory(Base):
    __tablename__ = "ticket_history"

    id = Column(Integer, primary_key=True, index=True)
    ticket_id = Column(Integer, ForeignKey("tickets.id"))
    action = Column(String)
    timestamp = Column(DateTime(timezone=True), server_default=func.now())