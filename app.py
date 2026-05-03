# app.py
from flask import Flask, render_template, request, jsonify, abort, redirect, session
from dbhelper import *
from datetime import datetime
import hashlib
from functools import wraps

# FOR REPORTS
from io import BytesIO
from reportlab.lib.pagesizes import landscape, letter
from reportlab.lib import colors
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.enums import TA_CENTER, TA_RIGHT, TA_LEFT
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle
from flask import request, send_file


app = Flask(__name__, static_folder="static", template_folder="templates")
app.secret_key = 'your-secret-key-here'  # Change to a secure key in production

# ---------- Audit Logging Helper ----------
def log_audit(user_id, action, details=None):
    """Log an action to the audit_log table"""
    try:
        addrecord(
            "audit_log",
            user_id=user_id,
            action=action,
            action_date=datetime.now(),
            details=details
        )
    except Exception as e:
        print(f"Error logging audit: {e}")

def hash_password(password):
    """Hash a password using SHA256"""
    return hashlib.sha256(password.encode()).hexdigest()

# ---------- Authentication Helpers ----------
def login_required(f):
    """Decorator to require login"""
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if 'user_id' not in session:
            return redirect('/admin-login')
        return f(*args, **kwargs)
    return decorated_function

def admin_only(f):
    """Decorator to require system admin role"""
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if 'user_id' not in session or session.get('role') != 'admin':
            return redirect('/dashboard')
        return f(*args, **kwargs)
    return decorated_function

# ---------- Public Pages ----------
@app.route("/", methods=["GET"])
def index():
    return render_template("index.html")

# ---------- Authentication Routes ----------
@app.route("/admin-login", methods=["GET"])
def admin_login_page():
    """Show admin login page"""
    if 'user_id' in session:
        return redirect('/dashboard')
    return render_template("admin-login.html")

@app.route("/admin-login", methods=["POST"])
def admin_login_submit():
    """Handle admin login"""
    username = request.form.get('username')
    password = request.form.get('password')
    
    if not username or not password:
        return redirect('/admin-login?error=1')
    
    # Check credentials
    hashed_pwd = hash_password(password)
    user = getrecord('user_account', username=username, password=hashed_pwd)
    
    if not user:
        return redirect('/admin-login?error=1')
    
    user_data = user[0]
    
    # Set session
    session['user_id'] = user_data['user_id']
    session['username'] = user_data['username']
    session['role'] = user_data['role']
    session['church_id'] = user_data.get('church_id')
    
    # Log the login
    log_audit(user_data['user_id'], 'LOGIN', f"User logged in")
    
    return redirect('/dashboard')

@app.route("/admin-logout", methods=["GET"])
def admin_logout():
    """Handle admin logout"""
    if 'user_id' in session:
        user_id = session['user_id']
        log_audit(user_id, 'LOGOUT', f"User logged out")
    
    session.clear()
    return redirect('/admin-login')

@app.route("/account-settings", methods=["GET"])
@login_required
def account_settings():
    """User account settings page"""
    user = getrecord('user_account', user_id=session.get('user_id'))
    if not user:
        return redirect('/admin-login')
    return render_template('account_settings.html', user=user[0])

@app.route("/account-settings", methods=["POST"])
@login_required
def account_settings_update():
    """Update account settings"""
    user_id = session.get('user_id')
    new_password = request.form.get('new_password')
    confirm_password = request.form.get('confirm_password')
    
    if new_password and new_password == confirm_password:
        hashed_pwd = hash_password(new_password)
        updaterecord('user_account', user_id=user_id, password=hashed_pwd)
        log_audit(user_id, 'UPDATE_ACCOUNT', 'User changed password')
    
    return redirect('/account-settings')

# ---------- Main Dashboard ----------

@app.route("/admin")
def admin_login():
    return render_template("admin-login.html")

@app.route("/dashboard")
@login_required
def dashboard():
    """Show dashboard - filtered by church for staff, all churches for admin"""
    user_role = session.get('role')
    user_church_id = session.get('church_id')
    
    if user_role == 'admin':
        # System admin sees all donations
        donation_list = getall_donations()
    else:
        # Church staff sees only their church donations
        if user_church_id:
            donation_list = getprocess("""
                SELECT 
                    d.donation_id,
                    COALESCE(p.first_name || ' ' || p.last_name, 'N/A') AS parishioner_name,
                    COALESCE(c.church_name, 'N/A') AS church_name,
                    d.amount,
                    d.donation_type,
                    d.date,
                    d.payment_method
                FROM donation d
                LEFT JOIN parishioner p ON p.parishioner_id = d.parishioner_id
                LEFT JOIN church c ON c.church_id = d.church_id
                WHERE d.church_id = ?
                ORDER BY d.date DESC
            """, [user_church_id])
        else:
            donation_list = []
    
    return render_template("dashboard.html", donations=donation_list)

@app.route("/churches", methods=["GET"])
@login_required
@admin_only
def churches():
    church_list = getall_churches() 
    print(church_list) 
    return render_template("church.html", churches=church_list)

@app.route("/donations")
@login_required
def donations():
    user_role = session.get('role')
    user_church_id = session.get('church_id')
    
    if user_role == 'admin':
        donation_list = getall_donations()
    else:
        if user_church_id:
            donation_list = getprocess("""
                SELECT 
                    d.donation_id,
                    COALESCE(p.first_name || ' ' || p.last_name, 'N/A') AS parishioner_name,
                    COALESCE(c.church_name, 'N/A') AS church_name,
                    d.amount,
                    d.donation_type,
                    d.date,
                    d.payment_method
                FROM donation d
                LEFT JOIN parishioner p ON p.parishioner_id = d.parishioner_id
                LEFT JOIN church c ON c.church_id = d.church_id
                WHERE d.church_id = ?
                ORDER BY d.date DESC
            """, [user_church_id])
        else:
            donation_list = []
    
    return render_template("donations.html", donations=donation_list)

