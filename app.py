"""Shaba Milk Bar - Main Flask application for dairy management."""

from datetime import datetime, timedelta
import json
from flask import Flask, render_template, request, redirect, url_for, flash, jsonify
import database

app = Flask(__name__)
app.secret_key = 'shaba-secret-key'  # Needed for flash messages


@app.route('/')
def index():
    """Dashboard with key metrics and charts"""
    conn = database.get_db_connection()
    today = datetime.now().strftime('%Y-%m-%d')

    # Get today's milk record
    today_milk = conn.execute(
        "SELECT * FROM daily_milk WHERE date = ?",
        (today,)
    ).fetchone()

    # If no record for today, create default values
    if not today_milk:
        today_milk = {
            'closing_stock': 0,
            'opening_stock': 0
        }

    # Get today's cash record
    today_cash = conn.execute(
        "SELECT * FROM daily_cash WHERE date = ?",
        (today,)
    ).fetchone()

    if not today_cash:
        today_cash = {
            'closing_cash': 0,
            'opening_cash': 0
        }

    # Get recent sales for today
    recent_sales = conn.execute('''
        SELECT s.*, p.name as product_name
        FROM sales s
        JOIN products p ON s.product_id = p.id
        WHERE s.date = ?
        ORDER BY s.id DESC LIMIT 10
    ''', (today,)).fetchall()

    # Calculate today's total sales
    today_sales = sum([sale['total'] for sale in recent_sales]) if recent_sales else 0

    # Get credit customers with balances
    credit_data = conn.execute('''
        SELECT c.name,
               COALESCE(SUM(ct.debit) - SUM(ct.credit), 0) as balance
        FROM customers c
        LEFT JOIN customer_transactions ct ON c.id = ct.customer_id
        GROUP BY c.id
        HAVING balance > 0
    ''').fetchall()

    total_credit = sum([c['balance'] for c in credit_data]) if credit_data else 0

    # Get last 7 days cash data for chart
    seven_days_ago = (datetime.now() - timedelta(days=7)).strftime('%Y-%m-%d')
    cash_history = conn.execute('''
        SELECT date, closing_cash
        FROM daily_cash
        WHERE date >= ?
        ORDER BY date
    ''', (seven_days_ago,)).fetchall()

    cash_dates = [row['date'][-5:] for row in cash_history]  # Show only MM-DD
    cash_balances = [row['closing_cash'] for row in cash_history]

    # Get milk usage for current month
    month_start = datetime.now().strftime('%Y-%m-01')
    milk_stats = conn.execute('''
        SELECT COALESCE(SUM(sales_added), 0) as total_sales,
               COALESCE(SUM(school), 0) as total_school,
               COALESCE(SUM(yoghurt_input), 0) as total_yoghurt,
               COALESCE(SUM(home_use), 0) as total_home,
               COALESCE(SUM(sour + poured_loss), 0) as total_loss
        FROM daily_milk
        WHERE date >= ?
    ''', (month_start,)).fetchone()

    conn.close()

    return render_template('dashboard.html',
                           today_milk=today_milk,
                           today_cash=today_cash,
                           recent_sales=recent_sales,
                           sales_count=len(recent_sales) if recent_sales else 0,
                           today_sales=today_sales,
                           credit_alerts=credit_data[:5],  # Top 5
                           total_credit=total_credit,
                           credit_count=len(credit_data),
                           cash_dates=cash_dates,
                           cash_balances=cash_balances,
                           milk_stats=milk_stats)


@app.route('/milk')
def milk_list():
    """Show all milk records"""
    conn = database.get_db_connection()
    records = conn.execute('SELECT * FROM daily_milk ORDER BY date DESC').fetchall()
    conn.close()
    return render_template('milk_list.html', records=records)


@app.route('/milk/new', methods=['GET', 'POST'])
@app.route('/milk/edit/<date>', methods=['GET', 'POST'])
def milk_edit(date=None):
    """Create new or edit existing milk record"""
    conn = database.get_db_connection()
    record = None

    # If editing, fetch the existing record
    if date:
        record = conn.execute('SELECT * FROM daily_milk WHERE date = ?', (date,)).fetchone()

    if request.method == 'POST':
        # Get form data
        data = {
            'date': request.form['date'],
            'opening_stock': float(request.form.get('opening_stock') or 0),
            'purchased': float(request.form.get('purchased') or 0),
            'sales_added': float(request.form.get('sales_added') or 0),
            'school': float(request.form.get('school') or 0),
            'yoghurt_input': float(request.form.get('yoghurt_input') or 0),
            'home_use': float(request.form.get('home_use') or 0),
            'milk_tea': float(request.form.get('milk_tea') or 0),
            'bonus': float(request.form.get('bonus') or 0),
            'sour': float(request.form.get('sour') or 0),
            'poured_loss': float(request.form.get('poured_loss') or 0),
            'actual_count': float(request.form.get('actual_count') or 0)
        }

        # Calculate closing stock
        total_used = (data['sales_added'] + data['school'] + data['yoghurt_input'] +
                      data['home_use'] + data['milk_tea'] + data['bonus'] +
                      data['sour'] + data['poured_loss'])
        data['closing_stock'] = data['opening_stock'] + data['purchased'] - total_used

        try:
            # Insert or replace
            conn.execute('''
                INSERT OR REPLACE INTO daily_milk 
                (date, opening_stock, purchased, sales_added, school, yoghurt_input, 
                 home_use, milk_tea, bonus, sour, poured_loss, closing_stock, actual_count)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            ''', (data['date'], data['opening_stock'], data['purchased'],
                  data['sales_added'], data['school'], data['yoghurt_input'],
                  data['home_use'], data['milk_tea'], data['bonus'], data['sour'],
                  data['poured_loss'], data['closing_stock'], data['actual_count']))
            conn.commit()
            flash('Milk record saved successfully!', 'success')
        except Exception as e:
            flash(f'Error saving record: {str(e)}', 'error')
        finally:
            conn.close()

        return redirect(url_for('milk_list'))

    conn.close()
    return render_template('milk_form.html', record=record)


