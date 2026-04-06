from sqlalchemy.orm import Session
from sqlalchemy import func
from . import models, schemas, security

def get_user_by_username(db: Session, username: str):
    return db.query(models.User).filter(models.User.username == username).first()

def get_user_by_email(db: Session, email: str):
    if not email: return None
    return db.query(models.User).filter(models.User.email == email).first()

def create_user(db: Session, user: schemas.UserCreate):
    hashed_password = security.get_password_hash(user.password)
    # Handle empty string as None to avoid unique constraint issues
    user_email = user.email if user.email and user.email.strip() else None
    
    db_user = models.User(
        username=user.username,
        email=user_email,
        hashed_password=hashed_password,
        role=user.role
    )
    db.add(db_user)
    db.commit()
    db.refresh(db_user)
    return db_user

def get_users(db: Session):
    return db.query(models.User).all()

def create_transaction(db: Session, transaction: schemas.TransactionCreate, user_id: int):
    db_transaction = models.Transaction(**transaction.model_dump(), owner_id=user_id)
    db.add(db_transaction)
    db.commit()
    db.refresh(db_transaction)
    return db_transaction

def get_transactions(
    db: Session, 
    skip: int = 0, 
    limit: int = 100, 
    transaction_type: str = None, 
    category: str = None,
    start_date: str = None,
    end_date: str = None,
    user_id: int = None,
    sort_by: str = "date",
    sort_dir: str = "desc",
    include_deleted: bool = False
):
    query = db.query(models.Transaction)
    
    if not include_deleted:
        query = query.filter(models.Transaction.is_deleted == 0)
    
    if user_id:
        query = query.filter(models.Transaction.owner_id == user_id)
    
    if transaction_type:
        query = query.filter(models.Transaction.type == transaction_type)
    if category:
        query = query.filter(models.Transaction.category == category)
    if start_date:
        query = query.filter(models.Transaction.date >= start_date)
    if end_date:
        query = query.filter(models.Transaction.date <= end_date)
        
    # Apply sorting
    if hasattr(models.Transaction, sort_by):
        col = getattr(models.Transaction, sort_by)
        if sort_dir == "desc":
            query = query.order_by(col.desc())
        else:
            query = query.order_by(col.asc())
    else:
        query = query.order_by(models.Transaction.date.desc())
        
    transactions = query.offset(skip).limit(limit).all()
    
    # Attach usernames for frontend display
    for tx in transactions:
        tx.owner_username = tx.owner.username if tx.owner else "Unknown"
        if tx.deleted_by_id:
            deleter = db.query(models.User).get(tx.deleted_by_id)
            tx.deleted_by_username = deleter.username if deleter else "Unknown"
            
    return transactions

def update_transaction(db: Session, transaction_id: int, updates: schemas.TransactionUpdate):
    db_transaction = get_transaction(db, transaction_id)
    if not db_transaction:
        return None
    
    update_data = updates.model_dump(exclude_unset=True)
    for key, value in update_data.items():
        setattr(db_transaction, key, value)
    
    db.commit()
    db.refresh(db_transaction)
    return db_transaction

def get_transaction(db: Session, transaction_id: int):
    return db.query(models.Transaction).filter(models.Transaction.id == transaction_id).first()

def delete_transaction(db: Session, transaction_id: int, admin_id: int):
    db_transaction = get_transaction(db, transaction_id)
    if db_transaction:
        db_transaction.is_deleted = 1
        db_transaction.deleted_at = datetime.utcnow()
        db_transaction.deleted_by_id = admin_id
        db.commit()
        return True
    return False

def get_summary(db: Session, user_id: int = None):
    query = db.query(models.Transaction).filter(models.Transaction.is_deleted == 0)
    if user_id:
        query = query.filter(models.Transaction.owner_id == user_id)
        
    income = query.filter(models.Transaction.type == "income").with_entities(func.sum(models.Transaction.amount)).scalar() or 0
    expense = query.filter(models.Transaction.type == "expense").with_entities(func.sum(models.Transaction.amount)).scalar() or 0
    debt = query.filter(models.Transaction.type == "debt").with_entities(func.sum(models.Transaction.amount)).scalar() or 0
    investment = query.filter(models.Transaction.type == "investment").with_entities(func.sum(models.Transaction.amount)).scalar() or 0
    
    cat_query = db.query(
        models.Transaction.category, 
        func.sum(models.Transaction.amount)
    ).filter(models.Transaction.is_deleted == 0)
    if user_id: cat_query = cat_query.filter(models.Transaction.owner_id == user_id)
    cat_results = cat_query.group_by(models.Transaction.category).all()
    category_breakdown = {cat: amt for cat, amt in cat_results}
    
    month_query = db.query(
        func.strftime('%Y-%m', models.Transaction.date).label('month'),
        func.sum(models.Transaction.amount)
    ).filter(models.Transaction.is_deleted == 0)
    if user_id: month_query = month_query.filter(models.Transaction.owner_id == user_id)
    month_results = month_query.group_by('month').all()
    monthly_totals = {mon: amt for mon, amt in month_results}

    return {
        "total_income": income,
        "total_expense": expense,
        "total_debt": debt,
        "total_investment": investment,
        "balance": income - expense,
        "category_breakdown": category_breakdown,
        "monthly_totals": monthly_totals
    }

def get_users_with_summaries(db: Session):
    users = db.query(models.User).all()
    result = []
    for user in users:
        summary = db.query(
            func.count(models.Transaction.id).label('count'),
            func.sum(models.Transaction.amount).filter(models.Transaction.type == 'expense').label('spent'),
            func.sum(models.Transaction.amount).filter(models.Transaction.type == 'income').label('earned')
        ).filter(models.Transaction.owner_id == user.id).first()
        
        result.append({
            "id": user.id,
            "username": user.username,
            "email": user.email,
            "role": user.role,
            "transaction_count": summary.count or 0,
            "total_spent": summary.spent or 0,
            "total_earned": summary.earned or 0
        })
    return result
