from flask import Flask, render_template, request, redirect, url_for, session, flash
from werkzeug.security import generate_password_hash, check_password_hash
import mysql.connector
from config import Config
from functools import wraps
import json
from datetime import datetime

app = Flask(__name__)
app.config.from_object(Config)
app.secret_key = Config.SECRET_KEY

# Database connection helper
def get_db_connection():
    conn = mysql.connector.connect(
        host=app.config['MYSQL_HOST'],
        user=app.config['MYSQL_USER'],
        password=app.config['MYSQL_PASSWORD'],
        database=app.config['MYSQL_DB']
    )
    return conn

# Login required decorator
def login_required(f):
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if 'user_id' not in session:
            flash('Please log in to access this page.', 'danger')
            return redirect(url_for('login'))
        return f(*args, **kwargs)
    return decorated_function

# Admin required decorator
def admin_required(f):
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if 'user_id' not in session or session.get('role') != 'admin':
            flash('Admin access required.', 'danger')
            return redirect(url_for('index'))
        return f(*args, **kwargs)
    return decorated_function

# ---------- Public Routes ----------
@app.route('/')
def index():
    conn = get_db_connection()
    cursor = conn.cursor(dictionary=True)
    cursor.execute("SELECT * FROM programs ORDER BY created_at DESC LIMIT 3")
    programs = cursor.fetchall()
    cursor.close()
    conn.close()
    return render_template('index.html', programs=programs)

@app.route('/about')
def about():
    return render_template('about.html')

@app.route('/programs')
def programs():
    conn = get_db_connection()
    cursor = conn.cursor(dictionary=True)
    cursor.execute("SELECT * FROM programs ORDER BY created_at DESC")
    programs = cursor.fetchall()
    cursor.close()
    conn.close()
    return render_template('programs.html', programs=programs)

@app.route('/trainers')
def trainers():
    conn = get_db_connection()
    cursor = conn.cursor(dictionary=True)
    cursor.execute("SELECT * FROM trainers ORDER BY created_at DESC")
    trainers = cursor.fetchall()
    cursor.close()
    conn.close()
    return render_template('trainers.html', trainers=trainers)

@app.route('/pricing')
def pricing():
    conn = get_db_connection()
    cursor = conn.cursor(dictionary=True)
    cursor.execute("SELECT * FROM pricing ORDER BY price ASC")
    plans = cursor.fetchall()
    cursor.close()
    conn.close()
    return render_template('pricing.html', plans=plans)

@app.route('/blog')
def blog():
    conn = get_db_connection()
    cursor = conn.cursor(dictionary=True)
    cursor.execute("SELECT * FROM blog ORDER BY created_at DESC")
    posts = cursor.fetchall()
    cursor.close()
    conn.close()
    return render_template('blog.html', posts=posts)

@app.route('/contact', methods=['GET', 'POST'])
def contact():
    if request.method == 'POST':
        name = request.form['name']
        email = request.form['email']
        message = request.form['message']
        conn = get_db_connection()
        cursor = conn.cursor()
        cursor.execute("INSERT INTO contacts (name, email, message) VALUES (%s, %s, %s)",
                       (name, email, message))
        conn.commit()
        cursor.close()
        conn.close()
        flash('Your message has been sent!', 'success')
        return redirect(url_for('contact'))
    return render_template('contact.html')

@app.route('/newsletter', methods=['POST'])
def newsletter():
    email = request.form['email']
    conn = get_db_connection()
    cursor = conn.cursor()
    try:
        cursor.execute("INSERT INTO newsletter (email) VALUES (%s)", (email,))
        conn.commit()
        flash('Subscribed successfully!', 'success')
    except mysql.connector.IntegrityError:
        flash('Email already subscribed.', 'warning')
    cursor.close()
    conn.close()
    return redirect(request.referrer or url_for('index'))

