🚀 Features
Employee CRUD – Add, view, update, and delete employee profiles.

Role-based access – Admin, HR, Manager, Employee.

Department management – Create and assign departments.

Attendance tracking – Clock‑in/out with date and time.

Leave management – Request, approve, and track leaves.

Payroll generation – Monthly salary slips (PDF export).

Search & filters – By name, department, role, or status.

Dashboard – Key metrics: total employees, attendance %, pending leaves.

🛠️ Tech Stack
Layer	Technology
Backend	Django, Django REST Framework
Frontend	HTML5, TailwindCSS / Bootstrap, JavaScript
Database	PostgreSQL (or SQLite for dev)
Auth	JWT / Django sessions
Deployment	Docker, Nginx, Gunicorn (optional)
📁 Project Structure
text
employee_management-system/
├── manage.py
├── requirements.txt
├── Dockerfile
├── .env.example
├── core/
│   ├── settings.py
│   └── urls.py
├── apps/
│   ├── employees/      # Employee profiles
│   ├── attendance/     # Clock‑in/out logic
│   ├── leave/          # Leave requests
│   └── payroll/        # Salary calculations
├── static/
├── media/
└── templates/
🧪 Getting Started
Prerequisites
Python 3.10+

PostgreSQL (optional – SQLite works for local)

Git

Installation
bash
# 1. Clone the repository
git clone https://github.com/jagriti0207/employee_management-system.git
cd employee_management-system

# 2. Create virtual environment
python -m venv venv
source venv/bin/activate   # On Windows: venv\Scripts\activate

# 3. Install dependencies
pip install -r requirements.txt

# 4. Set up environment variables
cp .env.example .env
# Edit .env with your database credentials and secret key

# 5. Run migrations
python manage.py migrate

# 6. Create a superuser (admin)
python manage.py createsuperuser

# 7. Start the development server
python manage.py runserver
