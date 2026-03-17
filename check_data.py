import sqlite3


def get_db_connection():
    conn = sqlite3.connect('shaba.db')
    conn.row_factory = sqlite3.Row
    return conn


def check_data():
    conn = get_db_connection()

    # Check milk records
    milk_count = conn.execute('SELECT COUNT(*) as count FROM daily_milk').fetchone()
    print(f"📊 Daily Milk records: {milk_count['count']}")

    if milk_count['count'] > 0:
        print("\n📋 Last 5 milk records:")
        records = conn.execute('''
                               SELECT date, opening_stock, purchased, sales_added, closing_stock
                               FROM daily_milk
                               ORDER BY date DESC
                                   LIMIT 5
                               ''').fetchall()

        for r in records:
            print(
                f"  {r['date']}: Opening={r['opening_stock']}, Purchased={r['purchased']}, Closing={r['closing_stock']}")

    # Check cash records
    cash_count = conn.execute('SELECT COUNT(*) as count FROM daily_cash').fetchone()
    print(f"\n📊 Daily Cash records: {cash_count['count']}")

    if cash_count['count'] > 0:
        print("\n📋 Last 5 cash records:")
        records = conn.execute('''
                               SELECT date, opening_cash, closing_cash
                               FROM daily_cash
                               ORDER BY date DESC
                                   LIMIT 5
                               ''').fetchall()

        for r in records:
            print(f"  {r['date']}: Opening={r['opening_cash']}, Closing={r['closing_cash']}")

    conn.close()


if __name__ == '__main__':
    check_data()