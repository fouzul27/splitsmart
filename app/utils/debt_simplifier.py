from typing import List, Dict, Tuple


def simplify_debts(ledger: Dict[str, Dict[str, float]]) -> List[Tuple[str, str, float]]:
    """
    Simplify debts from a ledger.
    
    Args:
        ledger: {person: {creditor: amount}}
    
    Returns:
        List of (debtor, creditor, amount) tuples
    """
    
    # Step 1: Calculate net balance for each person
    net_balance = {}
    
    for person, owes_to_dict in ledger.items():
        if person not in net_balance:
            net_balance[person] = 0
        
        for creditor, amount in owes_to_dict.items():
            net_balance[person] -= amount
            
            if creditor not in net_balance:
                net_balance[creditor] = 0
            net_balance[creditor] += amount
    
    # Step 2: Separate into debtors and creditors
    debtors = []
    creditors = []
    
    for person, balance in net_balance.items():
        if balance < 0:
            debtors.append((person, abs(balance)))
        elif balance > 0:
            creditors.append((person, balance))
    
    # Step 3: Sort by amount (descending)
    debtors.sort(key=lambda x: x[1], reverse=True)
    creditors.sort(key=lambda x: x[1], reverse=True)
    
    # Step 4: Greedy settlement
    transactions = []
    i, j = 0, 0
    
    while i < len(debtors) and j < len(creditors):
        debtor_name, debt_amount = debtors[i]
        creditor_name, credit_amount = creditors[j]
        
        settle_amount = min(debt_amount, credit_amount)
        
        transactions.append((debtor_name, creditor_name, settle_amount))
        
        debt_amount -= settle_amount
        credit_amount -= settle_amount
        
        if debt_amount == 0:
            i += 1
        else:
            debtors[i] = (debtor_name, debt_amount)
        
        if credit_amount == 0:
            j += 1
        else:
            creditors[j] = (creditor_name, credit_amount)
    
    return transactions


def build_ledger_from_expenses(expenses: List[Dict]) -> Dict[str, Dict[str, float]]:
    """
    Build a ledger from a list of expenses.
    """
    ledger = {}
    
    for expense in expenses:
        paid_by = expense["paid_by"]
        splits = expense["splits"]
        
        if paid_by not in ledger:
            ledger[paid_by] = {}
        
        for person, amount in splits.items():
            if person != paid_by and amount > 0:
                if person not in ledger:
                    ledger[person] = {}
                
                if paid_by not in ledger[person]:
                    ledger[person][paid_by] = 0
                
                ledger[person][paid_by] += amount
    
    return ledger