@app.route('/join_program', methods=['POST'])
@login_required
def join_program():
    program_id = request.form['program_id']
    user_id = session['user_id']
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM joined_programs WHERE user_id=%s AND program_id=%s",
                   (user_id, program_id))
    if cursor.fetchone():
        flash('You have already joined this program.', 'info')
    else:
        cursor.execute("INSERT INTO joined_programs (user_id, program_id) VALUES (%s, %s)",
                       (user_id, program_id))
        conn.commit()
        flash('Successfully joined the program!', 'success')
    cursor.close()
    conn.close()
    return redirect(url_for('programs'))

# ---------- Authentication ----------
@app.route('/register', methods=['GET', 'POST'])
def register():
    if request.method == 'POST':
        username = request.form['username']
        email = request.form['email']
        password = request.form['password']
        password_hash = generate_password_hash(password)

        conn = get_db_connection()
        cursor = conn.cursor()
        try:
            cursor.execute("INSERT INTO users (username, email, password_hash) VALUES (%s, %s, %s)",
                           (username, email, password_hash))
            conn.commit()
            flash('Registration successful! Please log in.', 'success')
            return redirect(url_for('login'))
        except mysql.connector.IntegrityError:
            flash('Username or email already exists.', 'danger')
        finally:
            cursor.close()
            conn.close()
    return render_template('register.html')

@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        username = request.form['username']
        password = request.form['password']
        conn = get_db_connection()
        cursor = conn.cursor(dictionary=True)
        cursor.execute("SELECT * FROM users WHERE username=%s", (username,))
        user = cursor.fetchone()
        cursor.close()
        conn.close()

        if user and check_password_hash(user['password_hash'], password):
            session['user_id'] = user['id']
            session['username'] = user['username']
            session['role'] = user['role']
            flash(f'Welcome back, {user["username"]}!', 'success')
            if user['role'] == 'admin':
                return redirect(url_for('admin_dashboard'))
            else:
                return redirect(url_for('user_dashboard'))
        else:
            flash('Invalid username or password.', 'danger')
    return render_template('login.html')

@app.route('/logout')
def logout():
    session.clear()
    flash('You have been logged out.', 'info')
    return redirect(url_for('index'))

# ---------- User Dashboard ----------
@app.route('/user/dashboard')
@login_required
def user_dashboard():
    user_id = session['user_id']
    conn = get_db_connection()
    cursor = conn.cursor(dictionary=True)

    cursor.execute("SELECT id, username, email, created_at FROM users WHERE id=%s", (user_id,))
    user = cursor.fetchone()

    cursor.execute("""
        SELECT p.* FROM programs p
        JOIN joined_programs jp ON p.id = jp.program_id
        WHERE jp.user_id = %s
    """, (user_id,))
    joined_programs = cursor.fetchall()

    cursor.close()
    conn.close()
    return render_template('user_dashboard.html', user=user, joined_programs=joined_programs)

@app.route('/user/edit_profile', methods=['GET', 'POST'])
@login_required
def edit_profile():
    user_id = session['user_id']
    conn = get_db_connection()
    cursor = conn.cursor(dictionary=True)

    if request.method == 'POST':
        username = request.form['username']
        email = request.form['email']
        cursor.execute("UPDATE users SET username=%s, email=%s WHERE id=%s",
                       (username, email, user_id))
        conn.commit()
        session['username'] = username
        flash('Profile updated successfully.', 'success')
        return redirect(url_for('user_dashboard'))

    cursor.execute("SELECT id, username, email FROM users WHERE id=%s", (user_id,))
    user = cursor.fetchone()
    cursor.close()
    conn.close()
    return render_template('edit_profile.html', user=user)

@app.route('/user/delete_account', methods=['POST'])
@login_required
def delete_account():
    user_id = session['user_id']
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute("DELETE FROM users WHERE id=%s", (user_id,))
    conn.commit()
    cursor.close()
    conn.close()
    session.clear()
    flash('Your account has been deleted.', 'info')
    return redirect(url_for('index'))

