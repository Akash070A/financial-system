from fastapi import APIRouter, Depends, HTTPException, Query, status
from fastapi.security import OAuth2PasswordRequestForm
from sqlalchemy.orm import Session
from datetime import timedelta
from typing import List, Optional
from . import crud, schemas, database, auth, models, security
from .config import settings

router = APIRouter()

@router.post("/login", response_model=schemas.Token)
def login_for_access_token(form_data: OAuth2PasswordRequestForm = Depends(), db: Session = Depends(database.get_db)):
    user = crud.get_user_by_username(db, username=form_data.username)
    if not user or not security.verify_password(form_data.password, user.hashed_password):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Incorrect username or password",
            headers={"WWW-Authenticate": "Bearer"},
        )
    access_token_expires = timedelta(minutes=settings.ACCESS_TOKEN_EXPIRE_MINUTES)
    access_token = security.create_access_token(
        data={"sub": user.username}, expires_delta=access_token_expires
    )
    return {"access_token": access_token, "token_type": "bearer"}

@router.get("/users/me", response_model=schemas.UserResponse, tags=["Users"])
def read_user_me(current_user: models.User = Depends(auth.get_current_user)):
    return current_user

@router.post("/users", response_model=schemas.UserResponse, tags=["Users"])
def create_user(user: schemas.UserCreate, db: Session = Depends(database.get_db)):
    db_username = crud.get_user_by_username(db, username=user.username)
    if db_username:
        raise HTTPException(status_code=400, detail="Username already registered")
    
    if user.email and user.email.strip():
        db_email = crud.get_user_by_email(db, email=user.email)
        if db_email:
            raise HTTPException(status_code=400, detail="Email already registered")
            
    return crud.create_user(db, user)

@router.get("/users", response_model=List[schemas.UserResponse], tags=["Users"])
def read_users(db: Session = Depends(database.get_db), current_user: models.User = Depends(auth.admin_only)):
    return crud.get_users(db)

@router.get("/admin/users", response_model=List[schemas.UserWithSummary], tags=["Admin"])
def read_users_admin(db: Session = Depends(database.get_db), current_user: models.User = Depends(auth.analyst_or_admin)):
    return crud.get_users_with_summaries(db)

@router.get("/admin/users/{user_id}/transactions", response_model=List[schemas.TransactionResponse], tags=["Admin"])
def read_user_transactions(
    user_id: int, 
    db: Session = Depends(database.get_db), 
    current_user: models.User = Depends(auth.analyst_or_admin),
    sort_by: str = "date",
    sort_dir: str = "desc"
):
    return crud.get_transactions(db, user_id=user_id, sort_by=sort_by, sort_dir=sort_dir)

@router.patch("/users/me/password", tags=["Users"])
def change_password(
    password_data: schemas.UserPasswordUpdate, 
    db: Session = Depends(database.get_db), 
    current_user: models.User = Depends(auth.get_current_user)
):
    if not security.verify_password(password_data.current_password, current_user.hashed_password):
        raise HTTPException(status_code=400, detail="Incorrect current password")
    
    new_hashed = security.get_password_hash(password_data.new_password)
    current_user.hashed_password = new_hashed
    db.commit()
    return {"message": "Password updated successfully"}

@router.post("/transactions/", response_model=schemas.TransactionResponse, tags=["Transactions"])
def create_transaction(
    transaction: schemas.TransactionCreate, 
    db: Session = Depends(database.get_db),
    current_user: models.User = Depends(auth.can_add_transactions)
):
    return crud.create_transaction(db, transaction, current_user.id)

@router.get("/transactions/", response_model=List[schemas.TransactionResponse], tags=["Transactions"])
def read_transactions(
    skip: int = 0,
    limit: int = 100,
    transaction_type: Optional[str] = Query(None, pattern="^(income|expense|debt|investment)$"),
    category: Optional[str] = None,
    start_date: Optional[str] = None,
    end_date: Optional[str] = None,
    sort_by: str = "date",
    sort_dir: str = "desc",
    is_global: bool = False,
    user_id: Optional[int] = None,
    db: Session = Depends(database.get_db),
    current_user: models.User = Depends(auth.any_user)
):
    # Only Admin and Analyst can see others' data or deleted data
    is_privileged = (is_global and current_user.role in ["admin", "analyst"])
    
    # If privileged and a specific user_id is requested, use it.
    # Otherwise, if privileged, use None (all). Standard users are forced to their own id.
    effective_user_id = user_id if is_privileged and user_id else (None if is_privileged else current_user.id)
    include_deleted = True if is_privileged else False
    
    return crud.get_transactions(
        db, skip, limit, transaction_type, category, start_date, end_date, 
        sort_by=sort_by, sort_dir=sort_dir, user_id=effective_user_id, include_deleted=include_deleted
    )

@router.get("/transactions/{transaction_id}", response_model=schemas.TransactionResponse, tags=["Transactions"])
def read_transaction(
    transaction_id: int, 
    db: Session = Depends(database.get_db),
    current_user: models.User = Depends(auth.any_user)
):
    db_transaction = crud.get_transaction(db, transaction_id)
    if not db_transaction:
        raise HTTPException(status_code=404, detail="Transaction not found")
    return db_transaction

@router.patch("/transactions/{transaction_id}", response_model=schemas.TransactionResponse, tags=["Transactions"])
def update_transaction(
    transaction_id: int,
    updates: schemas.TransactionUpdate,
    db: Session = Depends(database.get_db),
    current_user: models.User = Depends(auth.check_role(["admin"]))
):
    updated = crud.update_transaction(db, transaction_id, updates)
    if not updated:
        raise HTTPException(status_code=404, detail="Transaction not found")
    return updated

@router.delete("/transactions/{transaction_id}", tags=["Transactions"])
def delete_transaction(
    transaction_id: int, 
    db: Session = Depends(database.get_db),
    current_user: models.User = Depends(auth.check_role(["admin"]))
):
    success = crud.delete_transaction(db, transaction_id, current_user.id)
    if not success:
        raise HTTPException(status_code=404, detail="Transaction not found")
    return {"message": "Transaction deleted successfully"}

@router.get("/summary/all", response_model=schemas.FinancialSummary, tags=["Reports"])
def read_summary(
    is_global: bool = False,
    db: Session = Depends(database.get_db),
    current_user: models.User = Depends(auth.check_role(["analyst", "admin", "user"]))
):
    effective_user_id = None if (is_global and current_user.role in ["admin", "analyst"]) else current_user.id
    return crud.get_summary(db, user_id=effective_user_id)