@app.route("/parishioners")
@login_required
def parishioners():
    user_role = session.get('role')
    user_church_id = session.get('church_id')
    
    if user_role == 'admin':
        parishioner_list = getall_parishioners()
    else:
        if user_church_id:
            parishioner_list = getprocess("""
                SELECT
                    p.parishioner_id,
                    COALESCE(p.first_name || ' ' || p.last_name, 'N/A') AS parishioner_name,
                    COALESCE(c.church_name, 'N/A') AS church_name,
                    p.email,
                    p.phone
                FROM parishioner p
                LEFT JOIN church c ON c.church_id = p.church_id
                WHERE p.church_id = ?
            """, [user_church_id])
        else:
            parishioner_list = []
    
    return render_template("parishioners.html", parishioners=parishioner_list)  

@app.route("/expenses")
def expenses():
    return render_template("expenses.html")  

@app.route("/events")
def events():
    return render_template("events.html")  # future

@app.route("/reports")
@login_required
def reports():
    user_role = session.get('role')
    user_church_id = session.get('church_id')
    
    if user_role == 'admin':
        churches = getprocess("SELECT church_id, church_name FROM church")
    else:
        # Church staff only sees their church
        if user_church_id:
            churches = getrecord("church", church_id=user_church_id)
        else:
            churches = []
    
    return render_template("reports.html", churches=churches)


# ---------- API endpoints for CRUD (churches, parishioners, donations) ----------
@app.route('/api/churches', methods=['GET', 'POST'])
def api_churches():
    if request.method == 'GET':
        churches = getprocess("SELECT church_id, church_name, location, contact_info FROM church")
        return jsonify(churches)

    data = request.get_json() or {}
    if 'church_name' not in data:
        return jsonify({'success': False, 'error': 'church_name is required'}), 400

    new_id = addrecord(
        'church',
        church_name=data.get('church_name'),
        location=data.get('location'),
        contact_info=data.get('contact_info')
    )
    if new_id == 0:
        return jsonify({'success': False}), 500

    rec = getrecord('church', Church_ID=new_id)
    return jsonify({'success': True, 'church': rec[0] if rec else None})


@app.route('/api/churches/<int:church_id>', methods=['PUT', 'DELETE'])
def api_church(church_id):
    if request.method == 'PUT':
        data = request.get_json() or {}
        updaterecord(
            'church',
            Church_ID=church_id,
            church_name=data.get('church_name'),
            location=data.get('location'),
            contact_info=data.get('contact_info')
        )
        rec = getrecord('church', Church_ID=church_id)
        return jsonify({'success': True, 'church': rec[0] if rec else None})

    # DELETE
    deleteresult = deleterecord('church', Church_ID=church_id)
    return jsonify({'success': True})


@app.route('/api/parishioners', methods=['GET', 'POST'])
def api_parishioners():
    if request.method == 'GET':
        parish_list = getprocess("SELECT parishioner_id, first_name, last_name, email, phone, church_id FROM parishioner")
        return jsonify(parish_list)

    data = request.get_json() or {}
    required = ['first_name', 'last_name', 'email']
    if not all(k in data and data[k] for k in required):
        return jsonify({'success': False, 'error': 'Missing required fields'}), 400

    new_id = addrecord(
        'parishioner',
        first_name=data.get('first_name'),
        last_name=data.get('last_name'),
        email=data.get('email'),
        phone=data.get('phone'),
        church_id=data.get('church_id')
    )
    if new_id == 0:
        return jsonify({'success': False}), 500

    rec = getrecord('parishioner', parishioner_id=new_id)
    return jsonify({'success': True, 'parishioner': rec[0] if rec else None})


@app.route('/api/parishioners/<int:pid>', methods=['PUT', 'DELETE'])
def api_parishioner(pid):
    if request.method == 'PUT':
        data = request.get_json() or {}
        updaterecord(
            'parishioner',
            parishioner_id=pid,
            first_name=data.get('first_name'),
            last_name=data.get('last_name'),
            email=data.get('email'),
            phone=data.get('phone'),
            church_id=data.get('church_id')
        )
        rec = getrecord('parishioner', parishioner_id=pid)
        return jsonify({'success': True, 'parishioner': rec[0] if rec else None})

    deleteresult = deleterecord('parishioner', parishioner_id=pid)
    return jsonify({'success': True})


@app.route('/api/donations', methods=['GET', 'POST'])
def api_donations():
    if request.method == 'GET':
        donations = getall_donations()
        return jsonify(donations)

    # POST -> create donation (similar to /donate)
    data = request.get_json() or {}
    required_fields = ["first_name", "last_name", "email", "church_id", "donation_type", "amount", "payment_method"]
    if not all(field in data and data[field] for field in required_fields):
        return jsonify({"success": False, "error": "Please fill all required fields."}), 400

    # ensure parishioner exists
    parishioner = getrecord("parishioner", Email=data["email"])
    if parishioner:
        parishioner_id = parishioner[0]["parishioner_id"]
    else:
        parishioner_id = addrecord(
            "parishioner",
            first_name=data["first_name"],
            last_name=data["last_name"],
            email=data["email"],
            phone=data.get("phone"),
            church_id=data["church_id"]
        )
        if parishioner_id == 0:
            return jsonify({"success": False, "error": "Failed to add parishioner."}), 500

    donation_id = addrecord(
        "donation",
        parishioner_id=parishioner_id,
        church_id=data["church_id"],
        payment_method=data["payment_method"],
        amount=data["amount"],
        date=datetime.now(),
        donation_type=data["donation_type"]
    )
    if donation_id == 0:
        return jsonify({"success": False, "error": "Failed to save donation."}), 500

    church_record = getrecord("church", Church_ID=data["church_id"])
    church_name = church_record[0].get("church_name") if church_record else "Unknown Church"

    donation_obj = {
        "id": donation_id,
        "first_name": data["first_name"],
        "last_name": data["last_name"],
        "email": data["email"],
        "phone": data.get("phone"),
        "amount": data["amount"],
        "church_name": church_name,
        "donation_type": data["donation_type"],
        "payment_method": data["payment_method"]
    }

    return jsonify({"success": True, "donation": donation_obj})


