# 🎓 EduExit — Student LC Management System

A modern, paperless **Leaving Certificate (LC) Management System** for schools. Built with Python Flask and MySQL.

---

## ✨ Features

| Feature | Details |
|---|---|
| 🔐 Role-based Auth | Admin, Staff, and Student logins |
| 🎒 Student Records | Add, search, and manage student profiles |
| 📋 Leaving Records | Record departure details, fees, behavior & academic remarks |
| 📨 LC Requests | Students request LCs online; admins approve or reject |
| 📄 PDF Generation | Professional A4 PDF certificates with school header & signature blocks |
| 🔍 Audit Log | Full trail of all admin actions |
| 🚫 Duplicate Guard | Prevents multiple pending requests per student |
| 🔎 Search & Filter | Search students; filter LC requests by status |

---

## 🛠️ Tech Stack

- **Backend:** Python 3.10+ / Flask
- **Database:** MySQL 8.0+
- **PDF:** ReportLab
- **Frontend:** Vanilla HTML/CSS/JS (DM Sans font, no frameworks)

---

## 🚀 Setup Instructions

### 1. Clone / Extract the Project
```bash
cd EduExit
```

### 2. Create a Virtual Environment
```bash
python -m venv venv

# Windows
venv\Scripts\activate

# macOS / Linux
source venv/bin/activate
```

### 3. Install Dependencies
```bash
pip install -r requirements.txt
```

> **Windows users:** You may need to install `mysqlclient` separately:
> ```bash
> pip install mysqlclient
> ```

### 4. Set Up the Database

**PowerShell (Windows):**
```powershell
Get-Content setup.sql | mysql -u root -p
```

**Command Prompt (cmd.exe):**
```cmd
mysql -u root -p < setup.sql
```

**Or connect to MySQL first, then source the file:**
```sql
mysql -u root -p
-- then inside MySQL:
source C:/path/to/EduExit/setup.sql
```
This creates the `eduexit_db` database with all tables, indexes, sample school data, and demo users.

### 5. Configure Environment
Edit `.env` and update your MySQL password:
```env
DB_HOST=localhost
DB_USER=root
DB_PASSWORD=your_mysql_password
DB_NAME=eduexit_db
SECRET_KEY=change-this-in-production
```

### 6. Run the Application
```bash
python app.py
```
Open your browser at: **http://127.0.0.1:5000**

---

## 🔑 Demo Login Credentials

| Role | Email | Password |
|------|-------|----------|
| Admin | admin@school.com | admin123 |
| Staff | staff@school.com | staff123 |

---

## 📁 Project Structure

```
EduExit/
├── app.py                         # Main Flask application
├── setup.sql                      # Database schema + sample data
├── requirements.txt               # Python dependencies
├── .env                           # Environment variables
├── static/
│   ├── css/style.css              # Main stylesheet
│   └── js/script.js               # Frontend JavaScript
└── templates/
    ├── base.html                  # Sidebar layout base
    ├── index.html                 # Landing page
    ├── login.html                 # Login page
    ├── register.html              # Register page
    ├── error.html                 # 404/500 error page
    ├── admin/
    │   ├── dashboard.html         # Admin dashboard with stats
    │   ├── students.html          # Student list with search
    │   ├── add_student.html       # Add student form
    │   ├── leaving_records.html   # Leaving records list
    │   ├── add_leaving_record.html# Add leaving record form
    │   ├── lc_requests.html       # LC requests with approve/reject
    │   └── audit_log.html         # System audit trail
    └── student/
        ├── dashboard.html         # Student dashboard
        └── request_lc.html        # LC request form
```

---

## 🗃️ Database Schema (ERD Summary)

```
schools (1) ──── (N) students
students (1) ──── (N) leaving_records
students (1) ──── (N) lc_requests
leaving_records (1) ──── (N) lc_requests
users (1) ──── (N) leaving_records [created_by]
users (1) ──── (N) lc_requests    [processed_by]
users (1) ──── (N) audit_log
```

### Tables
- **schools** — School master data
- **users** — Admins, staff, and students (with bcrypt-style SHA-256 passwords)
- **students** — Complete student profiles
- **leaving_records** — Departure details per student
- **lc_requests** — LC request workflow (pending → approved/rejected)
- **audit_log** — Immutable action log

---

## 🔄 LC Workflow

```
Student submits request (pending)
        ↓
Admin reviews in LC Requests panel
        ↓
    ┌───┴───┐
 Approve   Reject
    ↓
issued_date is set
    ↓
Student downloads PDF certificate
```

---

## 📜 License
MIT — Free to use for academic and educational purposes.
