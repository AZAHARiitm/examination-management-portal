
from pathlib import Path
import shutil

from app import app
from models import db

with app.app_context():
    # Find the exact database file used by Flask
    db_path = Path(db.engine.url.database)

    print("Database location:", db_path)

    if not db_path.exists():
        print("ERROR: Database file not found.")
    else:
        # Create a backup before changing the database
        backup_path = db_path.with_suffix(db_path.suffix + ".backup")

        if not backup_path.exists():
            shutil.copy2(db_path, backup_path)
            print("Database backup created:", backup_path)
        else:
            print("Existing backup preserved:", backup_path)

        # Check whether examiner_id already exists
        with db.engine.begin() as connection:
            columns = connection.exec_driver_sql(
                "PRAGMA table_info(examination)"
            ).fetchall()

            column_names = [column[1] for column in columns]

            if "examiner_id" not in column_names:
                connection.exec_driver_sql(
                    "ALTER TABLE examination "
                    "ADD COLUMN examiner_id INTEGER REFERENCES user(id)"
                )
                print("SUCCESS: examiner_id column added.")
            else:
                print("examiner_id column already exists.")

        print("Migration completed.")