@app.route('/api/donations/<int:did>', methods=['PUT', 'DELETE'])
def api_donation(did):
    if request.method == 'PUT':
        data = request.get_json() or {}
        updaterecord(
            'donation',
            donation_id=did,
            parishioner_name=data.get('parishioner_name'),
            church_id=data.get('church_id'),
            date=data.get('date'),
            payment_method=data.get('payment_method'),
            amount=data.get('amount'),
            donation_type=data.get('donation_type')
        )
        rec = getrecord('donation', donation_id=did)
        return jsonify({'success': True, 'donation': rec[0] if rec else None})

    deleteresult = deleterecord('donation', donation_id=did)
    return jsonify({'success': True})



# ---------- Donations into the database----------
@app.route("/donate", methods=["POST"])
def donate():
    data = request.get_json()
    
    required_fields = ["first_name", "last_name", "email", "church_id", "donation_type", "amount", "payment_method"]
    if not all(field in data and data[field] for field in required_fields):
        return jsonify({"success": False, "error": "Please fill all required fields."})

    # --- Get or insert parishioner ---
    parishioner = getrecord("parishioner", Email=data["email"])
    if parishioner:
        parishioner_id = parishioner[0]["parishioner_id"]
    else:
        print("Inserting parishioner with data:",
         {
            "first_name": data["first_name"],
            "last_name": data["last_name"],
            "email": data["email"],
            "phone": data.get("phone"),
            "church_id": data["church_id"]
        })
        parishioner_id = addrecord(
            "parishioner",
            first_name=data["first_name"],
            last_name=data["last_name"],
            email=data["email"],
            phone=data.get("phone"),
            church_id=data["church_id"]
        )
        if parishioner_id == 0:
            return jsonify({"success": False, "error": "Failed to add parishioner."})
        

    # --- Insert donation ---
    donation_id = addrecord(
        "donation",
        parishioner_id=parishioner_id,
        church_id=data["church_id"],
        payment_method=data["payment_method"],
        amount=data["amount"],
        date=datetime.now(),
        donation_type=data["donation_type"]
    )
    if donation_id == 0:
        return jsonify({"success": False, "error": "Failed to save donation."})

    # --- Fetch names for receipt ---
    church_record = getrecord("church", Church_ID=data["church_id"])
    church_name = church_record[0].get("church_name") if church_record else "Unknown Church"

    # --- Return donation object ---
    donation_obj = {
        "id": donation_id,
        "first_name": data["first_name"],
        "last_name": data["last_name"],
        "email": data["email"],
        "phone": data.get("phone"),
        "amount": data["amount"],
        "church_name": church_name,
        "donation_type": data["donation_type"],
        "payment_method": data["payment_method"]
    }

    print("DATA RECEIVED:", data)
    print("PARISHIONER ID:", parishioner_id)
    print("CHURCH NAME:", church_name)

    return jsonify({"success": True, "message": "Donation saved successfully.", "donation": donation_obj})


 
#---------Add Operations-------

#-------Donation Part----------

# Add donation form
@app.route("/donations/add", methods=["GET"])
def donation_add_form():
    churches = getprocess("SELECT church_id, church_name FROM church")
    return render_template(
        "donation_add.html", 
        churches=churches
    )

# Submit new donation
@app.route("/donations/add", methods=["POST"])
def donation_add_submit():
    # Collect form fields
    first_name = request.form.get("first_name")
    last_name = request.form.get("last_name")
    email = request.form.get("email")
    phone = request.form.get("phone")
    church_id = request.form.get("church_id")
    donation_type = request.form.get("donation_type")
    amount = request.form.get("amount")
    payment_method = request.form.get("payment_method")

    # Ensure parishioner exists or create
    parishioner = None
    if email:
        parishioner = getrecord("parishioner", Email=email)
    if parishioner:
        parishioner_id = parishioner[0]["parishioner_id"]
    else:
        parishioner_id = addrecord(
            "parishioner",
            first_name=first_name,
            last_name=last_name,
            email=email,
            phone=phone,
            church_id=church_id
        )
        if parishioner_id == 0:
            return jsonify({"success": False, "error": "Failed to add parishioner."})

    # Insert donation (auto-set date)
    donation_id = addrecord(
        "donation",
        parishioner_id=parishioner_id,
        church_id=church_id,
        payment_method=payment_method,
        amount=amount,
        date=datetime.now(),
        donation_type=donation_type
    )
    if donation_id == 0:
        return jsonify({"success": False, "error": "Failed to save donation."})

    return redirect("/donations")

