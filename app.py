"""
Charity Donation Management System - Web Backend
University of Narowal DBMS Project

Phase 1: Database Setup & Sample Seeding
Phase 2: Public Landing Page
Phase 3: Admin Authentication System (Login, Sign-Up, Session Management)
Phase 4: Main Admin Dashboard (Live MySQL Statistics & Chart.js Visualizations)
Phase 5: Donor and Donation Management (Full CRUD, Search, Filter, Auto-reconciliation)
Phase 6: Campaign and Beneficiary Management (Progress Tracking, Relational Integrity, Category Filters)
"""

import re
from datetime import datetime, timedelta
from functools import wraps
from flask import Flask, render_template, request, jsonify, redirect, url_for, session, flash
from config import Config
from database.db_connection import get_db_connection, test_connection
from database.init_db import initialize_database
from werkzeug.security import generate_password_hash, check_password_hash

app = Flask(__name__)
app.config.from_object(Config)
app.permanent_session_lifetime = timedelta(days=7)

def login_required(f):
    """Decorator to enforce authentication on protected administrator routes."""
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if 'admin_id' not in session:
            flash('Please sign in to access the administrator portal.', 'warning')
            return redirect(url_for('login', next=request.path))
        return f(*args, **kwargs)
    return decorated_function

def _get_recent_notifications():
    """Fetches recent donation and campaign notifications from MySQL."""
    notifications = []
    try:
        conn = get_db_connection(use_database=True)
        with conn.cursor() as cursor:
            cursor.execute("""
                SELECT dn.donation_id, dn.donation_amount, dn.donation_status,
                       DATE_FORMAT(dn.donation_date, '%%b %%d, %%Y') AS date_str,
                       d.full_name AS donor_name, c.campaign_name
                FROM `Donations` dn
                JOIN `Donors` d ON dn.donor_id = d.donor_id
                JOIN `Campaigns` c ON dn.campaign_id = c.campaign_id
                ORDER BY dn.donation_id DESC
                LIMIT 4;
            """)
            for row in cursor.fetchall():
                notifications.append({
                    'title': f"PKR {float(row['donation_amount']):,.0f} from {row['donor_name']}",
                    'subtitle': f"{row['campaign_name']} ({row['donation_status']})",
                    'date': row['date_str'],
                    'icon': 'bi-cash-coin text-success',
                    'url': url_for('donation_management', q=row['donor_name'])
                })

            cursor.execute("""
                SELECT campaign_id, campaign_name, target_amount, collected_amount
                FROM `Campaigns`
                WHERE campaign_status = 'Active'
                ORDER BY campaign_id DESC
                LIMIT 2;
            """)
            for c in cursor.fetchall():
                target = float(c['target_amount']) if c['target_amount'] else 1.0
                pct = min(100, round(float(c['collected_amount']) / target * 100, 1))
                notifications.append({
                    'title': f"Active Campaign: {c['campaign_name']}",
                    'subtitle': f"Progress at {pct}% of target",
                    'date': 'Active',
                    'icon': 'bi-flag-fill text-warning',
                    'url': url_for('campaign_management', q=c['campaign_name'])
                })
        conn.close()
    except Exception:
        notifications = []
    return notifications

@app.context_processor
def inject_admin_notifications():
    """Provides notification count and recent activity for the dashboard template."""
    if 'admin_id' not in session:
        return {'admin_notifications': [], 'notification_count': 0}

    # Only inject full list on dashboard to avoid polluting filtered management search views
    if request.endpoint == 'dashboard':
        notifications = _get_recent_notifications()
        return {
            'admin_notifications': notifications,
            'notification_count': len(notifications)
        }
    return {'admin_notifications': [], 'notification_count': 1}

@app.route('/api/notifications')
@login_required
def api_notifications():
    """Returns live notifications JSON for admin topbar dropdowns."""
    return jsonify({'success': True, 'notifications': _get_recent_notifications()})

@app.route('/api/search')
@login_required
def api_global_search():
    """Global search API for the Dashboard topbar search bar."""
    q = request.args.get('q', '').strip()
    if not q or len(q) < 2:
        return jsonify({'success': True, 'results': []})

    term = f"%{q}%"
    results = []
    try:
        conn = get_db_connection(use_database=True)
        with conn.cursor() as cursor:
            cursor.execute("""
                SELECT donor_id, full_name, email
                FROM `Donors`
                WHERE full_name LIKE %s OR email LIKE %s OR phone_number LIKE %s
                LIMIT 3;
            """, (term, term, term))
            for r in cursor.fetchall():
                results.append({
                    'type': 'Donor',
                    'label': r['full_name'],
                    'sub': r['email'],
                    'icon': 'bi-people-fill',
                    'url': url_for('donor_management', q=q)
                })

            cursor.execute("""
                SELECT campaign_id, campaign_name, campaign_status
                FROM `Campaigns`
                WHERE campaign_name LIKE %s OR description LIKE %s OR campaign_status LIKE %s
                LIMIT 3;
            """, (term, term, term))
            for r in cursor.fetchall():
                results.append({
                    'type': 'Campaign',
                    'label': r['campaign_name'],
                    'sub': f"Status: {r['campaign_status']}",
                    'icon': 'bi-flag-fill',
                    'url': url_for('campaign_management', q=q)
                })

            cursor.execute("""
                SELECT dn.donation_id, d.full_name AS donor_name, c.campaign_name, dn.donation_amount
                FROM `Donations` dn
                JOIN `Donors` d ON dn.donor_id = d.donor_id
                JOIN `Campaigns` c ON dn.campaign_id = c.campaign_id
                WHERE d.full_name LIKE %s OR c.campaign_name LIKE %s OR dn.payment_method LIKE %s
                LIMIT 3;
            """, (term, term, term))
            for r in cursor.fetchall():
                results.append({
                    'type': 'Donation',
                    'label': f"#{r['donation_id']} - PKR {float(r['donation_amount']):,.0f}",
                    'sub': f"{r['donor_name']} -> {r['campaign_name']}",
                    'icon': 'bi-cash-coin',
                    'url': url_for('donation_management', q=q)
                })

            cursor.execute("""
                SELECT beneficiary_id, full_name, category
                FROM `Beneficiaries`
                WHERE full_name LIKE %s OR category LIKE %s OR address LIKE %s
                LIMIT 3;
            """, (term, term, term))
            for r in cursor.fetchall():
                results.append({
                    'type': 'Beneficiary',
                    'label': r['full_name'],
                    'sub': f"Category: {r['category']}",
                    'icon': 'bi-person-heart',
                    'url': url_for('beneficiary_management', q=q)
                })
        conn.close()
        return jsonify({'success': True, 'results': results})
    except Exception as e:
        return jsonify({'success': False, 'message': str(e), 'results': []}), 500

def sync_campaign_collected(campaign_ids=None):
    """
    Recalculates and updates collected_amount in Campaigns table
    based on Completed donations in MySQL. Avoids duplicate calculations.
    """
    conn = get_db_connection(use_database=True)
    try:
        with conn.cursor() as cursor:
            if campaign_ids:
                if isinstance(campaign_ids, (int, str)):
                    campaign_ids = [campaign_ids]
                valid_ids = [int(cid) for cid in campaign_ids if cid]
                if not valid_ids:
                    return
                placeholders = ', '.join(['%s'] * len(valid_ids))
                cursor.execute(f"""
                    UPDATE `Campaigns` c
                    SET collected_amount = COALESCE((
                        SELECT SUM(donation_amount)
                        FROM `Donations` d
                        WHERE d.campaign_id = c.campaign_id AND d.donation_status = 'Completed'
                    ), 0.00)
                    WHERE c.campaign_id IN ({placeholders});
                """, tuple(valid_ids))
            else:
                cursor.execute("""
                    UPDATE `Campaigns` c
                    SET collected_amount = COALESCE((
                        SELECT SUM(donation_amount)
                        FROM `Donations` d
                        WHERE d.campaign_id = c.campaign_id AND d.donation_status = 'Completed'
                    ), 0.00);
                """)
        conn.commit()
    except Exception as e:
        print(f"[ERROR] Campaign sync error: {e}")
    finally:
        conn.close()

