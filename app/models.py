from sqlalchemy import Column, Integer, String, Float, DateTime, JSON, ForeignKey
from sqlalchemy.orm import relationship
from datetime import datetime
from app.database import Base

class Group(Base):
    __tablename__ = "groups"
    
    id = Column(String, primary_key=True)
    name = Column(String, index=True)
    members = Column(JSON)  # List of emails
    currency = Column(String, default="INR")
    created_by = Column(String)
    created_at = Column(DateTime, default=datetime.now)
    
    expenses = relationship("Expense", back_populates="group")
    balances = relationship("Balance", back_populates="group")


class Expense(Base):
    __tablename__ = "expenses"
    
    id = Column(String, primary_key=True)
    group_id = Column(String, ForeignKey("groups.id"))
    description = Column(String)
    amount = Column(Float)
    paid_by = Column(String)
    split_type = Column(String)  # "equal", "percentage", "exact"
    splits = Column(JSON)  # {person: amount}
    category = Column(String)
    created_at = Column(DateTime, default=datetime.now)
    
    group = relationship("Group", back_populates="expenses")


class Balance(Base):
    __tablename__ = "balances"
    
    id = Column(String, primary_key=True)
    group_id = Column(String, ForeignKey("groups.id"))
    person = Column(String)
    owes_to = Column(JSON, default={})  # {creditor: amount}
    owed_by = Column(JSON, default={})  # {debtor: amount}
    updated_at = Column(DateTime, default=datetime.now)
    
    group = relationship("Group", back_populates="balances")