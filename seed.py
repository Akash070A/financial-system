import sys
import os
from datetime import datetime, timedelta
import random

# Setup local path for imports
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from app.database import SessionLocal, engine, Base
from app.models import User, Transaction
from app.security import get_password_hash

def seed_data():
    print("Seeding database...")
    Base.metadata.drop_all(bind=engine)
    Base.metadata.create_all(bind=engine)
    
    db = SessionLocal()
    
    # Initial base accounts
    users_data = [
        ("admin", "admin@finance.in", "admin123", "admin"),
        ("analyst", "analyst@finance.in", "analyst123", "analyst"),
        ("user", "user@finance.in", "user123", "user"),
        ("shankar", "shankar@finance.in", "shankar123", "user"),
        ("priya", "priya@finance.in", "priya123", "user"),
        ("rahul", "rahul@finance.in", "rahul123", "user"),
    ]
    
    users = []
    for username, email, pwd, role in users_data:
        user = User(
            username=username,
            email=email,
            hashed_password=get_password_hash(pwd),
            role=role
        )
        db.add(user)
        users.append(user)
    
    db.commit()
    for u in users: db.refresh(u)
    
    # Generate sample transaction data 
    categories = {
        "income": ["Salary", "Freelance Code", "FD Interest", "Rental Income", "UPI Gift"],
        "expense": ["Rent", "Groceries (Reliance)", "Zomato/Swiggy", "Electric Bill", "Phone/Jio", "EMI", "LIC Premium"],
        "debt": ["Home Loan EMI", "Personal Loan", "Credit Card Bill"],
        "investment": ["Mutual Funds (SIP)", "Stock Market", "Gold (Tanishq)", "PPF", "NPS"]
    }
    
    now = datetime.utcnow()
    for i in range(60):
        t_type = random.choice(["income", "expense", "debt", "investment"])
        cat = random.choice(categories[t_type])
        
        # Standard ranges for different types
        if t_type == "income":
            amt = round(random.uniform(40000.0, 150000.0), 2)
        elif t_type == "expense":
            amt = round(random.uniform(200.0, 15000.0), 2)
        elif t_type == "debt":
            amt = round(random.uniform(5000.0, 45000.0), 2)
        else: # investment
            amt = round(random.uniform(2000.0, 25000.0), 2)
        
        owner = random.choice(users)
        
        transaction = Transaction(
            amount=amt,
            type=t_type,
            category=cat,
            description=f"Sample {t_type} entry for {cat}",
            date=now - timedelta(days=random.randint(0, 60)),
            owner_id=owner.id
        )
        db.add(transaction)
    
    db.commit()
    print("Successfully seeded 5 users and 50 transactions!")
    db.close()

if __name__ == "__main__":
    seed_data()