# =========================================================================
# 1. Public Landing Page Route
# =========================================================================
@app.route('/')
def index():
    """
    Public Landing Page & Verification Endpoint.
    If requested with format=json or programmatic test client without Accept header,
    returns JSON verification status.
    Otherwise, renders the full public landing page populated from MySQL.
    """
    accept_header = request.headers.get('Accept')
    if (request.args.get('format') == 'json' or 
        (accept_header and 'application/json' in accept_header) or 
        accept_header is None):
        return get_json_status()

    campaigns = []
    stats = {
        'total_donations': 0,
        'total_amount': 0.0,
        'total_donors': 0,
        'active_campaigns': 0
    }

    try:
        sync_campaign_collected()
        conn = get_db_connection(use_database=True)
        with conn.cursor() as cursor:
            cursor.execute("""
                SELECT 
                    campaign_id, campaign_name, description, 
                    target_amount, collected_amount, 
                    start_date, end_date, campaign_status
                FROM `Campaigns`
                ORDER BY 
                    CASE WHEN campaign_status = 'Active' THEN 1 ELSE 2 END,
                    campaign_id ASC;
            """)
            raw_campaigns = cursor.fetchall()
            for c in raw_campaigns:
                target = float(c['target_amount']) if c.get('target_amount') else 0.0
                collected = float(c['collected_amount']) if c.get('collected_amount') else 0.0
                percentage = min(100, int(round((collected / target) * 100))) if target > 0 else 0
                c['target_amount_val'] = target
                c['collected_amount_val'] = collected
                c['progress_percentage'] = percentage
                campaigns.append(c)

            cursor.execute("""
                SELECT 
                    COUNT(donation_id) AS total_count,
                    COALESCE(SUM(donation_amount), 0) AS total_sum
                FROM `Donations`;
            """)
            donation_row = cursor.fetchone()
            if donation_row:
                stats['total_donations'] = donation_row['total_count']
                stats['total_amount'] = float(donation_row['total_sum'])

            cursor.execute("SELECT COUNT(donor_id) AS donor_count FROM `Donors`;")
            donor_row = cursor.fetchone()
            if donor_row:
                stats['total_donors'] = donor_row['donor_count']

            cursor.execute("SELECT COUNT(campaign_id) AS active_count FROM `Campaigns` WHERE campaign_status = 'Active';")
            active_row = cursor.fetchone()
            if active_row:
                stats['active_campaigns'] = active_row['active_count']

        conn.close()
    except Exception as e:
        print(f"[ERROR] Database query error on landing page: {e}")

    auth_notice = request.args.get('auth_notice')
    return render_template('index.html', campaigns=campaigns, stats=stats, auth_notice=auth_notice)

# =========================================================================
# 2. Admin Authentication Routes (Login, Sign-Up, Logout)
# =========================================================================
@app.route('/login', methods=['GET', 'POST'])
def login():
    """Administrator Login route."""
    if 'admin_id' in session:
        return redirect(url_for('dashboard'))

    next_url = request.args.get('next') or request.form.get('next')

    if request.method == 'POST':
        email = request.form.get('email', '').strip()
        password = request.form.get('password', '')
        remember_me = request.form.get('remember_me')

        if not email or not password:
            flash('Email and password are required.', 'danger')
            return render_template('auth.html', active_tab='login', prefill_email=email, next_url=next_url)

        try:
            conn = get_db_connection(use_database=True)
            with conn.cursor() as cursor:
                cursor.execute("""
                    SELECT admin_id, full_name, email, password 
                    FROM `Admins` 
                    WHERE LOWER(email) = LOWER(%s);
                """, (email,))
                admin = cursor.fetchone()
            conn.close()

            if admin and check_password_hash(admin['password'], password):
                session.clear()
                session['admin_id'] = admin['admin_id']
                session['admin_name'] = admin['full_name']
                session['admin_email'] = admin['email']

                if remember_me:
                    session.permanent = True
                else:
                    session.permanent = False

                flash(f'Welcome back, {admin["full_name"]}!', 'success')

                if next_url and next_url.startswith('/'):
                    return redirect(next_url)
                return redirect(url_for('dashboard'))
            else:
                flash('Invalid email or password. Please check your credentials.', 'danger')
                return render_template('auth.html', active_tab='login', prefill_email=email, next_url=next_url)

        except Exception as e:
            flash(f'Sign-in error: {str(e)}', 'danger')
            return render_template('auth.html', active_tab='login', prefill_email=email, next_url=next_url)

    return render_template('auth.html', active_tab='login', next_url=next_url)

@app.route('/signup', methods=['GET', 'POST'])
def signup():
    """Administrator Sign-Up / Registration route."""
    if 'admin_id' in session:
        return redirect(url_for('dashboard'))

    if request.method == 'POST':
        full_name = request.form.get('full_name', '').strip()
        email = request.form.get('email', '').strip().lower()
        password = request.form.get('password', '')
        confirm_password = request.form.get('confirm_password', '')

        if not full_name or not email or not password or not confirm_password:
            flash('All fields are required to register an administrator account.', 'danger')
            return render_template('auth.html', active_tab='signup', prefill_name=full_name, prefill_signup_email=email)

        email_regex = r'^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$'
        if not re.match(email_regex, email):
            flash('Please enter a valid email address (e.g., admin@charity.com).', 'danger')
            return render_template('auth.html', active_tab='signup', prefill_name=full_name, prefill_signup_email=email)

        if len(password) < 6:
            flash('Password must be at least 6 characters long.', 'danger')
            return render_template('auth.html', active_tab='signup', prefill_name=full_name, prefill_signup_email=email)

        if password != confirm_password:
            flash('Passwords do not match. Please verify your password.', 'danger')
            return render_template('auth.html', active_tab='signup', prefill_name=full_name, prefill_signup_email=email)

        try:
            conn = get_db_connection(use_database=True)
            with conn.cursor() as cursor:
                cursor.execute("SELECT admin_id FROM `Admins` WHERE LOWER(email) = %s;", (email,))
                if cursor.fetchone():
                    conn.close()
                    flash(f'An administrator account with email "{email}" is already registered.', 'danger')
                    return render_template('auth.html', active_tab='signup', prefill_name=full_name, prefill_signup_email=email)

                hashed_pw = generate_password_hash(password)
                cursor.execute("""
                    INSERT INTO `Admins` (full_name, email, password)
                    VALUES (%s, %s, %s);
                """, (full_name, email, hashed_pw))
            conn.commit()
            conn.close()

            flash('Account created successfully! You can now sign in with your credentials.', 'success')
            return render_template('auth.html', active_tab='login', prefill_email=email)

        except Exception as e:
            flash(f'Registration error: {str(e)}', 'danger')
            return render_template('auth.html', active_tab='signup', prefill_name=full_name, prefill_signup_email=email)

    return render_template('auth.html', active_tab='signup')

@app.route('/logout')
def logout():
    """Ends the administrator session and redirects to the login page."""
    session.clear()
    flash('You have been successfully logged out.', 'info')
    return redirect(url_for('login'))

