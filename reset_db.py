import os


def reset_database():
    """Delete the database file if it exists"""
    db_file = 'shaba.db'

    if os.path.exists(db_file):
        os.remove(db_file)
        print(f"✅ Deleted {db_file}")
    else:
        print(f"⚠️  {db_file} not found")

    print("🔄 Now run database.py to create a fresh database")


if __name__ == '__main__':
    reset_database()