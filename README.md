# Charity Care — Charity Donation Management System

A full-stack **Charity Donation Management System** web application built with **Python**, **Flask**, **MySQL**, **HTML5**, **CSS3**, **Bootstrap 5**, and **Chart.js**. Designed with an aesthetic Deep Emerald Green (`#176B50`), Soft Sage (`#DCEBE2`), Warm Ivory (`#FAF9F4`), Champagne Gold (`#D6B879`), and Dark Charcoal (`#26332D`) theme, the platform streamlines charitable campaigns, donor tracking, donation reconciliation, beneficiary aid, reporting, and administrator settings.

---

## Key Features

### 1. Public Landing Page
- Full-bleed hero showcase with live impact snapshot (`Active Campaigns`, `Verified Donors`, `Total Funds Tracked`).
- **About Our Mission** section with community outreach photography and core humanitarian pillars.
- Live **Charity Campaigns** cards displaying target amounts, collected totals, and dynamic progress bars.
- **How It Works**, **Why Choose Us**, real-time **Statistics**, and footer contact directory.

### 2. Administrator Authentication Portal
- Split-screen **Sign In** and **Register Admin** interface.
- Password visibility toggles, *Remember Me* session persistence, password recovery modal, and secure password hashing (`Werkzeug` scrypt).
- Strict authentication guards protecting all administrative routes.

### 3. Admin Dashboard & Live Analytics
- Responsive collapsible 8-item sidebar and interactive top navigation bar (live global search across all modules, live activity notification dropdown, current date, and profile link).
- Four dynamic KPI cards: **Total Donors**, **Total Donations**, **Active Campaigns**, and **Total Beneficiaries**.
- Four live **Chart.js** visualizations:
  1. **Donation Distribution** (Doughnut chart by campaign)
  2. **Monthly Donation Overview** (Smooth curved line chart)
  3. **Campaign Performance** (Grouped bar chart: Target vs. Collected)
  4. **Donation Categories** (Circular chart by relief sector)

### 4. Management Modules (Full CRUD)
- **Donor Management**: Register, view, edit, delete (with donation history protection), search, and filter donors by registration date.
- **Donation Management**: Record, inspect, edit, and remove donations linked to donors and campaigns; automatic campaign `collected_amount` recalculation; filter by campaign, status, date range, and keywords.
- **Campaign Management**: Create, view, edit, and delete campaigns; visual campaign progress cards ($\text{Collected} / \text{Target} \times 100$) alongside a full campaign table.
- **Beneficiary Management**: Manage assistance recipients with keyword search and dynamic category filtering (*Healthcare*, *Education*, *Food Assistance*, *Clean Water*, *Winter Relief*).

### 5. Reports & Admin Settings
- **Five Real-Time Reports**: *Total Donation Report*, *Monthly Donation Report*, *Campaign Performance Report*, *Donor Report*, and *Beneficiary Report*, complete with date range filters, keyword search, and a print-ready `@media print` view (**Print Report**).
- **Admin Settings**: Update administrator name, email, and password (verifying the current password before updating).

---

## Project Screenshots

### Public Landing Page
| Hero Section & Live Impact | About Our Mission |
|---|---|
| ![Landing Page Hero](screenshots/01_landing_hero.png) | ![About Our Mission](screenshots/02_landing_mission.png) |

| Active Charity Campaigns | Admin Login & Sign Up Portal |
|---|---|
| ![Charity Campaigns](screenshots/03_landing_campaigns.png) | ![Admin Login Page](screenshots/04_login_page.png) |

### Admin Dashboard & Analytics
| Dashboard Overview & KPI Cards | Live Chart.js Visualizations |
|---|---|
| ![Admin Dashboard](screenshots/05_admin_dashboard.png) | ![Dashboard Charts](screenshots/06_dashboard_charts.png) |

### Management Modules
| Donor Management | Donation Management |
|---|---|
| ![Donor Management](screenshots/07_donor_management.png) | ![Donation Management](screenshots/08_donation_management.png) |

| Campaign Management | Beneficiary Management |
|---|---|
| ![Campaign Management](screenshots/09_campaign_management.png) | ![Beneficiary Management](screenshots/10_beneficiary_management.png) |

### Reports & Admin Settings
| Reports & Print View | Admin Profile & Security Settings |
|---|---|
| ![Reports and Analytics](screenshots/11_reports.png) | ![Admin Settings](screenshots/12_settings.png) |

---

## Technology Stack

- **Backend:** Python 3.11+, Flask, PyMySQL, Werkzeug Security
- **Database:** MySQL 8.0 (`charity_donation_db` — 5 normalized tables: `Admins`, `Donors`, `Campaigns`, `Donations`, `Beneficiaries`)
- **Frontend:** HTML5, CSS3, Bootstrap 5.3, Bootstrap Icons, Chart.js 4.4

---

## Project Structure

```text
├── app.py                      # Main Flask application, routes, APIs & auth guards
├── config.py                   # Environment-driven configuration
├── requirements.txt            # Python dependencies
├── .env.example                # Environment variable template
├── database/
│   ├── db_connection.py        # PyMySQL connection helpers
│   ├── init_db.py              # Idempotent schema & sample data initialization
│   ├── schema.sql              # MySQL relational table definitions
│   └── seed_data.sql           # Initial sample records
├── static/
│   ├── css/style.css           # Unified theme stylesheet & print styles
│   ├── js/main.js              # Smooth scroll & notification loader
│   └── images/                 # Landing & auth photography
├── templates/                  # Jinja2 HTML templates
└── screenshots/                # Project UI screenshots
```

---

## Getting Started

1. **Clone the repository:**
   ```bash
   git clone https://github.com/abdullahazam-708/Donation-Management-System.git
   cd Donation-Management-System
   ```

2. **Install Python dependencies:**
   ```bash
   pip install -r requirements.txt
   ```

3. **Configure environment variables:**
   Copy `.env.example` to `.env` and enter your local MySQL credentials:
   ```env
   SECRET_KEY=your-secret-key-here
   DB_HOST=localhost
   DB_PORT=3306
   DB_USER=root
   DB_PASSWORD=your_mysql_password
   DB_NAME=charity_donation_db
   ```

4. **Run the application:**
   ```bash
   python app.py
   ```
   On first startup, the app automatically creates `charity_donation_db`, all five relational tables, and initial sample records without duplicating data on subsequent restarts.

5. **Open in browser:**
   - **Public Landing Page:** `http://127.0.0.1:5000`
   - **Admin Login:** `http://127.0.0.1:5000/login`
     - **Demo Email:** `admin@charity.com`
     - **Demo Password:** `Admin@123`
