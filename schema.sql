-- ============================================================
--  Eat Now Pay Later — PostgreSQL Schema
-- ============================================================

CREATE EXTENSION IF NOT EXISTS "pgcrypto";

-- Institutions (universities or companies)
CREATE TABLE IF NOT EXISTS institutions (
    id          SERIAL PRIMARY KEY,
    name        VARCHAR(200) NOT NULL,
    type        VARCHAR(20) NOT NULL CHECK (type IN ('university', 'company')),
    created_at  TIMESTAMPTZ DEFAULT NOW()
);

-- Users (students / employees / staff / admins)
CREATE TABLE IF NOT EXISTS users (
    id              SERIAL PRIMARY KEY,
    institution_id  INT REFERENCES institutions(id) ON DELETE CASCADE,
    user_code       VARCHAR(50) UNIQUE NOT NULL,   -- e.g. ENE221-0232-2019
    full_name       VARCHAR(150) NOT NULL,
    email           VARCHAR(150) UNIQUE NOT NULL,
    phone           VARCHAR(20),
    role            VARCHAR(20) NOT NULL DEFAULT 'customer'
                        CHECK (role IN ('customer','cashier','admin')),
    password_hash   TEXT NOT NULL,
    credit_limit    NUMERIC(10,2) NOT NULL DEFAULT 5000.00,
    current_balance NUMERIC(10,2) NOT NULL DEFAULT 0.00,  -- amount owed
    is_active       BOOLEAN DEFAULT TRUE,
    created_at      TIMESTAMPTZ DEFAULT NOW()
);

-- Menu items
CREATE TABLE IF NOT EXISTS menu_items (
    id              SERIAL PRIMARY KEY,
    institution_id  INT REFERENCES institutions(id) ON DELETE CASCADE,
    name            VARCHAR(150) NOT NULL,
    category        VARCHAR(80),
    price           NUMERIC(10,2) NOT NULL,
    is_available    BOOLEAN DEFAULT TRUE,
    created_at      TIMESTAMPTZ DEFAULT NOW()
);

-- Orders (a tab opened per visit)
CREATE TABLE IF NOT EXISTS orders (
    id              SERIAL PRIMARY KEY,
    customer_id     INT NOT NULL REFERENCES users(id) ON DELETE RESTRICT,
    cashier_id      INT NOT NULL REFERENCES users(id) ON DELETE RESTRICT,
    status          VARCHAR(20) NOT NULL DEFAULT 'open'
                        CHECK (status IN ('open','closed','paid','cancelled')),
    total_amount    NUMERIC(10,2) NOT NULL DEFAULT 0.00,
    notes           TEXT,
    created_at      TIMESTAMPTZ DEFAULT NOW(),
    closed_at       TIMESTAMPTZ
);

-- Order line items
CREATE TABLE IF NOT EXISTS order_items (
    id          SERIAL PRIMARY KEY,
    order_id    INT NOT NULL REFERENCES orders(id) ON DELETE CASCADE,
    menu_item_id INT NOT NULL REFERENCES menu_items(id),
    quantity    INT NOT NULL DEFAULT 1,
    unit_price  NUMERIC(10,2) NOT NULL,
    subtotal    NUMERIC(10,2) GENERATED ALWAYS AS (quantity * unit_price) STORED
);

-- Payments
CREATE TABLE IF NOT EXISTS payments (
    id              SERIAL PRIMARY KEY,
    customer_id     INT NOT NULL REFERENCES users(id),
    amount          NUMERIC(10,2) NOT NULL,
    method          VARCHAR(30) NOT NULL CHECK (method IN ('mpesa','bank','payroll','cash','other')),
    reference       VARCHAR(100),
    recorded_by     INT REFERENCES users(id),
    created_at      TIMESTAMPTZ DEFAULT NOW()
);

-- Billing cycles
CREATE TABLE IF NOT EXISTS billing_cycles (
    id              SERIAL PRIMARY KEY,
    institution_id  INT REFERENCES institutions(id),
    cycle_name      VARCHAR(100) NOT NULL,
    start_date      DATE NOT NULL,
    end_date        DATE NOT NULL,
    is_closed       BOOLEAN DEFAULT FALSE,
    created_at      TIMESTAMPTZ DEFAULT NOW()
);

-- ---- Triggers: keep current_balance in sync ----

-- After an order is closed, add total to customer balance
CREATE OR REPLACE FUNCTION fn_add_order_to_balance()
RETURNS TRIGGER LANGUAGE plpgsql AS $$
BEGIN
    IF NEW.status = 'closed' AND OLD.status <> 'closed' THEN
        UPDATE users SET current_balance = current_balance + NEW.total_amount
        WHERE id = NEW.customer_id;
    END IF;
    RETURN NEW;
END;
$$;

DROP TRIGGER IF EXISTS trg_order_closed ON orders;
CREATE TRIGGER trg_order_closed
AFTER UPDATE ON orders
FOR EACH ROW EXECUTE FUNCTION fn_add_order_to_balance();

-- After a payment, subtract from customer balance
CREATE OR REPLACE FUNCTION fn_subtract_payment()
RETURNS TRIGGER LANGUAGE plpgsql AS $$
BEGIN
    UPDATE users SET current_balance = current_balance - NEW.amount
    WHERE id = NEW.customer_id;
    RETURN NEW;
END;
$$;

DROP TRIGGER IF EXISTS trg_payment_made ON payments;
CREATE TRIGGER trg_payment_made
AFTER INSERT ON payments
FOR EACH ROW EXECUTE FUNCTION fn_subtract_payment();

-- After order item is inserted, update order total
CREATE OR REPLACE FUNCTION fn_update_order_total()
RETURNS TRIGGER LANGUAGE plpgsql AS $$
BEGIN
    UPDATE orders
    SET total_amount = (
        SELECT COALESCE(SUM(subtotal), 0) FROM order_items WHERE order_id = NEW.order_id
    )
    WHERE id = NEW.order_id;
    RETURN NEW;
END;
$$;

DROP TRIGGER IF EXISTS trg_order_item_insert ON order_items;
CREATE TRIGGER trg_order_item_insert
AFTER INSERT OR UPDATE OR DELETE ON order_items
FOR EACH ROW EXECUTE FUNCTION fn_update_order_total();

-- ---- Seed data ----

INSERT INTO institutions (name, type) VALUES
    ('Nairobi University', 'university'),
    ('TechCorp Kenya', 'company')
ON CONFLICT DO NOTHING;
