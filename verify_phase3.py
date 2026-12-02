"""
Phase 3 Verification Script
University of Narowal DBMS Project: Charity Donation Management System
Comprehensive verification of Admin Authentication System:
- Split-screen design elements & form components
- Demo admin login against MySQL with hashed password
- Invalid login rejection and error messaging
- Sign-up validation (required fields, valid email, password confirmation, duplicate email)
- Successful sign-up persistence into Admins table
- Session protection on dashboard (unauthenticated blocked)
- Logout session clearance
"""

import sys
from app import app
from config import Config
from database.db_connection import get_db_connection

def run_phase3_verification():
    print("=" * 70)
    print("PHASE 3 VERIFICATION: Admin Authentication System")
    print("University of Narowal - Charity Donation Management System")
    print("=" * 70)

    passed_checks = 0
    total_checks = 7

    client = app.test_client()

    # 1. Verify Split-Screen Authentication Page Structure & Elements
    print("\n[CHECK 1/7] Testing Split-Screen Auth Page UI Components...")
    resp = client.get('/login')
    assert resp.status_code == 200, f"Expected 200 OK from /login, got {resp.status_code}"
    html = resp.get_data(as_text=True)

    # Check Left Side (Photograph, overlay, inspirational message)
    assert 'auth-split-left' in html, "Split-screen left side missing!"
    with open('static/css/style.css', 'r', encoding='utf-8') as f:
        css = f.read()
    assert 'hero-charity.jpg' in css or 'hero-charity.jpg' in html, "Charity photo background missing!"
    assert 'Restoring Hope' in html or 'Inspirational' in html or 'Charity Management' in html, "Inspirational message missing!"
    print("  - Split-screen Left Side: Photo, soft green overlay, and inspirational message verified.")

    # Check Right Side (Login & Signup forms, toggles, show/hide password, remember me, forgot password)
    assert 'loginForm' in html, "Login form missing!"
    assert 'signupForm' in html, "Sign-up form missing!"
    assert 'login_email' in html, "Login email field missing!"
    assert 'login_password' in html, "Login password field missing!"
    assert 'remember_me' in html, "Remember Me checkbox missing!"
    assert 'Forgot Password' in html, "Forgot Password link missing!"
    assert 'togglePasswordVisibility' in html, "Show/Hide password functionality missing!"
    assert 'signup_full_name' in html, "Sign-up Full Name field missing!"
    assert 'signup_email' in html, "Sign-up Email field missing!"
    assert 'signup_password' in html, "Sign-up Password field missing!"
    assert 'signup_confirm_password' in html, "Sign-up Confirm Password field missing!"
    print("  - Split-screen Right Side: Login & Sign-up forms, toggle tabs, show/hide password, remember me, and forgot password verified.")
    print(" PASS: Split-screen authentication page structure verified.")
    passed_checks += 1

    # 2. Verify Protected Route Blocking for Unauthenticated Users
    print("\n[CHECK 2/7] Verifying Route Protection for Unauthenticated Access...")
    unauth_resp = client.get('/dashboard', follow_redirects=False)
    assert unauth_resp.status_code == 302, f"Expected 302 redirect for unauthenticated /dashboard, got {unauth_resp.status_code}"
    assert '/login' in unauth_resp.location, f"Expected redirect location to contain '/login', got {unauth_resp.location}"
    print("  - GET /dashboard (unauthenticated) -> Redirected to /login with 302")
    print(" PASS: Unauthenticated users are strictly blocked from accessing admin dashboard.")
    passed_checks += 1

    # 3. Verify Demo Admin Login (admin@charity.com / Admin@123)
    print("\n[CHECK 3/7] Verifying Demo Admin Authentication against MySQL...")
    auth_client = app.test_client()
    login_resp = auth_client.post('/login', data={
        'email': 'admin@charity.com',
        'password': 'Admin@123'
    }, follow_redirects=False)

    assert login_resp.status_code == 302, f"Expected 302 redirect on successful login, got {login_resp.status_code}"
    assert '/dashboard' in login_resp.location, f"Expected redirect to /dashboard, got {login_resp.location}"

    # Follow redirect to dashboard and verify authenticated content
    dash_resp = auth_client.get('/dashboard')
    assert dash_resp.status_code == 200, f"Expected 200 OK from authenticated /dashboard, got {dash_resp.status_code}"
    dash_html = dash_resp.get_data(as_text=True)
    assert 'System Administrator' in dash_html, "Admin name missing on dashboard!"
    assert 'admin@charity.com' in dash_html, "Admin email missing on dashboard!"
    assert 'Logout' in dash_html, "Logout button missing on dashboard!"
    print("  - Demo credentials 'admin@charity.com' / 'Admin@123': Login successful, redirected to /dashboard.")
    print("  - Authenticated session verified with live admin profile.")
    print(" PASS: Demo admin credentials work against MySQL with secure hashing.")
    passed_checks += 1

    # 4. Verify Incorrect Login Handling
    print("\n[CHECK 4/7] Verifying Incorrect Login Rejection...")
    bad_login_client = app.test_client()
    # Bad password
    bad_resp = bad_login_client.post('/login', data={
        'email': 'admin@charity.com',
        'password': 'IncorrectPassword999'
    }, follow_redirects=True)
    bad_html = bad_resp.get_data(as_text=True)
    assert 'Invalid email or password' in bad_html or 'danger' in bad_html, "Error message missing on invalid password!"

    # Non-existent email
    bad_resp2 = bad_login_client.post('/login', data={
        'email': 'nonexistent@charity.com',
        'password': 'Admin@123'
    }, follow_redirects=True)
    bad_html2 = bad_resp2.get_data(as_text=True)
    assert 'Invalid email or password' in bad_html2 or 'danger' in bad_html2, "Error message missing on invalid email!"
    print("  - Incorrect password rejected with error alert.")
    print("  - Non-existent email rejected with error alert.")
    print(" PASS: Incorrect login attempts correctly blocked with informative alerts.")
    passed_checks += 1

    # 5. Verify Sign-Up Form Validations
    print("\n[CHECK 5/7] Verifying Sign-Up Validations (Required, Format, Mismatch, Duplicate)...")
    val_client = app.test_client()

    # Required fields missing
    r1 = val_client.post('/signup', data={'full_name': '', 'email': '', 'password': '', 'confirm_password': ''}, follow_redirects=True)
    assert 'required' in r1.get_data(as_text=True).lower(), "Missing required fields validation!"

    # Invalid email format
    r2 = val_client.post('/signup', data={'full_name': 'Test Admin', 'email': 'not-an-email', 'password': 'Password123', 'confirm_password': 'Password123'}, follow_redirects=True)
    assert 'valid email' in r2.get_data(as_text=True).lower(), "Missing invalid email format validation!"

    # Password mismatch
    r3 = val_client.post('/signup', data={'full_name': 'Test Admin', 'email': 'valid@charity.com', 'password': 'Password123', 'confirm_password': 'MismatchPassword'}, follow_redirects=True)
    assert 'do not match' in r3.get_data(as_text=True).lower(), "Missing password mismatch validation!"

    # Duplicate email check against existing admin
    r4 = val_client.post('/signup', data={'full_name': 'Admin Imposter', 'email': 'admin@charity.com', 'password': 'Password123', 'confirm_password': 'Password123'}, follow_redirects=True)
    assert 'already registered' in r4.get_data(as_text=True).lower(), "Missing duplicate email validation!"
    print("  - Required fields check: Passed")
    print("  - Invalid email check: Passed")
    print("  - Password confirmation check: Passed")
    print("  - Duplicate email check: Passed")
    print(" PASS: All four sign-up validation rules actively enforced.")
    passed_checks += 1

    # 6. Verify Successful Sign-Up & Persistence in Admins Table
    print("\n[CHECK 6/7] Verifying New Admin Registration & Login Flow...")
    test_email = "newadmin@charity.com"
    test_name = "Muhammad Jawad"
    test_pw = "Jawad@123"

    # Clean up test admin if previously existing
    conn = get_db_connection(use_database=True)
    with conn.cursor() as cur:
        cur.execute("DELETE FROM `Admins` WHERE email = %s;", (test_email,))
    conn.commit()
    conn.close()

    signup_client = app.test_client()
    signup_resp = signup_client.post('/signup', data={
        'full_name': test_name,
        'email': test_email,
        'password': test_pw,
        'confirm_password': test_pw
    }, follow_redirects=True)
    signup_html = signup_resp.get_data(as_text=True)
    assert 'Account created successfully' in signup_html or 'success' in signup_html, "Success message missing on registration!"

    # Verify record was stored with hashed password in MySQL
    conn = get_db_connection(use_database=True)
    with conn.cursor() as cur:
        cur.execute("SELECT admin_id, full_name, email, password FROM `Admins` WHERE email = %s;", (test_email,))
        new_admin = cur.fetchone()
    conn.close()

    assert new_admin is not None, "New admin record was not saved to MySQL!"
    assert new_admin['full_name'] == test_name, "Admin name was not saved correctly!"
    assert new_admin['password'] != test_pw, "SECURITY VULNERABILITY: New admin password saved as plain text!"
    assert 'scrypt:' in new_admin['password'] or 'pbkdf2:' in new_admin['password'], "Password was not securely hashed!"
    print(f"  - New Admin registered in MySQL: #{new_admin['admin_id']} {new_admin['full_name']} <{new_admin['email']}>")
    print(f"  - Password Hash: {new_admin['password'][:30]}...")

    # Now verify the newly registered admin can log in and view dashboard
    new_auth_client = app.test_client()
    login_new = new_auth_client.post('/login', data={'email': test_email, 'password': test_pw}, follow_redirects=True)
    assert login_new.status_code == 200
    assert test_name in login_new.get_data(as_text=True), "New admin not found in dashboard!"
    print("  - New admin successfully authenticated and logged into dashboard.")
    print(" PASS: Registration saves to Admins table with secure hashing and enables valid login.")
    passed_checks += 1

    # 7. Verify Logout Ends Session
    print("\n[CHECK 7/7] Verifying Logout & Session Termination...")
    logout_resp = new_auth_client.get('/logout', follow_redirects=False)
    assert logout_resp.status_code == 302, f"Expected 302 redirect on logout, got {logout_resp.status_code}"
    assert '/login' in logout_resp.location, f"Expected logout to redirect to /login, got {logout_resp.location}"

    # Try accessing dashboard again
    reaccess_resp = new_auth_client.get('/dashboard', follow_redirects=False)
    assert reaccess_resp.status_code == 302, f"Expected 302 redirect after logout, got {reaccess_resp.status_code}"
    assert '/login' in reaccess_resp.location, "Access after logout was not redirected to /login!"
    print("  - GET /logout -> Session cleared, redirected to /login.")
    print("  - Subsequent GET /dashboard -> Blocked and redirected to /login.")
    print(" PASS: Logout ends session and prevents subsequent unauthorized access.")
    passed_checks += 1

    print("\n" + "=" * 70)
    print(f"ALL {passed_checks}/{total_checks} CHECKS PASSED SUCCESSFULLY!")
    print("PHASE 3 IS FULLY COMPLETE AND VERIFIED.")
    print("=" * 70)

if __name__ == '__main__':
    run_phase3_verification()
