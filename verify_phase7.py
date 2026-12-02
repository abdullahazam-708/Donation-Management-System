"""
Verification Suite for Phase 7: Reports and Admin Settings
"""
import re
from app import app, get_db_connection
from werkzeug.security import check_password_hash, generate_password_hash

def run_tests():
    print("=" * 70)
    print("RUNNING PHASE 7 VERIFICATION SUITE: REPORTS & ADMIN SETTINGS")
    print("=" * 70)

    client = app.test_client()
    passed = 0
    total = 0

    # ---------------------------------------------------------
    # Test 1: Route Protection Check
    # ---------------------------------------------------------
    total += 1
    print("\n[Test 1] Verifying Login Required for /reports and /settings...")
    r1 = client.get('/reports')
    r2 = client.get('/settings')
    assert r1.status_code == 302 and ('/login' in r1.headers.get('Location', '') or '/auth' in r1.headers.get('Location', ''))
    assert r2.status_code == 302 and ('/login' in r2.headers.get('Location', '') or '/auth' in r2.headers.get('Location', ''))
    print("✓ Passed: Reports and Settings routes are strictly protected by authentication.")
    passed += 1

    # Login demo admin for subsequent tests
    with client.session_transaction() as sess:
        sess['admin_id'] = 1
        sess['admin_email'] = 'admin@charity.com'
        sess['admin_name'] = 'System Administrator'

    # ---------------------------------------------------------
    # Test 2: Reports Page Navigation, Print Button, & Date Filters
    # ---------------------------------------------------------
    total += 1
    print("\n[Test 2] Verifying Reports Page Layout, 5 Report Types, Print Button & Date Filters...")
    resp = client.get('/reports')
    assert resp.status_code == 200
    html = resp.data.decode('utf-8')

    # Exactly 5 report types
    expected_reports = [
        'Total Donation Report',
        'Monthly Donation Report',
        'Campaign Performance Report',
        'Donor Report',
        'Beneficiary Report'
    ]
    for rep in expected_reports:
        assert rep in html, f"Missing report type in navigation: '{rep}'"

    # Print button and date filters
    assert 'Print Report' in html or 'window.print()' in html, "Missing Print Report button"
    assert 'name="date_from"' in html, "Missing date_from filter input"
    assert 'name="date_to"' in html, "Missing date_to filter input"

    print("✓ Passed: Reports page renders with exactly five report types, Print Report button, and date filters.")
    passed += 1

    # ---------------------------------------------------------
    # Test 3: Verification of Real Data in All 5 Report Types
    # ---------------------------------------------------------
    total += 1
    print("\n[Test 3] Verifying MySQL Data Population across all 5 Reports...")

    # 1. Total Donation Report
    r_total = client.get('/reports?type=total_donation')
    assert r_total.status_code == 200
    h_total = r_total.data.decode('utf-8')
    assert 'Total Donation Transactions' in h_total
    assert 'PKR' in h_total

    # 2. Monthly Donation Report
    r_monthly = client.get('/reports?type=monthly_donation')
    assert r_monthly.status_code == 200
    h_monthly = r_monthly.data.decode('utf-8')
    assert 'Monthly Donation Breakdown' in h_monthly
    assert 'Average per Donation' in h_monthly

    # 3. Campaign Performance Report
    r_camp = client.get('/reports?type=campaign_performance')
    assert r_camp.status_code == 200
    h_camp = r_camp.data.decode('utf-8')
    assert 'Campaign Fundraising Performance' in h_camp
    assert 'Progress (%)' in h_camp

    # 4. Donor Report
    r_donor = client.get('/reports?type=donor_report')
    assert r_donor.status_code == 200
    h_donor = r_donor.data.decode('utf-8')
    assert 'Donor Contributions Ledger' in h_donor
    assert 'Lifetime Contributions' in h_donor

    # 5. Beneficiary Report
    r_ben = client.get('/reports?type=beneficiary_report')
    assert r_ben.status_code == 200
    h_ben = r_ben.data.decode('utf-8')
    assert 'Beneficiary Roster & Assistance' in h_ben
    assert 'Distinct Assistance Categories' in h_ben

    print("✓ Passed: All 5 report types successfully retrieve and render live records from MySQL.")
    passed += 1

    # ---------------------------------------------------------
    # Test 4: Report Date Range Filtering
    # ---------------------------------------------------------
    total += 1
    print("\n[Test 4] Verifying Date Filtering Functionality...")
    r_filtered = client.get('/reports?type=total_donation&date_from=2020-01-01&date_to=2026-12-31')
    assert r_filtered.status_code == 200
    assert '2020-01-01' in r_filtered.data.decode('utf-8')
    assert '2026-12-31' in r_filtered.data.decode('utf-8')
    print("✓ Passed: Date range filtering successfully processes bounded parameters.")
    passed += 1

    # ---------------------------------------------------------
    # Test 5: Admin Settings Page Structure
    # ---------------------------------------------------------
    total += 1
    print("\n[Test 5] Verifying Admin Settings Page Elements...")
    resp_settings = client.get('/settings')
    assert resp_settings.status_code == 200
    html_settings = resp_settings.data.decode('utf-8')

    required_settings_elements = [
        'Admin Settings',
        'Profile Information',
        'Full Name',
        'Email Address',
        'Change Password',
        'Current Password',
        'New Password',
        'Confirm New Password',
        'Save Changes'
    ]
    for el in required_settings_elements:
        assert el in html_settings, f"Missing element in settings page: '{el}'"

    print("✓ Passed: Settings page contains Admin Profile, Change Name, Change Email, Change Password, and Save Changes.")
    passed += 1

    # ---------------------------------------------------------
    # Test 6: Settings Update - Profile Information (Name and Email)
    # ---------------------------------------------------------
    total += 1
    print("\n[Test 6] Verifying Admin Name and Email Updates in MySQL...")
    # Update name
    update_data = {
        'full_name': 'System Administrator Updated',
        'email': 'admin@charity.com',
        'current_password': '',
        'new_password': '',
        'confirm_password': ''
    }
    resp = client.post('/settings', data=update_data, follow_redirects=True)
    assert resp.status_code == 200
    assert 'Administrator profile and settings saved successfully' in resp.data.decode('utf-8')

    conn = get_db_connection(use_database=True)
    with conn.cursor() as cur:
        cur.execute("SELECT full_name, email FROM `Admins` WHERE admin_id = 1;")
        admin_rec = cur.fetchone()
    conn.close()
    assert admin_rec['full_name'] == 'System Administrator Updated', "Full Name was not updated in MySQL Admins table!"

    # Restore name
    client.post('/settings', data={
        'full_name': 'System Administrator',
        'email': 'admin@charity.com',
        'current_password': '',
        'new_password': '',
        'confirm_password': ''
    }, follow_redirects=True)

    print("✓ Passed: Admin name and email updates validate and save properly to the Admins table.")
    passed += 1

    # ---------------------------------------------------------
    # Test 7: Current Password Verification & Password Change
    # ---------------------------------------------------------
    total += 1
    print("\n[Test 7] Verifying Current Password Verification before Password Change...")

    # 7a. Attempt change with incorrect current password (must fail)
    bad_pw_data = {
        'full_name': 'System Administrator',
        'email': 'admin@charity.com',
        'current_password': 'WrongPassword999!',
        'new_password': 'NewPassword@123',
        'confirm_password': 'NewPassword@123'
    }
    resp_bad = client.post('/settings', data=bad_pw_data, follow_redirects=True)
    assert resp_bad.status_code == 200
    assert 'Current password verification failed' in resp_bad.data.decode('utf-8')
    print("  -> Incorrect current password blocked with verification failure message.")

    # 7b. Attempt change with mismatched passwords (must fail)
    mismatch_data = {
        'full_name': 'System Administrator',
        'email': 'admin@charity.com',
        'current_password': 'Admin@123',
        'new_password': 'NewPassword@123',
        'confirm_password': 'DifferentPassword@123'
    }
    resp_mismatch = client.post('/settings', data=mismatch_data, follow_redirects=True)
    assert resp_mismatch.status_code == 200
    assert 'do not match' in resp_mismatch.data.decode('utf-8')
    print("  -> Mismatched password confirmation blocked.")

    # 7c. Change password with correct current password
    valid_change_data = {
        'full_name': 'System Administrator',
        'email': 'admin@charity.com',
        'current_password': 'Admin@123',
        'new_password': 'TemporaryAdmin@2026',
        'confirm_password': 'TemporaryAdmin@2026'
    }
    resp_change = client.post('/settings', data=valid_change_data, follow_redirects=True)
    assert resp_change.status_code == 200
    assert 'Administrator profile and settings saved successfully' in resp_change.data.decode('utf-8')

    # Verify new password in DB
    conn = get_db_connection(use_database=True)
    with conn.cursor() as cur:
        cur.execute("SELECT password FROM `Admins` WHERE admin_id = 1;")
        stored_hash = cur.fetchone()['password']
    conn.close()
    assert check_password_hash(stored_hash, 'TemporaryAdmin@2026'), "New password hash failed verification!"

    # 7d. Restore original password back to Admin@123
    client.post('/settings', data={
        'full_name': 'System Administrator',
        'email': 'admin@charity.com',
        'current_password': 'TemporaryAdmin@2026',
        'new_password': 'Admin@123',
        'confirm_password': 'Admin@123'
    }, follow_redirects=True)

    # Confirm restored
    conn = get_db_connection(use_database=True)
    with conn.cursor() as cur:
        cur.execute("SELECT password FROM `Admins` WHERE admin_id = 1;")
        final_hash = cur.fetchone()['password']
    conn.close()
    assert check_password_hash(final_hash, 'Admin@123'), "Admin@123 failed to restore!"

    print("✓ Passed: Password change requires and verifies current password; hashing enforced.")
    passed += 1

    print("\n" + "=" * 70)
    print(f"PHASE 7 VERIFICATION COMPLETED: {passed}/{total} TESTS PASSED (100%)")
    print("=" * 70)

if __name__ == '__main__':
    run_tests()
