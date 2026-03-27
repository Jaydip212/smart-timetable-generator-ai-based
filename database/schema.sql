-- Smart Timetable Generator - Database Schema
-- Run: mysql -u root -p < schema.sql

CREATE DATABASE IF NOT EXISTS smart_timetable;
USE smart_timetable;

-- Time Slots Table
CREATE TABLE IF NOT EXISTS time_slots (
    id INT AUTO_INCREMENT PRIMARY KEY,
    slot_index INT NOT NULL UNIQUE,
    label VARCHAR(20) NOT NULL,
    start_time TIME NOT NULL,
    end_time TIME NOT NULL,
    is_break BOOLEAN DEFAULT FALSE
);

-- Subjects Table
CREATE TABLE IF NOT EXISTS subjects (
    id INT AUTO_INCREMENT PRIMARY KEY,
    name VARCHAR(100) NOT NULL,
    code VARCHAR(20) NOT NULL UNIQUE,
    credits INT DEFAULT 3,
    is_practical BOOLEAN DEFAULT FALSE,
    hours_per_week INT DEFAULT 3,
    duration_slots INT DEFAULT 1,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- Teachers Table
CREATE TABLE IF NOT EXISTS teachers (
    id INT AUTO_INCREMENT PRIMARY KEY,
    name VARCHAR(100) NOT NULL,
    email VARCHAR(100) UNIQUE,
    department VARCHAR(100),
    max_hours_per_week INT DEFAULT 20,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- Teacher-Subject Assignment (M2M)
CREATE TABLE IF NOT EXISTS teacher_subjects (
    teacher_id INT NOT NULL,
    subject_id INT NOT NULL,
    PRIMARY KEY (teacher_id, subject_id),
    FOREIGN KEY (teacher_id) REFERENCES teachers(id) ON DELETE CASCADE,
    FOREIGN KEY (subject_id) REFERENCES subjects(id) ON DELETE CASCADE
);

-- Teacher Availability
CREATE TABLE IF NOT EXISTS teacher_availability (
    id INT AUTO_INCREMENT PRIMARY KEY,
    teacher_id INT NOT NULL,
    day_of_week ENUM('Monday','Tuesday','Wednesday','Thursday','Friday','Saturday') NOT NULL,
    slot_index INT NOT NULL,
    is_available BOOLEAN DEFAULT TRUE,
    UNIQUE KEY unique_avail (teacher_id, day_of_week, slot_index),
    FOREIGN KEY (teacher_id) REFERENCES teachers(id) ON DELETE CASCADE
);

-- Timetables
CREATE TABLE IF NOT EXISTS timetables (
    id INT AUTO_INCREMENT PRIMARY KEY,
    name VARCHAR(200) NOT NULL,
    class_name VARCHAR(100),
    semester VARCHAR(50),
    academic_year VARCHAR(20),
    is_active BOOLEAN DEFAULT TRUE,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP
);

-- Timetable Entries
CREATE TABLE IF NOT EXISTS timetable_entries (
    id INT AUTO_INCREMENT PRIMARY KEY,
    timetable_id INT NOT NULL,
    day_of_week ENUM('Monday','Tuesday','Wednesday','Thursday','Friday','Saturday') NOT NULL,
    slot_index INT NOT NULL,
    subject_id INT,
    teacher_id INT,
    room VARCHAR(50),
    is_free_period BOOLEAN DEFAULT FALSE,
    UNIQUE KEY unique_entry (timetable_id, day_of_week, slot_index),
    FOREIGN KEY (timetable_id) REFERENCES timetables(id) ON DELETE CASCADE,
    FOREIGN KEY (subject_id) REFERENCES subjects(id) ON DELETE SET NULL,
    FOREIGN KEY (teacher_id) REFERENCES teachers(id) ON DELETE SET NULL
);

-- Rooms
CREATE TABLE IF NOT EXISTS rooms (
    id INT AUTO_INCREMENT PRIMARY KEY,
    name VARCHAR(50) NOT NULL,
    capacity INT DEFAULT 60,
    has_projector BOOLEAN DEFAULT FALSE,
    is_lab BOOLEAN DEFAULT FALSE
);

-- =============================================
-- SEED DATA
-- =============================================

-- Time Slots (8 AM to 5 PM with lunch break)
INSERT INTO time_slots (slot_index, label, start_time, end_time, is_break) VALUES
(0, '08:00 - 09:00', '08:00:00', '09:00:00', FALSE),
(1, '09:00 - 10:00', '09:00:00', '10:00:00', FALSE),
(2, '10:00 - 10:15', '10:00:00', '10:15:00', TRUE),
(3, '10:15 - 11:15', '10:15:00', '11:15:00', FALSE),
(4, '11:15 - 12:15', '11:15:00', '12:15:00', FALSE),
(5, '12:15 - 13:00', '12:15:00', '13:00:00', TRUE),
(6, '13:00 - 14:00', '13:00:00', '14:00:00', FALSE),
(7, '14:00 - 15:00', '14:00:00', '15:00:00', FALSE),
(8, '15:00 - 16:00', '15:00:00', '16:00:00', FALSE);

-- Sample Rooms
INSERT INTO rooms (name, capacity, has_projector, is_lab) VALUES
('Room 101', 60, TRUE, FALSE),
('Room 102', 60, TRUE, FALSE),
('Room 201', 60, FALSE, FALSE),
('Lab 301', 30, TRUE, TRUE),
('Lab 302', 30, TRUE, TRUE);

-- Sample Subjects
INSERT INTO subjects (name, code, credits, is_practical, hours_per_week, duration_slots) VALUES
('Data Structures', 'DS101', 4, FALSE, 4, 1),
('Database Management', 'DBMS201', 3, FALSE, 3, 1),
('Operating Systems', 'OS301', 3, FALSE, 3, 1),
('Computer Networks', 'CN401', 3, FALSE, 3, 1),
('Software Engineering', 'SE501', 3, FALSE, 3, 1),
('DS Lab', 'DSL101', 2, TRUE, 2, 2),
('DBMS Lab', 'DBMSL201', 2, TRUE, 2, 2),
('Mathematics', 'MATH101', 4, FALSE, 4, 1),
('Theory of Computation', 'TOC601', 3, FALSE, 3, 1);

-- Sample Teachers
INSERT INTO teachers (name, email, department, max_hours_per_week) VALUES
('Prof. Rajesh Sharma', 'rajesh.sharma@college.edu', 'Computer Science', 20),
('Prof. Priya Mehta', 'priya.mehta@college.edu', 'Computer Science', 18),
('Prof. Suresh Patil', 'suresh.patil@college.edu', 'Mathematics', 22),
('Prof. Anita Desai', 'anita.desai@college.edu', 'Computer Science', 20),
('Prof. Vikram Joshi', 'vikram.joshi@college.edu', 'Computer Science', 20);

-- Teacher-Subject Assignments
INSERT INTO teacher_subjects (teacher_id, subject_id) VALUES
(1, 1), (1, 6),  -- Rajesh: DS, DS Lab
(2, 2), (2, 7),  -- Priya: DBMS, DBMS Lab
(3, 8),          -- Suresh: Math
(4, 3), (4, 5),  -- Anita: OS, SE
(5, 4), (5, 9);  -- Vikram: CN, TOC
