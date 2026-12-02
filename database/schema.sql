-- Charity Donation Management System
-- Database Schema Definition
-- University of Narowal DBMS Project

CREATE DATABASE IF NOT EXISTS `charity_donation_db`
DEFAULT CHARACTER SET utf8mb4
DEFAULT COLLATE utf8mb4_unicode_ci;

USE `charity_donation_db`;

-- Table 1: Admins
CREATE TABLE IF NOT EXISTS `Admins` (
    `admin_id` INT AUTO_INCREMENT PRIMARY KEY,
    `full_name` VARCHAR(100) NOT NULL,
    `email` VARCHAR(100) NOT NULL UNIQUE,
    `password` VARCHAR(255) NOT NULL,
    `created_at` DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- Table 2: Donors
CREATE TABLE IF NOT EXISTS `Donors` (
    `donor_id` INT AUTO_INCREMENT PRIMARY KEY,
    `full_name` VARCHAR(100) NOT NULL,
    `email` VARCHAR(100) NOT NULL UNIQUE,
    `phone_number` VARCHAR(20) NOT NULL,
    `address` TEXT,
    `registration_date` DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- Table 3: Campaigns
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

-- Table 4: Donations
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

-- Table 5: Beneficiaries
CREATE TABLE IF NOT EXISTS `Beneficiaries` (
    `beneficiary_id` INT AUTO_INCREMENT PRIMARY KEY,
    `full_name` VARCHAR(100) NOT NULL,
    `contact_number` VARCHAR(20) NOT NULL,
    `address` TEXT NOT NULL,
    `category` VARCHAR(50) NOT NULL,
    `assistance_required` TEXT NOT NULL,
    `registration_date` DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;
