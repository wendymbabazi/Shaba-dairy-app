from flask import Flask, render_template, request, redirect, url_for, flash, json
import database
from datetime import datetime

app = Flask(__name__)
app.secret_key = 'shaba-secret-key'  # Needed for flash messages


@app.route('/')
def index():
    """Dashboard with key metrics and charts"""
    conn = database.get_db_connection()
    today = datetime.now().strftime('%Y-%m-%d')

    # Get today's milk record
    today_milk = conn.execute('SELECT * FROM daily_milk WHERE date = ?', (today,)).fetchone()
    if not today_milk:
        today_milk = {'opening_stock': 0, 'closing_stock': 0}

    # Get today's cash record
    today_cash = conn.execute('SELECT * FROM daily_cash WHERE date = ?', (today,)).fetchone()
    if not today_cash:
        today_cash = {'opening_cash': 0, 'closing_cash': 0}

    # Get today's sales
    today_sales_row = conn.execute('SELECT SUM(total) as total, COUNT(*) as count FROM sales WHERE date = ?',
                                   (today,)).fetchone()
    today_sales = today_sales_row['total'] if today_sales_row and today_sales_row['total'] else 0
    sales_count = today_sales_row['count'] if today_sales_row and today_sales_row['count'] else 0

    # Get recent sales
    recent_sales = conn.execute('''
                                SELECT s.*, p.name as product_name
                                FROM sales s
                                         JOIN products p ON s.product_id = p.id
                                WHERE s.date = ?
                                ORDER BY s.id DESC LIMIT 5
                                ''', (today,)).fetchall()

    # SAFELY get credit totals - with error handling
    try:
        credit_total = conn.execute('SELECT SUM(balance) as total FROM customer_credit').fetchone()
        total_credit = credit_total['total'] if credit_total and credit_total['total'] else 0

        credit_count_row = conn.execute(
            'SELECT COUNT(DISTINCT customer_name) as count FROM customer_credit WHERE balance > 0').fetchone()
        credit_count = credit_count_row['count'] if credit_count_row and credit_count_row['count'] else 0

        credit_alerts = conn.execute('''
                                     SELECT customer_name as name, SUM(balance) as balance
                                     FROM customer_credit
                                     GROUP BY customer_name
                                     HAVING balance > 0
                                     ORDER BY balance DESC LIMIT 3
                                     ''').fetchall()
    except:
        # If customer_credit table doesn't exist, set default values
        total_credit = 0
        credit_count = 0
        credit_alerts = []

    # Cash flow data for last 7 days
    cash_flow = conn.execute('''
                             SELECT date, closing_cash
                             FROM daily_cash
                             WHERE date >= date ('now', '-7 days')
                             ORDER BY date
                             ''').fetchall()

    cash_dates = [row['date'][5:] for row in cash_flow] if cash_flow else []  # Show MM-DD
    cash_balances = [row['closing_cash'] for row in cash_flow] if cash_flow else []

    # Milk usage stats for current month
    current_month = today[:7] + '%'  # YYYY-MM%
    milk_stats = conn.execute('''
                              SELECT COALESCE(SUM(sales_added), 0)                as sales,
                                     COALESCE(SUM(school), 0)                     as school,
                                     COALESCE(SUM(yoghurt_input), 0)              as yoghurt,
                                     COALESCE(SUM(home_use), 0)                   as home,
                                     COALESCE(SUM(bonus + sour + poured_loss), 0) as loss
                              FROM daily_milk
                              WHERE date LIKE ?
                              ''', (current_month,)).fetchone()

    conn.close()

    return render_template('dashboard.html',
                           today_milk=today_milk,
                           today_cash=today_cash,
                           today_sales=today_sales,
                           sales_count=sales_count,
                           recent_sales=recent_sales,
                           total_credit=total_credit,
                           credit_count=credit_count,
                           credit_alerts=credit_alerts,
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
    products = conn.execute('''
                            SELECT *
                            FROM products
                            WHERE active = 1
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
                             milk_sales    = milk_sales + ?,
                             bread_sales   = bread_sales + ?,
                             other_sales   = other_sales + ?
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
    database.init_products()
    app.run(debug=True)