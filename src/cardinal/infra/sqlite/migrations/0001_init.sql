CREATE TABLE contacts (
    id          INTEGER PRIMARY KEY,
    nom         TEXT NOT NULL DEFAULT '',
    prenom      TEXT NOT NULL DEFAULT '',
    fn          TEXT NOT NULL DEFAULT '',
    org         TEXT NOT NULL DEFAULT '',
    emails      TEXT NOT NULL DEFAULT '',   -- "a@x.fr | b@y.fr"
    tels        TEXT NOT NULL DEFAULT '',   -- "+33612345678 | ..."
    note        TEXT NOT NULL DEFAULT '',
    statut      TEXT NOT NULL DEFAULT 'a_verifier'
                CHECK (statut IN ('a_verifier', 'ok', 'fusionne', 'a_supprimer')),
    merged_into INTEGER REFERENCES contacts (id),
    created_at  TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at  TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
    raw_hash    TEXT NOT NULL UNIQUE,
    raw_vcard   TEXT NOT NULL DEFAULT ''
);

CREATE INDEX idx_contacts_statut ON contacts (statut);

-- Les modifications faites depuis NocoDB mettent aussi updated_at à jour.
CREATE TRIGGER contacts_touch AFTER UPDATE ON contacts
FOR EACH ROW WHEN NEW.updated_at = OLD.updated_at
BEGIN
    UPDATE contacts SET updated_at = CURRENT_TIMESTAMP WHERE id = NEW.id;
END;

CREATE TABLE sources (
    id          INTEGER PRIMARY KEY,
    fichier     TEXT NOT NULL,
    file_hash   TEXT NOT NULL UNIQUE,
    imported_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE contact_sources (
    contact_id INTEGER NOT NULL REFERENCES contacts (id) ON DELETE CASCADE,
    source_id  INTEGER NOT NULL REFERENCES sources (id) ON DELETE CASCADE,
    PRIMARY KEY (contact_id, source_id)
);