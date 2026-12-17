-- P4 Booking Agent: tables used by the agent tools and the approval workflow.
-- Run once: docker compose -f n8n/docker-compose.yml exec -T postgres psql -U p3 -d p3 -f - < db/p4-schema.sql

CREATE TABLE IF NOT EXISTS inventory (
  day DATE PRIMARY KEY,
  rooms_total INT NOT NULL,
  rooms_booked INT NOT NULL DEFAULT 0
);

CREATE TABLE IF NOT EXISTS bookings (
  id SERIAL PRIMARY KEY,
  guest_name TEXT NOT NULL,
  phone TEXT NOT NULL,
  start_day DATE NOT NULL,
  nights INT NOT NULL CHECK (nights > 0),
  total_brl INT NOT NULL,
  status TEXT NOT NULL DEFAULT 'pending' CHECK (status IN ('pending','confirmed','rejected')),
  created_at TIMESTAMPTZ NOT NULL DEFAULT now(),
  notified BOOLEAN NOT NULL DEFAULT false
);

-- Demo data: 4 rooms per day (fictional inn), a few days already full.
INSERT INTO inventory (day, rooms_total, rooms_booked)
SELECT d::date, 4, 0
FROM generate_series('2026-12-17'::date, '2027-03-31'::date, '1 day') AS d
ON CONFLICT DO NOTHING;
UPDATE inventory SET rooms_booked = 4 WHERE day IN ('2026-12-20', '2026-12-31');
UPDATE inventory SET rooms_booked = 3 WHERE day = '2026-12-25';