# Edit donation form
@app.route("/donations/edit/<int:donation_id>", methods=["GET"])
def donation_edit_form(donation_id):
    row = getprocess("SELECT d.donation_id, d.parishioner_id, COALESCE(p.first_name || ' ' || p.last_name, '') AS parishioner_name, d.church_id, d.amount, d.donation_type, d.date, d.payment_method FROM donation d LEFT JOIN parishioner p ON p.parishioner_id = d.parishioner_id WHERE d.donation_id = ?", [donation_id])

    if not row:
        abort(404)

    donation = row[0]

    churches = getprocess("SELECT church_id, church_name FROM church")

    return render_template(
        "donation_edit.html",
        donation=donation,
        churches=churches
    )


# Submit edited donation
@app.route("/donations/edit/<int:donation_id>", methods=["POST"])
def donation_edit_submit(donation_id):
    parishioner_name = request.form.get("parishioner_name")
    church_id = request.form.get("church_id")
    donation_type = request.form.get("donation_type")
    amount = request.form.get("amount")
    payment_method = request.form.get("payment_method")

    updateresult = updaterecord(
        "donation",
        donation_id=donation_id,
        church_id=church_id,
        amount=amount,
        donation_type=donation_type,
        payment_method=payment_method
    )

    return redirect("/donations")

# Delete donation
@app.route("/donations/delete/<int:donation_id>", methods=["POST"])
def donation_delete(donation_id):
    deleteresult = deleterecord("donation", donation_id=donation_id)
    return redirect("/donations")



#-------Church Part----------

# Add church form
@app.route("/churches/add", methods=["GET"])
def church_add_form():
    return render_template("church_add.html")

# Submit new church
@app.route("/churches/add", methods=["POST"])
def church_add_submit():
    church_name = request.form.get("church_name")
    location = request.form.get("location")
    contact_info = request.form.get("contact_info")

    addrecord(
        "church",
        church_name=church_name,
        location=location,
        contact_info=contact_info
    )
    return redirect("/churches")

# Edit church form
@app.route("/churches/edit/<int:church_id>", methods=["GET"])
def church_edit_form(church_id):
    church = getrecord("church", Church_ID=church_id)
    if not church:
        abort(404)
    return render_template("church_edit.html", church=church[0])

# Submit edited church
@app.route("/churches/edit/<int:church_id>", methods=["POST"])
def church_edit_submit(church_id):
    church_name = request.form.get("church_name")
    location = request.form.get("location")
    contact_info = request.form.get("contact_info")
   
    updateresult = updaterecord(
        "church",
        Church_ID=church_id,           
        church_name=church_name,
        location=location,
        contact_info=contact_info
    )

    return redirect("/churches")

# Delete church
@app.route("/churches/delete/<int:church_id>", methods=["POST"])
def church_delete(church_id):
    deleteresult = deleterecord("church", Church_ID=church_id)
    return redirect("/churches")

#----------Parishioner----------

# Add Parishioner Form
@app.route("/parishioners/add", methods=["GET"])
def parishioner_add_form():
    churches = getprocess("SELECT church_id, church_name FROM church")
    return render_template("parishioner_add.html", churches=churches)

# Submit New Parishioner
@app.route("/parishioners/add", methods=["POST"])
def parishioner_add_submit():
    first_name = request.form.get("first_name")
    last_name = request.form.get("last_name")
    email = request.form.get("email")
    phone = request.form.get("phone")
    church_id = request.form.get("church_id")

    addrecord(
        "parishioner",
        first_name=first_name,
        last_name=last_name,
        email=email,
        phone=phone,
        church_id=church_id
    )
    return redirect("/parishioners")

# Edit Parishioner Form
@app.route("/parishioners/edit/<int:parishioner_id>", methods=["GET"])
def parishioner_edit_form(parishioner_id):
    parishioner = getrecord("parishioner", parishioner_id=parishioner_id)
    if not parishioner:
        abort(404)
    churches = getprocess("SELECT church_id, church_name FROM church")
    return render_template("parishioner_edit.html", parishioner=parishioner[0], churches=churches)

# Submit Edited Parishioner
@app.route("/parishioners/edit/<int:parishioner_id>", methods=["POST"])
def parishioner_edit_submit(parishioner_id):
    first_name = request.form.get("first_name")
    last_name = request.form.get("last_name")
    email = request.form.get("email")
    phone = request.form.get("phone")
    church_id = request.form.get("church_id")

    updaterecord(
        "parishioner",
        parishioner_id=parishioner_id,
        first_name=first_name,
        last_name=last_name,
        email=email,
        phone=phone,
        church_id=church_id
    )
    return redirect("/parishioners")

# Delete Parishioner
@app.route("/parishioners/delete/<int:parishioner_id>", methods=["POST"])
def parishioner_delete(parishioner_id):
    deleteresult = deleterecord("parishioner", parishioner_id=parishioner_id)
    return redirect("/parishioners")


#----------User Management----------

# List Users
@app.route("/users", methods=["GET"])
@login_required
@admin_only
def user_list():
    try:
        users_list = getprocess("SELECT user_id, username, role, church_id FROM user_account ORDER BY user_id DESC")
        churches = getprocess("SELECT church_id, church_name FROM church")
        print(f"[DEBUG] Fetched {len(users_list)} users from database")
        return render_template("users.html", users=users_list, churches=churches)
    except Exception as e:
        print(f"[ERROR] Failed to load users: {e}")
        return render_template("users.html", users=[], churches=[])

# Add User Form
@app.route("/users/add", methods=["GET"])
@login_required
@admin_only
def user_add_form():
    churches = getprocess("SELECT church_id, church_name FROM church")
    return render_template("user_add.html", churches=churches)

