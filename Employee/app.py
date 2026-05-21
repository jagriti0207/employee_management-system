# app.py - Updated with Authentication
from flask import Flask, render_template, request, redirect, url_for, flash, jsonify, session
import psycopg2
from psycopg2.extras import RealDictCursor
import os
from datetime import datetime
from functools import wraps
import hashlib
import secrets

app = Flask(__name__)
app.secret_key = 'your-secret-key-change-in-production'  # Change this to a secure key

# Database configuration for Windows PostgreSQL
DATABASE_CONFIG = {
    'host': 'localhost',
    'database': 'employee_management',
    'user': 'postgres',
    'password': 'postgresql2025',  # Your PostgreSQL password
    'port': 5432,
    'client_encoding': 'UTF8'
}

# Helper function to hash passwords
def hash_password(password):
    """Hash a password using SHA-256"""
    return hashlib.sha256(password.encode()).hexdigest()

# Login required decorator
def login_required(f):
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if 'user_id' not in session:
            flash('Please login to access this page.', 'warning')
            return redirect(url_for('login'))
        return f(*args, **kwargs)
    return decorated_function

# Admin required decorator (optional - for super admin features)
def admin_required(f):
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if 'user_id' not in session or session.get('role') != 'admin':
            flash('Admin access required.', 'danger')
            return redirect(url_for('index'))
        return f(*args, **kwargs)
    return decorated_function

def get_db_connection():
    """Create and return a database connection for Windows"""
    try:
        conn = psycopg2.connect(**DATABASE_CONFIG)
        return conn
    except psycopg2.Error as e:
        print(f"Database connection error: {e}")
        return None

def init_db():
    """Initialize the database with tables"""
    conn = get_db_connection()
    if conn is None:
        print("\n⚠️  Cannot initialize database. Please check PostgreSQL installation.")
        return
    
    cur = conn.cursor()
    try:
        # Create employees table
        cur.execute('''
            CREATE TABLE IF NOT EXISTS employees (
                id SERIAL PRIMARY KEY,
                first_name VARCHAR(100) NOT NULL,
                last_name VARCHAR(100) NOT NULL,
                email VARCHAR(255) UNIQUE NOT NULL,
                phone VARCHAR(20),
                department VARCHAR(100),
                position VARCHAR(100),
                hire_date DATE,
                salary DECIMAL(10, 2),
                status VARCHAR(50) DEFAULT 'Active',
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        ''')
        
        # Create users table for authentication
        cur.execute('''
            CREATE TABLE IF NOT EXISTS users (
                id SERIAL PRIMARY KEY,
                username VARCHAR(100) UNIQUE NOT NULL,
                email VARCHAR(255) UNIQUE NOT NULL,
                password_hash VARCHAR(255) NOT NULL,
                full_name VARCHAR(200),
                role VARCHAR(50) DEFAULT 'admin',
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                last_login TIMESTAMP
            )
        ''')
        
        # Create indexes
        cur.execute('CREATE INDEX IF NOT EXISTS idx_employee_name ON employees(first_name, last_name)')
        cur.execute('CREATE INDEX IF NOT EXISTS idx_employee_email ON employees(email)')
        cur.execute('CREATE INDEX IF NOT EXISTS idx_users_username ON users(username)')
        
        conn.commit()
        print("✓ Database initialized successfully on Windows!")
        print("✓ Employees table created/verified")
        print("✓ Users table created/verified")
        
        # Check if default admin exists, if not create one
        cur.execute("SELECT * FROM users WHERE username = 'admin'")
        if not cur.fetchone():
            default_password = hash_password('admin123')
            cur.execute('''
                INSERT INTO users (username, email, password_hash, full_name, role)
                VALUES (%s, %s, %s, %s, %s)
            ''', ('admin', 'admin@example.com', default_password, 'System Administrator', 'admin'))
            conn.commit()
            print("✓ Default admin user created (username: admin, password: admin123)")
        
    except psycopg2.Error as e:
        print(f"Database initialization error: {e}")
        conn.rollback()
    finally:
        cur.close()
        conn.close()

def execute_query(query, params=None, fetch_one=False, fetch_all=False, commit=False):
    """Execute a database query with error handling"""
    conn = get_db_connection()
    if conn is None:
        return None if not fetch_one and not fetch_all else []
    
    cur = conn.cursor(cursor_factory=RealDictCursor)
    try:
        cur.execute(query, params or ())
        
        if commit:
            conn.commit()
            result = True
        elif fetch_one:
            result = cur.fetchone()
        elif fetch_all:
            result = cur.fetchall()
        else:
            result = None
            
        return result
    except psycopg2.Error as e:
        if commit:
            conn.rollback()
        print(f"Database error: {e}")
        raise
    finally:
        cur.close()
        conn.close()