# ==================== NEW SHOP & CART ROUTES ====================
@app.route('/shop')
def shop():
    conn = get_db_connection()
    cursor = conn.cursor(dictionary=True)
    cursor.execute("SELECT * FROM products WHERE stock > 0 ORDER BY created_at DESC")
    products = cursor.fetchall()
    cursor.close()
    conn.close()
    return render_template('shop.html', products=products)

@app.route('/product/<int:id>')
def product_detail(id):
    conn = get_db_connection()
    cursor = conn.cursor(dictionary=True)
    cursor.execute("SELECT * FROM products WHERE id = %s", (id,))
    product = cursor.fetchone()
    cursor.close()
    conn.close()
    if not product:
        flash('Product not found.', 'danger')
        return redirect(url_for('shop'))
    return render_template('product.html', product=product)

@app.route('/add_to_cart/<int:id>', methods=['POST'])
@login_required
def add_to_cart(id):
    quantity = int(request.form.get('quantity', 1))
    conn = get_db_connection()
    cursor = conn.cursor(dictionary=True)
    cursor.execute("SELECT * FROM products WHERE id = %s", (id,))
    product = cursor.fetchone()
    cursor.close()
    conn.close()
    if not product:
        flash('Product not found.', 'danger')
        return redirect(url_for('shop'))

    if 'cart' not in session:
        session['cart'] = []

    cart = session['cart']
    found = False
    for item in cart:
        if item.get('product_id') == id and item.get('type') == 'product':
            item['quantity'] += quantity
            found = True
            break
    if not found:
        cart.append({
            'type': 'product',
            'product_id': id,
            'name': product['name'],
            'price': float(product['price']),
            'quantity': quantity,
            'image': product['image_url']
        })
    session['cart'] = cart
    flash(f'{product["name"]} added to cart.', 'success')
    return redirect(request.referrer or url_for('shop'))

@app.route('/cart')
@login_required
def view_cart():
    cart = session.get('cart', [])
    total = sum(item['price'] * item['quantity'] for item in cart)
    return render_template('cart.html', cart=cart, total=total)

@app.route('/update_cart', methods=['POST'])
@login_required
def update_cart():
    cart = session.get('cart', [])
    for item in cart:
        if item['type'] == 'product':
            qty_key = f"quantity_{item['product_id']}"
        else:  # membership
            qty_key = f"quantity_{item['plan_id']}"
        if qty_key in request.form:
            new_qty = int(request.form[qty_key])
            if new_qty > 0:
                item['quantity'] = new_qty
            else:
                cart = [i for i in cart if i.get('product_id') != item.get('product_id') and i.get('plan_id') != item.get('plan_id')]
    session['cart'] = cart
    flash('Cart updated.', 'success')
    return redirect(url_for('view_cart'))

@app.route('/remove_from_cart/<int:id>', methods=['POST'])
@login_required
def remove_from_cart(id):
    cart = session.get('cart', [])
    cart = [item for item in cart if item.get('product_id') != id and item.get('plan_id') != id]
    session['cart'] = cart
    flash('Item removed from cart.', 'info')
    return redirect(url_for('view_cart'))

@app.route('/checkout', methods=['GET', 'POST'])
@login_required
def checkout():
    cart = session.get('cart', [])
    if not cart:
        flash('Your cart is empty.', 'warning')
        return redirect(url_for('shop'))

    if request.method == 'POST':
        payment_method = request.form.get('payment_method', 'card')
        total = sum(item['price'] * item['quantity'] for item in cart)

        conn = get_db_connection()
        cursor = conn.cursor()

        cursor.execute(
            "INSERT INTO orders (user_id, total_amount, status, payment_method) VALUES (%s, %s, %s, %s)",
            (session['user_id'], total, 'paid', payment_method)
        )
        order_id = cursor.lastrowid

        for item in cart:
            if item['type'] == 'product':
                cursor.execute(
                    "INSERT INTO order_items (order_id, product_id, quantity, price) VALUES (%s, %s, %s, %s)",
                    (order_id, item['product_id'], item['quantity'], item['price'] * item['quantity'])
                )
            elif item['type'] == 'membership':
                cursor.execute(
                    """INSERT INTO order_items 
                       (order_id, membership_plan_name, membership_price, quantity, price) 
                       VALUES (%s, %s, %s, %s, %s)""",
                    (order_id, item['plan_name'], item['price'], item['quantity'], item['price'] * item['quantity'])
                )
        conn.commit()
        cursor.close()
        conn.close()

        session.pop('cart', None)
        flash('Payment successful! Your order has been placed.', 'success')
        return redirect(url_for('order_confirmation', id=order_id))

    total = sum(item['price'] * item['quantity'] for item in cart)
    return render_template('checkout.html', cart=cart, total=total)