# Submit New User
@app.route("/users/add", methods=["POST"])
@login_required
@admin_only
def user_add_submit():
    username = request.form.get("username")
    password = request.form.get("password")
    role = request.form.get("role")
    church_id = request.form.get("church_id")

    # Validate inputs
    if not username or not password or not role:
        return jsonify({"success": False, "error": "Missing required fields"}), 400

    # Check if username exists
    existing = getrecord("user_account", username=username)
    if existing:
        return jsonify({"success": False, "error": "Username already exists"}), 400

    # Hash password and insert
    hashed_pwd = hash_password(password)
    new_id = addrecord(
        "user_account",
        username=username,
        password=hashed_pwd,
        role=role,
        church_id=church_id if church_id else None
    )

    if new_id == 0:
        return jsonify({"success": False, "error": "Failed to create user"}), 500

    # Log action (use user_id 1 as admin for now)
    log_audit(1, f"CREATE_USER", f"Created user: {username} with role: {role}")

    return redirect("/users")

# Edit User Form
@app.route("/users/edit/<int:user_id>", methods=["GET"])
def user_edit_form(user_id):
    user = getrecord("user_account", user_id=user_id)
    if not user:
        abort(404)
    churches = getprocess("SELECT church_id, church_name FROM church")
    return render_template("user_edit.html", user=user[0], churches=churches)

# Submit Edited User
@app.route("/users/edit/<int:user_id>", methods=["POST"])
def user_edit_submit(user_id):
    username = request.form.get("username")
    password = request.form.get("password")
    role = request.form.get("role")
    church_id = request.form.get("church_id")

    # If password is provided, hash it; otherwise skip
    update_fields = {
        "user_id": user_id,
        "username": username,
        "role": role,
        "church_id": church_id if church_id else None
    }

    if password:
        update_fields["password"] = hash_password(password)

    updaterecord("user_account", **update_fields)

    # Log action
    log_audit(1, "UPDATE_USER", f"Updated user: {username}")

    return redirect("/users")

# Delete User
@app.route("/users/delete/<int:user_id>", methods=["POST"])
def user_delete(user_id):
    user = getrecord("user_account", user_id=user_id)
    username = user[0]["username"] if user else "Unknown"

    deleterecord("user_account", user_id=user_id)

    # Log action
    log_audit(1, "DELETE_USER", f"Deleted user: {username}")

    return redirect("/users")


#----------Audit Logs----------

# View Audit Logs
@app.route("/audit-logs", methods=["GET"])
@login_required
@admin_only
def audit_logs():
    logs = getprocess("""
        SELECT 
            a.log_id,
            a.user_id,
            u.username,
            a.action,
            a.action_date,
            a.details
        FROM audit_log a
        LEFT JOIN user_account u ON u.user_id = a.user_id
        ORDER BY a.action_date DESC
        LIMIT 500
    """)
    return render_template("audit_logs.html", logs=logs)


#----------API Endpoints for Users----------

@app.route('/api/users', methods=['GET', 'POST'])
def api_users():
    if request.method == 'GET':
        users_list = getprocess("SELECT user_id, username, role, church_id FROM user_account")
        return jsonify(users_list)

    data = request.get_json() or {}
    required = ['username', 'password', 'role']
    if not all(k in data and data[k] for k in required):
        return jsonify({'success': False, 'error': 'Missing required fields'}), 400

    # Check if username exists
    existing = getrecord("user_account", username=data['username'])
    if existing:
        return jsonify({'success': False, 'error': 'Username already exists'}), 400

    hashed_pwd = hash_password(data['password'])
    new_id = addrecord(
        'user_account',
        username=data['username'],
        password=hashed_pwd,
        role=data['role'],
        church_id=data.get('church_id')
    )

    if new_id == 0:
        return jsonify({'success': False}), 500

    log_audit(1, 'CREATE_USER', f"Created user: {data['username']}")
    rec = getrecord('user_account', user_id=new_id)
    return jsonify({'success': True, 'user': rec[0] if rec else None})


@app.route('/api/users/<int:uid>', methods=['PUT', 'DELETE'])
def api_user(uid):
    if request.method == 'PUT':
        data = request.get_json() or {}
        update_fields = {"user_id": uid}

        if 'username' in data:
            update_fields['username'] = data['username']
        if 'password' in data and data['password']:
            update_fields['password'] = hash_password(data['password'])
        if 'role' in data:
            update_fields['role'] = data['role']
        if 'church_id' in data:
            update_fields['church_id'] = data['church_id']

        updaterecord('user_account', **update_fields)
        log_audit(1, 'UPDATE_USER', f"Updated user ID: {uid}")

        rec = getrecord('user_account', user_id=uid)
        return jsonify({'success': True, 'user': rec[0] if rec else None})

    # DELETE
    user = getrecord('user_account', user_id=uid)
    username = user[0]['username'] if user else "Unknown"
    deleterecord('user_account', user_id=uid)
    log_audit(1, 'DELETE_USER', f"Deleted user: {username}")

    return jsonify({'success': True})


@app.route('/api/audit-logs', methods=['GET'])
def api_audit_logs():
    logs = getprocess("""
        SELECT 
            a.log_id,
            a.user_id,
            u.username,
            a.action,
            a.action_date,
            a.details
        FROM audit_log a
        LEFT JOIN user_account u ON u.user_id = a.user_id
        ORDER BY a.action_date DESC
        LIMIT 500
    """)
    return jsonify(logs)


# ---------- Reports API Endpoints ----------

