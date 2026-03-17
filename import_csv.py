import sqlite3
import csv
import os


def get_db_connection():
    conn = sqlite3.connect('shaba.db')
    conn.row_factory = sqlite3.Row
    return conn


def import_csv_to_table(csv_file, table_name, conn):
    """Import a CSV file into a database table"""
    try:
        with open(csv_file, 'r') as file:
            csv_reader = csv.reader(file)
            headers = next(csv_reader)  # Get column names

            # Clean headers (remove any spaces)
            headers = [h.strip() for h in headers]

            # Create placeholders for SQL query
            placeholders = ','.join(['?' for _ in headers])

            # Insert each row
            count = 0
            for row in csv_reader:
                # Clean each value
                clean_row = [v.strip() if v else None for v in row]

                # Build the INSERT query
                query = f"INSERT INTO {table_name} ({','.join(headers)}) VALUES ({placeholders})"

                try:
                    conn.execute(query, clean_row)
                    count += 1
                except Exception as row_error:
                    print(f"⚠️  Error on row {count + 1}: {row_error}")
                    print(f"   Data: {clean_row}")

            conn.commit()
            print(f"✅ Imported {count} rows into {table_name}")
            return True
    except FileNotFoundError:
        print(f"⚠️  File {csv_file} not found - skipping")
        return False
    except Exception as e:
        print(f"❌ Error importing {csv_file}: {e}")
        return False


def check_and_create_tables(conn):
    """Make sure all tables exist"""
    # Check if customer_credit table exists
    tables = conn.execute("SELECT name FROM sqlite_master WHERE type='table'").fetchall()
    table_names = [t['name'] for t in tables]

    if 'customer_credit' not in table_names:
        print("📝 Creating customer_credit table...")
        conn.execute('''
                     CREATE TABLE IF NOT EXISTS customer_credit
                     (
                         id
                         INTEGER
                         PRIMARY
                         KEY
                         AUTOINCREMENT,
                         date
                         TEXT,
                         customer_name
                         TEXT,
                         description
                         TEXT,
                         debit
                         REAL,
                         credit
                         REAL,
                         balance
                         REAL
                     )
                     ''')
        conn.commit()
        print("✅ customer_credit table created")


def main():
    print("=" * 50)
    print("📥 CSV IMPORTER FOR SHABA MILK BAR")
    print("=" * 50)

    # Check if database exists
    if not os.path.exists('shaba.db'):
        print("❌ Database not found. Please run database.py first.")
        return

    conn = get_db_connection()

    # Make sure all tables exist
    check_and_create_tables(conn)

    # List of CSV files and their target tables
    csv_files = [
        ('daily_milk.csv', 'daily_milk'),
        ('daily_cash.csv', 'daily_cash'),
        ('customer_credit.csv', 'customer_credit'),
    ]

    # Import each CSV file
    success_count = 0
    for csv_file, table in csv_files:
        print(f"\n📄 Processing {csv_file} -> {table}...")
        if import_csv_to_table(csv_file, table, conn):
            success_count += 1

    conn.close()

    print("\n" + "=" * 50)
    print(f"✅ Import complete! {success_count} files imported successfully.")
    print("=" * 50)

    # Show summary
    conn = get_db_connection()

    # Check each table
    tables_to_check = ['daily_milk', 'daily_cash', 'customer_credit', 'products', 'sales']
    for table in tables_to_check:
        try:
            count = conn.execute(f'SELECT COUNT(*) as count FROM {table}').fetchone()
            print(f"   {table}: {count['count']} records")
        except:
            print(f"   {table}: Table not found")

    conn.close()


if __name__ == '__main__':
    main()