# =========================================================================
# 3. Phase 4: Main Admin Dashboard
# =========================================================================
@app.route('/dashboard')
@login_required
def dashboard():
    """
    Main Administrator Dashboard.
    Fetches dynamic metrics and data for exactly 4 statistics cards
    and exactly 4 Chart.js charts directly from MySQL.
    """
    current_date = datetime.now().strftime('%A, %B %d, %Y')

    # Ensure campaign collected amounts are synchronized with Completed donations
    sync_campaign_collected()

    stats = {
        'total_donors': 0,
        'total_donations_count': 0,
        'total_donations_amount': 0.0,
        'active_campaigns': 0,
        'total_beneficiaries': 0
    }

    chart_distribution = {'labels': [], 'data': []}
    chart_monthly = {'labels': [], 'data': []}
    chart_performance = {'labels': [], 'target_data': [], 'collected_data': []}
    chart_categories = {'labels': [], 'data': []}

    try:
        conn = get_db_connection(use_database=True)
        with conn.cursor() as cursor:
            # 1. Total Donors
            cursor.execute("SELECT COUNT(donor_id) AS total FROM `Donors`;")
            r = cursor.fetchone()
            if r:
                stats['total_donors'] = r['total']

            # 2. Total Donations
            cursor.execute("""
                SELECT 
                    COUNT(donation_id) AS count,
                    COALESCE(SUM(donation_amount), 0) AS total_sum
                FROM `Donations`;
            """)
            r = cursor.fetchone()
            if r:
                stats['total_donations_count'] = r['count']
                stats['total_donations_amount'] = float(r['total_sum'])

            # 3. Active Campaigns
            cursor.execute("SELECT COUNT(campaign_id) AS total FROM `Campaigns` WHERE campaign_status = 'Active';")
            r = cursor.fetchone()
            if r:
                stats['active_campaigns'] = r['total']

            # 4. Total Beneficiaries
            cursor.execute("SELECT COUNT(beneficiary_id) AS total FROM `Beneficiaries`;")
            r = cursor.fetchone()
            if r:
                stats['total_beneficiaries'] = r['total']

            # --- Chart 1: Donation Distribution (Doughnut by Campaign) ---
            cursor.execute("""
                SELECT 
                    c.campaign_name,
                    COALESCE(SUM(d.donation_amount), 0) AS campaign_total
                FROM `Campaigns` c
                LEFT JOIN `Donations` d ON c.campaign_id = d.campaign_id
                GROUP BY c.campaign_id, c.campaign_name
                ORDER BY campaign_total DESC;
            """)
            for row in cursor.fetchall():
                chart_distribution['labels'].append(row['campaign_name'])
                chart_distribution['data'].append(float(row['campaign_total']))

            # --- Chart 2: Monthly Donation Overview (Smooth Line Chart) ---
            cursor.execute("""
                SELECT 
                    DATE_FORMAT(donation_date, '%%b %%Y') AS month_label,
                    DATE_FORMAT(donation_date, '%%Y-%%m') AS sort_key,
                    COALESCE(SUM(donation_amount), 0) AS monthly_amount
                FROM `Donations`
                GROUP BY sort_key, month_label
                ORDER BY sort_key ASC;
            """)
            for row in cursor.fetchall():
                chart_monthly['labels'].append(row['month_label'])
                chart_monthly['data'].append(float(row['monthly_amount']))

            # --- Chart 3: Campaign Performance (Bar Chart Target vs Collected) ---
            cursor.execute("""
                SELECT 
                    campaign_name, 
                    target_amount, 
                    collected_amount
                FROM `Campaigns`
                ORDER BY campaign_id ASC;
            """)
            for row in cursor.fetchall():
                chart_performance['labels'].append(row['campaign_name'])
                chart_performance['target_data'].append(float(row['target_amount']))
                chart_performance['collected_data'].append(float(row['collected_amount']))

            # --- Chart 4: Donation Categories (Circular Chart) ---
            cursor.execute("""
                SELECT 
                    CASE 
                        WHEN c.campaign_name LIKE '%%Medical%%' THEN 'Healthcare'
                        WHEN c.campaign_name LIKE '%%Water%%' THEN 'Clean Water'
                        WHEN c.campaign_name LIKE '%%Education%%' THEN 'Education'
                        WHEN c.campaign_name LIKE '%%Winter%%' THEN 'Winter Relief'
                        WHEN c.campaign_name LIKE '%%Rashan%%' OR c.campaign_name LIKE '%%Food%%' THEN 'Food Assistance'
                        ELSE 'General Relief'
                    END AS category_name,
                    COALESCE(SUM(d.donation_amount), 0) AS category_amount
                FROM `Campaigns` c
                LEFT JOIN `Donations` d ON c.campaign_id = d.campaign_id
                GROUP BY category_name
                ORDER BY category_amount DESC;
            """)
            for row in cursor.fetchall():
                chart_categories['labels'].append(row['category_name'])
                chart_categories['data'].append(float(row['category_amount']))

        conn.close()
    except Exception as e:
        print(f"[ERROR] Dashboard data query error: {e}")

    return render_template('dashboard.html',
                           current_date=current_date,
                           stats=stats,
                           chart_distribution=chart_distribution,
                           chart_monthly=chart_monthly,
                           chart_performance=chart_performance,
                           chart_categories=chart_categories)

# =========================================================================
# 4. Phase 5: Donor Management Module
# =========================================================================
@app.route('/donors')
@app.route('/donor-management')
@login_required
def donor_management():
    """Donor Management View."""
    current_date = datetime.now().strftime('%A, %B %d, %Y')
    q = request.args.get('q', '').strip()
    date_from = request.args.get('date_from', '').strip()
    date_to = request.args.get('date_to', '').strip()

    donors = []
    total_count = 0

    try:
        conn = get_db_connection(use_database=True)
        with conn.cursor() as cursor:
            base_sql = """
                SELECT 
                    d.donor_id, d.full_name, d.email, d.phone_number, d.address, 
                    DATE_FORMAT(d.registration_date, '%%Y-%%m-%%d %%H:%%i') AS reg_date_str,
                    COUNT(dn.donation_id) AS total_donations_count,
                    COALESCE(SUM(dn.donation_amount), 0) AS total_donated
                FROM `Donors` d
                LEFT JOIN `Donations` dn ON d.donor_id = dn.donor_id
                WHERE 1=1
            """
            params = []

            if q:
                base_sql += " AND (d.full_name LIKE %s OR d.email LIKE %s OR d.phone_number LIKE %s OR d.address LIKE %s)"
                search_term = f"%{q}%"
                params.extend([search_term, search_term, search_term, search_term])

            if date_from:
                base_sql += " AND DATE(d.registration_date) >= %s"
                params.append(date_from)

            if date_to:
                base_sql += " AND DATE(d.registration_date) <= %s"
                params.append(date_to)

            base_sql += " GROUP BY d.donor_id ORDER BY d.donor_id DESC;"
            cursor.execute(base_sql, tuple(params))
            donors = cursor.fetchall()
            total_count = len(donors)

        conn.close()
    except Exception as e:
        print(f"[ERROR] Donor query error: {e}")
        flash(f'Error retrieving donors: {str(e)}', 'danger')

    return render_template('donors.html',
                           current_date=current_date,
                           donors=donors,
                           total_count=total_count,
                           q=q,
                           date_from=date_from,
                           date_to=date_to)

@app.route('/donors/add', methods=['POST'])
@login_required
def add_donor():
    """Add a new donor with validation."""
    full_name = request.form.get('full_name', '').strip()
    email = request.form.get('email', '').strip().lower()
    phone_number = request.form.get('phone_number', '').strip()
    address = request.form.get('address', '').strip()

    if not full_name or not email or not phone_number:
        flash('Full Name, Email, and Phone Number are required fields.', 'danger')
        return redirect(url_for('donor_management'))

    email_regex = r'^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$'
    if not re.match(email_regex, email):
        flash('Please enter a valid email address.', 'danger')
        return redirect(url_for('donor_management'))

    try:
        conn = get_db_connection(use_database=True)
        with conn.cursor() as cursor:
            cursor.execute("SELECT donor_id FROM `Donors` WHERE LOWER(email) = %s;", (email,))
            if cursor.fetchone():
                conn.close()
                flash(f'A donor with email "{email}" already exists in the system.', 'danger')
                return redirect(url_for('donor_management'))

            cursor.execute("""
                INSERT INTO `Donors` (full_name, email, phone_number, address, registration_date)
                VALUES (%s, %s, %s, %s, NOW());
            """, (full_name, email, phone_number, address))
        conn.commit()
        conn.close()
        flash(f'Donor "{full_name}" registered successfully!', 'success')
    except Exception as e:
        flash(f'Error creating donor: {str(e)}', 'danger')

    return redirect(url_for('donor_management'))

@app.route('/donors/edit/<int:donor_id>', methods=['POST'])
@login_required
def edit_donor(donor_id):
    """Edit an existing donor record with validation."""
    full_name = request.form.get('full_name', '').strip()
    email = request.form.get('email', '').strip().lower()
    phone_number = request.form.get('phone_number', '').strip()
    address = request.form.get('address', '').strip()

    if not full_name or not email or not phone_number:
        flash('Full Name, Email, and Phone Number are required fields.', 'danger')
        return redirect(url_for('donor_management'))

    try:
        conn = get_db_connection(use_database=True)
        with conn.cursor() as cursor:
            cursor.execute("SELECT donor_id FROM `Donors` WHERE LOWER(email) = %s AND donor_id != %s;", (email, donor_id))
            if cursor.fetchone():
                conn.close()
                flash(f'Another donor is already registered with email "{email}".', 'danger')
                return redirect(url_for('donor_management'))

            cursor.execute("""
                UPDATE `Donors`
                SET full_name = %s, email = %s, phone_number = %s, address = %s
                WHERE donor_id = %s;
            """, (full_name, email, phone_number, address, donor_id))
        conn.commit()
        conn.close()
        flash(f'Donor record #{donor_id} updated successfully!', 'success')
    except Exception as e:
        flash(f'Error updating donor: {str(e)}', 'danger')

    return redirect(url_for('donor_management'))

@app.route('/donors/delete/<int:donor_id>', methods=['POST'])
@login_required
def delete_donor(donor_id):
    """Delete a donor with relational constraint protection."""
    try:
        conn = get_db_connection(use_database=True)
        with conn.cursor() as cursor:
            cursor.execute("SELECT COUNT(*) AS count FROM `Donations` WHERE donor_id = %s;", (donor_id,))
            linked_donations = cursor.fetchone()['count']
            if linked_donations > 0:
                conn.close()
                flash(f'Cannot delete donor #{donor_id}: this donor has {linked_donations} linked donation records. Please preserve donation history.', 'danger')
                return redirect(url_for('donor_management'))

            cursor.execute("DELETE FROM `Donors` WHERE donor_id = %s;", (donor_id,))
        conn.commit()
        conn.close()
        flash(f'Donor #{donor_id} removed successfully.', 'success')
    except Exception as e:
        flash(f'Error deleting donor: {str(e)}', 'danger')

    return redirect(url_for('donor_management'))

