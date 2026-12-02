-- Charity Donation Management System
-- Initial Sample Data SQL Script
-- University of Narowal DBMS Project

USE `charity_donation_db`;

-- Note: In production or initialization, administrator password is securely hashed
-- via werkzeug.security (Admin@123). See database/init_db.py.

-- 1. Demo Administrator (Password: Admin@123 hashed)
INSERT IGNORE INTO `Admins` (`admin_id`, `full_name`, `email`, `password`)
VALUES (1, 'System Administrator', 'admin@charity.com', 'scrypt:32768:8:1$7F44Fp6Uf...$Admin@123Hashed');

-- 2. Donors (At least 8 donors)
INSERT IGNORE INTO `Donors` (`donor_id`, `full_name`, `email`, `phone_number`, `address`, `registration_date`) VALUES
(1, 'Muhammad Ali', 'ali.muhammad@gmail.com', '+92-300-1234567', 'Main Market, Gulberg, Lahore', '2026-01-10 10:00:00'),
(2, 'Fatima Zahra', 'fatima.zahra@yahoo.com', '+92-321-9876543', 'Sector F-7/2, Islamabad', '2026-01-15 11:30:00'),
(3, 'Ahmad Khan', 'ahmad.khan@outlook.com', '+92-333-4567890', 'Circular Road, Narowal', '2026-01-20 14:15:00'),
(4, 'Ayesha Siddiqa', 'ayesha.siddiqa@gmail.com', '+92-312-3456789', 'Clifton Block 5, Karachi', '2026-02-01 09:45:00'),
(5, 'Bilal Hassan', 'bilal.hassan@gmail.com', '+92-345-6789012', 'D-Ground, Peoples Colony, Faisalabad', '2026-02-05 16:20:00'),
(6, 'Zainab Bibi', 'zainab.bibi@hotmail.com', '+92-301-2345678', 'Kashmir Road, Sialkot', '2026-02-12 12:10:00'),
(7, 'Usman Tariq', 'usman.tariq@gmail.com', '+92-322-8765432', 'Satellite Town, Rawalpindi', '2026-02-18 15:50:00'),
(8, 'Maryam Nawaz', 'maryam.nawaz@outlook.com', '+92-334-1122334', 'Model Town, Gujranwala', '2026-02-25 13:00:00');

-- 3. Campaigns (At least 5 campaigns)
INSERT IGNORE INTO `Campaigns` (`campaign_id`, `campaign_name`, `description`, `target_amount`, `collected_amount`, `start_date`, `end_date`, `campaign_status`) VALUES
(1, 'Emergency Medical Relief', 'Providing emergency medical treatments, vital surgeries, and life-saving medicines to underprivileged patients.', 500000.00, 80000.00, '2026-01-01', '2026-12-31', 'Active'),
(2, 'Clean Drinking Water Initiative', 'Installing solar-powered deep water filtration plants in remote rural areas of District Narowal.', 750000.00, 185000.00, '2026-01-15', '2026-11-30', 'Active'),
(3, 'Orphan Education Sponsorship', 'Covering complete annual schooling expenses, textbooks, uniforms, and meals for orphan and deserving children.', 1000000.00, 35000.00, '2026-01-10', '2026-12-31', 'Active'),
(4, 'Winter Warmth Drive', 'Distributing heavy winter blankets, jackets, and heating equipment to destitute families facing harsh weather.', 300000.00, 45000.00, '2026-01-01', '2026-03-31', 'Completed'),
(5, 'Ramadan Rashan Distribution', 'Supplying comprehensive monthly grocery and food ration packages to impoverished households during Ramadan.', 850000.00, 75000.00, '2026-02-01', '2026-05-15', 'Active');

-- 4. Donations (At least 10 donations)
INSERT IGNORE INTO `Donations` (`donation_id`, `donor_id`, `campaign_id`, `donation_amount`, `donation_date`, `payment_method`, `donation_status`) VALUES
(1, 1, 1, 25000.00, '2026-01-15 14:30:00', 'Bank Transfer', 'Completed'),
(2, 2, 2, 50000.00, '2026-01-20 10:15:00', 'JazzCash', 'Completed'),
(3, 3, 3, 15000.00, '2026-01-25 16:45:00', 'EasyPaisa', 'Completed'),
(4, 4, 4, 30000.00, '2026-02-02 11:00:00', 'Credit Card', 'Completed'),
(5, 5, 5, 40000.00, '2026-02-08 17:20:00', 'Bank Transfer', 'Completed'),
(6, 6, 1, 10000.00, '2026-02-14 13:10:00', 'EasyPaisa', 'Completed'),
(7, 7, 2, 75000.00, '2026-02-20 09:30:00', 'Bank Transfer', 'Completed'),
(8, 8, 3, 20000.00, '2026-02-28 15:40:00', 'JazzCash', 'Completed'),
(9, 1, 4, 15000.00, '2026-03-05 18:00:00', 'Credit Card', 'Completed'),
(10, 3, 5, 35000.00, '2026-03-10 12:00:00', 'Bank Transfer', 'Completed'),
(11, 2, 1, 45000.00, '2026-03-12 16:20:00', 'Bank Transfer', 'Completed'),
(12, 4, 2, 60000.00, '2026-03-15 14:10:00', 'Debit Card', 'Completed');

-- 5. Beneficiaries (At least 8 beneficiaries)
INSERT IGNORE INTO `Beneficiaries` (`beneficiary_id`, `full_name`, `contact_number`, `address`, `category`, `assistance_required`, `registration_date`) VALUES
(1, 'Abdul Rehman', '+92-300-8877661', 'Village Zafarwal, Narowal', 'Healthcare', 'Urgent financial assistance for cardiovascular surgery', '2026-01-05 10:00:00'),
(2, 'Rashida Begum', '+92-321-7766552', 'Mohallah Islamnagar, Narowal', 'Food Assistance', 'Monthly grocery rations for family of five after breadwinner demise', '2026-01-12 11:30:00'),
(3, 'Tariq Mehmood', '+92-333-6655443', 'Railway Road, Shakargarh, Narowal', 'Clean Water', 'Community borehole installation for clean drinking water in locality', '2026-01-18 14:15:00'),
(4, 'Saima Parveen', '+92-312-5544332', 'Village Qila Sobha Singh, Narowal', 'Education', 'University tuition fee support for meritorious orphan student', '2026-01-25 09:45:00'),
(5, 'Ghulam Nabi', '+92-345-4433221', 'Near Old Kachehri, Narowal', 'Winter Relief', 'Warm blankets and winter clothing assistance for elderly persons', '2026-02-02 16:20:00'),
(6, 'Shamim Akhtar', '+92-301-3322110', 'Mohallah Rasool Nagar, Baddomalhi, Narowal', 'Healthcare', 'Monthly dialysis expense and specialized medication support', '2026-02-08 12:10:00'),
(7, 'Muhammad Irfan', '+92-322-2211009', 'Village Dabbanwala, Narowal', 'Food Assistance', 'Emergency ration bag package for flood-affected subsistence farmer', '2026-02-14 15:50:00'),
(8, 'Bushra Bibi', '+92-334-1100998', 'Circular Road, Narowal', 'Education', 'Secondary school books, stationery, and examination fee sponsorship', '2026-02-20 13:00:00');
