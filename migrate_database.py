import sqlite3
from pathlib import Path

DB_PATH = Path(__file__).resolve().parent / "opsledger.db"


def migrate_database():

    conn = sqlite3.connect(DB_PATH)

    try:

        columns = {
            row[1]
            for row in conn.execute(
                "PRAGMA table_info(orders)"
            )
        }

        new_columns = {
            "order_date": "TEXT",
            "delivery_date": "TEXT",
            "verified_defect": "INTEGER DEFAULT 0",
            "customer_notes": "TEXT DEFAULT ''",
            "return_condition": "TEXT DEFAULT 'unknown'",
            "identity_verified": "INTEGER DEFAULT 0",
            "payment_verified": "INTEGER DEFAULT 0"
        }

        for name, definition in new_columns.items():

            if name not in columns:

                conn.execute(
                    f"ALTER TABLE orders "
                    f"ADD COLUMN {name} {definition}"
                )

                print(f"Added column: {name}")

            else:

                print(f"Already exists: {name}")

        conn.commit()

        print("\nDatabase migration successful!")

    finally:

        conn.close()


if __name__ == "__main__":

    migrate_database()