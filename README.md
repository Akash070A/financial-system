# FinanceFlow: Enterprise Expense Tracker

A professional, role-based financial management system for tracking income, expenses, and investments.

## Features

- **Multi-User Role-Based Access Control (RBAC)**:
    - **Admin**: Full system control, user management, and global financial oversight.
    - **Analyst**: Global audit access to all transactions (read-only) for in-depth analysis.
    - **User**: Personal financial tracking with private data isolation.
- **Privacy & Security**:
    - Strict data isolation where users only see their own records by default.
    - OAuth2 JWT-based authentication.
    - Soft-deletion of transactions with a permanent audit trail for administrators.
- **Financial Visualization**:
    - Dynamic doughnut charts for category breakdown.
    - Real-time balance and summary cards.
- **Transaction Management**:
    - 5 Professional sorting options (Date, Amount, Category).
    - Advanced filtering by transaction type.
    - Audit-ready history showing creators and creation timestamps.

## Tech Stack

- **Backend**: FastAPI (Python), SQLAlchemy (ORM), SQLite (Database).
- **Frontend**: Vanilla HTML5, CSS3 (Glassmorphism design), JavaScript (ES6+).
- **Charts**: Chart.js.
- **Icons**: Lucide Icons.

## Setup Instructions

1. **Install Dependencies**:
   ```bash
   pip install -r requirements.txt
   ```

2. **Seed the Database** (Optional):
   ```bash
   python seed.py
   ```

3. **Start the Application**:
   ```bash
   python start.py
   ```
   The application will be available at `http://localhost:8000`.

## Default Accounts (for testing)

| Role      | Username | Password |
|-----------|----------|----------|
| Admin     | admin    | admin123 |
| Analyst   | analyst  | analyst123|
| User      | shankar  | shankar123|
