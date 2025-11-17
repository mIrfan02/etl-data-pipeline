DROP TABLE IF EXISTS etl_audit_log CASCADE;
DROP TABLE IF EXISTS customers CASCADE;

CREATE TABLE customers (
    customer_id SERIAL PRIMARY KEY,
    customer_name VARCHAR(255) NOT NULL,
    email VARCHAR(255) UNIQUE NOT NULL,
    phone VARCHAR(20),
    city VARCHAR(100),
    salary DECIMAL(12, 2),
    record_hash VARCHAR(64),
    last_updated TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE etl_audit_log (
    log_id SERIAL PRIMARY KEY,
    pipeline_name VARCHAR(255) NOT NULL,
    execution_start TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    execution_end TIMESTAMP,
    records_read INTEGER DEFAULT 0,
    records_inserted INTEGER DEFAULT 0,
    records_updated INTEGER DEFAULT 0,
    records_skipped INTEGER DEFAULT 0,
    status VARCHAR(50),
    error_message TEXT,
    execution_time_seconds DECIMAL(10, 3)
);

CREATE INDEX idx_email ON customers(email);
CREATE INDEX idx_created_at ON customers(created_at);
CREATE INDEX idx_audit_pipeline ON etl_audit_log(pipeline_name);
CREATE INDEX idx_audit_status ON etl_audit_log(status);