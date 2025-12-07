CREATE DATABASE IF NOT EXISTS meli_ordenes CHARACTER SET utf8mb4 COLLATE utf8mb4_general_ci;
USE meli_ordenes;

CREATE TABLE IF NOT EXISTS sellers_data (
  id BIGINT PRIMARY KEY,
  nickname VARCHAR(150),
  email VARCHAR(200) NULL,
  created_at DATETIME DEFAULT NOW(),
  updated_at DATETIME DEFAULT NOW() ON UPDATE NOW()
);

CREATE TABLE IF NOT EXISTS seller_credentials (
  seller_id BIGINT PRIMARY KEY,
  nickname VARCHAR(150),
  access_token TEXT,
  refresh_token TEXT,
  expires_at DATETIME NULL,
  last_token_refresh DATETIME NULL,
  account_status JSON NULL,
  is_primary TINYINT(1) DEFAULT 0,
  created_at DATETIME DEFAULT NOW(),
  updated_at DATETIME DEFAULT NOW() ON UPDATE NOW()
);

CREATE TABLE IF NOT EXISTS items (
  id BIGINT PRIMARY KEY,
  seller_id BIGINT,
  title VARCHAR(255),
  category_id VARCHAR(50),
  price DECIMAL(16,2),
  currency_id VARCHAR(10) DEFAULT 'ARS',
  available_quantity INT,
  sold_quantity INT DEFAULT 0,
  listing_type_id VARCHAR(50),
  status VARCHAR(30),
  permalink TEXT,
  parent_item_id BIGINT NULL,
  revive_count INT DEFAULT 0,
  last_republish_at DATETIME NULL,
  last_checked DATETIME NULL,
  json_raw LONGTEXT,
  created_at DATETIME DEFAULT NOW(),
  updated_at DATETIME DEFAULT NOW() ON UPDATE NOW(),
  INDEX idx_seller (seller_id),
  INDEX idx_status (status)
);

CREATE TABLE IF NOT EXISTS item_visits (
  id INT AUTO_INCREMENT PRIMARY KEY,
  item_id BIGINT,
  seller_id BIGINT,
  date DATE,
  total_visits INT DEFAULT 0,
  visits_detail JSON NULL,
  created_at DATETIME DEFAULT NOW(),
  UNIQUE KEY ux_item_date (item_id, date)
);

CREATE TABLE IF NOT EXISTS revive_log (
  id INT AUTO_INCREMENT PRIMARY KEY,
  item_id BIGINT,
  seller_id BIGINT,
  action ENUM('closed_then_republish','paused_then_republish') DEFAULT 'closed_then_republish',
  started_at DATETIME DEFAULT NOW(),
  finished_at DATETIME NULL,
  status ENUM('pending','done','error') DEFAULT 'pending',
  discount_percent INT DEFAULT 0,
  old_price DECIMAL(16,2) NULL,
  new_price DECIMAL(16,2) NULL,
  notes TEXT
);

CREATE TABLE IF NOT EXISTS bulk_jobs (
  id INT AUTO_INCREMENT PRIMARY KEY,
  seller_id BIGINT,
  job_type VARCHAR(80),
  params JSON,
  created_at DATETIME DEFAULT NOW(),
  started_at DATETIME NULL,
  finished_at DATETIME NULL,
  status ENUM('pending','running','done','error') DEFAULT 'pending',
  result TEXT
);

CREATE TABLE IF NOT EXISTS api_logs (
  id INT AUTO_INCREMENT PRIMARY KEY,
  seller_id BIGINT NULL,
  endpoint VARCHAR(200),
  method VARCHAR(10),
  request_at DATETIME DEFAULT NOW(),
  response_code INT,
  notes TEXT
);

CREATE TABLE IF NOT EXISTS system_settings (
  id INT PRIMARY KEY AUTO_INCREMENT,
  key_name VARCHAR(100) UNIQUE,
  value_text TEXT,
  created_at DATETIME DEFAULT NOW(),
  updated_at DATETIME DEFAULT NOW() ON UPDATE NOW()
);
