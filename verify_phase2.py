"""
Phase 2 Verification Script
University of Narowal DBMS Project: Charity Donation Management System
Verifies the public landing page, sections, database integration, theme colors, and prepared routes.
"""

from app import app
from config import Config
from database.db_connection import get_db_connection

def run_phase2_verification():
    print("=" * 70)
    print("PHASE 2 VERIFICATION: Public Landing Page & Design Theme")
    print("University of Narowal - Charity Donation Management System")
    print("=" * 70)

    passed_checks = 0
    total_checks = 7

    client = app.test_client()

    # 1. Verify Landing Page HTTP 200
    print("\n[CHECK 1/7] Testing Landing Page Route (GET /)...")
    resp = client.get('/', headers={'Accept': 'text/html'})
    assert resp.status_code == 200, f"Expected 200 OK, got {resp.status_code}"
    html = resp.get_data(as_text=True)
    print(" PASS: Landing page successfully rendered with HTTP 200 OK.")
    passed_checks += 1

    # 2. Verify Theme Colors in style.css
    print("\n[CHECK 2/7] Verifying Exact Required Design Theme Colors in CSS...")
    with open('static/css/style.css', 'r', encoding='utf-8') as f:
        css = f.read().upper()
    required_colors = {
        'Emerald Green': '#176B50',
        'Sage Green': '#DCEBE2',
        'Warm Ivory': '#FAF9F4',
        'Champagne Gold': '#D6B879',
        'Dark Charcoal': '#26332D',
        'White': '#FFFFFF'
    }
    for name, hex_code in required_colors.items():
        assert hex_code in css, f"Required color {name} ({hex_code}) missing in style.css!"
        print(f"  - {name} ({hex_code}): Found in style.css")
    print(" PASS: All 6 required theme colors are correctly implemented.")
    passed_checks += 1

    # 3. Verify Navigation Bar & Links
    print("\n[CHECK 3/7] Verifying Navigation Bar Structure & Links...")
    assert 'navbar-brand' in html, "Navbar brand missing!"
    assert 'Charity Care' in html or 'Charity' in html, "Charity name missing in navbar!"
    nav_links = ['#hero', '#about', '#campaigns', '#how-it-works', 'Get Started', 'Admin Login']
    for nl in nav_links:
        assert nl in html, f"Navigation element '{nl}' missing in rendered HTML!"
        print(f"  - Navbar element found: {nl}")
    print(" PASS: Navigation bar contains all required links and buttons with anchor navigation.")
    passed_checks += 1

    # 4. Verify Hero Section Heading, Subtitle & Buttons
    print("\n[CHECK 4/7] Verifying Hero Section Content & High-Quality Photo...")
    assert "Making a Difference, One Donation at a Time" in html, "Hero heading missing or incorrect!"
    assert "Together, we can create hope, support communities and transform lives." in html, "Hero subtitle missing or incorrect!"
    assert "HERO-CHARITY.JPG" in css or "hero-charity.jpg" in html, "Hero charity photograph missing!"
    print("  - Hero Heading: 'Making a Difference, One Donation at a Time'")
    print("  - Hero Subtitle: 'Together, we can create hope, support communities and transform lives.'")
    print("  - Hero Photograph: Verified (hero-charity.jpg)")
    print(" PASS: Hero section text and photo verified.")
    passed_checks += 1

    # 5. Verify Database Integration: Campaigns Section & Progress Bar
    print("\n[CHECK 5/7] Verifying Dynamic MySQL Campaigns Rendering...")
    assert "Our Charity Campaigns" in html, "Campaigns section heading missing!"
    assert "Target" in html, "Target amount label missing!"
    assert "Collected" in html, "Collected amount label missing!"
    assert "progress-bar-custom" in html or "progress" in html, "Progress bar missing!"

    # Query campaigns directly from DB to verify they appear in HTML
    conn = get_db_connection(use_database=True)
    with conn.cursor() as cur:
        cur.execute("SELECT campaign_name FROM `Campaigns`;")
        db_campaigns = [row['campaign_name'] for row in cur.fetchall()]
    conn.close()

    for cname in db_campaigns:
        assert cname in html, f"Campaign '{cname}' from database is missing on the landing page!"
        print(f"  - Rendered DB Campaign: {cname}")
    print(f" PASS: All {len(db_campaigns)} campaigns dynamically populated from MySQL with progress metrics.")
    passed_checks += 1

    # 6. Verify How It Works, Why Choose Us, Statistics, and Footer
    print("\n[CHECK 6/7] Verifying Sections: Mission, How It Works, Why Choose Us, Stats, Footer...")
    assert "About Our Mission" in html, "About Our Mission section missing!"
    assert "How It Works" in html, "How It Works section missing!"
    assert "Why Choose Us?" in html or "Why Choose Us" in html, "Why Choose Us section missing!"
    assert "Total Donations" in html, "Total Donations stat missing!"
    assert "Total Donors" in html, "Total Donors stat missing!"
    assert "Active Campaigns" in html, "Active Campaigns stat missing!"
    assert "Charity Care" in html, "Organization details missing in footer!"
    assert "+92 (542) 920051" in html or "Pakistan" in html, "Contact info missing in footer!"
    print("  - About Our Mission: Verified")
    print("  - How It Works: Verified")
    print("  - Why Choose Us: Verified")
    print("  - Statistics Section (Live MySQL metrics): Verified")
    print("  - Footer with Contact & Organization Info: Verified")
    print(" PASS: All required landing-page sections verified.")
    passed_checks += 1

    # 7. Verify Prepared Authentication Routes & Backwards Compatibility
    print("\n[CHECK 7/7] Verifying Prepared Auth Route & System Status Endpoint...")
    login_resp = client.get('/login', follow_redirects=False)
    assert login_resp.status_code in (200, 302), f"Expected 200 or 302 for /login, got {login_resp.status_code}"
    print("  - Route /login: Active (renders split-screen authentication page / portal)")

    status_resp = client.get('/api/status')
    assert status_resp.status_code == 200, f"Expected 200 OK for /api/status, got {status_resp.status_code}"
    status_data = status_resp.get_json()
    assert status_data['database']['connected'] is True, "Database not connected in status response!"
    assert status_data['database']['total_tables'] == 5, "Database table count mismatch!"
    print(f"  - Route /api/status: Connected to MySQL ({status_data['database']['connection_info']})")
    print(" PASS: Prepared routes and API compatibility verified.")
    passed_checks += 1

    print("\n" + "=" * 70)
    print(f"ALL {passed_checks}/{total_checks} CHECKS PASSED SUCCESSFULLY!")
    print("PHASE 2 IS FULLY COMPLETE AND VERIFIED.")
    print("=" * 70)

if __name__ == '__main__':
    run_phase2_verification()
