"""
Comprehensive Verification Script for Phase 1
University of Narowal DBMS Project: Charity Donation Management System
"""

import sys
import pymysql
from werkzeug.security import check_password_hash
from app import app
from config import Config
from database.db_connection import get_db_connection, test_connection
from database.init_db import initialize_database, seed_sample_data

def run_verification():
    print("=" * 70)
    print("PHASE 1 VERIFICATION: Charity Donation Management System")
    print("University of Narowal - DBMS Project")
    print("=" * 70)
    
    passed_checks = 0
    total_checks = 6

    # 1. Verify MySQL Connection
    print("\n[CHECK 1/6] Testing MySQL Connection...")
    success, msg = test_connection()
    assert success, f"MySQL connection failed: {msg}"
    print(f" PASS: {msg}")
    passed_checks += 1

    # 2. Verify Table Existence (Exactly 5 tables)
    print("\n[CHECK 2/6] Verifying Table Existence and Exact Count...")
    conn = get_db_connection(use_database=True)
    expected_tables = {'admins', 'donors', 'campaigns', 'donations', 'beneficiaries'}
    try:
        with conn.cursor() as cursor:
            cursor.execute("""
                SELECT table_name 
                FROM information_schema.tables 
                WHERE table_schema = %s;
            """, (Config.DB_NAME,))
            existing_tables = {row['TABLE_NAME'].lower() for row in cursor.fetchall()}
            
            print(f" Detected Tables: {existing_tables}")
            assert expected_tables == existing_tables, f"Tables mismatch! Expected: {expected_tables}, Found: {existing_tables}"
            assert len(existing_tables) == 5, f"Expected exactly 5 tables, found {len(existing_tables)}"
            print(" PASS: Exactly 5 tables found (Admins, Donors, Campaigns, Donations, Beneficiaries).")
            passed_checks += 1

            # 3. Verify Foreign-Key Relationships
            print("\n[CHECK 3/6] Verifying Foreign Key Constraints...")
            cursor.execute("""
                SELECT 
                    TABLE_NAME, COLUMN_NAME, CONSTRAINT_NAME, 
                    REFERENCED_TABLE_NAME, REFERENCED_COLUMN_NAME
                FROM 
                    information_schema.KEY_COLUMN_USAGE
                WHERE 
                    TABLE_SCHEMA = %s AND REFERENCED_TABLE_NAME IS NOT NULL;
            """, (Config.DB_NAME,))
            fk_rows = cursor.fetchall()
            print(" Foreign Key Constraints registered in schema:")
            for fk in fk_rows:
                print(f"  - {fk['TABLE_NAME']}.{fk['COLUMN_NAME']} -> {fk['REFERENCED_TABLE_NAME']}.{fk['REFERENCED_COLUMN_NAME']} ({fk['CONSTRAINT_NAME']})")

            # Test foreign key enforcement by attempting invalid insert
            try:
                cursor.execute("""
                    INSERT INTO `Donations` (donor_id, campaign_id, donation_amount, donation_date, payment_method, donation_status)
                    VALUES (999999, 999999, 500.00, NOW(), 'Test', 'Completed');
                """)
                conn.commit()
                fk_enforced = False
            except pymysql.err.IntegrityError:
                fk_enforced = True
                conn.rollback()

            assert fk_enforced, "Foreign key constraint was NOT enforced on invalid insertion!"
            print(" PASS: Foreign key constraints are correctly defined and actively enforced by MySQL InnoDB.")
            passed_checks += 1

            # 4. Verify Sample Records
            print("\n[CHECK 4/6] Verifying Sample Record Counts...")
            counts = {}
            for t in ['Admins', 'Donors', 'Campaigns', 'Donations', 'Beneficiaries']:
                cursor.execute(f"SELECT COUNT(*) AS total FROM `{t}`;")
                counts[t] = cursor.fetchone()['total']
                print(f"  - {t}: {counts[t]} records")

            assert counts['Admins'] >= 1, f"Expected at least 1 Admin, found {counts['Admins']}"
            assert counts['Donors'] >= 8, f"Expected at least 8 Donors, found {counts['Donors']}"
            assert counts['Campaigns'] >= 5, f"Expected at least 5 Campaigns, found {counts['Campaigns']}"
            assert counts['Donations'] >= 10, f"Expected at least 10 Donations, found {counts['Donations']}"
            assert counts['Beneficiaries'] >= 8, f"Expected at least 8 Beneficiaries, found {counts['Beneficiaries']}"
            print(" PASS: All tables meet or exceed required sample record quotas.")
            passed_checks += 1

            # 5. Verify Password Hashing
            print("\n[CHECK 5/6] Verifying Secure Password Hashing for Administrator...")
            cursor.execute("SELECT full_name, email, password FROM `Admins` WHERE email = 'admin@charity.com';")
            admin = cursor.fetchone()
            assert admin is not None, "Demo admin 'admin@charity.com' was not found!"
            assert admin['password'] != 'Admin@123', "SECURITY VULNERABILITY: Password is stored in plain text!"
            assert check_password_hash(admin['password'], 'Admin@123'), "Password hash failed verification against 'Admin@123'!"
            assert not check_password_hash(admin['password'], 'WrongPassword123'), "Password hash falsely validated incorrect password!"
            print(f"  Admin: {admin['full_name']} <{admin['email']}>")
            print(f"  Stored Hash (truncated): {admin['password'][:30]}...")
            print(" PASS: Administrator password is securely hashed and successfully verified.")
            passed_checks += 1

    finally:
        conn.close()

    # 6. Verify Flask Starts and Responds
    print("\n[CHECK 6/6] Verifying Flask Application Starts Successfully...")
    with app.test_client() as client:
        response = client.get('/')
        assert response.status_code == 200, f"Flask returned status {response.status_code}"
        data = response.get_json()
        assert data['status'] == 'Completed', "Flask index response status is not 'Completed'"
        assert data['database']['connected'] is True, "Flask did not confirm database connectivity"
        assert data['admin_verification']['password_hash_verified'] is True, "Flask admin verification failed"
        print(f" Flask response code: {response.status_code}")
        print(f" Flask response body: {data}")
        print(" PASS: Flask application starts successfully and endpoint responds.")
        passed_checks += 1

    print("\n" + "=" * 70)
    print(f"ALL {passed_checks}/{total_checks} CHECKS PASSED SUCCESSFULLY!")
    print("PHASE 1 IS FULLY COMPLETE AND VERIFIED.")
    print("=" * 70)

if __name__ == '__main__':
    run_verification()
