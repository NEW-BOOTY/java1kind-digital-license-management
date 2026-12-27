-- Copyright © Devin B. Royal. All Rights Reserved.
-- Digital License Management Platform Initial Migration
CREATE TABLE IF NOT EXISTS users (id INTEGER PRIMARY KEY AUTOINCREMENT, username TEXT NOT NULL UNIQUE, email TEXT NOT NULL UNIQUE, password_hash TEXT NOT NULL, created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP);
CREATE TABLE IF NOT EXISTS vendors (id INTEGER PRIMARY KEY AUTOINCREMENT, name TEXT NOT NULL UNIQUE, website TEXT, support_email TEXT);
CREATE TABLE IF NOT EXISTS software_licenses (id INTEGER PRIMARY KEY AUTOINCREMENT, name TEXT NOT NULL, vendor_id INTEGER REFERENCES vendors(id), license_key TEXT, license_type TEXT DEFAULT 'perpetual', total_seats INTEGER DEFAULT 1, purchase_date DATE, renewal_date DATE, cost REAL DEFAULT 0.0, status TEXT DEFAULT 'active', created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP);
CREATE TABLE IF NOT EXISTS seats (id INTEGER PRIMARY KEY AUTOINCREMENT, license_id INTEGER REFERENCES software_licenses(id), seat_name TEXT NOT NULL, is_assigned BOOLEAN DEFAULT 0);
CREATE TABLE IF NOT EXISTS assignments (id INTEGER PRIMARY KEY AUTOINCREMENT, seat_id INTEGER REFERENCES seats(id), assigned_to TEXT NOT NULL, assigned_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP);
CREATE TABLE IF NOT EXISTS renewals (id INTEGER PRIMARY KEY AUTOINCREMENT, license_id INTEGER REFERENCES software_licenses(id), renewal_date DATE NOT NULL, cost REAL, completed BOOLEAN DEFAULT 0);
-- Copyright © Devin B. Royal. All Rights Reserved.
