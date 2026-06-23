from pydantic import BaseModel, Field
from typing import Dict, List, Optional
from datetime import datetime


class GroupCreate(BaseModel):
    name: str
    members: List[str]
    currency: str = "INR"


class GroupResponse(BaseModel):
    id: str
    name: str
    members: List[str]
    created_by: str
    created_at: datetime
    currency: str


class ExpenseCreate(BaseModel):
    group_id: str
    description: str
    amount: float = Field(..., gt=0)
    paid_by: str
    split_type: str
    splits: Dict[str, float]
    category: str


class ExpenseResponse(BaseModel):
    id: str
    group_id: str
    description: str
    amount: float
    paid_by: str
    split_type: str
    splits: Dict[str, float]
    category: str
    created_at: datetime


class BalanceResponse(BaseModel):
    person: str
    owes_to: Dict[str, float]
    owed_by: Dict[str, float]


class SettlementTransaction(BaseModel):
    from_person: str
    to_person: str
    amount: float