@app.route('/api/donation-stats', methods=['GET'])
def api_donation_stats():
    """Get donation statistics (total, average, count)"""

    church_id = request.args.get('church_id')
    start_date = request.args.get('start_date')
    end_date = request.args.get('end_date')

    query = """
        SELECT 
            COUNT(*) as total_donations,
            COALESCE(SUM(amount), 0) as total_amount,
            COALESCE(AVG(amount), 0) as average_amount
        FROM donation
        WHERE 1=1
    """

    params = []

    if church_id:
        query += " AND church_id = ?"
        params.append(church_id)

    if start_date:
        query += " AND DATE(date) >= ?"
        params.append(start_date)

    if end_date:
        query += " AND DATE(date) <= ?"
        params.append(end_date)

    stats = getprocess(query, params)

    if stats:
        print(stats[0])
        return jsonify(stats[0])

    return jsonify({
        "total_donations": 0,
        "total_amount": 0,
        "average_amount": 0
    })

@app.route('/api/donation-trend', methods=['GET'])
def api_donation_trend():
    """Get donation trends by period (daily, weekly, monthly)"""

    period = request.args.get('period', 'daily')
    church_id = request.args.get('church_id')
    start_date = request.args.get('start_date')
    end_date = request.args.get('end_date')

    # Grouping logic
    if period == 'monthly':
        group_field = "strftime('%Y-%m', d.date)"
    elif period == 'weekly':
        group_field = "strftime('%Y-%W', d.date)"
    else:
        group_field = "strftime('%Y-%m-%d', d.date)"

    query = f"""
        SELECT 
            {group_field} as period,
            SUM(d.amount) as total_amount
        FROM donation d
        WHERE 1=1
    """

    params = []

    # Church filter
    if church_id:
        query += " AND d.church_id = ?"
        params.append(church_id)

    # Date range filter 
    if start_date:
        query += " AND DATE(d.date) >= ?"
        params.append(start_date)

    if end_date:
        query += " AND DATE(d.date) <= ?"
        params.append(end_date)

    query += f"""
        GROUP BY {group_field}
        ORDER BY period ASC
    """

    data = getprocess(query, params)

    labels = [row['period'] for row in data]
    amounts = [float(row['total_amount']) for row in data]
    print(labels)
    print(amounts)
    return jsonify({
        "labels": labels,
        "amounts": amounts
    })

@app.route('/api/top-donors', methods=['GET'])
def api_top_donors():
    """Get top donors with highest total donation amounts"""

    church_id = request.args.get('church_id')
    start_date = request.args.get('start_date')
    end_date = request.args.get('end_date')

    query = """
        SELECT 
            p.parishioner_id,
            COALESCE(p.first_name || ' ' || p.last_name, 'Unknown Donor') as parishioner_name,
            c.church_name,
            SUM(d.amount) as total_donated
        FROM donation d
        LEFT JOIN parishioner p ON p.parishioner_id = d.parishioner_id
        LEFT JOIN church c ON c.church_id = d.church_id
        WHERE 1=1
    """

    params = []

    # Church filter
    if church_id:
        query += " AND d.church_id = ?"
        params.append(church_id)

    # Date range filter (IMPORTANT ADDITION)
    if start_date:
        query += " AND DATE(d.date) >= ?"
        params.append(start_date)

    if end_date:
        query += " AND DATE(d.date) <= ?"
        params.append(end_date)

    query += """
        GROUP BY d.parishioner_id, d.church_id
        ORDER BY SUM(d.amount) DESC
        LIMIT 10
    """

    donors = getprocess(query, params)

    return jsonify(donors)

@app.route('/api/donations-filtered', methods=['GET'])
def api_donations_filtered():

    church_id = request.args.get('church_id')
    start_date = request.args.get('start_date')
    end_date = request.args.get('end_date')

    query = """
        SELECT 
            d.donation_id,
            COALESCE(p.first_name || ' ' || p.last_name, 'Unknown') AS parishioner_name,
            c.church_name,
            d.amount,
            d.donation_type,
            d.payment_method,
            d.date
        FROM donation d
        LEFT JOIN parishioner p ON p.parishioner_id = d.parishioner_id
        LEFT JOIN church c ON c.church_id = d.church_id
        WHERE 1=1
    """

    params = []

    if church_id:
        query += " AND d.church_id = ?"
        params.append(church_id)

    if start_date:
        query += " AND DATE(d.date) >= ?"
        params.append(start_date)

    if end_date:
        query += " AND DATE(d.date) <= ?"
        params.append(end_date)

    query += " ORDER BY d.date DESC"

    data = getprocess(query, params)

    return jsonify(data)


@app.route('/api/donation-types', methods=['GET'])
def api_donation_types():

    church_id = request.args.get('church_id')
    start_date = request.args.get('start_date')
    end_date = request.args.get('end_date')

    query = """
        SELECT 
            d.donation_type,
            COUNT(*) as total_count,
            SUM(d.amount) as total_amount
        FROM donation d
        WHERE 1=1
    """

    params = []

    if church_id:
        query += " AND d.church_id = ?"
        params.append(church_id)

    if start_date:
        query += " AND DATE(d.date) >= ?"
        params.append(start_date)

    if end_date:
        query += " AND DATE(d.date) <= ?"
        params.append(end_date)

    query += """
        GROUP BY d.donation_type
        ORDER BY total_amount DESC
    """

    data = getprocess(query, params)

    return jsonify(data)


# ── Palette ────────────────────────────────────────────────────────────────────
RED         = colors.HexColor("#7B1C1C")
RED_BG      = colors.HexColor("#F9F0F0")
GREY_DARK   = colors.HexColor("#444444")
GREY_MID    = colors.HexColor("#888888")
GREY_LIGHT  = colors.HexColor("#F5F5F5")
GREY_BORDER = colors.HexColor("#DDDDDD")
WHITE       = colors.white
BLACK       = colors.HexColor("#1A1A1A")
 
FULL_WIDTH  = 732   # 792pt page - 30pt margins each side
COL3        = FULL_WIDTH / 3
 