@app.route('/order_confirmation/<int:id>')
@login_required
def order_confirmation(id):
    conn = get_db_connection()
    cursor = conn.cursor(dictionary=True)
    cursor.execute("SELECT * FROM orders WHERE id = %s AND user_id = %s", (id, session['user_id']))
    order = cursor.fetchone()
    if not order:
        flash('Order not found.', 'danger')
        return redirect(url_for('index'))
    cursor.execute("SELECT * FROM order_items WHERE order_id = %s", (id,))
    items = cursor.fetchall()
    cursor.close()
    conn.close()
    return render_template('order_confirmation.html', order=order, items=items)

@app.route('/buy_membership/<int:id>', methods=['POST'])
@login_required
def buy_membership(id):
    conn = get_db_connection()
    cursor = conn.cursor(dictionary=True)
    cursor.execute("SELECT * FROM pricing WHERE id = %s", (id,))
    plan = cursor.fetchone()
    cursor.close()
    conn.close()
    if not plan:
        flash('Plan not found.', 'danger')
        return redirect(url_for('pricing'))

    if 'cart' not in session:
        session['cart'] = []

    cart = session['cart']
    for item in cart:
        if item.get('type') == 'membership' and item.get('plan_id') == id:
            flash('This membership plan is already in your cart.', 'info')
            return redirect(url_for('view_cart'))
    cart.append({
        'type': 'membership',
        'plan_id': id,
        'plan_name': plan['plan_name'],
        'price': float(plan['price']),
        'quantity': 1,
        'image': url_for('static', filename='images/membership.jpg')
    })
    session['cart'] = cart
    flash(f'Membership "{plan["plan_name"]}" added to cart.', 'success')
    return redirect(url_for('view_cart'))

# ---------- Admin: Product Management ----------
@app.route('/admin/products')
@admin_required
def admin_products():
    conn = get_db_connection()
    cursor = conn.cursor(dictionary=True)
    cursor.execute("SELECT * FROM products ORDER BY created_at DESC")
    products = cursor.fetchall()
    cursor.close()
    conn.close()
    return render_template('admin_products.html', products=products)

@app.route('/admin/products/add', methods=['GET', 'POST'])
@admin_required
def admin_product_add():
    if request.method == 'POST':
        name = request.form['name']
        description = request.form['description']
        price = request.form['price']
        category = request.form['category']
        image_url = request.form['image_url']
        stock = request.form['stock']
        conn = get_db_connection()
        cursor = conn.cursor()
        cursor.execute(
            "INSERT INTO products (name, description, price, category, image_url, stock) VALUES (%s, %s, %s, %s, %s, %s)",
            (name, description, price, category, image_url, stock)
        )
        conn.commit()
        cursor.close()
        conn.close()
        flash('Product added successfully.', 'success')
        return redirect(url_for('admin_products'))
    return render_template('admin_product_add.html')