@app.route('/api/donors/<int:donor_id>')
@login_required
def api_donor_details(donor_id):
    """API endpoint to fetch single donor details for modals."""
    try:
        conn = get_db_connection(use_database=True)
        with conn.cursor() as cursor:
            cursor.execute("""
                SELECT donor_id, full_name, email, phone_number, address, 
                       DATE_FORMAT(registration_date, '%%Y-%%m-%%d %%H:%%i') AS reg_date
                FROM `Donors` 
                WHERE donor_id = %s;
            """, (donor_id,))
            donor = cursor.fetchone()
        conn.close()
        if donor:
            return jsonify({'success': True, 'donor': donor})
        return jsonify({'success': False, 'message': 'Donor not found'}), 404
    except Exception as e:
        return jsonify({'success': False, 'message': str(e)}), 500

# =========================================================================
# 5. Phase 5: Donation Management Module
# =========================================================================
@app.route('/donations')
@app.route('/donation-management')
@login_required
def donation_management():
    """Donation Management View."""
    current_date = datetime.now().strftime('%A, %B %d, %Y')
    q = request.args.get('q', '').strip()
    campaign_filter = request.args.get('campaign_id', '').strip()
    date_from = request.args.get('date_from', '').strip()
    date_to = request.args.get('date_to', '').strip()
    status_filter = request.args.get('status', '').strip()

    donations = []
    donors_list = []
    campaigns_list = []
    total_filtered_amount = 0.0
    total_completed_amount = 0.0
    total_count = 0

    try:
        conn = get_db_connection(use_database=True)
        with conn.cursor() as cursor:
            cursor.execute("SELECT donor_id, full_name, email FROM `Donors` ORDER BY full_name ASC;")
            donors_list = cursor.fetchall()

            cursor.execute("SELECT campaign_id, campaign_name FROM `Campaigns` ORDER BY campaign_name ASC;")
            campaigns_list = cursor.fetchall()

            base_sql = """
                SELECT 
                    dn.donation_id, dn.donor_id, dn.campaign_id,
                    dn.donation_amount, dn.payment_method, dn.donation_status,
                    DATE_FORMAT(dn.donation_date, '%%Y-%%m-%%d %%H:%%i') AS donation_date_str,
                    d.full_name AS donor_name, d.email AS donor_email,
                    c.campaign_name
                FROM `Donations` dn
                JOIN `Donors` d ON dn.donor_id = d.donor_id
                JOIN `Campaigns` c ON dn.campaign_id = c.campaign_id
                WHERE 1=1
            """
            params = []

            if q:
                base_sql += """ AND (
                    d.full_name LIKE %s OR 
                    c.campaign_name LIKE %s OR 
                    dn.payment_method LIKE %s OR 
                    CAST(dn.donation_id AS CHAR) LIKE %s
                )"""
                term = f"%{q}%"
                params.extend([term, term, term, term])

            if campaign_filter and campaign_filter.isdigit():
                base_sql += " AND dn.campaign_id = %s"
                params.append(int(campaign_filter))

            if status_filter:
                base_sql += " AND dn.donation_status = %s"
                params.append(status_filter)

            if date_from:
                base_sql += " AND DATE(dn.donation_date) >= %s"
                params.append(date_from)

            if date_to:
                base_sql += " AND DATE(dn.donation_date) <= %s"
                params.append(date_to)

            base_sql += " ORDER BY dn.donation_id DESC;"
            cursor.execute(base_sql, tuple(params))
            donations = cursor.fetchall()

            total_count = len(donations)
            for row in donations:
                amt = float(row['donation_amount'])
                total_filtered_amount += amt
                if row['donation_status'] == 'Completed':
                    total_completed_amount += amt

        conn.close()
    except Exception as e:
        print(f"[ERROR] Donation query error: {e}")
        flash(f'Error retrieving donations: {str(e)}', 'danger')

    return render_template('donations.html',
                           current_date=current_date,
                           donations=donations,
                           donors_list=donors_list,
                           campaigns_list=campaigns_list,
                           total_count=total_count,
                           total_filtered_amount=total_filtered_amount,
                           total_completed_amount=total_completed_amount,
                           q=q,
                           campaign_filter=campaign_filter,
                           date_from=date_from,
                           date_to=date_to,
                           status_filter=status_filter)

@app.route('/donations/add', methods=['POST'])
@login_required
def add_donation():
    """Add a new donation with foreign key validation and campaign sync."""
    donor_id = request.form.get('donor_id')
    campaign_id = request.form.get('campaign_id')
    donation_amount = request.form.get('donation_amount', '').strip()
    payment_method = request.form.get('payment_method', '').strip()
    donation_status = request.form.get('donation_status', 'Completed').strip()
    donation_date = request.form.get('donation_date', '').strip()

    if not donor_id or not campaign_id or not donation_amount or not payment_method:
        flash('Please fill in all required donation fields.', 'danger')
        return redirect(url_for('donation_management'))

    try:
        amount_val = float(donation_amount)
        if amount_val <= 0:
            flash('Donation amount must be greater than zero.', 'danger')
            return redirect(url_for('donation_management'))
    except ValueError:
        flash('Please enter a valid numeric donation amount.', 'danger')
        return redirect(url_for('donation_management'))

    try:
        conn = get_db_connection(use_database=True)
        with conn.cursor() as cursor:
            cursor.execute("SELECT donor_id FROM `Donors` WHERE donor_id = %s;", (donor_id,))
            if not cursor.fetchone():
                conn.close()
                flash('Selected donor does not exist.', 'danger')
                return redirect(url_for('donation_management'))

            cursor.execute("SELECT campaign_id FROM `Campaigns` WHERE campaign_id = %s;", (campaign_id,))
            if not cursor.fetchone():
                conn.close()
                flash('Selected campaign does not exist.', 'danger')
                return redirect(url_for('donation_management'))

            if donation_date:
                cursor.execute("""
                    INSERT INTO `Donations` (donor_id, campaign_id, donation_amount, donation_date, payment_method, donation_status)
                    VALUES (%s, %s, %s, %s, %s, %s);
                """, (donor_id, campaign_id, amount_val, donation_date, payment_method, donation_status))
            else:
                cursor.execute("""
                    INSERT INTO `Donations` (donor_id, campaign_id, donation_amount, donation_date, payment_method, donation_status)
                    VALUES (%s, %s, %s, NOW(), %s, %s);
                """, (donor_id, campaign_id, amount_val, payment_method, donation_status))

        conn.commit()
        conn.close()

        sync_campaign_collected(campaign_id)
        flash(f'Donation of PKR {amount_val:,.2f} recorded successfully!', 'success')
    except Exception as e:
        flash(f'Error recording donation: {str(e)}', 'danger')

    return redirect(url_for('donation_management'))

@app.route('/donations/edit/<int:donation_id>', methods=['POST'])
@login_required
def edit_donation(donation_id):
    """Edit an existing donation and recalculate affected campaigns."""
    donor_id = request.form.get('donor_id')
    campaign_id = request.form.get('campaign_id')
    donation_amount = request.form.get('donation_amount', '').strip()
    payment_method = request.form.get('payment_method', '').strip()
    donation_status = request.form.get('donation_status', 'Completed').strip()
    donation_date = request.form.get('donation_date', '').strip()

    if not donor_id or not campaign_id or not donation_amount or not payment_method:
        flash('Please fill in all required fields.', 'danger')
        return redirect(url_for('donation_management'))

    try:
        amount_val = float(donation_amount)
        if amount_val <= 0:
            flash('Donation amount must be greater than zero.', 'danger')
            return redirect(url_for('donation_management'))
    except ValueError:
        flash('Invalid numeric amount.', 'danger')
        return redirect(url_for('donation_management'))

    try:
        conn = get_db_connection(use_database=True)
        with conn.cursor() as cursor:
            cursor.execute("SELECT campaign_id FROM `Donations` WHERE donation_id = %s;", (donation_id,))
            old_record = cursor.fetchone()
            if not old_record:
                conn.close()
                flash('Donation record not found.', 'danger')
                return redirect(url_for('donation_management'))
            old_campaign_id = old_record['campaign_id']

            if donation_date:
                cursor.execute("""
                    UPDATE `Donations`
                    SET donor_id = %s, campaign_id = %s, donation_amount = %s, 
                        donation_date = %s, payment_method = %s, donation_status = %s
                    WHERE donation_id = %s;
                """, (donor_id, campaign_id, amount_val, donation_date, payment_method, donation_status, donation_id))
            else:
                cursor.execute("""
                    UPDATE `Donations`
                    SET donor_id = %s, campaign_id = %s, donation_amount = %s, 
                        payment_method = %s, donation_status = %s
                    WHERE donation_id = %s;
                """, (donor_id, campaign_id, amount_val, payment_method, donation_status, donation_id))

        conn.commit()
        conn.close()

        sync_campaign_collected([old_campaign_id, campaign_id])
        flash(f'Donation record #{donation_id} updated successfully!', 'success')
    except Exception as e:
        flash(f'Error updating donation: {str(e)}', 'danger')

    return redirect(url_for('donation_management'))

