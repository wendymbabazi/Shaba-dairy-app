import sqlite3


def get_db_connection():
    """Create a connection to the SQLite database"""
    conn = sqlite3.connect('shaba.db')
    conn.row_factory = sqlite3.Row
    return conn


def init_db():
    """Create all the tables if they don't exist"""
    conn = get_db_connection()

    # Create daily_milk table
    conn.execute('''
                 CREATE TABLE IF NOT EXISTS daily_milk
                 (
                     id
                     INTEGER
                     PRIMARY
                     KEY
                     AUTOINCREMENT,
                     date
                     TEXT
                     UNIQUE,
                     opening_stock
                     REAL,
                     purchased
                     REAL,
                     sales_added
                     REAL,
                     school
                     REAL,
                     yoghurt_input
                     REAL,
                     home_use
                     REAL,
                     milk_tea
                     REAL,
                     bonus
                     REAL,
                     sour
                     REAL,
                     poured_loss
                     REAL,
                     closing_stock
                     REAL,
                     actual_count
                     REAL
                 )
                 ''')

    # Create products table
    conn.execute('''
                 CREATE TABLE IF NOT EXISTS products
                 (
                     id
                     INTEGER
                     PRIMARY
                     KEY
                     AUTOINCREMENT,
                     name
                     TEXT
                     UNIQUE,
                     category
                     TEXT,
                     price
                     REAL,
                     unit
                     TEXT,
                     active
                     INTEGER
                     DEFAULT
                     1
                 )
                 ''')

    # Create sales table
    conn.execute('''
                 CREATE TABLE IF NOT EXISTS sales
                 (
                     id
                     INTEGER
                     PRIMARY
                     KEY
                     AUTOINCREMENT,
                     date
                     TEXT,
                     product_id
                     INTEGER,
                     quantity
                     REAL,
                     unit_price
                     REAL,
                     total
                     REAL,
                     payment_method
                     TEXT,
                     client_name
                     TEXT,
                     FOREIGN
                     KEY
                 (
                     product_id
                 ) REFERENCES products
                 (
                     id
                 )
                     )
                 ''')

    # Create daily_cash table
    conn.execute('''
                 CREATE TABLE IF NOT EXISTS daily_cash
                 (
                     id
                     INTEGER
                     PRIMARY
                     KEY
                     AUTOINCREMENT,
                     date
                     TEXT
                     UNIQUE,
                     opening_cash
                     REAL,
                     milk_sales
                     REAL
                     DEFAULT
                     0,
                     yoghurt_sales
                     REAL
                     DEFAULT
                     0,
                     bread_sales
                     REAL
                     DEFAULT
                     0,
                     other_sales
                     REAL
                     DEFAULT
                     0,
                     milk_purchases
                     REAL
                     DEFAULT
                     0,
                     packaging
                     REAL
                     DEFAULT
                     0,
                     fuel
                     REAL
                     DEFAULT
                     0,
                     repairs
                     REAL
                     DEFAULT
                     0,
                     facilitation
                     REAL
                     DEFAULT
                     0,
                     other_expenses
                     REAL
                     DEFAULT
                     0,
                     cash_withdrawn
                     REAL
                     DEFAULT
                     0,
                     closing_cash
                     REAL
                 )
                 ''')

    # Create customer_credit table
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
    conn.close()
    print("Database initialized successfully with all tables!")


def init_products():
    """Insert default products into the database"""
    conn = get_db_connection()

    products = [
        ('Loaf', 'bread', 3500, 'loaf'),
        ('Bun', 'bread', 500, 'piece'),
        ('1L Yoghurt', 'yoghurt', 5000, 'bottle'),
        ('3L Yoghurt', 'yoghurt', 15000, 'bottle'),
        ('5L Yoghurt', 'yoghurt', 25000, 'bottle'),
        ('220ml Yoghurt', 'yoghurt', 1000, 'bottle'),
        ('Fresh Milk (cup)', 'milk', 1500, 'cup'),
        ('Fresh Milk (1L)', 'milk', 5000, 'litre'),
        ('Milk Tea', 'tea', 2000, 'cup'),
        ('Honey', 'other', 12000, 'jar')
    ]

    for product in products:
        conn.execute('''
                     INSERT
                     OR IGNORE INTO products (name, category, price, unit)
            VALUES (?, ?, ?, ?)
                     ''', product)

    conn.commit()
    conn.close()
    print("Products initialized successfully!")


if __name__ == '__main__':
    init_db()
    init_products()