# ==================== POS ROUTES ====================

@app.route('/pos')
def pos():
    """Point of Sale interface"""
    conn = database.get_db_connection()

    # Get all active products grouped by category
    # Note: Add 'active' column to products table if not exists
    products = conn.execute('''
        SELECT *
        FROM products
        ORDER BY category, name
    ''').fetchall()

    # Group products by category
    products_by_category = {}
    for product in products:
        category = product['category']
        if category not in products_by_category:
            products_by_category[category] = []
        products_by_category[category].append(dict(product))

    conn.close()

    today = datetime.now().strftime('%A %d %B %Y')
    return render_template('pos.html', products=products_by_category, today=today)


@app.route('/pos/sale', methods=['POST'])
def process_sale():
    """Process a sale from the POS"""
    try:
        # Get form data
        items_json = request.form.get('items', '[]')
        total = float(request.form.get('total', 0))
        payment_method = request.form.get('payment_method', 'cash')
        client_name = request.form.get('client_name', '')

        items = json.loads(items_json)

        if not items:
            flash('No items in sale', 'error')
            return redirect(url_for('pos'))

        conn = database.get_db_connection()
        today = datetime.now().strftime('%Y-%m-%d')

        # Insert each sale item
        for item in items:
            conn.execute('''
                INSERT INTO sales (date, product_id, quantity, unit_price, total, payment_method, client_name)
                VALUES (?, ?, ?, ?, ?, ?, ?)
            ''', (today, item['id'], item['quantity'], item['price'],
                  item['quantity'] * item['price'], payment_method, client_name))

        # Update daily_cash
        # First, check if we have a cash record for today
        cash_record = conn.execute('SELECT * FROM daily_cash WHERE date = ?', (today,)).fetchone()

        # Calculate sales by category
        yoghurt_total = 0
        milk_total = 0
        bread_total = 0
        other_total = 0

        for item in items:
            product = conn.execute('SELECT category FROM products WHERE id = ?', (item['id'],)).fetchone()
            category = product['category'] if product else 'other'
            item_total = item['quantity'] * item['price']

            if category == 'yoghurt':
                yoghurt_total += item_total
            elif category == 'milk':
                milk_total += item_total
            elif category == 'bread':
                bread_total += item_total
            else:
                other_total += item_total

        if cash_record:
            # Update existing cash record
            conn.execute('''
                UPDATE daily_cash
                SET yoghurt_sales = yoghurt_sales + ?,
                    milk_sales = milk_sales + ?,
                    bread_sales = bread_sales + ?,
                    other_sales = other_sales + ?
                WHERE date = ?
            ''', (yoghurt_total, milk_total, bread_total, other_total, today))
        else:
            # Get previous day's closing cash
            prev_day = conn.execute('''
                SELECT closing_cash
                FROM daily_cash
                WHERE date < ?
                ORDER BY date DESC LIMIT 1
            ''', (today,)).fetchone()

            opening_cash = prev_day['closing_cash'] if prev_day else 500000

            # Create new cash record
            conn.execute('''
                INSERT INTO daily_cash
                (date, opening_cash, yoghurt_sales, milk_sales, bread_sales, other_sales, closing_cash)
                VALUES (?, ?, ?, ?, ?, ?, ?)
            ''', (today, opening_cash, yoghurt_total, milk_total, bread_total, other_total,
                  opening_cash + yoghurt_total + milk_total + bread_total + other_total))

        conn.commit()
        conn.close()

        flash(f'Sale completed successfully! Total: {total:,.0f} UGX', 'success')

    except Exception as e:
        flash(f'Error processing sale: {str(e)}', 'error')

    return redirect(url_for('pos'))


@app.route('/pos/today')
def pos_today():
    """Show today's sales"""
    conn = database.get_db_connection()
    today = datetime.now().strftime('%Y-%m-%d')

    # Get today's sales
    sales = conn.execute('''
        SELECT s.*, p.name as product_name
        FROM sales s
        JOIN products p ON s.product_id = p.id
        WHERE s.date = ?
        ORDER BY s.id DESC
    ''', (today,)).fetchall()

    # Get today's total
    total_row = conn.execute('SELECT SUM(total) as total FROM sales WHERE date = ?', (today,)).fetchone()
    total = total_row['total'] if total_row and total_row['total'] else 0

    conn.close()

    return render_template('pos_today.html', sales=sales, total=total, today=today)


# ==================== END POS ROUTES ====================

if __name__ == '__main__':
    # Initialize database
    database.init_db()
    try:
        database.init_products()
    except AttributeError:
        # If init_products doesn't exist, call add_sample_products instead
        database.add_sample_products()
    app.run(debug=True)