# Authentication Routes
@app.route('/register', methods=['GET', 'POST'])
def register():
    if request.method == 'POST':
        username = request.form['username']
        email = request.form['email']
        password = request.form['password']
        confirm_password = request.form['confirm_password']
        full_name = request.form['full_name']
        
        # Validation
        if not username or not email or not password:
            flash('Please fill in all required fields.', 'danger')
            return render_template('register.html')
        
        if password != confirm_password:
            flash('Passwords do not match!', 'danger')
            return render_template('register.html')
        
        if len(password) < 6:
            flash('Password must be at least 6 characters long.', 'danger')
            return render_template('register.html')
        
        # Hash password
        password_hash = hash_password(password)
        
        try:
            execute_query('''
                INSERT INTO users (username, email, password_hash, full_name, role)
                VALUES (%s, %s, %s, %s, %s)
            ''', (username, email, password_hash, full_name, 'admin'), commit=True)
            
            flash('Registration successful! Please login.', 'success')
            return redirect(url_for('login'))
        except psycopg2.Error as e:
            if 'unique constraint' in str(e):
                if 'username' in str(e):
                    flash('Username already exists!', 'danger')
                elif 'email' in str(e):
                    flash('Email already registered!', 'danger')
                else:
                    flash('Username or email already exists!', 'danger')
            else:
                flash(f'Registration error: {str(e)}', 'danger')
    
    return render_template('register.html')

@app.route('/login', methods=['GET', 'POST'])
def login():
    # If already logged in, redirect to dashboard
    if 'user_id' in session:
        return redirect(url_for('index'))
    
    if request.method == 'POST':
        username = request.form['username']
        password = request.form['password']
        
        # Hash the provided password
        password_hash = hash_password(password)
        
        # Check credentials
        user = execute_query('''
            SELECT * FROM users WHERE username = %s AND password_hash = %s
        ''', (username, password_hash), fetch_one=True)
        
        if user:
            # Update last login time
            execute_query('''
                UPDATE users SET last_login = CURRENT_TIMESTAMP WHERE id = %s
            ''', (user['id'],), commit=True)
            
            # Store user info in session
            session['user_id'] = user['id']
            session['username'] = user['username']
            session['full_name'] = user['full_name']
            session['role'] = user['role']
            
            flash(f'Welcome back, {user["full_name"] or user["username"]}!', 'success')
            return redirect(url_for('index'))
        else:
            flash('Invalid username or password!', 'danger')
    
    return render_template('login.html')

@app.route('/logout')
def logout():
    session.clear()
    flash('You have been logged out successfully.', 'info')
    return redirect(url_for('login'))

@app.route('/profile')
@login_required
def profile():
    user = execute_query('''
        SELECT id, username, email, full_name, role, created_at, last_login
        FROM users WHERE id = %s
    ''', (session['user_id'],), fetch_one=True)
    return render_template('profile.html', user=user)

@app.route('/change-password', methods=['GET', 'POST'])
@login_required
def change_password():
    if request.method == 'POST':
        current_password = request.form['current_password']
        new_password = request.form['new_password']
        confirm_password = request.form['confirm_password']
        
        # Verify current password
        user = execute_query('''
            SELECT password_hash FROM users WHERE id = %s
        ''', (session['user_id'],), fetch_one=True)
        
        if user['password_hash'] != hash_password(current_password):
            flash('Current password is incorrect!', 'danger')
            return render_template('change_password.html')
        
        if new_password != confirm_password:
            flash('New passwords do not match!', 'danger')
            return render_template('change_password.html')
        
        if len(new_password) < 6:
            flash('New password must be at least 6 characters long.', 'danger')
            return render_template('change_password.html')
        
        # Update password
        execute_query('''
            UPDATE users SET password_hash = %s WHERE id = %s
        ''', (hash_password(new_password), session['user_id']), commit=True)
        
        flash('Password changed successfully!', 'success')
        return redirect(url_for('profile'))
    
    return render_template('change_password.html')

# Protected Routes (require login)
@app.route('/')
@login_required
def index():
    try:
        employees = execute_query(
            'SELECT * FROM employees ORDER BY id DESC',
            fetch_all=True
        )
        return render_template('index.html', employees=employees or [])
    except Exception as e:
        flash(f'Error loading employees: {str(e)}', 'danger')
        return render_template('index.html', employees=[])

