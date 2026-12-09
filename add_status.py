import sqlite3

db = sqlite3.connect("desk.db")
columns = [row[1] for row in db.execute("PRAGMA table_info(complaints)")]

if "status" not in columns:
    db.execute("ALTER TABLE complaints ADD COLUMN status VARCHAR NOT NULL DEFAULT 'open'")
    db.commit()
    print("Complaint status column added successfully")
else:
    print("Status column already exists")

db.close()