@app.route('/admin/products/edit/<int:id>', methods=['GET', 'POST'])
@admin_required
def admin_product_edit(id):
    conn = get_db_connection()
    cursor = conn.cursor(dictionary=True)
    if request.method == 'POST':
        name = request.form['name']
        description = request.form['description']
        price = request.form['price']
        category = request.form['category']
        image_url = request.form['image_url']
        stock = request.form['stock']
        cursor.execute(
            "UPDATE products SET name=%s, description=%s, price=%s, category=%s, image_url=%s, stock=%s WHERE id=%s",
            (name, description, price, category, image_url, stock, id)
        )
        conn.commit()
        flash('Product updated.', 'success')
        return redirect(url_for('admin_products'))

    cursor.execute("SELECT * FROM products WHERE id=%s", (id,))
    product = cursor.fetchone()
    cursor.close()
    conn.close()
    return render_template('admin_product_edit.html', product=product)

@app.route('/admin/products/delete/<int:id>', methods=['POST'])
@admin_required
def admin_product_delete(id):
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute("DELETE FROM products WHERE id=%s", (id,))
    conn.commit()
    cursor.close()
    conn.close()
    flash('Product deleted.', 'info')
    return redirect(url_for('admin_products'))

# ---------- Existing Admin Routes (unchanged) ----------
@app.route('/admin/dashboard')
@admin_required
def admin_dashboard():
    conn = get_db_connection()
    cursor = conn.cursor(dictionary=True)
    cursor.execute("SELECT COUNT(*) as count FROM users WHERE role='user'")
    users_count = cursor.fetchone()['count']
    cursor.execute("SELECT COUNT(*) as count FROM programs")
    programs_count = cursor.fetchone()['count']
    cursor.execute("SELECT COUNT(*) as count FROM trainers")
    trainers_count = cursor.fetchone()['count']
    cursor.execute("SELECT COUNT(*) as count FROM contacts")
    messages_count = cursor.fetchone()['count']
    cursor.close()
    conn.close()
    return render_template('admin_dashboard.html', users_count=users_count,
                           programs_count=programs_count, trainers_count=trainers_count,
                           messages_count=messages_count)

@app.route('/admin/programs')
@admin_required
def admin_programs():
    conn = get_db_connection()
    cursor = conn.cursor(dictionary=True)
    cursor.execute("SELECT * FROM programs ORDER BY created_at DESC")
    programs = cursor.fetchall()
    cursor.close()
    conn.close()
    return render_template('admin_programs.html', programs=programs)

@app.route('/admin/programs/add', methods=['GET', 'POST'])
@admin_required
def admin_program_add():
    if request.method == 'POST':
        name = request.form['name']
        description = request.form['description']
        category = request.form['category']
        duration = request.form['duration']
        image_url = request.form['image_url']
        conn = get_db_connection()
        cursor = conn.cursor()
        cursor.execute("INSERT INTO programs (name, description, category, duration, image_url) VALUES (%s, %s, %s, %s, %s)",
                       (name, description, category, duration, image_url))
        conn.commit()
        cursor.close()
        conn.close()
        flash('Program added successfully.', 'success')
        return redirect(url_for('admin_programs'))
    return render_template('admin_program_add.html')

@app.route('/admin/programs/edit/<int:id>', methods=['GET', 'POST'])
@admin_required
def admin_program_edit(id):
    conn = get_db_connection()
    cursor = conn.cursor(dictionary=True)
    if request.method == 'POST':
        name = request.form['name']
        description = request.form['description']
        category = request.form['category']
        duration = request.form['duration']
        image_url = request.form['image_url']
        cursor.execute("""
            UPDATE programs SET name=%s, description=%s, category=%s,
            duration=%s, image_url=%s WHERE id=%s
        """, (name, description, category, duration, image_url, id))
        conn.commit()
        flash('Program updated.', 'success')
        return redirect(url_for('admin_programs'))

    cursor.execute("SELECT * FROM programs WHERE id=%s", (id,))
    program = cursor.fetchone()
    cursor.close()
    conn.close()
    return render_template('admin_program_edit.html', program=program)

@app.route('/admin/programs/delete/<int:id>', methods=['POST'])
@admin_required
def admin_program_delete(id):
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute("DELETE FROM programs WHERE id=%s", (id,))
    conn.commit()
    cursor.close()
    conn.close()
    flash('Program deleted.', 'info')
    return redirect(url_for('admin_programs'))

