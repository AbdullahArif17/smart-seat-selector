-- =============================================================
-- Smart Seat Selector — Neon PostgreSQL Schema
-- CSC-102 Data Structures & Algorithms (Dr. Syeda Nazia Ashraf)
-- =============================================================

-- 1. Venues (Cinema Hall, University Lecture Hall, Event Hall, Custom)
CREATE TABLE IF NOT EXISTS venues (
    id              SERIAL PRIMARY KEY,
    name            VARCHAR(120) NOT NULL UNIQUE,
    venue_type      VARCHAR(40)  NOT NULL, -- 'cinema' | 'university' | 'event_hall' | 'custom'
    total_rows      INTEGER      NOT NULL CHECK (total_rows > 0 AND total_rows <= 26),
    total_cols      INTEGER      NOT NULL CHECK (total_cols > 0 AND total_cols <= 30),
    description     TEXT         DEFAULT '',
    created_at      TIMESTAMPTZ  DEFAULT NOW()
);

-- 2. Individual Seats (2-D Matrix cells M[row_num][col_num])
CREATE TABLE IF NOT EXISTS seats (
    id              SERIAL PRIMARY KEY,
    venue_id        INTEGER      NOT NULL REFERENCES venues(id) ON DELETE CASCADE,
    row_num         INTEGER      NOT NULL,
    col_num         INTEGER      NOT NULL,
    seat_code       VARCHAR(10)  NOT NULL,
    status          VARCHAR(20)  NOT NULL DEFAULT 'available', -- 'available' | 'booked'
    UNIQUE (venue_id, row_num, col_num),
    UNIQUE (venue_id, seat_code)
);

-- 3. Structured Booking Records
CREATE TABLE IF NOT EXISTS bookings (
    id              SERIAL PRIMARY KEY,
    venue_id        INTEGER      NOT NULL REFERENCES venues(id) ON DELETE CASCADE,
    customer_id     VARCHAR(50)  NOT NULL,
    customer_name   VARCHAR(120) NOT NULL,
    seat_id         INTEGER      NOT NULL REFERENCES seats(id) ON DELETE CASCADE,
    seat_code       VARCHAR(10)  NOT NULL,
    row_num         INTEGER      NOT NULL,
    col_num         INTEGER      NOT NULL,
    status          VARCHAR(20)  NOT NULL DEFAULT 'active', -- 'active' | 'cancelled'
    priority        INTEGER      NOT NULL DEFAULT 1,
    booked_at       TIMESTAMPTZ  NOT NULL DEFAULT NOW(),
    cancelled_at    TIMESTAMPTZ
);

-- Enforce duplicate-seat and duplicate-active-customer guarantees at DB level
CREATE UNIQUE INDEX IF NOT EXISTS uq_active_booking_seat
    ON bookings (seat_id)
    WHERE status = 'active';

CREATE UNIQUE INDEX IF NOT EXISTS uq_active_booking_customer_venue
    ON bookings (venue_id, UPPER(customer_id))
    WHERE status = 'active';

-- 4. FIFO Waiting Queue Entries
CREATE TABLE IF NOT EXISTS waitlist (
    id              SERIAL PRIMARY KEY,
    venue_id        INTEGER      NOT NULL REFERENCES venues(id) ON DELETE CASCADE,
    customer_id     VARCHAR(50)  NOT NULL,
    customer_name   VARCHAR(120) NOT NULL,
    priority        INTEGER      NOT NULL DEFAULT 1,
    position        INTEGER      NOT NULL,
    status          VARCHAR(20)  NOT NULL DEFAULT 'waiting', -- 'waiting' | 'assigned' | 'cancelled'
    joined_at       TIMESTAMPTZ  NOT NULL DEFAULT NOW(),
    assigned_at     TIMESTAMPTZ
);

CREATE UNIQUE INDEX IF NOT EXISTS uq_waiting_customer_venue
    ON waitlist (venue_id, UPPER(customer_id))
    WHERE status = 'waiting';

-- 5. LIFO Action Log (for persistent Undo Stack)
CREATE TABLE IF NOT EXISTS action_log (
    id                   SERIAL PRIMARY KEY,
    venue_id             INTEGER      NOT NULL REFERENCES venues(id) ON DELETE CASCADE,
    action_type          VARCHAR(30)  NOT NULL, -- 'book' | 'cancel' | 'cancel_and_assign' | 'waitlist_join'
    booking_id           INTEGER      REFERENCES bookings(id) ON DELETE SET NULL,
    secondary_booking_id INTEGER      REFERENCES bookings(id) ON DELETE SET NULL,
    waitlist_id          INTEGER      REFERENCES waitlist(id) ON DELETE SET NULL,
    customer_id          VARCHAR(50),
    customer_name        VARCHAR(120),
    seat_code            VARCHAR(10),
    row_num              INTEGER,
    col_num              INTEGER,
    payload              JSONB        NOT NULL DEFAULT '{}'::jsonb,
    performed_at         TIMESTAMPTZ  NOT NULL DEFAULT NOW(),
    undone               BOOLEAN      NOT NULL DEFAULT FALSE
);

-- 6. Seed Default Venue Presets
INSERT INTO venues (name, venue_type, total_rows, total_cols, description) VALUES
    ('Galaxy Cinema Hall',        'cinema',     8,  12, '8x12 curved cinema auditorium (96 seats)'),
    ('SMIU Lecture Hall CSC-102', 'university', 6,  10, '6x10 university lecture theater (60 seats)'),
    ('Grand Event Hall',          'event_hall', 10, 15, '10x15 main convention & event hall (150 seats)')
ON CONFLICT (name) DO NOTHING;

-- 7. Populate Seats for Any Newly Seeded Venues
INSERT INTO seats (venue_id, row_num, col_num, seat_code, status)
SELECT
    v.id,
    r.row_num,
    c.col_num,
    CHR(65 + r.row_num) || (c.col_num + 1)::TEXT,
    'available'
FROM venues v
CROSS JOIN LATERAL generate_series(0, v.total_rows - 1) AS r(row_num)
CROSS JOIN LATERAL generate_series(0, v.total_cols - 1) AS c(col_num)
ON CONFLICT (venue_id, row_num, col_num) DO NOTHING;
