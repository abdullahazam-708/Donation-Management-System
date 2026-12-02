import os
import sys
from werkzeug.security import generate_password_hash, check_password_hash

# Ensure project root is in sys.path
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

from config import Config
from database.db_connection import get_db_connection

def create_database():
    """Create charity_donation_db database if it doesn't already exist."""
    conn = get_db_connection(use_database=False)
    try:
        with conn.cursor() as cursor:
            cursor.execute(f"CREATE DATABASE IF NOT EXISTS `{Config.DB_NAME}` DEFAULT CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;")
        conn.commit()
        print(f"[OK] Database '{Config.DB_NAME}' ensured.")
    finally:
        conn.close()

def create_tables():
    """Create exactly the 5 required tables with relational constraints."""
    conn = get_db_connection(use_database=True)
    try:
        with conn.cursor() as cursor:
            # 1. Admins Table
            cursor.execute("""
            CREATE TABLE IF NOT EXISTS `Admins` (
                `admin_id` INT AUTO_INCREMENT PRIMARY KEY,
                `full_name` VARCHAR(100) NOT NULL,
                `email` VARCHAR(100) NOT NULL UNIQUE,
                `password` VARCHAR(255) NOT NULL,
                `created_at` DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP
            ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;
            """)

            # 2. Donors Table
            cursor.execute("""
            CREATE TABLE IF NOT EXISTS `Donors` (
                `donor_id` INT AUTO_INCREMENT PRIMARY KEY,
                `full_name` VARCHAR(100) NOT NULL,
                `email` VARCHAR(100) NOT NULL UNIQUE,
                `phone_number` VARCHAR(20) NOT NULL,
                `address` TEXT,
                `registration_date` DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP
            ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;
            """)

            # 3. Campaigns Table
            cursor.execute("""
            CREATE TABLE IF NOT EXISTS `Campaigns` (
                `campaign_id` INT AUTO_INCREMENT PRIMARY KEY,
                `campaign_name` VARCHAR(150) NOT NULL UNIQUE,
                `description` TEXT,
                `target_amount` DECIMAL(12, 2) NOT NULL,
                `collected_amount` DECIMAL(12, 2) NOT NULL DEFAULT 0.00,
                `start_date` DATE NOT NULL,
                `end_date` DATE NOT NULL,
                `campaign_status` VARCHAR(20) NOT NULL DEFAULT 'Active'
            ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;
            """)

            # 4. Donations Table
            cursor.execute("""
            CREATE TABLE IF NOT EXISTS `Donations` (
                `donation_id` INT AUTO_INCREMENT PRIMARY KEY,
                `donor_id` INT NOT NULL,
                `campaign_id` INT NOT NULL,
                `donation_amount` DECIMAL(10, 2) NOT NULL,
                `donation_date` DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
                `payment_method` VARCHAR(50) NOT NULL,
                `donation_status` VARCHAR(20) NOT NULL DEFAULT 'Completed',
                CONSTRAINT `fk_donations_donor` FOREIGN KEY (`donor_id`)
                    REFERENCES `Donors` (`donor_id`)
                    ON DELETE RESTRICT
                    ON UPDATE CASCADE,
                CONSTRAINT `fk_donations_campaign` FOREIGN KEY (`campaign_id`)
                    REFERENCES `Campaigns` (`campaign_id`)
                    ON DELETE RESTRICT
                    ON UPDATE CASCADE
            ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;
            """)

            # 5. Beneficiaries Table
            cursor.execute("""
            CREATE TABLE IF NOT EXISTS `Beneficiaries` (
                `beneficiary_id` INT AUTO_INCREMENT PRIMARY KEY,
                `full_name` VARCHAR(100) NOT NULL,
                `contact_number` VARCHAR(20) NOT NULL,
                `address` TEXT NOT NULL,
                `category` VARCHAR(50) NOT NULL,
                `assistance_required` TEXT NOT NULL,
                `registration_date` DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP
            ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;
            """)

        conn.commit()
        print("[OK] All 5 required tables ensured: Admins, Donors, Campaigns, Donations, Beneficiaries.")
    finally:
        conn.close()

