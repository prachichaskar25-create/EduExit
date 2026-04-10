-- EduExit Migration (MySQL 8.4 compatible)
-- Run: Get-Content migrate.sql | & "C:\Program Files\MySQL\MySQL Server 8.4\bin\mysql.exe" -u root -p eduexit_db

USE eduexit_db;

-- 1. Add user_id column to students if missing
SELECT COUNT(*) INTO @has_uid FROM information_schema.COLUMNS
  WHERE TABLE_SCHEMA='eduexit_db' AND TABLE_NAME='students' AND COLUMN_NAME='user_id';
SET @s1 = IF(@has_uid=0,
  'ALTER TABLE students ADD COLUMN user_id INT NULL AFTER school_id',
  'SELECT "user_id already exists" AS info');
PREPARE p1 FROM @s1; EXECUTE p1; DEALLOCATE PREPARE p1;

-- 2. Add foreign key for user_id if missing
SELECT COUNT(*) INTO @has_fk FROM information_schema.KEY_COLUMN_USAGE
  WHERE TABLE_SCHEMA='eduexit_db' AND TABLE_NAME='students' AND COLUMN_NAME='user_id' AND REFERENCED_TABLE_NAME='users';
SET @s2 = IF(@has_fk=0,
  'ALTER TABLE students ADD CONSTRAINT fk_stu_user FOREIGN KEY (user_id) REFERENCES users(user_id) ON DELETE SET NULL',
  'SELECT "fk already exists" AS info');
PREPARE p2 FROM @s2; EXECUTE p2; DEALLOCATE PREPARE p2;

-- 3. Add collection_date to lc_requests if missing
SELECT COUNT(*) INTO @has_cd FROM information_schema.COLUMNS
  WHERE TABLE_SCHEMA='eduexit_db' AND TABLE_NAME='lc_requests' AND COLUMN_NAME='collection_date';
SET @s3 = IF(@has_cd=0,
  'ALTER TABLE lc_requests ADD COLUMN collection_date DATETIME NULL AFTER issued_date',
  'SELECT "collection_date already exists" AS info');
PREPARE p3 FROM @s3; EXECUTE p3; DEALLOCATE PREPARE p3;

-- 4. Auto-link existing students to users by matching email
UPDATE students s
  JOIN users u ON s.email = u.email AND u.role = 'student'
  SET s.user_id = u.user_id
  WHERE s.user_id IS NULL AND s.email IS NOT NULL AND s.email != '';

SELECT CONCAT('Migration complete! ', ROW_COUNT(), ' student(s) auto-linked by email.') AS status;
