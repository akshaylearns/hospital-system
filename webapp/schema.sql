CREATE TABLE IF NOT EXISTS users (
 id INT PRIMARY KEY AUTO_INCREMENT,
 username VARCHAR(60) NOT NULL UNIQUE,
 password_hash VARCHAR(255) NOT NULL,
 role ENUM('admin','doctor') NOT NULL,
 name VARCHAR(100) NOT NULL,
 specialty VARCHAR(100)
) ENGINE=InnoDB;
CREATE TABLE IF NOT EXISTS patients (
 id INT PRIMARY KEY AUTO_INCREMENT,
 name VARCHAR(100) NOT NULL,
 age SMALLINT UNSIGNED NOT NULL CHECK (age <= 125),
 doctor_id INT NOT NULL,
 admitted_at DATETIME NOT NULL,
 discharged_at DATETIME NULL,
 FOREIGN KEY (doctor_id) REFERENCES users(id)
) ENGINE=InnoDB;
CREATE TABLE IF NOT EXISTS appointments (
 id INT PRIMARY KEY AUTO_INCREMENT,
 patient_id INT NOT NULL,
 doctor_id INT NOT NULL,
 starts_at DATETIME NOT NULL,
 status ENUM('Booked','Completed','Cancelled') NOT NULL DEFAULT 'Booked',
 active_slot DATETIME GENERATED ALWAYS AS (CASE WHEN status = 'Booked' THEN starts_at END) STORED,
 UNIQUE KEY doctor_slot (doctor_id, active_slot),
 UNIQUE KEY patient_slot (patient_id, active_slot),
 FOREIGN KEY (patient_id) REFERENCES patients(id) ON DELETE CASCADE,
 FOREIGN KEY (doctor_id) REFERENCES users(id)
) ENGINE=InnoDB;