@app.route('/donations/delete/<int:donation_id>', methods=['POST'])
@login_required
def delete_donation(donation_id):
    """Delete a donation record and recalculate campaign collected amount."""
    try:
        conn = get_db_connection(use_database=True)
        with conn.cursor() as cursor:
            cursor.execute("SELECT campaign_id, donation_amount FROM `Donations` WHERE donation_id = %s;", (donation_id,))
            row = cursor.fetchone()
            if not row:
                conn.close()
                flash('Donation record not found.', 'danger')
                return redirect(url_for('donation_management'))
            campaign_id = row['campaign_id']
            cursor.execute("DELETE FROM `Donations` WHERE donation_id = %s;", (donation_id,))
        conn.commit()
        conn.close()

        sync_campaign_collected(campaign_id)
        flash(f'Donation #{donation_id} deleted successfully.', 'success')
    except Exception as e:
        flash(f'Error deleting donation: {str(e)}', 'danger')

    return redirect(url_for('donation_management'))

@app.route('/api/donations/<int:donation_id>')
@login_required
def api_donation_details(donation_id):
    """API endpoint to fetch single donation details for modals."""
    try:
        conn = get_db_connection(use_database=True)
        with conn.cursor() as cursor:
            cursor.execute("""
                SELECT 
                    dn.donation_id, dn.donor_id, dn.campaign_id,
                    dn.donation_amount, dn.payment_method, dn.donation_status,
                    DATE_FORMAT(dn.donation_date, '%%Y-%%m-%%d %%H:%%i') AS donation_date_str,
                    DATE_FORMAT(dn.donation_date, '%%Y-%%m-%%d') AS donation_date_input,
                    d.full_name AS donor_name, d.email AS donor_email,
                    c.campaign_name
                FROM `Donations` dn
                JOIN `Donors` d ON dn.donor_id = d.donor_id
                JOIN `Campaigns` c ON dn.campaign_id = c.campaign_id
                WHERE dn.donation_id = %s;
            """, (donation_id,))
            donation = cursor.fetchone()
        conn.close()
        if donation:
            donation['donation_amount_float'] = float(donation['donation_amount'])
            return jsonify({'success': True, 'donation': donation})
        return jsonify({'success': False, 'message': 'Donation not found'}), 404
    except Exception as e:
        return jsonify({'success': False, 'message': str(e)}), 500

# =========================================================================
# 6. Phase 6: Campaign Management Module
# =========================================================================
@app.route('/campaign-management')
@app.route('/campaigns-admin')
@app.route('/admin/campaigns')
@login_required
def campaign_management():
    """
    Campaign Management View.
    Displays campaign cards with progress bars and full data table.
    Calculates collected amounts using existing donation records.
    """
    current_date = datetime.now().strftime('%A, %B %d, %Y')
    q = request.args.get('q', '').strip()
    status_filter = request.args.get('status', '').strip()

    # Recalculate collected amount based on Completed donations
    sync_campaign_collected()

    campaigns = []
    total_target_all = 0.0
    total_collected_all = 0.0
    active_count = 0

    try:
        conn = get_db_connection(use_database=True)
        with conn.cursor() as cursor:
            base_sql = """
                SELECT 
                    c.campaign_id, c.campaign_name, c.description,
                    c.target_amount, c.collected_amount,
                    DATE_FORMAT(c.start_date, '%%Y-%%m-%%d') AS start_date_str,
                    DATE_FORMAT(c.end_date, '%%Y-%%m-%%d') AS end_date_str,
                    c.campaign_status,
                    COUNT(d.donation_id) AS donor_donations_count
                FROM `Campaigns` c
                LEFT JOIN `Donations` d ON c.campaign_id = d.campaign_id AND d.donation_status = 'Completed'
                WHERE 1=1
            """
            params = []

            if q:
                base_sql += " AND (c.campaign_name LIKE %s OR c.description LIKE %s OR c.campaign_status LIKE %s)"
                term = f"%{q}%"
                params.extend([term, term, term])

            if status_filter:
                base_sql += " AND c.campaign_status = %s"
                params.append(status_filter)

            base_sql += " GROUP BY c.campaign_id ORDER BY c.campaign_id ASC;"
            cursor.execute(base_sql, tuple(params))
            raw_campaigns = cursor.fetchall()

            for c in raw_campaigns:
                target = float(c['target_amount']) if c.get('target_amount') else 0.0
                collected = float(c['collected_amount']) if c.get('collected_amount') else 0.0
                progress_raw = (collected / target * 100.0) if target > 0 else 0.0
                progress_capped = min(100.0, round(progress_raw, 1))

                c['target_val'] = target
                c['collected_val'] = collected
                c['progress_percentage'] = progress_capped
                c['progress_actual'] = round(progress_raw, 1)

                total_target_all += target
                total_collected_all += collected
                if c['campaign_status'] == 'Active':
                    active_count += 1

                campaigns.append(c)

        conn.close()
    except Exception as e:
        print(f"[ERROR] Campaign query error: {e}")
        flash(f'Error retrieving campaigns: {str(e)}', 'danger')

    return render_template('campaigns_admin.html',
                           current_date=current_date,
                           campaigns=campaigns,
                           total_count=len(campaigns),
                           active_count=active_count,
                           total_target_all=total_target_all,
                           total_collected_all=total_collected_all,
                           q=q,
                           status_filter=status_filter)

@app.route('/campaigns/create', methods=['POST'])
@login_required
def create_campaign():
    """Create a new campaign with validation."""
    campaign_name = request.form.get('campaign_name', '').strip()
    description = request.form.get('description', '').strip()
    target_amount = request.form.get('target_amount', '').strip()
    start_date = request.form.get('start_date', '').strip()
    end_date = request.form.get('end_date', '').strip()
    campaign_status = request.form.get('campaign_status', 'Active').strip()

    if not campaign_name or not target_amount or not start_date or not end_date:
        flash('Campaign Name, Target Amount, Start Date, and End Date are required.', 'danger')
        return redirect(url_for('campaign_management'))

    try:
        target_val = float(target_amount)
        if target_val <= 0:
            flash('Target Amount must be greater than zero.', 'danger')
            return redirect(url_for('campaign_management'))
    except ValueError:
        flash('Please enter a valid numeric target amount.', 'danger')
        return redirect(url_for('campaign_management'))

    try:
        conn = get_db_connection(use_database=True)
        with conn.cursor() as cursor:
            cursor.execute("SELECT campaign_id FROM `Campaigns` WHERE LOWER(campaign_name) = LOWER(%s);", (campaign_name,))
            if cursor.fetchone():
                conn.close()
                flash(f'A campaign with the name "{campaign_name}" already exists.', 'danger')
                return redirect(url_for('campaign_management'))

            cursor.execute("""
                INSERT INTO `Campaigns` (campaign_name, description, target_amount, collected_amount, start_date, end_date, campaign_status)
                VALUES (%s, %s, %s, 0.00, %s, %s, %s);
            """, (campaign_name, description, target_val, start_date, end_date, campaign_status))
        conn.commit()
        conn.close()
        flash(f'Campaign "{campaign_name}" created successfully!', 'success')
    except Exception as e:
        flash(f'Error creating campaign: {str(e)}', 'danger')

    return redirect(url_for('campaign_management'))