@app.route('/add', methods=['GET', 'POST'])
@login_required
def add_employee():
    if request.method == 'POST':
        first_name = request.form['first_name']
        last_name = request.form['last_name']
        email = request.form['email']
        phone = request.form['phone']
        department = request.form['department']
        position = request.form['position']
        hire_date = request.form['hire_date'] if request.form['hire_date'] else None
        salary = request.form['salary'] if request.form['salary'] else None
        status = request.form['status']
        
        try:
            execute_query('''
                INSERT INTO employees 
                (first_name, last_name, email, phone, department, position, hire_date, salary, status)
                VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s)
            ''', (first_name, last_name, email, phone, department, position, hire_date, salary, status), commit=True)
            
            flash('✅ Employee added successfully!', 'success')
        except psycopg2.Error as e:
            if 'duplicate key' in str(e) or 'unique constraint' in str(e):
                flash('❌ Email already exists!', 'danger')
            else:
                flash(f'❌ Error adding employee: {str(e)}', 'danger')
        return redirect(url_for('index'))
    
    return render_template('add_employee.html')

@app.route('/edit/<int:id>', methods=['GET', 'POST'])
@login_required
def edit_employee(id):
    if request.method == 'POST':
        first_name = request.form['first_name']
        last_name = request.form['last_name']
        email = request.form['email']
        phone = request.form['phone']
        department = request.form['department']
        position = request.form['position']
        hire_date = request.form['hire_date'] if request.form['hire_date'] else None
        salary = request.form['salary'] if request.form['salary'] else None
        status = request.form['status']
        
        try:
            execute_query('''
                UPDATE employees SET 
                    first_name = %s, 
                    last_name = %s, 
                    email = %s, 
                    phone = %s, 
                    department = %s, 
                    position = %s, 
                    hire_date = %s, 
                    salary = %s, 
                    status = %s,
                    updated_at = CURRENT_TIMESTAMP
                WHERE id = %s
            ''', (first_name, last_name, email, phone, department, position, hire_date, salary, status, id), commit=True)
            
            flash('✅ Employee updated successfully!', 'success')
        except psycopg2.Error as e:
            if 'duplicate key' in str(e) or 'unique constraint' in str(e):
                flash('❌ Email already exists!', 'danger')
            else:
                flash(f'❌ Error updating employee: {str(e)}', 'danger')
        return redirect(url_for('index'))
    
    # GET request - fetch employee data
    employee = execute_query(
        'SELECT * FROM employees WHERE id = %s',
        (id,),
        fetch_one=True
    )
    
    if employee is None:
        flash('❌ Employee not found!', 'danger')
        return redirect(url_for('index'))
    
    return render_template('edit_employee.html', employee=employee)

@app.route('/delete/<int:id>')
@login_required
def delete_employee(id):
    try:
        execute_query('DELETE FROM employees WHERE id = %s', (id,), commit=True)
        flash('✅ Employee deleted successfully!', 'success')
    except psycopg2.Error as e:
        flash(f'❌ Error deleting employee: {str(e)}', 'danger')
    
    return redirect(url_for('index'))

@app.route('/search')
@login_required
def search():
    query = request.args.get('q', '')
    try:
        employees = execute_query('''
            SELECT * FROM employees WHERE 
                first_name ILIKE %s OR 
                last_name ILIKE %s OR 
                email ILIKE %s OR 
                department ILIKE %s
            ORDER BY id DESC
        ''', (f'%{query}%', f'%{query}%', f'%{query}%', f'%{query}%'), fetch_all=True)
        
        return render_template('index.html', employees=employees or [], search_query=query)
    except Exception as e:
        flash(f'Search error: {str(e)}', 'danger')
        return redirect(url_for('index'))

# Public API endpoints (no login required for API)
@app.route('/api/employees')
def api_employees():
    try:
        employees = execute_query(
            'SELECT * FROM employees ORDER BY id DESC',
            fetch_all=True
        )
        return jsonify(employees or [])
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@app.route('/api/stats')
def api_stats():
    try:
        stats = execute_query('''
            SELECT 
                COUNT(*) as total_employees,
                COUNT(CASE WHEN status = 'Active' THEN 1 END) as active_employees,
                COUNT(CASE WHEN status = 'On Leave' THEN 1 END) as on_leave,
                COUNT(CASE WHEN status = 'Terminated' THEN 1 END) as terminated,
                COUNT(DISTINCT department) as total_departments,
                COALESCE(SUM(salary), 0) as total_salary,
                COALESCE(AVG(salary), 0) as average_salary
            FROM employees
        ''', fetch_one=True)
        
        return jsonify(stats)
    except Exception as e:
        return jsonify({'error': str(e)}), 500

if __name__ == '__main__':
    print("=" * 50)
    print("Employee Management System - Windows Setup")
    print("=" * 50)
    print("\nInitializing database...")
    init_db()
    print("\n" + "=" * 50)
    print("Starting Flask Server...")
    print("Access the application at: http://127.0.0.1:5000")
    print("Default admin login: admin / admin123")
    print("Press CTRL+C to stop the server")
    print("=" * 50)
    app.run(debug=True)