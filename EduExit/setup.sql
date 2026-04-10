-- ============================================================
--  EduExit — Student LC Management System
--  Database Setup Script
--  Run: mysql -u root -p < setup.sql
-- ============================================================

CREATE DATABASE IF NOT EXISTS eduexit_db CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;
USE eduexit_db;

-- ──────────────────────────────────────────────
--  SCHOOLS
-- ──────────────────────────────────────────────
CREATE TABLE IF NOT EXISTS schools (
    school_id      INT PRIMARY KEY AUTO_INCREMENT,
    school_name    VARCHAR(150) NOT NULL,
    address        VARCHAR(255),
    phone          VARCHAR(20),
    email          VARCHAR(100),
    principal_name VARCHAR(100),
    created_at     TIMESTAMP DEFAULT CURRENT_TIMESTAMP
) ENGINE=InnoDB;

-- ──────────────────────────────────────────────
--  USERS
-- ──────────────────────────────────────────────
CREATE TABLE IF NOT EXISTS users (
    user_id    INT PRIMARY KEY AUTO_INCREMENT,
    name       VARCHAR(100) NOT NULL,
    email      VARCHAR(100) UNIQUE NOT NULL,
    password   VARCHAR(255) NOT NULL,
    role       ENUM('admin', 'staff', 'student') DEFAULT 'student',
    school_id  INT,
    is_active  TINYINT(1) DEFAULT 1,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (school_id) REFERENCES schools(school_id) ON DELETE SET NULL
) ENGINE=InnoDB;

-- ──────────────────────────────────────────────
--  STUDENTS
-- ──────────────────────────────────────────────
CREATE TABLE IF NOT EXISTS students (
    student_id     INT PRIMARY KEY AUTO_INCREMENT,
    school_id      INT,
    roll_number    VARCHAR(20),
    name           VARCHAR(100) NOT NULL,
    class          VARCHAR(20),
    admission_date DATE,
    date_of_birth  DATE,
    father_name    VARCHAR(100),
    mother_name    VARCHAR(100),
    contact_number VARCHAR(20),
    email          VARCHAR(100),
    address        TEXT,
    created_at     TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (school_id) REFERENCES schools(school_id) ON DELETE SET NULL,
    INDEX idx_student_roll (roll_number),
    INDEX idx_student_name (name)
) ENGINE=InnoDB;

-- ──────────────────────────────────────────────
--  LEAVING RECORDS
-- ──────────────────────────────────────────────
CREATE TABLE IF NOT EXISTS leaving_records (
    record_id          INT PRIMARY KEY AUTO_INCREMENT,
    student_id         INT NOT NULL,
    school_id          INT,
    date_of_leaving    DATE,
    reason_for_leaving VARCHAR(255),
    total_fee_paid     DECIMAL(10, 2) DEFAULT 0.00,
    behavior_remarks   VARCHAR(255),
    academic_remarks   VARCHAR(255),
    created_by         INT,
    created_at         TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (student_id) REFERENCES students(student_id) ON DELETE CASCADE,
    FOREIGN KEY (school_id)  REFERENCES schools(school_id)   ON DELETE SET NULL,
    FOREIGN KEY (created_by) REFERENCES users(user_id)       ON DELETE SET NULL
) ENGINE=InnoDB;

-- ──────────────────────────────────────────────
--  LC REQUESTS
-- ──────────────────────────────────────────────
CREATE TABLE IF NOT EXISTS lc_requests (
    request_id   INT PRIMARY KEY AUTO_INCREMENT,
    student_id   INT NOT NULL,
    record_id    INT,
    request_date TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    status       ENUM('pending', 'approved', 'rejected', 'issued') DEFAULT 'pending',
    issued_date  DATE,
    notes        TEXT,
    processed_by INT,
    FOREIGN KEY (student_id)   REFERENCES students(student_id) ON DELETE CASCADE,
    FOREIGN KEY (record_id)    REFERENCES leaving_records(record_id) ON DELETE SET NULL,
    FOREIGN KEY (processed_by) REFERENCES users(user_id) ON DELETE SET NULL,
    INDEX idx_lc_student (student_id),
    INDEX idx_lc_status  (status)
) ENGINE=InnoDB;

-- ──────────────────────────────────────────────
--  AUDIT LOG
-- ──────────────────────────────────────────────
CREATE TABLE IF NOT EXISTS audit_log (
    log_id     INT PRIMARY KEY AUTO_INCREMENT,
    user_id    INT,
    action     VARCHAR(255),
    table_name VARCHAR(100),
    record_id  INT,
    ip_address VARCHAR(45),
    timestamp  TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (user_id) REFERENCES users(user_id) ON DELETE SET NULL,
    INDEX idx_audit_user      (user_id),
    INDEX idx_audit_timestamp (timestamp)
) ENGINE=InnoDB;

-- ──────────────────────────────────────────────
--  SAMPLE DATA
-- ──────────────────────────────────────────────
INSERT INTO schools (school_name, address, phone, email, principal_name) VALUES
('Sunrise Public School', '14 Gandhi Road, Nagpur, Maharashtra 440001', '0712-2345678', 'principal@sunriseschool.edu.in', 'Dr. Priya Sharma');

-- Admin and staff users (passwords: admin123 / staff123)
INSERT INTO users (name, email, password, role, school_id) VALUES
('Admin User',  'admin@school.com', SHA2('admin123', 256), 'admin', 1),
('Staff Member','staff@school.com', SHA2('staff123', 256), 'staff', 1);

-- Sample students
INSERT INTO students (school_id, roll_number, name, class, admission_date, date_of_birth, father_name, mother_name, contact_number, email, address) VALUES
(1, 'R001', 'Aarav Mehta',    '10-A', '2020-06-15', '2006-03-12', 'Rajesh Mehta',   'Sunita Mehta',   '9876543210', 'aarav@example.com',    'Plot 5, Civil Lines, Nagpur'),
(1, 'R002', 'Priya Patil',    '10-B', '2020-06-15', '2006-07-25', 'Suresh Patil',   'Kavita Patil',   '9876543211', 'priya@example.com',    'Flat 3, Dharampeth, Nagpur'),
(1, 'R003', 'Rohan Sharma',   '9-A',  '2021-06-10', '2007-11-08', 'Vikram Sharma',  'Asha Sharma',    '9876543212', 'rohan@example.com',    '22 Sitabuldi, Nagpur'),
(1, 'R004', 'Sneha Joshi',    '9-B',  '2021-06-10', '2007-04-18', 'Mahesh Joshi',   'Rekha Joshi',    '9876543213', 'sneha@example.com',    '8 Ramdaspeth, Nagpur'),
(1, 'R005', 'Kiran Kumar',    '8-A',  '2022-06-12', '2008-09-30', 'Anil Kumar',     'Lata Kumar',     '9876543214', 'kiran@example.com',    '16 Pratap Nagar, Nagpur');

-- Sample leaving records
INSERT INTO leaving_records (student_id, school_id, date_of_leaving, reason_for_leaving, total_fee_paid, behavior_remarks, academic_remarks, created_by) VALUES
(1, 1, '2026-03-20', 'Family relocation to Pune', 45000.00, 'Excellent — Always disciplined and respectful', 'Outstanding — Consistently achieved top grades', 1),
(2, 1, '2026-03-22', 'Admitted to another institution', 42000.00, 'Good — Cooperative and well-behaved',         'Good — Above average performance',              1);

-- Sample LC request
INSERT INTO lc_requests (student_id, record_id, status, notes) VALUES
(1, 1, 'pending', 'Urgently needed for new school admission.');