def seed_sample_data():
    """
    Inserts sample records idempotently without duplicates:
    - 1 demo administrator (admin@charity.com / Admin@123 hashed)
    - At least 8 donors
    - At least 5 campaigns
    - At least 10 donations
    - At least 8 beneficiaries
    """
    conn = get_db_connection(use_database=True)
    try:
        with conn.cursor() as cursor:
            # 1. Seed Demo Administrator
            admin_email = "admin@charity.com"
            cursor.execute("SELECT admin_id, password FROM `Admins` WHERE email = %s;", (admin_email,))
            existing_admin = cursor.fetchone()
            if not existing_admin:
                hashed_pw = generate_password_hash("Admin@123")
                cursor.execute("""
                    INSERT INTO `Admins` (full_name, email, password)
                    VALUES (%s, %s, %s);
                """, ("System Administrator", admin_email, hashed_pw))
                print(f"[SEED] Administrator created: {admin_email} (Password hashed securely).")
            else:
                # Verify existing hash
                is_valid = check_password_hash(existing_admin['password'], "Admin@123")
                print(f"[SKIP] Administrator '{admin_email}' already exists. Password hash verification: {is_valid}.")

            # 2. Seed Donors (At least 8)
            sample_donors = [
                ("Muhammad Ali", "ali.muhammad@gmail.com", "+92-300-1234567", "Main Market, Gulberg, Lahore", "2026-01-10 10:00:00"),
                ("Fatima Zahra", "fatima.zahra@yahoo.com", "+92-321-9876543", "Sector F-7/2, Islamabad", "2026-01-15 11:30:00"),
                ("Ahmad Khan", "ahmad.khan@outlook.com", "+92-333-4567890", "Circular Road, Narowal", "2026-01-20 14:15:00"),
                ("Ayesha Siddiqa", "ayesha.siddiqa@gmail.com", "+92-312-3456789", "Clifton Block 5, Karachi", "2026-02-01 09:45:00"),
                ("Bilal Hassan", "bilal.hassan@gmail.com", "+92-345-6789012", "D-Ground, Peoples Colony, Faisalabad", "2026-02-05 16:20:00"),
                ("Zainab Bibi", "zainab.bibi@hotmail.com", "+92-301-2345678", "Kashmir Road, Sialkot", "2026-02-12 12:10:00"),
                ("Usman Tariq", "usman.tariq@gmail.com", "+92-322-8765432", "Satellite Town, Rawalpindi", "2026-02-18 15:50:00"),
                ("Maryam Nawaz", "maryam.nawaz@outlook.com", "+92-334-1122334", "Model Town, Gujranwala", "2026-02-25 13:00:00")
            ]

            donors_inserted = 0
            for name, email, phone, addr, reg_date in sample_donors:
                cursor.execute("SELECT donor_id FROM `Donors` WHERE email = %s;", (email,))
                if not cursor.fetchone():
                    cursor.execute("""
                        INSERT INTO `Donors` (full_name, email, phone_number, address, registration_date)
                        VALUES (%s, %s, %s, %s, %s);
                    """, (name, email, phone, addr, reg_date))
                    donors_inserted += 1

            print(f"[SEED] Donors: {donors_inserted} new inserted (Total in DB: {len(sample_donors)}).")

            # 3. Seed Campaigns (At least 5)
            sample_campaigns = [
                ("Emergency Medical Relief", 
                 "Providing emergency medical treatments, vital surgeries, and life-saving medicines to underprivileged patients.", 
                 500000.00, "2026-01-01", "2026-12-31", "Active"),
                ("Clean Drinking Water Initiative", 
                 "Installing solar-powered deep water filtration plants in remote rural areas of District Narowal.", 
                 750000.00, "2026-01-15", "2026-11-30", "Active"),
                ("Orphan Education Sponsorship", 
                 "Covering complete annual schooling expenses, textbooks, uniforms, and meals for orphan and deserving children.", 
                 1000000.00, "2026-01-10", "2026-12-31", "Active"),
                ("Winter Warmth Drive", 
                 "Distributing heavy winter blankets, jackets, and heating equipment to destitute families facing harsh weather.", 
                 300000.00, "2026-01-01", "2026-03-31", "Completed"),
                ("Ramadan Rashan Distribution", 
                 "Supplying comprehensive monthly grocery and food ration packages to impoverished households during Ramadan.", 
                 850000.00, "2026-02-01", "2026-05-15", "Active")
            ]

            campaigns_inserted = 0
            for title, desc, target, s_date, e_date, status in sample_campaigns:
                cursor.execute("SELECT campaign_id FROM `Campaigns` WHERE campaign_name = %s;", (title,))
                if not cursor.fetchone():
                    cursor.execute("""
                        INSERT INTO `Campaigns` (campaign_name, description, target_amount, collected_amount, start_date, end_date, campaign_status)
                        VALUES (%s, %s, %s, 0.00, %s, %s, %s);
                    """, (title, desc, target, s_date, e_date, status))
                    campaigns_inserted += 1

            print(f"[SEED] Campaigns: {campaigns_inserted} new inserted (Total in DB: {len(sample_campaigns)}).")

            # 4. Seed Donations (At least 10)
            # Retrieve map of emails to donor_ids and campaign names to campaign_ids
            cursor.execute("SELECT donor_id, email FROM `Donors`;")
            donor_map = {row['email']: row['donor_id'] for row in cursor.fetchall()}

            cursor.execute("SELECT campaign_id, campaign_name FROM `Campaigns`;")
            campaign_map = {row['campaign_name']: row['campaign_id'] for row in cursor.fetchall()}

            sample_donations = [
                ("ali.muhammad@gmail.com", "Emergency Medical Relief", 25000.00, "2026-01-15 14:30:00", "Bank Transfer", "Completed"),
                ("fatima.zahra@yahoo.com", "Clean Drinking Water Initiative", 50000.00, "2026-01-20 10:15:00", "JazzCash", "Completed"),
                ("ahmad.khan@outlook.com", "Orphan Education Sponsorship", 15000.00, "2026-01-25 16:45:00", "EasyPaisa", "Completed"),
                ("ayesha.siddiqa@gmail.com", "Winter Warmth Drive", 30000.00, "2026-02-02 11:00:00", "Credit Card", "Completed"),
                ("bilal.hassan@gmail.com", "Ramadan Rashan Distribution", 40000.00, "2026-02-08 17:20:00", "Bank Transfer", "Completed"),
                ("zainab.bibi@hotmail.com", "Emergency Medical Relief", 10000.00, "2026-02-14 13:10:00", "EasyPaisa", "Completed"),
                ("usman.tariq@gmail.com", "Clean Drinking Water Initiative", 75000.00, "2026-02-20 09:30:00", "Bank Transfer", "Completed"),
                ("maryam.nawaz@outlook.com", "Orphan Education Sponsorship", 20000.00, "2026-02-28 15:40:00", "JazzCash", "Completed"),
                ("ali.muhammad@gmail.com", "Winter Warmth Drive", 15000.00, "2026-03-05 18:00:00", "Credit Card", "Completed"),
                ("ahmad.khan@outlook.com", "Ramadan Rashan Distribution", 35000.00, "2026-03-10 12:00:00", "Bank Transfer", "Completed"),
                ("fatima.zahra@yahoo.com", "Emergency Medical Relief", 45000.00, "2026-03-12 16:20:00", "Bank Transfer", "Completed"),
                ("ayesha.siddiqa@gmail.com", "Clean Drinking Water Initiative", 60000.00, "2026-03-15 14:10:00", "Debit Card", "Completed")
            ]

            donations_inserted = 0
            for d_email, c_title, amount, d_date, p_method, d_status in sample_donations:
                d_id = donor_map.get(d_email)
                c_id = campaign_map.get(c_title)
                if d_id and c_id:
                    cursor.execute("""
                        SELECT donation_id FROM `Donations`
                        WHERE donor_id = %s AND campaign_id = %s AND donation_date = %s AND donation_amount = %s;
                    """, (d_id, c_id, d_date, amount))
                    if not cursor.fetchone():
                        cursor.execute("""
                            INSERT INTO `Donations` (donor_id, campaign_id, donation_amount, donation_date, payment_method, donation_status)
                            VALUES (%s, %s, %s, %s, %s, %s);
                        """, (d_id, c_id, amount, d_date, p_method, d_status))
                        donations_inserted += 1

            # Recalculate collected_amount for campaigns
            cursor.execute("""
                UPDATE `Campaigns` c
                SET collected_amount = COALESCE((
                    SELECT SUM(donation_amount) 
                    FROM `Donations` d 
                    WHERE d.campaign_id = c.campaign_id AND d.donation_status = 'Completed'
                ), 0.00);
            """)

            print(f"[SEED] Donations: {donations_inserted} new inserted (Total sample entries: {len(sample_donations)}).")

            # 5. Seed Beneficiaries (At least 8)
            sample_beneficiaries = [
                ("Abdul Rehman", "+92-300-8877661", "Village Zafarwal, Narowal", "Healthcare", "Urgent financial assistance for cardiovascular surgery", "2026-01-05 10:00:00"),
                ("Rashida Begum", "+92-321-7766552", "Mohallah Islamnagar, Narowal", "Food Assistance", "Monthly grocery rations for family of five after breadwinner demise", "2026-01-12 11:30:00"),
                ("Tariq Mehmood", "+92-333-6655443", "Railway Road, Shakargarh, Narowal", "Clean Water", "Community borehole installation for clean drinking water in locality", "2026-01-18 14:15:00"),
                ("Saima Parveen", "+92-312-5544332", "Village Qila Sobha Singh, Narowal", "Education", "University tuition fee support for meritorious orphan student", "2026-01-25 09:45:00"),
                ("Ghulam Nabi", "+92-345-4433221", "Near Old Kachehri, Narowal", "Winter Relief", "Warm blankets and winter clothing assistance for elderly persons", "2026-02-02 16:20:00"),
                ("Shamim Akhtar", "+92-301-3322110", "Mohallah Rasool Nagar, Baddomalhi, Narowal", "Healthcare", "Monthly dialysis expense and specialized medication support", "2026-02-08 12:10:00"),
                ("Muhammad Irfan", "+92-322-2211009", "Village Dabbanwala, Narowal", "Food Assistance", "Emergency ration bag package for flood-affected subsistence farmer", "2026-02-14 15:50:00"),
                ("Bushra Bibi", "+92-334-1100998", "Circular Road, Narowal", "Education", "Secondary school books, stationery, and examination fee sponsorship", "2026-02-20 13:00:00")
            ]

            beneficiaries_inserted = 0
            for name, phone, addr, cat, need, reg_date in sample_beneficiaries:
                cursor.execute("""
                    SELECT beneficiary_id FROM `Beneficiaries`
                    WHERE full_name = %s AND contact_number = %s;
                """, (name, phone))
                if not cursor.fetchone():
                    cursor.execute("""
                        INSERT INTO `Beneficiaries` (full_name, contact_number, address, category, assistance_required, registration_date)
                        VALUES (%s, %s, %s, %s, %s, %s);
                    """, (name, phone, addr, cat, need, reg_date))
                    beneficiaries_inserted += 1

            print(f"[SEED] Beneficiaries: {beneficiaries_inserted} new inserted (Total in DB: {len(sample_beneficiaries)}).")

        conn.commit()
        print("[OK] Database initialization and sample seeding completed successfully.")
    finally:
        conn.close()

def initialize_database():
    """Complete initialization pipeline."""
    print("=" * 60)
    print("Initializing Charity Donation Management System Database")
    print("=" * 60)
    create_database()
    create_tables()
    seed_sample_data()
    print("=" * 60)

if __name__ == '__main__':
    initialize_database()
