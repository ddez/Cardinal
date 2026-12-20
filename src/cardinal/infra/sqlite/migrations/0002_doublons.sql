CREATE TABLE doublons (
    id         INTEGER PRIMARY KEY,
    group_id   INTEGER NOT NULL,
    contact_id INTEGER NOT NULL REFERENCES contacts (id) ON DELETE CASCADE,
    score      INTEGER NOT NULL,
    raison     TEXT NOT NULL,
    garder     INTEGER NOT NULL DEFAULT 0 CHECK (garder IN (0, 1)),
    UNIQUE (group_id, contact_id)
);

CREATE INDEX idx_doublons_group ON doublons (group_id);
CREATE INDEX idx_doublons_contact ON doublons (contact_id);