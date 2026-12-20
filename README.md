# Cardinal
Une application pour organiser/dédupliquer/fusionner ses contacts (vcard etc.)

écrite en python

```bash
Cardinal/
├── pyproject.toml
├── Dockerfile
├── src/contacts/
│   ├── domain/                  # Python pur, aucune I/O
│   │   ├── models.py            # dataclasses : Contact, DuplicateGroup, MergeResult
│   │   ├── normalize.py         # emails, téléphones, clé de nom
│   │   ├── matching.py          # blocking, scoring, union-find
│   │   └── merging.py           # règles de fusion de contacts
│   │
│   ├── services/                # cas d'usage (orchestration)
│   │   ├── import_vcards.py
│   │   ├── detect_duplicates.py
│   │   ├── merge_groups.py
│   │   └── export_vcards.py
│   │
│   ├── infra/                   # adaptateurs vers l'extérieur
│   │   ├── sqlite/
│   │   │   ├── connection.py    # WAL, busy_timeout
│   │   │   ├── schema.sql
│   │   │   └── repository.py    # ContactRepository
│   │   └── vcard/
│   │       ├── reader.py        # VCF → Contact
│   │       └── writer.py        # Contact → VCF
│   │
│   └── cli.py                   # point d'entrée (argparse)
│
└── tests/
    ├── unit/                    # domain : sans base, sans fichier
    └── integration/             # SQLite en mémoire + VCF de fixtures
``` 