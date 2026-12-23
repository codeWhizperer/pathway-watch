-- Safe to run again at any time: it only adds what is missing.

CREATE TABLE IF NOT EXISTS updates (
    id            BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    title         TEXT NOT NULL,
    link          TEXT NOT NULL UNIQUE,
    source        TEXT NOT NULL,
    summary       TEXT,
    published_at  TIMESTAMPTZ,
    collected_at  TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE TABLE IF NOT EXISTS users (
    id             BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    phone          TEXT UNIQUE,
    status         TEXT,
    next_status    TEXT,
    province       TEXT,
    would_move_to  TEXT[] NOT NULL DEFAULT '{}'
);

-- People answer one question at a time, so these start out empty
ALTER TABLE users ALTER COLUMN status DROP NOT NULL;
ALTER TABLE users ALTER COLUMN province DROP NOT NULL;
ALTER TABLE users ADD COLUMN IF NOT EXISTS citizenship TEXT;
ALTER TABLE users ADD COLUMN IF NOT EXISTS signup_step INT;            -- empty means finished
ALTER TABLE users ADD COLUMN IF NOT EXISTS paused BOOLEAN NOT NULL DEFAULT false;
ALTER TABLE users ADD COLUMN IF NOT EXISTS last_message_at TIMESTAMPTZ;

CREATE TABLE IF NOT EXISTS pathways (
    id        TEXT PRIMARY KEY,
    name      TEXT NOT NULL,
    province  TEXT,
    status    TEXT NOT NULL
);

INSERT INTO pathways (id, name, province, status) VALUES
    ('cec', 'Canadian Experience Class', NULL, 'open'),
    ('ontario_workforce', 'Ontario Workforce Priority', 'Ontario', 'open')
ON CONFLICT (id) DO NOTHING;

CREATE TABLE IF NOT EXISTS user_pathways (
    user_id     BIGINT NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    pathway_id  TEXT NOT NULL REFERENCES pathways(id),
    PRIMARY KEY (user_id, pathway_id)
);

CREATE TABLE IF NOT EXISTS alerts (
    user_id     BIGINT NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    update_id   BIGINT NOT NULL REFERENCES updates(id),
    level       TEXT NOT NULL,
    reason      TEXT NOT NULL,
    sent_at     TIMESTAMPTZ,
    PRIMARY KEY (user_id, update_id)
);

-- WhatsApp can deliver the same message to us twice, so remember which we have seen
CREATE TABLE IF NOT EXISTS received (
    message_id   TEXT PRIMARY KEY,
    received_at  TIMESTAMPTZ NOT NULL DEFAULT now()
);
