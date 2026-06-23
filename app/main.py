from fastapi import FastAPI, HTTPException, Depends
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy.orm import Session
from sqlalchemy import select
import uuid
from datetime import datetime

from app.database import engine, get_db, Base
from app.models import Group, Expense, Balance
from app.schemas import (
    GroupCreate, GroupResponse, 
    ExpenseCreate, ExpenseResponse,
    BalanceResponse, SettlementTransaction
)
from app.utils.debt_simplifier import simplify_debts, build_ledger_from_expenses

# Create tables
Base.metadata.create_all(bind=engine)

# Create FastAPI app
app = FastAPI(
    title="SplitSmart API",
    description="Expense splitting with debt simplification",
    version="1.0.0"
)

# Enable CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/health")
async def health_check():
    return {"status": "ok", "service": "SplitSmart API"}


# ============ GROUPS API ============

@app.post("/api/groups/", response_model=GroupResponse)
async def create_group(group: GroupCreate, db: Session = Depends(get_db)):
    try:
        group_id = str(uuid.uuid4())[:8]
        
        db_group = Group(
            id=group_id,
            name=group.name,
            members=group.members,
            currency=group.currency,
            created_by=group.members[0],
            created_at=datetime.now()
        )
        
        db.add(db_group)
        db.commit()
        db.refresh(db_group)
        
        return GroupResponse(
            id=db_group.id,
            name=db_group.name,
            members=db_group.members,
            created_by=db_group.created_by,
            created_at=db_group.created_at,
            currency=db_group.currency
        )
    
    except Exception as e:
        db.rollback()
        raise HTTPException(status_code=400, detail=str(e))


@app.get("/api/groups/{group_id}", response_model=GroupResponse)
async def get_group(group_id: str, db: Session = Depends(get_db)):
    try:
        db_group = db.query(Group).filter(Group.id == group_id).first()
        
        if not db_group:
            raise HTTPException(status_code=404, detail="Group not found")
        
        return GroupResponse(
            id=db_group.id,
            name=db_group.name,
            members=db_group.members,
            created_by=db_group.created_by,
            created_at=db_group.created_at,
            currency=db_group.currency
        )
    
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))


@app.get("/api/groups/")
async def list_groups(db: Session = Depends(get_db)):
    try:
        groups = db.query(Group).all()
        return [
            GroupResponse(
                id=g.id,
                name=g.name,
                members=g.members,
                created_by=g.created_by,
                created_at=g.created_at,
                currency=g.currency
            ) for g in groups
        ]
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))


# ============ EXPENSES API ============

@app.post("/api/expenses/", response_model=ExpenseResponse)
async def create_expense(expense: ExpenseCreate, db: Session = Depends(get_db)):
    try:
        expense_id = str(uuid.uuid4())[:8]
        
        db_expense = Expense(
            id=expense_id,
            group_id=expense.group_id,
            description=expense.description,
            amount=expense.amount,
            paid_by=expense.paid_by,
            split_type=expense.split_type,
            splits=expense.splits,
            category=expense.category,
            created_at=datetime.now()
        )
        
        db.add(db_expense)
        db.commit()
        db.refresh(db_expense)
        
        # Update balances
        update_balances(expense.group_id, db)
        
        return ExpenseResponse(
            id=db_expense.id,
            group_id=db_expense.group_id,
            description=db_expense.description,
            amount=db_expense.amount,
            paid_by=db_expense.paid_by,
            split_type=db_expense.split_type,
            splits=db_expense.splits,
            category=db_expense.category,
            created_at=db_expense.created_at
        )
    
    except Exception as e:
        db.rollback()
        raise HTTPException(status_code=400, detail=str(e))


@app.get("/api/expenses/{group_id}")
async def get_group_expenses(group_id: str, db: Session = Depends(get_db)):
    try:
        expenses = db.query(Expense).filter(Expense.group_id == group_id).all()
        return [
            ExpenseResponse(
                id=e.id,
                group_id=e.group_id,
                description=e.description,
                amount=e.amount,
                paid_by=e.paid_by,
                split_type=e.split_type,
                splits=e.splits,
                category=e.category,
                created_at=e.created_at
            ) for e in expenses
        ]
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))


# ============ SETTLEMENTS API ============

@app.get("/api/settlements/simplified/{group_id}")
async def get_simplified_settlements(group_id: str, db: Session = Depends(get_db)):
    try:
        expenses = db.query(Expense).filter(Expense.group_id == group_id).all()
        
        if not expenses:
            return []
        
        # Build ledger
        expense_dicts = [
            {
                "paid_by": e.paid_by,
                "splits": e.splits
            } for e in expenses
        ]
        
        ledger = build_ledger_from_expenses(expense_dicts)
        transactions = simplify_debts(ledger)
        
        result = []
        for debtor, creditor, amount in transactions:
            result.append({
                "from": debtor,
                "to": creditor,
                "amount": round(amount, 2),
            })
        
        return result
    
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))


def update_balances(group_id: str, db: Session):
    """Recalculate balances after expense is added"""
    try:
        # Get all expenses
        expenses = db.query(Expense).filter(Expense.group_id == group_id).all()
        
        # Get group
        group = db.query(Group).filter(Group.id == group_id).first()
        if not group:
            return
        
        # Build ledger
        expense_dicts = [
            {
                "paid_by": e.paid_by,
                "splits": e.splits
            } for e in expenses
        ]
        
        ledger = build_ledger_from_expenses(expense_dicts)
        
        # Update balances for each member
        for member in group.members:
            # Delete old balance
            db.query(Balance).filter(
                Balance.group_id == group_id,
                Balance.person == member
            ).delete()
            
            # Create new balance
            owes_to = ledger.get(member, {})
            owed_by = {}
            
            for other_person, owes_dict in ledger.items():
                if member in owes_dict:
                    owed_by[other_person] = owes_dict[member]
            
            db_balance = Balance(
                id=str(uuid.uuid4())[:8],
                group_id=group_id,
                person=member,
                owes_to=owes_to,
                owed_by=owed_by,
                updated_at=datetime.now()
            )
            
            db.add(db_balance)
        
        db.commit()
    
    except Exception as e:
        print(f"Error updating balances: {e}")
        db.rollback()


if __name__ == "__main__":
    import uvicorn
    uvicorn.run("app.main:app", host="0.0.0.0", port=8000, reload=True)