@app.route('/campaigns/edit/<int:campaign_id>', methods=['POST'])
@login_required
def edit_campaign(campaign_id):
    """Edit an existing campaign record with validation."""
    campaign_name = request.form.get('campaign_name', '').strip()
    description = request.form.get('description', '').strip()
    target_amount = request.form.get('target_amount', '').strip()
    start_date = request.form.get('start_date', '').strip()
    end_date = request.form.get('end_date', '').strip()
    campaign_status = request.form.get('campaign_status', 'Active').strip()

    if not campaign_name or not target_amount or not start_date or not end_date:
        flash('Please fill in all required fields.', 'danger')
        return redirect(url_for('campaign_management'))

    try:
        target_val = float(target_amount)
        if target_val <= 0:
            flash('Target Amount must be greater than zero.', 'danger')
            return redirect(url_for('campaign_management'))
    except ValueError:
        flash('Please enter a valid numeric target amount.', 'danger')
        return redirect(url_for('campaign_management'))

    try:
        conn = get_db_connection(use_database=True)
        with conn.cursor() as cursor:
            cursor.execute("SELECT campaign_id FROM `Campaigns` WHERE LOWER(campaign_name) = LOWER(%s) AND campaign_id != %s;", (campaign_name, campaign_id))
            if cursor.fetchone():
                conn.close()
                flash(f'Another campaign with the name "{campaign_name}" already exists.', 'danger')
                return redirect(url_for('campaign_management'))

            cursor.execute("""
                UPDATE `Campaigns`
                SET campaign_name = %s, description = %s, target_amount = %s, 
                    start_date = %s, end_date = %s, campaign_status = %s
                WHERE campaign_id = %s;
            """, (campaign_name, description, target_val, start_date, end_date, campaign_status, campaign_id))
        conn.commit()
        conn.close()

        sync_campaign_collected(campaign_id)
        flash(f'Campaign #{campaign_id} updated successfully!', 'success')
    except Exception as e:
        flash(f'Error updating campaign: {str(e)}', 'danger')

    return redirect(url_for('campaign_management'))

@app.route('/campaigns/delete/<int:campaign_id>', methods=['POST'])
@login_required
def delete_campaign(campaign_id):
    """Delete a campaign with relational foreign key protection."""
    try:
        conn = get_db_connection(use_database=True)
        with conn.cursor() as cursor:
            cursor.execute("SELECT COUNT(*) AS count FROM `Donations` WHERE campaign_id = %s;", (campaign_id,))
            linked_count = cursor.fetchone()['count']
            if linked_count > 0:
                conn.close()
                flash(f'Cannot delete campaign #{campaign_id}: this campaign has {linked_count} linked donation records. Please preserve donation history.', 'danger')
                return redirect(url_for('campaign_management'))

            cursor.execute("DELETE FROM `Campaigns` WHERE campaign_id = %s;", (campaign_id,))
        conn.commit()
        conn.close()
        flash(f'Campaign #{campaign_id} deleted successfully.', 'success')
    except Exception as e:
        flash(f'Error deleting campaign: {str(e)}', 'danger')

    return redirect(url_for('campaign_management'))

@app.route('/api/campaigns/<int:campaign_id>')
@login_required
def api_campaign_details(campaign_id):
    """API endpoint to fetch campaign details for modals."""
    try:
        conn = get_db_connection(use_database=True)
        with conn.cursor() as cursor:
            cursor.execute("""
                SELECT 
                    campaign_id, campaign_name, description,
                    target_amount, collected_amount,
                    DATE_FORMAT(start_date, '%%Y-%%m-%%d') AS start_date_str,
                    DATE_FORMAT(end_date, '%%Y-%%m-%%d') AS end_date_str,
                    campaign_status
                FROM `Campaigns`
                WHERE campaign_id = %s;
            """, (campaign_id,))
            campaign = cursor.fetchone()
        conn.close()
        if campaign:
            target = float(campaign['target_amount'])
            collected = float(campaign['collected_amount'])
            prog = (collected / target * 100.0) if target > 0 else 0.0
            campaign['target_val'] = target
            campaign['collected_val'] = collected
            campaign['progress_percentage'] = min(100.0, round(prog, 1))
            return jsonify({'success': True, 'campaign': campaign})
        return jsonify({'success': False, 'message': 'Campaign not found'}), 404
    except Exception as e:
        return jsonify({'success': False, 'message': str(e)}), 500

# =========================================================================
# 7. Phase 6: Beneficiary Management Module
# =========================================================================
@app.route('/beneficiaries')
@app.route('/beneficiary-management')
@login_required
def beneficiary_management():
    """
    Beneficiary Management View.
    Supports Searching, Filter by Category, and Full CRUD.
    """
    current_date = datetime.now().strftime('%A, %B %d, %Y')
    q = request.args.get('q', '').strip()
    category_filter = request.args.get('category', '').strip()

    beneficiaries = []
    categories_list = []
    total_count = 0

    try:
        conn = get_db_connection(use_database=True)
        with conn.cursor() as cursor:
            # 1. Fetch categories for filter dropdown
            cursor.execute("SELECT DISTINCT category FROM `Beneficiaries` ORDER BY category ASC;")
            categories_list = [r['category'] for r in cursor.fetchall()]

            # 2. Build dynamic beneficiary query
            base_sql = """
                SELECT 
                    beneficiary_id, full_name, contact_number, address,
                    category, assistance_required,
                    DATE_FORMAT(registration_date, '%%Y-%%m-%%d %%H:%%i') AS reg_date_str
                FROM `Beneficiaries`
                WHERE 1=1
            """
            params = []

            if q:
                base_sql += """ AND (
                    full_name LIKE %s OR 
                    contact_number LIKE %s OR 
                    address LIKE %s OR 
                    assistance_required LIKE %s OR 
                    category LIKE %s
                )"""
                term = f"%{q}%"
                params.extend([term, term, term, term, term])

            if category_filter:
                base_sql += " AND category = %s"
                params.append(category_filter)

            base_sql += " ORDER BY beneficiary_id DESC;"
            cursor.execute(base_sql, tuple(params))
            beneficiaries = cursor.fetchall()
            total_count = len(beneficiaries)

        conn.close()
    except Exception as e:
        print(f"[ERROR] Beneficiary query error: {e}")
        flash(f'Error retrieving beneficiaries: {str(e)}', 'danger')

    return render_template('beneficiaries.html',
                           current_date=current_date,
                           beneficiaries=beneficiaries,
                           categories_list=categories_list,
                           total_count=total_count,
                           q=q,
                           category_filter=category_filter)

@app.route('/beneficiaries/add', methods=['POST'])
@login_required
def add_beneficiary():
    """Add a new beneficiary with validation."""
    full_name = request.form.get('full_name', '').strip()
    contact_number = request.form.get('contact_number', '').strip()
    address = request.form.get('address', '').strip()
    category = request.form.get('category', '').strip()
    assistance_required = request.form.get('assistance_required', '').strip()

    if not full_name or not contact_number or not address or not category or not assistance_required:
        flash('All fields are required to register a beneficiary.', 'danger')
        return redirect(url_for('beneficiary_management'))

    try:
        conn = get_db_connection(use_database=True)
        with conn.cursor() as cursor:
            cursor.execute("""
                INSERT INTO `Beneficiaries` (full_name, contact_number, address, category, assistance_required, registration_date)
                VALUES (%s, %s, %s, %s, %s, NOW());
            """, (full_name, contact_number, address, category, assistance_required))
        conn.commit()
        conn.close()
        flash(f'Beneficiary "{full_name}" registered successfully!', 'success')
    except Exception as e:
        flash(f'Error registering beneficiary: {str(e)}', 'danger')

    return redirect(url_for('beneficiary_management'))

@app.route('/beneficiaries/edit/<int:beneficiary_id>', methods=['POST'])
@login_required
def edit_beneficiary(beneficiary_id):
    """Edit an existing beneficiary record with validation."""
    full_name = request.form.get('full_name', '').strip()
    contact_number = request.form.get('contact_number', '').strip()
    address = request.form.get('address', '').strip()
    category = request.form.get('category', '').strip()
    assistance_required = request.form.get('assistance_required', '').strip()

    if not full_name or not contact_number or not address or not category or not assistance_required:
        flash('All fields are required to update a beneficiary.', 'danger')
        return redirect(url_for('beneficiary_management'))

    try:
        conn = get_db_connection(use_database=True)
        with conn.cursor() as cursor:
            cursor.execute("""
                UPDATE `Beneficiaries`
                SET full_name = %s, contact_number = %s, address = %s, 
                    category = %s, assistance_required = %s
                WHERE beneficiary_id = %s;
            """, (full_name, contact_number, address, category, assistance_required, beneficiary_id))
        conn.commit()
        conn.close()
        flash(f'Beneficiary record #{beneficiary_id} updated successfully!', 'success')
    except Exception as e:
        flash(f'Error updating beneficiary: {str(e)}', 'danger')

    return redirect(url_for('beneficiary_management'))

@app.route('/beneficiaries/delete/<int:beneficiary_id>', methods=['POST'])
@login_required
def delete_beneficiary(beneficiary_id):
    """Delete a beneficiary record."""
    try:
        conn = get_db_connection(use_database=True)
        with conn.cursor() as cursor:
            cursor.execute("DELETE FROM `Beneficiaries` WHERE beneficiary_id = %s;", (beneficiary_id,))
        conn.commit()
        conn.close()
        flash(f'Beneficiary #{beneficiary_id} removed successfully.', 'success')
    except Exception as e:
        flash(f'Error deleting beneficiary: {str(e)}', 'danger')

    return redirect(url_for('beneficiary_management'))

