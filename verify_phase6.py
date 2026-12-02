"""
Verification Suite for Phase 6: Campaign and Beneficiary Management
"""
import sys
import json
from app import app, get_db_connection

def run_tests():
    print("=" * 70)
    print("RUNNING PHASE 6 VERIFICATION SUITE")
    print("=" * 70)

    client = app.test_client()
    passed = 0
    total = 0

    # ---------------------------------------------------------
    # Test 1: Route Protection & Authentication Check
    # ---------------------------------------------------------
    total += 1
    print("\n[Test 1] Verifying Login Required for Campaign & Beneficiary Routes...")
    r1 = client.get('/campaign-management')
    r2 = client.get('/beneficiary-management')
    assert r1.status_code == 302 and ('/login' in r1.headers.get('Location', '') or '/auth' in r1.headers.get('Location', '')), "Unauthenticated /campaign-management must redirect to login"
    assert r2.status_code == 302 and ('/login' in r2.headers.get('Location', '') or '/auth' in r2.headers.get('Location', '')), "Unauthenticated /beneficiary-management must redirect to login"
    print("✓ Passed: All Campaign and Beneficiary routes are strictly protected by authentication.")
    passed += 1

    # Login demo admin for remaining tests
    with client.session_transaction() as sess:
        sess['admin_id'] = 1
        sess['admin_email'] = 'admin@charity.com'
        sess['admin_name'] = 'System Administrator'

    # ---------------------------------------------------------
    # Test 2: Campaign Management Page Rendering & Columns
    # ---------------------------------------------------------
    total += 1
    print("\n[Test 2] Verifying Campaign Management Page and Required Columns...")
    resp = client.get('/campaign-management')
    assert resp.status_code == 200, f"Expected 200, got {resp.status_code}"
    html = resp.data.decode('utf-8')

    required_campaign_elements = [
        'Campaign Management',
        'Campaign ID',
        'Campaign Name',
        'Description',
        'Target Amount',
        'Collected Amount',
        'Start Date',
        'End Date',
        'Campaign Status',
        'Actions',
        'Track Campaign Progress',
        'progress-bar'
    ]
    for el in required_campaign_elements:
        assert el in html, f"Missing required campaign page element: '{el}'"

    print("✓ Passed: Campaign Management page contains all required table columns, cards, and progress bars.")
    passed += 1

    # ---------------------------------------------------------
    # Test 3: Campaign Creation & API Retrieval
    # ---------------------------------------------------------
    total += 1
    print("\n[Test 3] Verifying Campaign Creation and JSON Details API...")
    create_data = {
        'campaign_name': 'Test Emergency Winter Aid 2026',
        'description': 'Targeted winter package distribution for northern families.',
        'target_amount': '350000.00',
        'start_date': '2026-12-01',
        'end_date': '2026-12-31',
        'campaign_status': 'Active'
    }
    resp = client.post('/campaigns/create', data=create_data, follow_redirects=True)
    assert resp.status_code == 200
    assert 'Test Emergency Winter Aid 2026' in resp.data.decode('utf-8')

    conn = get_db_connection(use_database=True)
    with conn.cursor() as cur:
        cur.execute("SELECT campaign_id, target_amount, campaign_status FROM `Campaigns` WHERE campaign_name = %s;", ('Test Emergency Winter Aid 2026',))
        created_camp = cur.fetchone()
    conn.close()
    assert created_camp is not None, "Created campaign was not found in database!"
    test_camp_id = created_camp['campaign_id']

    # Fetch via API
    api_resp = client.get(f'/api/campaigns/{test_camp_id}')
    assert api_resp.status_code == 200
    api_data = json.loads(api_resp.data.decode('utf-8'))
    assert api_data['success'] is True
    assert api_data['campaign']['campaign_name'] == 'Test Emergency Winter Aid 2026'
    assert float(api_data['campaign']['target_amount']) == 350000.00
    print(f"✓ Passed: Campaign #{test_camp_id} created and verified via API.")
    passed += 1

    # ---------------------------------------------------------
    # Test 4: Campaign Edit & Relational Deletion Protection
    # ---------------------------------------------------------
    total += 1
    print("\n[Test 4] Verifying Campaign Edit and Foreign Key Integrity Protection...")
    # 4a. Edit
    edit_data = {
        'campaign_name': 'Test Emergency Winter Aid 2026 - Updated',
        'description': 'Updated scope for cold relief.',
        'target_amount': '400000.00',
        'start_date': '2026-12-01',
        'end_date': '2026-12-31',
        'campaign_status': 'Active'
    }
    resp = client.post(f'/campaigns/edit/{test_camp_id}', data=edit_data, follow_redirects=True)
    assert resp.status_code == 200
    assert 'Test Emergency Winter Aid 2026 - Updated' in resp.data.decode('utf-8')

    # 4b. Deletion Protection check: Campaign #1 has linked donations
    resp_del_blocked = client.post('/campaigns/delete/1', follow_redirects=True)
    assert resp_del_blocked.status_code == 200
    assert 'Cannot delete campaign #1' in resp_del_blocked.data.decode('utf-8')
    print("  -> Deletion of campaign with linked donations correctly blocked by relational checks.")

    # 4c. Delete the test campaign that has no donations
    resp_del_ok = client.post(f'/campaigns/delete/{test_camp_id}', follow_redirects=True)
    assert resp_del_ok.status_code == 200
    assert f'Campaign #{test_camp_id} deleted successfully' in resp_del_ok.data.decode('utf-8')
    print("✓ Passed: Campaign Edit, Deletion Protection, and Deletion verified.")
    passed += 1

    # ---------------------------------------------------------
    # Test 5: Beneficiary Management Page Rendering & Columns
    # ---------------------------------------------------------
    total += 1
    print("\n[Test 5] Verifying Beneficiary Management Page and Table Columns...")
    resp = client.get('/beneficiary-management')
    assert resp.status_code == 200
    html = resp.data.decode('utf-8')

    required_beneficiary_cols = [
        'Beneficiary Management',
        'Beneficiary ID',
        'Full Name',
        'Contact Number',
        'Address',
        'Category',
        'Assistance Required',
        'Registration Date',
        'Actions',
        'Filter by Category'
    ]
    for col in required_beneficiary_cols:
        assert col in html, f"Missing required beneficiary table column/element: '{col}'"

    print("✓ Passed: Beneficiary Management page contains all required columns and category filter.")
    passed += 1

    # ---------------------------------------------------------
    # Test 6: Beneficiary Full CRUD & Filter
    # ---------------------------------------------------------
    total += 1
    print("\n[Test 6] Verifying Beneficiary CRUD & Category Filter...")
    # 6a. Add Beneficiary
    ben_data = {
        'full_name': 'Zahid Mehmood Test',
        'contact_number': '+92 300 9998877',
        'address': 'Chak 12, Zafarwal, Narowal',
        'category': 'Healthcare',
        'assistance_required': 'Dialysis and kidney medicine support'
    }
    resp = client.post('/beneficiaries/add', data=ben_data, follow_redirects=True)
    assert resp.status_code == 200
    assert 'Zahid Mehmood Test' in resp.data.decode('utf-8')

    conn = get_db_connection(use_database=True)
    with conn.cursor() as cur:
        cur.execute("SELECT beneficiary_id, category FROM `Beneficiaries` WHERE full_name = %s;", ('Zahid Mehmood Test',))
        new_ben = cur.fetchone()
    conn.close()
    assert new_ben is not None
    test_ben_id = new_ben['beneficiary_id']

    # 6b. API view
    api_resp = client.get(f'/api/beneficiaries/{test_ben_id}')
    assert api_resp.status_code == 200
    api_data = json.loads(api_resp.data.decode('utf-8'))
    assert api_data['success'] is True
    assert api_data['beneficiary']['contact_number'] == '+92 300 9998877'

    # 6c. Edit
    edit_ben_data = {
        'full_name': 'Zahid Mehmood Test Updated',
        'contact_number': '+92 300 9998877',
        'address': 'Chak 12, Zafarwal, Narowal',
        'category': 'Healthcare',
        'assistance_required': 'Dialysis treatment completed; nutritional aid required'
    }
    resp = client.post(f'/beneficiaries/edit/{test_ben_id}', data=edit_ben_data, follow_redirects=True)
    assert resp.status_code == 200
    assert 'Zahid Mehmood Test Updated' in resp.data.decode('utf-8')

    # 6d. Filter by Category
    filter_resp = client.get('/beneficiary-management?category=Healthcare')
    assert filter_resp.status_code == 200
    assert 'Healthcare' in filter_resp.data.decode('utf-8')

    # 6e. Delete
    del_resp = client.post(f'/beneficiaries/delete/{test_ben_id}', follow_redirects=True)
    assert del_resp.status_code == 200
    assert f'Beneficiary #{test_ben_id} removed successfully' in del_resp.data.decode('utf-8')

    print("✓ Passed: Beneficiary Add, Details API, Edit, Category Filter, and Delete fully verified.")
    passed += 1

    # ---------------------------------------------------------
    # Test 7: Dashboard Integration Verification
    # ---------------------------------------------------------
    total += 1
    print("\n[Test 7] Verifying Dashboard Integration for Campaigns & Beneficiaries...")
    dash_resp = client.get('/dashboard')
    assert dash_resp.status_code == 200
    dash_html = dash_resp.data.decode('utf-8')

    assert 'Active Campaigns' in dash_html
    assert 'Total Beneficiaries' in dash_html
    assert 'Campaign Performance' in dash_html
    print("✓ Passed: Dashboard correctly integrates dynamic campaign and beneficiary metrics.")
    passed += 1

    print("\n" + "=" * 70)
    print(f"PHASE 6 VERIFICATION COMPLETED: {passed}/{total} TESTS PASSED (100%)")
    print("=" * 70)

if __name__ == '__main__':
    run_tests()
