# 🍽 TabTrack — Eat Now Pay Later System

A full-stack web application for cafeterias at universities and companies to manage meal tabs, track balances, and collect payments.

---

## ✅ Features

- **New Order** — cashier searches customer by name/ID, adds menu items, closes tab instantly
- **Customer Tab** — balance tracked per user; credit limit enforced
- **Payments** — record M-Pesa, bank, payroll, cash payments; marks orders as paid automatically
- **Individual Reports** — full order + payment history per user, filterable by date
- **Overall Reports** — revenue trends, top customers, top menu items, payment method breakdown
- **User Management** — add customers, cashiers, admins; set credit limits; activate/deactivate
- **Menu Management** — add/hide/delete items with categories and prices

---

## 🚀 Setup Instructions

### 1. Prerequisites

- Python 3.10+
- PostgreSQL (running locally or remote)
- pip

### 2. Clone / Extract the project

```bash
cd eatnowpaylater
```

### 3. Create a virtual environment

```bash
python -m venv venv
source venv/bin/activate        # Mac/Linux
venv\Scripts\activate           # Windows
```

### 4. Install dependencies

```bash
pip install -r requirements.txt
```

### 5. Set up your database

Create a PostgreSQL database:

```sql
CREATE DATABASE eatnowpaylater;
```

### 6. Configure environment

```bash
cp .env.example .env
```

Edit `.env` and fill in your PostgreSQL credentials:

```
DATABASE_URL=postgresql://youruser:yourpassword@localhost:5432/eatnowpaylater
SECRET_KEY=some-very-long-random-string-here
```

### 7. Run the seed script

This creates all tables and your first admin user:

```bash
python seed.py
```

Output:
```
✅ Tables created.
✅ Institutions seeded.
✅ Admin user created.
   Email:    admin@eatnow.co.ke
   Password: Admin@1234
✅ Cashier created — cashier@eatnow.co.ke / Cashier@1234
✅ 10 menu items seeded.

🚀 Setup complete! Run:  flask run
```

### 8. Run the app

```bash
python run.py
```

Open your browser at: **http://localhost:5000**

---

## 👤 Default Accounts

| Role    | Email                   | Password     |
|---------|-------------------------|--------------|
| Admin   | admin@eatnow.co.ke      | Admin@1234   |
| Cashier | cashier@eatnow.co.ke    | Cashier@1234 |

> **Change these passwords immediately after first login via the Users section.**

---

## 📁 Project Structure

```
eatnowpaylater/
├── run.py              ← Start the app
├── app.py              ← Flask factory + extensions
├── models.py           ← SQLAlchemy models
├── seed.py             ← DB setup + initial data
├── schema.sql          ← Raw SQL schema (for reference)
├── requirements.txt
├── .env.example
├── routes/
│   ├── auth.py         ← Login / logout
│   ├── dashboard.py    ← Main dashboard stats
│   ├── orders.py       ← Create & view orders
│   ├── payments.py     ← Record & list payments
│   ├── users.py        ← User management
│   ├── reports.py      ← Individual & overall reports
│   └── menu.py         ← Menu item management
└── templates/
    ├── base.html        ← Sidebar layout
    ├── login.html
    ├── dashboard.html
    ├── new_order.html
    ├── orders.html
    ├── order_detail.html
    ├── payments.html
    ├── record_payment.html
    ├── users.html
    ├── add_user.html
    ├── user_detail.html
    ├── menu.html
    ├── report_individual.html
    └── report_overall.html
```

---

## 💡 Workflow

1. **Add customers** via Users → Add User (set their credit limit)
2. **Add menu items** via Menu Items
3. **Cashier creates orders**: New Order → search customer → add items → submit
4. **Customer owes** → balance shown on dashboard and user profile
5. **When customer pays**: Payments → Record Payment → enter amount + M-Pesa ref
6. **Generate reports**: Individual (per person) or Overall (full picture)

---

## 🛠 Tech Stack

| Layer    | Technology              |
|----------|-------------------------|
| Backend  | Python 3 + Flask        |
| Database | PostgreSQL              |
| ORM      | SQLAlchemy              |
| Auth     | Flask-Login             |
| Frontend | Jinja2 + Vanilla JS     |
| Fonts    | Syne + DM Sans (Google) |