@app.route('/admin/trainers')
@admin_required
def admin_trainers():
    conn = get_db_connection()
    cursor = conn.cursor(dictionary=True)
    cursor.execute("SELECT * FROM trainers ORDER BY created_at DESC")
    trainers = cursor.fetchall()
    cursor.close()
    conn.close()
    return render_template('admin_trainers.html', trainers=trainers)

@app.route('/admin/trainers/add', methods=['GET', 'POST'])
@admin_required
def admin_trainer_add():
    if request.method == 'POST':
        name = request.form['name']
        specialty = request.form['specialty']
        bio = request.form['bio']
        image_url = request.form['image_url']
        conn = get_db_connection()
        cursor = conn.cursor()
        cursor.execute("INSERT INTO trainers (name, specialty, bio, image_url) VALUES (%s, %s, %s, %s)",
                       (name, specialty, bio, image_url))
        conn.commit()
        cursor.close()
        conn.close()
        flash('Trainer added.', 'success')
        return redirect(url_for('admin_trainers'))
    return render_template('admin_trainer_add.html')

@app.route('/admin/trainers/edit/<int:id>', methods=['GET', 'POST'])
@admin_required
def admin_trainer_edit(id):
    conn = get_db_connection()
    cursor = conn.cursor(dictionary=True)
    if request.method == 'POST':
        name = request.form['name']
        specialty = request.form['specialty']
        bio = request.form['bio']
        image_url = request.form['image_url']
        cursor.execute("UPDATE trainers SET name=%s, specialty=%s, bio=%s, image_url=%s WHERE id=%s",
                       (name, specialty, bio, image_url, id))
        conn.commit()
        flash('Trainer updated.', 'success')
        return redirect(url_for('admin_trainers'))
    cursor.execute("SELECT * FROM trainers WHERE id=%s", (id,))
    trainer = cursor.fetchone()
    cursor.close()
    conn.close()
    return render_template('admin_trainer_edit.html', trainer=trainer)

@app.route('/admin/trainers/delete/<int:id>', methods=['POST'])
@admin_required
def admin_trainer_delete(id):
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute("DELETE FROM trainers WHERE id=%s", (id,))
    conn.commit()
    cursor.close()
    conn.close()
    flash('Trainer deleted.', 'info')
    return redirect(url_for('admin_trainers'))

@app.route('/admin/pricing')
@admin_required
def admin_pricing():
    conn = get_db_connection()
    cursor = conn.cursor(dictionary=True)
    cursor.execute("SELECT * FROM pricing ORDER BY price ASC")
    plans = cursor.fetchall()
    cursor.close()
    conn.close()
    return render_template('admin_pricing.html', plans=plans)

@app.route('/admin/pricing/add', methods=['GET', 'POST'])
@admin_required
def admin_pricing_add():
    if request.method == 'POST':
        plan_name = request.form['plan_name']
        price = request.form['price']
        features = request.form['features']
        conn = get_db_connection()
        cursor = conn.cursor()
        cursor.execute("INSERT INTO pricing (plan_name, price, features) VALUES (%s, %s, %s)",
                       (plan_name, price, features))
        conn.commit()
        cursor.close()
        conn.close()
        flash('Pricing plan added.', 'success')
        return redirect(url_for('admin_pricing'))
    return render_template('admin_pricing_add.html')

@app.route('/admin/pricing/edit/<int:id>', methods=['GET', 'POST'])
@admin_required
def admin_pricing_edit(id):
    conn = get_db_connection()
    cursor = conn.cursor(dictionary=True)
    if request.method == 'POST':
        plan_name = request.form['plan_name']
        price = request.form['price']
        features = request.form['features']
        cursor.execute("UPDATE pricing SET plan_name=%s, price=%s, features=%s WHERE id=%s",
                       (plan_name, price, features, id))
        conn.commit()
        flash('Pricing plan updated.', 'success')
        return redirect(url_for('admin_pricing'))
    cursor.execute("SELECT * FROM pricing WHERE id=%s", (id,))
    plan = cursor.fetchone()
    cursor.close()
    conn.close()
    return render_template('admin_pricing_edit.html', plan=plan)

