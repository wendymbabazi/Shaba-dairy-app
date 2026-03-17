import csv
import os


def check_csv_file(filename):
    """Check if a CSV file exists and show its contents"""
    print(f"\n📄 Checking {filename}...")

    if not os.path.exists(filename):
        print(f"❌ {filename} not found in current directory")
        return False

    try:
        with open(filename, 'r') as file:
            csv_reader = csv.reader(file)
            headers = next(csv_reader)
            print(f"   Headers: {headers}")

            # Count rows
            rows = list(csv_reader)
            print(f"   Total rows: {len(rows)}")

            # Show first row as sample
            if rows:
                print(f"   Sample row: {rows[0]}")

            return True
    except Exception as e:
        print(f"❌ Error reading {filename}: {e}")
        return False


def main():
    print("=" * 50)
    print("🔍 CSV FILE CHECKER")
    print("=" * 50)

    files_to_check = [
        'daily_milk.csv',
        'daily_cash.csv',
        'customer_credit.csv'
    ]

    all_good = True
    for filename in files_to_check:
        if not check_csv_file(filename):
            all_good = False

    if all_good:
        print("\n✅ All CSV files found and readable!")
    else:
        print("\n⚠️  Some CSV files are missing. Please check the filenames.")


if __name__ == '__main__':
    main()