@app.route('/api/beneficiaries/<int:beneficiary_id>')
@login_required
def api_beneficiary_details(beneficiary_id):
    """API endpoint to fetch single beneficiary details for modals."""
    try:
        conn = get_db_connection(use_database=True)
        with conn.cursor() as cursor:
            cursor.execute("""
                SELECT 
                    beneficiary_id, full_name, contact_number, address,
                    category, assistance_required,
                    DATE_FORMAT(registration_date, '%%Y-%%m-%%d %%H:%%i') AS reg_date_str
                FROM `Beneficiaries`
                WHERE beneficiary_id = %s;
            """, (beneficiary_id,))
            beneficiary = cursor.fetchone()
        conn.close()
        if beneficiary:
            return jsonify({'success': True, 'beneficiary': beneficiary})
        return jsonify({'success': False, 'message': 'Beneficiary not found'}), 404
    except Exception as e:
        return jsonify({'success': False, 'message': str(e)}), 500

# =========================================================================
# 8. Phase 7: Reports and Analytics Module
# =========================================================================
@app.route('/reports')
@login_required
def reports():
    """
    Reports Page View.
    Supports exactly five report types:
    1. Total Donation Report (total_donation)
    2. Monthly Donation Report (monthly_donation)
    3. Campaign Performance Report (campaign_performance)
    4. Donor Report (donor_report)
    5. Beneficiary Report (beneficiary_report)
    """
    current_date = datetime.now().strftime('%A, %B %d, %Y')
    report_type = request.args.get('type', 'total_donation').strip().lower()
    date_from = request.args.get('date_from', '').strip()
    date_to = request.args.get('date_to', '').strip()
    q = request.args.get('q', '').strip()

    valid_reports = ['total_donation', 'monthly_donation', 'campaign_performance', 'donor_report', 'beneficiary_report']
    if report_type not in valid_reports:
        report_type = 'total_donation'

    # Ensure sync before computing reports
    sync_campaign_collected()

    report_data = []
    summary = {}

    try:
        conn = get_db_connection(use_database=True)
        with conn.cursor() as cursor:
            if report_type == 'total_donation':
                # 1. Total Donation Report
                sql = """
                    SELECT 
                        dn.donation_id,
                        d.full_name AS donor_name,
                        d.email AS donor_email,
                        c.campaign_name,
                        dn.donation_amount,
                        DATE_FORMAT(dn.donation_date, '%%Y-%%m-%%d %%H:%%i') AS donation_date_str,
                        dn.payment_method,
                        dn.donation_status
                    FROM `Donations` dn
                    JOIN `Donors` d ON dn.donor_id = d.donor_id
                    JOIN `Campaigns` c ON dn.campaign_id = c.campaign_id
                    WHERE 1=1
                """
                params = []
                if date_from:
                    sql += " AND DATE(dn.donation_date) >= %s"
                    params.append(date_from)
                if date_to:
                    sql += " AND DATE(dn.donation_date) <= %s"
                    params.append(date_to)
                if q:
                    sql += " AND (d.full_name LIKE %s OR c.campaign_name LIKE %s OR dn.payment_method LIKE %s OR dn.donation_status LIKE %s OR CAST(dn.donation_id AS CHAR) LIKE %s)"
                    term = f"%{q}%"
                    params.extend([term, term, term, term, term])
                sql += " ORDER BY dn.donation_id DESC;"
                cursor.execute(sql, tuple(params))
                report_data = cursor.fetchall()

                total_amount = sum(float(r['donation_amount']) for r in report_data)
                completed_amount = sum(float(r['donation_amount']) for r in report_data if r['donation_status'] == 'Completed')
                completed_count = sum(1 for r in report_data if r['donation_status'] == 'Completed')
                avg_donation = (total_amount / len(report_data)) if report_data else 0.0

                summary = {
                    'total_count': len(report_data),
                    'total_amount': total_amount,
                    'completed_amount': completed_amount,
                    'completed_count': completed_count,
                    'avg_donation': avg_donation
                }

            elif report_type == 'monthly_donation':
                # 2. Monthly Donation Report
                sql = """
                    SELECT 
                        DATE_FORMAT(dn.donation_date, '%%Y-%%m') AS donation_month,
                        DATE_FORMAT(dn.donation_date, '%%M %%Y') AS month_name_year,
                        COUNT(dn.donation_id) AS transaction_count,
                        COALESCE(SUM(dn.donation_amount), 0) AS total_amount,
                        COALESCE(SUM(CASE WHEN dn.donation_status = 'Completed' THEN dn.donation_amount ELSE 0 END), 0) AS completed_amount,
                        COALESCE(AVG(dn.donation_amount), 0) AS avg_donation
                    FROM `Donations` dn
                    WHERE 1=1
                """
                params = []
                if date_from:
                    sql += " AND DATE(dn.donation_date) >= %s"
                    params.append(date_from)
                if date_to:
                    sql += " AND DATE(dn.donation_date) <= %s"
                    params.append(date_to)
                if q:
                    sql += " AND (DATE_FORMAT(dn.donation_date, '%%M %%Y') LIKE %s OR DATE_FORMAT(dn.donation_date, '%%Y-%%m') LIKE %s)"
                    term = f"%{q}%"
                    params.extend([term, term])
                sql += " GROUP BY DATE_FORMAT(dn.donation_date, '%%Y-%%m'), DATE_FORMAT(dn.donation_date, '%%M %%Y') ORDER BY donation_month DESC;"
                cursor.execute(sql, tuple(params))
                report_data = cursor.fetchall()

                total_overall = sum(float(r['total_amount']) for r in report_data)
                total_transactions = sum(int(r['transaction_count']) for r in report_data)
                summary = {
                    'total_months': len(report_data),
                    'total_overall': total_overall,
                    'total_transactions': total_transactions
                }

            elif report_type == 'campaign_performance':
                # 3. Campaign Performance Report
                sql = """
                    SELECT 
                        c.campaign_id,
                        c.campaign_name,
                        c.target_amount,
                        c.collected_amount,
                        DATE_FORMAT(c.start_date, '%%Y-%%m-%%d') AS start_date_str,
                        DATE_FORMAT(c.end_date, '%%Y-%%m-%%d') AS end_date_str,
                        c.campaign_status,
                        COUNT(d.donation_id) AS total_donations_count,
                        COUNT(DISTINCT d.donor_id) AS unique_donors_count
                    FROM `Campaigns` c
                    LEFT JOIN `Donations` d ON c.campaign_id = d.campaign_id AND d.donation_status = 'Completed'
                    WHERE 1=1
                """
                params = []
                if date_from:
                    sql += " AND DATE(c.start_date) >= %s"
                    params.append(date_from)
                if date_to:
                    sql += " AND DATE(c.end_date) <= %s"
                    params.append(date_to)
                if q:
                    sql += " AND (c.campaign_name LIKE %s OR c.campaign_status LIKE %s OR c.description LIKE %s)"
                    term = f"%{q}%"
                    params.extend([term, term, term])
                sql += " GROUP BY c.campaign_id ORDER BY c.campaign_id ASC;"
                cursor.execute(sql, tuple(params))
                rows = cursor.fetchall()
                for row in rows:
                    target = float(row['target_amount'])
                    collected = float(row['collected_amount'])
                    prog = (collected / target * 100.0) if target > 0 else 0.0
                    row['target_val'] = target
                    row['collected_val'] = collected
                    row['progress_percentage'] = round(prog, 1)
                    report_data.append(row)

                total_target = sum(r['target_val'] for r in report_data)
                total_collected = sum(r['collected_val'] for r in report_data)
                overall_rate = (total_collected / total_target * 100.0) if total_target > 0 else 0.0
                summary = {
                    'total_campaigns': len(report_data),
                    'total_target': total_target,
                    'total_collected': total_collected,
                    'overall_rate': round(overall_rate, 1)
                }

            elif report_type == 'donor_report':
                # 4. Donor Report
                sql = """
                    SELECT 
                        d.donor_id,
                        d.full_name,
                        d.email,
                        d.phone_number,
                        d.address,
                        DATE_FORMAT(d.registration_date, '%%Y-%%m-%%d') AS reg_date_str,
                        COUNT(dn.donation_id) AS donation_count,
                        COALESCE(SUM(CASE WHEN dn.donation_status = 'Completed' THEN dn.donation_amount ELSE 0 END), 0) AS total_donated,
                        DATE_FORMAT(MAX(dn.donation_date), '%%Y-%%m-%%d') AS last_donation_date_str
                    FROM `Donors` d
                    LEFT JOIN `Donations` dn ON d.donor_id = dn.donor_id
                    WHERE 1=1
                """
                params = []
                if date_from:
                    sql += " AND DATE(d.registration_date) >= %s"
                    params.append(date_from)
                if date_to:
                    sql += " AND DATE(d.registration_date) <= %s"
                    params.append(date_to)
                if q:
                    sql += " AND (d.full_name LIKE %s OR d.email LIKE %s OR d.phone_number LIKE %s OR d.address LIKE %s)"
                    term = f"%{q}%"
                    params.extend([term, term, term, term])
                sql += " GROUP BY d.donor_id ORDER BY total_donated DESC, d.donor_id ASC;"
                cursor.execute(sql, tuple(params))
                report_data = cursor.fetchall()

                total_giving = sum(float(r['total_donated']) for r in report_data)
                active_contributors = sum(1 for r in report_data if float(r['total_donated']) > 0)
                summary = {
                    'total_donors': len(report_data),
                    'active_contributors': active_contributors,
                    'total_giving': total_giving
                }

            elif report_type == 'beneficiary_report':
                # 5. Beneficiary Report
                sql = """
                    SELECT 
                        b.beneficiary_id,
                        b.full_name,
                        b.contact_number,
                        b.address,
                        b.category,
                        b.assistance_required,
                        DATE_FORMAT(b.registration_date, '%%Y-%%m-%%d') AS reg_date_str
                    FROM `Beneficiaries` b
                    WHERE 1=1
                """
                params = []
                if date_from:
                    sql += " AND DATE(b.registration_date) >= %s"
                    params.append(date_from)
                if date_to:
                    sql += " AND DATE(b.registration_date) <= %s"
                    params.append(date_to)
                if q:
                    sql += " AND (b.full_name LIKE %s OR b.category LIKE %s OR b.address LIKE %s OR b.assistance_required LIKE %s OR b.contact_number LIKE %s)"
                    term = f"%{q}%"
                    params.extend([term, term, term, term, term])
                sql += " ORDER BY b.beneficiary_id ASC;"
                cursor.execute(sql, tuple(params))
                report_data = cursor.fetchall()

                categories = set(r['category'] for r in report_data)
                summary = {
                    'total_beneficiaries': len(report_data),
                    'total_categories': len(categories)
                }

        conn.close()
    except Exception as e:
        print(f"[ERROR] Reports query error: {e}")
        flash(f'Error generating report: {str(e)}', 'danger')

    return render_template('reports.html',
                           current_date=current_date,
                           report_type=report_type,
                           report_data=report_data,
                           summary=summary,
                           date_from=date_from,
                           date_to=date_to,
                           q=q)


