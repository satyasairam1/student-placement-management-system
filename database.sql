-- ============================================================================
-- Student Placement Management System - MySQL Database Initialization Script
-- ============================================================================
-- Run this script in MySQL Workbench or MySQL CLI before running Django migrations:
--   mysql -u root -p < database.sql
-- ============================================================================

CREATE DATABASE IF NOT EXISTS student_placement_db
    CHARACTER SET utf8mb4
    COLLATE utf8mb4_unicode_ci;

USE student_placement_db;

-- Note: Django ORM (via `python manage.py migrate`) automatically creates and
-- manages the following relational tables with primary keys, foreign keys,
-- unique constraints, and indexes:
--   1. users              (accounts.User)
--   2. students           (accounts.Student)
--   3. academic_details   (accounts.AcademicDetail)
--   4. skills             (accounts.Skill)
--   5. resumes            (accounts.Resume)
--   6. companies          (placement.Company)
--   7. job_postings       (placement.JobPosting)
--   8. job_eligibility    (placement.JobEligibility)
--   9. applications       (placement.Application)
--  10. placement_results  (placement.PlacementResult)