@app.route('/admin/pricing/delete/<int:id>', methods=['POST'])
@admin_required
def admin_pricing_delete(id):
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute("DELETE FROM pricing WHERE id=%s", (id,))
    conn.commit()
    cursor.close()
    conn.close()
    flash('Pricing plan deleted.', 'info')
    return redirect(url_for('admin_pricing'))

@app.route('/admin/blog')
@admin_required
def admin_blog():
    conn = get_db_connection()
    cursor = conn.cursor(dictionary=True)
    cursor.execute("SELECT * FROM blog ORDER BY created_at DESC")
    posts = cursor.fetchall()
    cursor.close()
    conn.close()
    return render_template('admin_blog.html', posts=posts)

@app.route('/admin/blog/add', methods=['GET', 'POST'])
@admin_required
def admin_blog_add():
    if request.method == 'POST':
        title = request.form['title']
        content = request.form['content']
        author = request.form['author']
        image_url = request.form['image_url']
        conn = get_db_connection()
        cursor = conn.cursor()
        cursor.execute("INSERT INTO blog (title, content, author, image_url) VALUES (%s, %s, %s, %s)",
                       (title, content, author, image_url))
        conn.commit()
        cursor.close()
        conn.close()
        flash('Blog post added.', 'success')
        return redirect(url_for('admin_blog'))
    return render_template('admin_blog_add.html')

@app.route('/admin/blog/edit/<int:id>', methods=['GET', 'POST'])
@admin_required
def admin_blog_edit(id):
    conn = get_db_connection()
    cursor = conn.cursor(dictionary=True)
    if request.method == 'POST':
        title = request.form['title']
        content = request.form['content']
        author = request.form['author']
        image_url = request.form['image_url']
        cursor.execute("UPDATE blog SET title=%s, content=%s, author=%s, image_url=%s WHERE id=%s",
                       (title, content, author, image_url, id))
        conn.commit()
        flash('Blog post updated.', 'success')
        return redirect(url_for('admin_blog'))
    cursor.execute("SELECT * FROM blog WHERE id=%s", (id,))
    post = cursor.fetchone()
    cursor.close()
    conn.close()
    return render_template('admin_blog_edit.html', post=post)

@app.route('/admin/blog/delete/<int:id>', methods=['POST'])
@admin_required
def admin_blog_delete(id):
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute("DELETE FROM blog WHERE id=%s", (id,))
    conn.commit()
    cursor.close()
    conn.close()
    flash('Blog post deleted.', 'info')
    return redirect(url_for('admin_blog'))

@app.route('/admin/users')
@admin_required
def admin_users():
    conn = get_db_connection()
    cursor = conn.cursor(dictionary=True)
    cursor.execute("SELECT id, username, email, role, created_at FROM users WHERE role='user' ORDER BY created_at DESC")
    users = cursor.fetchall()
    cursor.close()
    conn.close()
    return render_template('admin_users.html', users=users)

@app.route('/admin/messages')
@admin_required
def admin_messages():
    conn = get_db_connection()
    cursor = conn.cursor(dictionary=True)
    cursor.execute("SELECT * FROM contacts ORDER BY created_at DESC")
    messages = cursor.fetchall()
    cursor.close()
    conn.close()
    return render_template('admin_messages.html', messages=messages)

@app.route('/admin/message/delete/<int:id>', methods=['POST'])
@admin_required
def admin_message_delete(id):
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute("DELETE FROM contacts WHERE id=%s", (id,))
    conn.commit()
    cursor.close()
    conn.close()
    flash('Message deleted.', 'info')
    return redirect(url_for('admin_messages'))

# ---------- Run ----------
if __name__ == '__main__':
    app.run(debug=True, host='0.0.0.0', port=5000)