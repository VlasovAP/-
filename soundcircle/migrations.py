"""Аддитивное обновление исходной SQLite-схемы; старые строки не удаляются."""
import sqlite3
from pathlib import Path

COLUMNS = {
    'user': {'bio': "TEXT NOT NULL DEFAULT ''", 'genre': "VARCHAR(80) NOT NULL DEFAULT ''", 'avatar': "VARCHAR(255) NOT NULL DEFAULT ''"},
    'music_submission': {'title': "VARCHAR(120) NOT NULL DEFAULT ''", 'genre': "VARCHAR(80) NOT NULL DEFAULT ''", 'description': "TEXT NOT NULL DEFAULT ''", 'review_note': "TEXT NOT NULL DEFAULT ''", 'reviewed_at': 'DATETIME', 'reviewer_id': 'INTEGER REFERENCES user(id)'},
}

def upgrade_legacy(path):
    path = Path(path)
    if not path.is_file():
        return False
    with sqlite3.connect(path, timeout=15) as conn:
        conn.execute('BEGIN IMMEDIATE')
        missing = []
        for table, columns in COLUMNS.items():
            existing = {row[1] for row in conn.execute(f'PRAGMA table_info("{table}")')}
            if existing:
                missing.extend((table, name, spec) for name, spec in columns.items() if name not in existing)
        if not missing:
            return False
        backup = path.with_name(path.name + '.before-v2.bak')
        if not backup.exists():
            with sqlite3.connect(path) as source, sqlite3.connect(backup) as dest:
                source.backup(dest)
        for table, name, spec in missing:
            conn.execute(f'ALTER TABLE "{table}" ADD COLUMN "{name}" {spec}')
    return True