# =========================================================================
# 9. Phase 7: Admin Settings Module
# =========================================================================
@app.route('/settings', methods=['GET', 'POST'])
@login_required
def settings():
    """
    Admin Settings View and Update Handler.
    Allows changing Admin Profile (Full Name, Email) and Password.
    Verifies current password before allowing password change.
    """
    current_date = datetime.now().strftime('%A, %B %d, %Y')
    admin_id = session.get('admin_id')

    if request.method == 'POST':
        full_name = request.form.get('full_name', '').strip()
        email = request.form.get('email', '').strip().lower()
        current_password = request.form.get('current_password', '')
        new_password = request.form.get('new_password', '')
        confirm_password = request.form.get('confirm_password', '')

        # Validations
        if not full_name:
            flash('Full Name is required.', 'danger')
            return redirect(url_for('settings'))

        email_regex = r'^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$'
        if not email or not re.match(email_regex, email):
            flash('Please enter a valid email address.', 'danger')
            return redirect(url_for('settings'))

        try:
            conn = get_db_connection(use_database=True)
            with conn.cursor() as cursor:
                # 1. Fetch current admin record
                cursor.execute("SELECT admin_id, full_name, email, password FROM `Admins` WHERE admin_id = %s;", (admin_id,))
                admin = cursor.fetchone()
                if not admin:
                    conn.close()
                    flash('Admin account not found.', 'danger')
                    return redirect(url_for('login'))

                # 2. Check if email is already taken by another admin
                cursor.execute("SELECT admin_id FROM `Admins` WHERE LOWER(email) = %s AND admin_id != %s;", (email, admin_id))
                if cursor.fetchone():
                    conn.close()
                    flash(f'The email "{email}" is already registered by another administrator.', 'danger')
                    return redirect(url_for('settings'))

                # 3. Handle password change if requested
                new_password_hash = None
                if current_password or new_password or confirm_password:
                    if not current_password:
                        conn.close()
                        flash('Current password is required to change your password.', 'danger')
                        return redirect(url_for('settings'))

                    # Verify current password
                    if not check_password_hash(admin['password'], current_password):
                        conn.close()
                        flash('Current password verification failed. Please try again.', 'danger')
                        return redirect(url_for('settings'))

                    if not new_password:
                        conn.close()
                        flash('New password cannot be empty.', 'danger')
                        return redirect(url_for('settings'))

                    if len(new_password) < 6:
                        conn.close()
                        flash('New password must be at least 6 characters long.', 'danger')
                        return redirect(url_for('settings'))

                    if new_password != confirm_password:
                        conn.close()
                        flash('New password and confirmation password do not match.', 'danger')
                        return redirect(url_for('settings'))

                    new_password_hash = generate_password_hash(new_password)

                # 4. Perform update
                if new_password_hash:
                    cursor.execute("""
                        UPDATE `Admins`
                        SET full_name = %s, email = %s, password = %s
                        WHERE admin_id = %s;
                    """, (full_name, email, new_password_hash, admin_id))
                else:
                    cursor.execute("""
                        UPDATE `Admins`
                        SET full_name = %s, email = %s
                        WHERE admin_id = %s;
                    """, (full_name, email, admin_id))

            conn.commit()
            conn.close()

            # Update session variables
            session['admin_name'] = full_name
            session['admin_email'] = email

            flash('Administrator profile and settings saved successfully!', 'success')
            return redirect(url_for('settings'))
        except Exception as e:
            flash(f'Error updating settings: {str(e)}', 'danger')
            return redirect(url_for('settings'))

    # GET request: load admin data
    admin = None
    try:
        conn = get_db_connection(use_database=True)
        with conn.cursor() as cursor:
            cursor.execute("""
                SELECT admin_id, full_name, email, 
                       DATE_FORMAT(created_at, '%%Y-%%m-%%d %%H:%%i') AS created_at_str
                FROM `Admins` 
                WHERE admin_id = %s;
            """, (admin_id,))
            admin = cursor.fetchone()
        conn.close()
    except Exception as e:
        print(f"[ERROR] Fetching admin settings: {e}")

    return render_template('settings.html',
                           current_date=current_date,
                           admin=admin)

# =========================================================================
# 9. System Status API & Phase Verification Endpoint
# =========================================================================
@app.route('/api/status')
def api_status():
    """Explicit JSON status endpoint for system health & test verification."""
    return get_json_status()

def get_json_status():
    """Generates JSON verification report."""
    db_success, db_message = test_connection()
    if not db_success:
        return jsonify({
            'status': 'error',
            'phase': 'Charity Donation Management System',
            'database_connected': False,
            'error': db_message
        }), 500

    conn = get_db_connection(use_database=True)
    try:
        with conn.cursor() as cursor:
            cursor.execute("""
                SELECT table_name 
                FROM information_schema.tables 
                WHERE table_schema = %s;
            """, (Config.DB_NAME,))
            tables = sorted([row['TABLE_NAME'] for row in cursor.fetchall()])
            tables_lower = {t.lower(): t for t in tables}

            counts = {}
            for t in ['Admins', 'Donors', 'Campaigns', 'Donations', 'Beneficiaries']:
                matched = tables_lower.get(t.lower())
                if matched:
                    cursor.execute(f"SELECT COUNT(*) AS total FROM `{matched}`;")
                    counts[t] = cursor.fetchone()['total']
                else:
                    counts[t] = 0

            cursor.execute("SELECT email, password FROM `Admins` WHERE email = 'admin@charity.com';")
            admin_record = cursor.fetchone()
            admin_verified = False
            if admin_record:
                admin_verified = check_password_hash(admin_record['password'], 'Admin@123')

        return jsonify({
            'project': 'Charity Donation Management System',
            'institution': 'University of Narowal',
            'phase': 'Phase 7: Reports and Admin Settings',
            'status': 'Completed',
            'database': {
                'name': Config.DB_NAME,
                'connected': True,
                'connection_info': db_message,
                'tables': tables,
                'total_tables': len(tables),
                'table_counts': counts
            },
            'admin_verification': {
                'email': 'admin@charity.com',
                'exists': bool(admin_record),
                'password_hash_verified': admin_verified
            }
        })
    finally:
        conn.close()

if __name__ == '__main__':
    initialize_database()
    print("\n* Starting Flask Charity Donation Management System server...")
    app.run(host='127.0.0.1', port=5000, debug=Config.DEBUG)