# ── Page header/footer drawn on every page ────────────────────────────────────
def _draw_page_chrome(canvas, doc):
    canvas.saveState()
    w, h = landscape(letter)
 
    # Top red banner
    canvas.setFillColor(RED)
    canvas.rect(0, h - 48, w, 48, fill=1, stroke=0)
    canvas.setFillColor(WHITE)
    canvas.setFont("Helvetica-Bold", 20)
    canvas.drawString(30, h - 32, "Donation Report")
    canvas.setFont("Helvetica", 9)
    canvas.setFillColor(colors.HexColor("#FFCCCC"))
    canvas.drawString(30, h - 44, "Parish Financial Overview")
 
    # Footer
    canvas.setStrokeColor(GREY_BORDER)
    canvas.setLineWidth(0.5)
    canvas.line(30, 24, w - 30, 24)
    canvas.setFont("Helvetica", 8)
    canvas.setFillColor(GREY_MID)
    canvas.drawString(30, 12, "Confidential – For internal use only")
    canvas.drawRightString(w - 30, 12, f"Page {doc.page}")
 
    canvas.restoreState()

@app.route("/api/reports/donations/pdf", methods=["GET"])
@login_required
def export_donations_pdf():
 
    church_id  = request.args.get("church_id")
    start_date = request.args.get("start_date")
    end_date   = request.args.get("end_date")
 
    # ---------- MAIN QUERY ----------
    query = """
        SELECT 
            d.donation_id,
            COALESCE(p.first_name || ' ' || p.last_name, 'Unknown') AS parishioner_name,
            c.church_name,
            d.amount,
            d.donation_type,
            d.payment_method,
            d.date
        FROM donation d
        LEFT JOIN parishioner p ON p.parishioner_id = d.parishioner_id
        LEFT JOIN church c ON c.church_id = d.church_id
        WHERE 1=1
    """
    params = []
    if church_id:
        query += " AND d.church_id = ?"
        params.append(church_id)
    if start_date:
        query += " AND DATE(d.date) >= ?"
        params.append(start_date)
    if end_date:
        query += " AND DATE(d.date) <= ?"
        params.append(end_date)
    query += " ORDER BY d.date DESC"
 
    data = getprocess(query, params)
 
    # ---------- SUMMARY QUERY ----------
    summary = getprocess(f"""
        SELECT 
            COUNT(*) as total_count,
            COALESCE(SUM(amount), 0) as total_amount,
            COALESCE(AVG(amount), 0) as avg_amount
        FROM donation d
        WHERE 1=1
        {"AND d.church_id = ?" if church_id else ""}
    """, [church_id] if church_id else [])[0]
 
    # ---------- TOP DONORS ----------
    top_donors = getprocess("""
        SELECT 
            COALESCE(p.first_name || ' ' || p.last_name, 'Unknown') AS name,
            SUM(d.amount) as total
        FROM donation d
        LEFT JOIN parishioner p ON p.parishioner_id = d.parishioner_id
        WHERE 1=1
        """ + (" AND d.church_id = ?" if church_id else "") + """
        GROUP BY d.parishioner_id
        ORDER BY total DESC
        LIMIT 5
    """, [church_id] if church_id else [])
 
    # ---------- PDF SETUP ----------
    buffer = BytesIO()
    doc = SimpleDocTemplate(
        buffer,
        pagesize=landscape(letter),
        rightMargin=30, leftMargin=30,
        topMargin=68,   bottomMargin=40,  # extra top margin for red banner
    )
    elements = []
 
    church_name = data[0]["church_name"] if church_id and data else "All Churches"
 
    # ── Paragraph style helpers ────────────────────────────────────────────────
    def ps(name, size, font="Helvetica", color=BLACK, align=TA_LEFT, **kw):
        return ParagraphStyle(name, fontSize=size, fontName=font,
                              textColor=color, alignment=align, **kw)
 
    def th(text, align=TA_LEFT):
        return Paragraph(text, ps("th", 8, "Helvetica-Bold", WHITE, align))
 
    def td(text, align=TA_LEFT, bold=False, color=BLACK):
        return Paragraph(str(text), ps("td", 8,
            "Helvetica-Bold" if bold else "Helvetica", color, align))
 
    def section_label(text):
        return Paragraph(text, ps("sec", 10, "Helvetica-Bold", RED, spaceAfter=5))
 
    shared_body_style = [
        ("TOPPADDING",    (0, 0), (-1, -1), 6),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 6),
        ("LEFTPADDING",   (0, 0), (-1, -1), 10),
        ("RIGHTPADDING",  (0, 0), (-1, -1), 10),
        ("LINEBELOW",     (0, 0), (-1, -1), 0.3, GREY_BORDER),
        ("ROWBACKGROUNDS",(0, 1), (-1, -1), [WHITE, GREY_LIGHT]),
        ("VALIGN",        (0, 0), (-1, -1), "MIDDLE"),
        ("BACKGROUND",    (0, 0), (-1,  0), RED),
    ]
 
    # ── FILTER BAR ─────────────────────────────────────────────────────────────
    filter_table = Table(
        [
            [Paragraph("CHURCH",     ps("fl", 7, "Helvetica-Bold", GREY_MID)),
             Paragraph("START DATE", ps("fl", 7, "Helvetica-Bold", GREY_MID)),
             Paragraph("END DATE",   ps("fl", 7, "Helvetica-Bold", GREY_MID))],
            [Paragraph(church_name,           ps("fv", 11, "Helvetica-Bold", RED)),
             Paragraph(start_date or "—",     ps("fv", 11, "Helvetica-Bold", BLACK)),
             Paragraph(end_date   or "—",     ps("fv", 11, "Helvetica-Bold", BLACK))],
        ],
        colWidths=[COL3, COL3, COL3]
    )
    filter_table.setStyle(TableStyle([
        ("BACKGROUND",    (0, 0), (-1, -1), GREY_LIGHT),
        ("BACKGROUND",    (0, 0), (0,  -1), RED_BG),
        ("BOX",           (0, 0), (-1, -1), 0.5, GREY_BORDER),
        ("LINEBEFORE",    (1, 0), (-1, -1), 0.5, GREY_BORDER),
        ("TOPPADDING",    (0, 0), (-1, -1), 7),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 7),
        ("LEFTPADDING",   (0, 0), (-1, -1), 12),
        ("RIGHTPADDING",  (0, 0), (-1, -1), 12),
        ("VALIGN",        (0, 0), (-1, -1), "MIDDLE"),
    ]))
    elements.append(filter_table)
    elements.append(Spacer(1, 18))
 
    # ── SUMMARY CARDS ──────────────────────────────────────────────────────────
    card_w = COL3 - 6
 
    def summary_card(label, value, highlight=False):
        t = Table(
            [[Paragraph(label, ps("cl", 7, "Helvetica-Bold", RED if highlight else GREY_MID))],
             [Paragraph(value,  ps("cv", 15, "Helvetica-Bold", RED if highlight else BLACK))]],
            colWidths=[card_w - 24]
        )
        t.setStyle(TableStyle([
            ("TOPPADDING",    (0,0), (-1,-1), 4),
            ("BOTTOMPADDING", (0,0), (-1,-1), 4),
        ]))
        outer = Table([[t]], colWidths=[card_w])
        outer.setStyle(TableStyle([
            ("BACKGROUND",    (0,0), (-1,-1), RED_BG if highlight else GREY_LIGHT),
            ("BOX",           (0,0), (-1,-1), 1 if highlight else 0.5,
                              RED if highlight else GREY_BORDER),
            ("LEFTPADDING",   (0,0), (-1,-1), 12),
            ("RIGHTPADDING",  (0,0), (-1,-1), 12),
            ("TOPPADDING",    (0,0), (-1,-1), 8),
            ("BOTTOMPADDING", (0,0), (-1,-1), 8),
        ]))
        return outer
 
    cards = Table([[
        summary_card("TOTAL DONATIONS",  str(summary["total_count"])),
        summary_card("TOTAL AMOUNT",     f"P{float(summary['total_amount']):,.2f}", highlight=True),
        summary_card("AVERAGE DONATION", f"P{float(summary['avg_amount']):,.2f}"),
    ]], colWidths=[card_w + 6] * 3, hAlign="LEFT")
    cards.setStyle(TableStyle([
        ("LEFTPADDING",  (0,0), (-1,-1), 3),
        ("RIGHTPADDING", (0,0), (-1,-1), 3),
    ]))
    elements.append(cards)
    elements.append(Spacer(1, 20))
 
    # ── TOP DONORS ─────────────────────────────────────────────────────────────
    elements.append(section_label("TOP DONORS"))
    TOP_COLS = [36, FULL_WIDTH - 36 - 150, 150]
 
    top_rows = [[th("#", TA_CENTER), th("Name"), th("Total Donated", TA_RIGHT)]]
    for i, d in enumerate(top_donors):
        top_rows.append([
            td(str(i + 1), TA_CENTER, color=GREY_MID),
            td(d["name"]),
            td(f"P{float(d['total']):,.2f}", TA_RIGHT, bold=True, color=RED),
        ])
 
    top_table = Table(top_rows, colWidths=TOP_COLS)
    top_table.setStyle(TableStyle(shared_body_style))
    elements.append(top_table)
    elements.append(Spacer(1, 20))
 
    # ── DONATION RECORDS ───────────────────────────────────────────────────────
    # ID  | Parishioner | Church | Amount | Type | Payment | Date  → sum = 732
    # 40  |     175     |  145   |   90   |  100 |   100   |  82
    elements.append(section_label("DONATION RECORDS"))
    MAIN_COLS = [40, 175, 145, 90, 100, 100, 82]
 
    main_rows = [[
        th("ID", TA_CENTER), th("Parishioner"), th("Church"),
        th("Amount", TA_RIGHT), th("Type", TA_CENTER),
        th("Payment", TA_CENTER), th("Date", TA_CENTER),
    ]]
    for row in data:
        main_rows.append([
            td(row["donation_id"],       TA_CENTER, color=GREY_MID),
            td(row["parishioner_name"]),
            td(row["church_name"],       color=GREY_DARK),
            td(f"P{float(row['amount']):,.2f}", TA_RIGHT, bold=True, color=RED),
            td(row["donation_type"],     TA_CENTER),
            td(row["payment_method"],    TA_CENTER),
            td(str(row["date"]),         TA_CENTER, color=GREY_MID),
        ])
 
    main_table = Table(main_rows, colWidths=MAIN_COLS, repeatRows=1)
    main_table.setStyle(TableStyle(shared_body_style))
    elements.append(main_table)
 
    # ---------- BUILD ----------
    doc.build(elements, onFirstPage=_draw_page_chrome, onLaterPages=_draw_page_chrome)
    buffer.seek(0)
 
    return send_file(
        buffer,
        as_attachment=True,
        download_name="donation_report.pdf",
        mimetype="application/pdf",
    )
 

'''
#THIS IS FOR SEARCHING
@app.route("/search_donations", methods=["POST"])
def search_donations_route():
    keyword = request.json.get("keyword", "")
    results = search_donations(keyword)
    return jsonify(results)
'''






if __name__ == "__main__":
    app.run(debug=True)
