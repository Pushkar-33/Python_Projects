CREATE TABLE IF NOT EXISTS users (
 id INT PRIMARY KEY AUTO_INCREMENT,
 username VARCHAR(30) NOT NULL UNIQUE,
 password_hash VARCHAR(300) NOT NULL,
 role VARCHAR(20) NOT NULL,
 created_at VARCHAR(32) NOT NULL DEFAULT ''
) ENGINE=InnoDB;
CREATE TABLE IF NOT EXISTS events (
 id INT PRIMARY KEY AUTO_INCREMENT,
 title VARCHAR(100) NOT NULL,
 description VARCHAR(1000) NOT NULL,
 date VARCHAR(10) NOT NULL,
 time VARCHAR(5) NOT NULL,
 venue VARCHAR(100) NOT NULL,
 max_capacity INT NOT NULL,
 organizer_id INT NOT NULL,
 created_at VARCHAR(32) NOT NULL,
 CONSTRAINT fk_events_org FOREIGN KEY (organizer_id) REFERENCES users(id) ON DELETE CASCADE
) ENGINE=InnoDB;
CREATE TABLE IF NOT EXISTS registrations (
 id INT PRIMARY KEY AUTO_INCREMENT,
 user_id INT NOT NULL,
 event_id INT NOT NULL,
 registration_date VARCHAR(32) NOT NULL DEFAULT '',
 UNIQUE KEY uq_registration (user_id,event_id),
 CONSTRAINT fk_reg_user FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE,
 CONSTRAINT fk_reg_event FOREIGN KEY (event_id) REFERENCES events(id) ON DELETE CASCADE
) ENGINE=InnoDB;
CREATE INDEX IF NOT EXISTS idx_events_when ON events(date,time);
CREATE INDEX IF NOT EXISTS idx_events_org ON events(organizer_id);
CREATE INDEX IF NOT EXISTS idx_reg_event ON registrations(event_id);
CREATE INDEX IF NOT EXISTS idx_reg_user ON registrations(user_id);
CREATE TABLE IF NOT EXISTS lab_sessions (
 id INT PRIMARY KEY AUTO_INCREMENT,
 course_name VARCHAR(100) NOT NULL,
 session_date VARCHAR(10) NOT NULL,
 start_time VARCHAR(5) NOT NULL,
 end_time VARCHAR(5) NOT NULL,
 room VARCHAR(100) NOT NULL,
 teacher_id INT NOT NULL,
 capacity INT NOT NULL,
 created_at VARCHAR(32) NOT NULL,
 CONSTRAINT fk_lab_teacher FOREIGN KEY (teacher_id) REFERENCES users(id) ON DELETE CASCADE
) ENGINE=InnoDB;
CREATE INDEX IF NOT EXISTS idx_lab_when ON lab_sessions(session_date,start_time,end_time);
