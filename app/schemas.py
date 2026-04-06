from pydantic import BaseModel, field_validator, ConfigDict
from datetime import datetime
from typing import Optional

class TransactionBase(BaseModel):
    amount: float
    type: str
    category: str
    description: Optional[str] = None

    @field_validator("amount")
    @classmethod
    def validate_amount(cls, value: float) -> float:
        if value <= 0:
            raise ValueError("Amount must be greater than 0")
        return value

    @field_validator("type")
    @classmethod
    def validate_type(cls, value: str) -> str:
        allowed_types = ["income", "expense", "debt", "investment"]
        if value not in allowed_types:
            raise ValueError(f"Type must be one of {allowed_types}")
        return value

class TransactionCreate(TransactionBase):
    pass

class TransactionUpdate(BaseModel):
    amount: Optional[float] = None
    type: Optional[str] = None
    category: Optional[str] = None
    description: Optional[str] = None

    @field_validator("amount")
    @classmethod
    def validate_amount(cls, value: Optional[float]) -> Optional[float]:
        if value is not None and value <= 0:
            raise ValueError("Amount must be greater than 0")
        return value

class TransactionResponse(TransactionBase):
    id: int
    date: datetime
    owner_id: Optional[int] = None
    owner_username: Optional[str] = None
    is_deleted: int = 0
    deleted_at: Optional[datetime] = None
    deleted_by_id: Optional[int] = None
    deleted_by_username: Optional[str] = None

    model_config = ConfigDict(from_attributes=True)

class FinancialSummary(BaseModel):
    total_income: float
    total_expense: float
    total_debt: float
    total_investment: float
    balance: float
    category_breakdown: dict[str, float]
    monthly_totals: dict[str, float]

class UserBase(BaseModel):
    username: str
    email: Optional[str] = None
    role: str = "viewer"

class UserCreate(UserBase):
    password: str 

class UserResponse(UserBase):
    id: int
    model_config = ConfigDict(from_attributes=True)

class UserWithSummary(UserResponse):
    transaction_count: int
    total_spent: float
    total_earned: float

class UserPasswordUpdate(BaseModel):
    current_password: str
    new_password: str

class Token(BaseModel):
    access_token: str
    token_type: str

class TokenData(BaseModel):
    username: Optional[str] = None
    role: Optional[str] = None
