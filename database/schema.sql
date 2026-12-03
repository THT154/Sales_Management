CREATE DATABASE IF NOT EXISTS sales_management CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;
CREATE USER IF NOT EXISTS 'sales_app'@'%' IDENTIFIED BY 'change-me';
GRANT SELECT, INSERT, UPDATE, DELETE, CREATE, ALTER, INDEX ON sales_management.* TO 'sales_app'@'%';
FLUSH PRIVILEGES;

USE sales_management;
CREATE TABLE IF NOT EXISTS roles (
  id INT AUTO_INCREMENT PRIMARY KEY, code VARCHAR(24) NOT NULL UNIQUE
) ENGINE=InnoDB;
CREATE TABLE IF NOT EXISTS users (
  id INT AUTO_INCREMENT PRIMARY KEY, username VARCHAR(64) NOT NULL UNIQUE, password_hash VARCHAR(255) NOT NULL,
  full_name VARCHAR(120) NOT NULL, role_id INT NOT NULL, active BOOLEAN NOT NULL DEFAULT TRUE,
  must_change_password BOOLEAN NOT NULL DEFAULT FALSE,
  CONSTRAINT fk_users_role FOREIGN KEY (role_id) REFERENCES roles(id), INDEX ix_users_username (username)
) ENGINE=InnoDB;
CREATE TABLE IF NOT EXISTS categories (
  id INT AUTO_INCREMENT PRIMARY KEY, name VARCHAR(100) NOT NULL UNIQUE, active BOOLEAN NOT NULL DEFAULT TRUE
) ENGINE=InnoDB;
CREATE TABLE IF NOT EXISTS products (
  id INT AUTO_INCREMENT PRIMARY KEY, sku VARCHAR(50) NOT NULL UNIQUE, name VARCHAR(180) NOT NULL,
  category_id INT NULL, unit VARCHAR(30) NOT NULL DEFAULT 'cái', cost_price DECIMAL(14,2) NOT NULL DEFAULT 0,
  sell_price DECIMAL(14,2) NOT NULL DEFAULT 0, stock_qty INT NOT NULL DEFAULT 0,
  low_stock_threshold INT NOT NULL DEFAULT 5, active BOOLEAN NOT NULL DEFAULT TRUE,
  image_path VARCHAR(255) NULL,
  CONSTRAINT fk_products_category FOREIGN KEY (category_id) REFERENCES categories(id),
  CONSTRAINT ck_products_prices CHECK (cost_price >= 0 AND sell_price >= 0),
  CONSTRAINT ck_products_stock CHECK (stock_qty >= 0), INDEX ix_products_name (name), INDEX ix_products_sku (sku)
) ENGINE=InnoDB;
CREATE TABLE IF NOT EXISTS customers (
  id INT AUTO_INCREMENT PRIMARY KEY, name VARCHAR(140) NOT NULL, phone VARCHAR(24) NULL UNIQUE, address VARCHAR(250) NULL,
  INDEX ix_customers_name (name)
) ENGINE=InnoDB;
CREATE TABLE IF NOT EXISTS invoices (
  id INT AUTO_INCREMENT PRIMARY KEY, invoice_no VARCHAR(40) NOT NULL UNIQUE, customer_id INT NULL, employee_id INT NOT NULL,
  status VARCHAR(16) NOT NULL DEFAULT 'PAID', subtotal DECIMAL(14,2) NOT NULL, discount DECIMAL(14,2) NOT NULL DEFAULT 0,
  total DECIMAL(14,2) NOT NULL, voucher_code VARCHAR(40) NULL, payment_method VARCHAR(24) NULL,
  payment_reference VARCHAR(100) NULL, created_at DATETIME NOT NULL, voided_by INT NULL, voided_at DATETIME NULL, void_reason VARCHAR(250) NULL,
  CONSTRAINT fk_invoice_customer FOREIGN KEY (customer_id) REFERENCES customers(id),
  CONSTRAINT fk_invoice_employee FOREIGN KEY (employee_id) REFERENCES users(id),
  CONSTRAINT fk_invoice_void_user FOREIGN KEY (voided_by) REFERENCES users(id),
  CONSTRAINT ck_invoice_amounts CHECK (subtotal >= 0 AND discount >= 0 AND discount <= subtotal AND total >= 0),
  INDEX ix_invoices_created_status (created_at,status), INDEX ix_invoices_customer_date (customer_id,created_at)
) ENGINE=InnoDB;
CREATE TABLE IF NOT EXISTS vouchers (
  id INT AUTO_INCREMENT PRIMARY KEY, code VARCHAR(40) NOT NULL UNIQUE, name VARCHAR(120) NOT NULL,
  discount_type VARCHAR(12) NOT NULL, value DECIMAL(12,2) NOT NULL,
  min_subtotal DECIMAL(12,2) NOT NULL DEFAULT 0, max_discount DECIMAL(12,2) NULL,
  starts_at DATETIME NOT NULL, ends_at DATETIME NULL, usage_limit INT NULL,
  used_count INT NOT NULL DEFAULT 0, reserved_count INT NOT NULL DEFAULT 0,
  active BOOLEAN NOT NULL DEFAULT TRUE,
  INDEX ix_vouchers_code (code)
) ENGINE=InnoDB;
CREATE TABLE IF NOT EXISTS invoice_details (
  id INT AUTO_INCREMENT PRIMARY KEY, invoice_id INT NOT NULL, product_id INT NOT NULL,
  product_name_snapshot VARCHAR(180) NOT NULL, quantity INT NOT NULL, unit_price DECIMAL(14,2) NOT NULL,
  unit_cost_snapshot DECIMAL(14,2) NOT NULL, line_total DECIMAL(14,2) NOT NULL,
  CONSTRAINT fk_detail_invoice FOREIGN KEY (invoice_id) REFERENCES invoices(id),
  CONSTRAINT fk_detail_product FOREIGN KEY (product_id) REFERENCES products(id),
  CONSTRAINT ck_detail_positive CHECK (quantity > 0 AND unit_price >= 0 AND line_total >= 0),
  INDEX ix_invoice_details_invoice (invoice_id)
) ENGINE=InnoDB;
CREATE TABLE IF NOT EXISTS stock_transactions (
  id INT AUTO_INCREMENT PRIMARY KEY, product_id INT NOT NULL, user_id INT NOT NULL, type VARCHAR(20) NOT NULL,
  quantity_delta INT NOT NULL, unit_cost DECIMAL(14,2) NULL, invoice_id INT NULL, note VARCHAR(250) NULL,
  created_at DATETIME NOT NULL, CONSTRAINT fk_stock_product FOREIGN KEY (product_id) REFERENCES products(id),
  CONSTRAINT fk_stock_user FOREIGN KEY (user_id) REFERENCES users(id),
  CONSTRAINT fk_stock_invoice FOREIGN KEY (invoice_id) REFERENCES invoices(id),
  INDEX ix_stock_product_date (product_id,created_at)
) ENGINE=InnoDB;
CREATE TABLE IF NOT EXISTS audit_logs (
  id INT AUTO_INCREMENT PRIMARY KEY, user_id INT NULL, action VARCHAR(80) NOT NULL, entity_type VARCHAR(40) NOT NULL,
  entity_id INT NULL, created_at DATETIME NOT NULL, CONSTRAINT fk_audit_user FOREIGN KEY (user_id) REFERENCES users(id)
) ENGINE=InnoDB;
