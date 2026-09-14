"""
One-time migration for the new dataset "plain-language explanation" and
institutional-activity multi-image features.

This adds the missing column/table to your EXISTING voyage.db in place —
it does not delete or touch any of your current data.

Usage (run from anywhere in the project):
    python migrate_db.py
    python migrate_db.py /path/to/voyage.db   # if it can't find the db automatically
"""
import os
import sys
import sqlite3


def find_db():
    if len(sys.argv) > 1:
        return [sys.argv[1]]
    here = os.path.dirname(os.path.abspath(__file__))
    found = []
    for root, dirs, files in os.walk(here):
        dirs[:] = [d for d in dirs if d not in ('.venv', '__pycache__', 'node_modules', '.git')]
        for f in files:
            if f == 'voyage.db':
                found.append(os.path.join(root, f))
    return found


def migrate(db_path):
    print(f"Migrating {db_path} ...")
    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    # 1. asset.plain_explanation and asset.subcategory
    cur.execute("PRAGMA table_info(asset)")
    asset_cols = [row[1] for row in cur.fetchall()]
    if 'plain_explanation' not in asset_cols:
        cur.execute("ALTER TABLE asset ADD COLUMN plain_explanation TEXT")
        print("  + added asset.plain_explanation")
    if 'subcategory' not in asset_cols:
        cur.execute("ALTER TABLE asset ADD COLUMN subcategory VARCHAR(50)")
        print("  + added asset.subcategory")

    # 2. home_feed.publication_id and home_feed.activity_id
    cur.execute("PRAGMA table_info(home_feed)")
    hf_cols = [row[1] for row in cur.fetchall()]
    if 'publication_id' not in hf_cols:
        cur.execute("ALTER TABLE home_feed ADD COLUMN publication_id INTEGER")
        print("  + added home_feed.publication_id")
    if 'activity_id' not in hf_cols:
        cur.execute("ALTER TABLE home_feed ADD COLUMN activity_id INTEGER")
        print("  + added home_feed.activity_id")

    # 3. institutional_activity_image table
    cur.execute("SELECT name FROM sqlite_master WHERE type='table' AND name='institutional_activity_image'")
    if not cur.fetchone():
        cur.execute("""
            CREATE TABLE institutional_activity_image (
                id INTEGER PRIMARY KEY,
                activity_id INTEGER NOT NULL REFERENCES institutional_activity (id),
                image_path VARCHAR(300) NOT NULL,
                created_at DATETIME
            )
        """)
        print("  + created institutional_activity_image table")

    conn.commit()
    conn.close()
    print("Done.\n")


if __name__ == '__main__':
    dbs = find_db()
    if not dbs:
        print("Could not find voyage.db automatically.")
        print("Run again with the path: python migrate_db.py /path/to/voyage.db")
        sys.exit(1)
    for db in dbs:
        migrate(db)