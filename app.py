from flask import Flask, render_template, request, redirect, session, url_for, flash, g, jsonify
import sqlite3
import os
import qrcode
from io import BytesIO
import base64
from werkzeug.security import generate_password_hash, check_password_hash
from models import init_db, add_sample_data

app = Flask(__name__)
app.secret_key = 'your_secret_key_here'

# Initialize database
init_db()
add_sample_data()

def get_db():
    if 'db' not in g:
        g.db = sqlite3.connect('database.db')
        g.db.row_factory = sqlite3.Row
    return g.db

@app.teardown_appcontext
def close_db(e=None):
    db = g.pop('db', None)
    if db is not None:
        db.close()

@app.route('/')
def index():
    db = get_db()
    featured_books = db.execute('SELECT * FROM books ORDER BY rating DESC LIMIT 4').fetchall()
    return render_template('index.html', featured_books=featured_books)

@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        username = request.form['username']
        password = request.form['password']
        
        db = get_db()
        user = db.execute('SELECT * FROM users WHERE username = ?', (username,)).fetchone()
        
        if user and check_password_hash(user['password'], password):
            session['user_id'] = user['id']
            session['username'] = user['username']
            flash('Login successful!', 'success')
            return redirect(url_for('index'))
        else:
            flash('Invalid username or password', 'danger')
    
    return render_template('login.html')

@app.route('/register', methods=['GET', 'POST'])
def register():
    if request.method == 'POST':
        username = request.form['username']
        email = request.form['email']
        password = request.form['password']
        confirm_password = request.form['confirm_password']
        
        if password != confirm_password:
            flash('Passwords do not match', 'danger')
            return render_template('register.html')
        
        db = get_db()
        
        # Check if username already exists
        if db.execute('SELECT id FROM users WHERE username = ?', (username,)).fetchone():
            flash('Username already exists', 'danger')
            return render_template('register.html')
        
        # Check if email already exists
        if db.execute('SELECT id FROM users WHERE email = ?', (email,)).fetchone():
            flash('Email already registered', 'danger')
            return render_template('register.html')
        
        # Create new user
        hashed_password = generate_password_hash(password)
        db.execute(
            'INSERT INTO users (username, email, password) VALUES (?, ?, ?)',
            (username, email, hashed_password)
        )
        db.commit()
        
        flash('Registration successful! Please login.', 'success')
        return redirect(url_for('login'))
    
    return render_template('register.html')

@app.route('/logout')
def logout():
    session.pop('user_id', None)
    session.pop('username', None)
    flash('You have been logged out', 'info')
    return redirect(url_for('index'))

@app.route('/books')
def books():
    # Get filter parameters
    genre = request.args.get('genre')
    author = request.args.get('author')
    min_price = request.args.get('min_price')
    max_price = request.args.get('max_price')
    
    db = get_db()
    
    # Build query
    query = 'SELECT * FROM books WHERE 1=1'
    params = []
    
    if genre:
        query += ' AND genre = ?'
        params.append(genre)
    
    if author:
        query += ' AND author LIKE ?'
        params.append(f'%{author}%')
    
    if min_price:
        query += ' AND price >= ?'
        params.append(float(min_price))
    
    if max_price:
        query += ' AND price <= ?'
        params.append(float(max_price))
    
    books = db.execute(query, params).fetchall()
    return render_template('books.html', books=books)

@app.route('/book/<int:book_id>')
def book_detail(book_id):
    db = get_db()
    book = db.execute('SELECT * FROM books WHERE id = ?', (book_id,)).fetchone()
    
    if book is None:
        flash('Book not found', 'danger')
        return redirect(url_for('books'))
    
    # Get reviews for this book
    reviews = db.execute(
        'SELECT r.*, u.username FROM reviews r JOIN users u ON r.user_id = u.id WHERE r.book_id = ?',
        (book_id,)
    ).fetchall()
    
    # Check if book is in user's wishlist
    in_wishlist = False
    if 'user_id' in session:
        wishlist_item = db.execute(
            'SELECT * FROM wishlist WHERE user_id = ? AND book_id = ?',
            (session['user_id'], book_id)
        ).fetchone()
        in_wishlist = wishlist_item is not None
    
    return render_template('book_detail.html', book=book, reviews=reviews, in_wishlist=in_wishlist)

@app.route('/add_review/<int:book_id>', methods=['POST'])
def add_review(book_id):
    if 'user_id' not in session:
        flash('You need to login to add a review', 'danger')
        return redirect(url_for('login'))
    
    rating = request.form['rating']
    comment = request.form['comment']
    
    db = get_db()
    db.execute(
        'INSERT INTO reviews (book_id, user_id, rating, comment) VALUES (?, ?, ?, ?)',
        (book_id, session['user_id'], rating, comment)
    )
    db.commit()
    
    # Update book rating
    avg_rating = db.execute(
        'SELECT AVG(rating) as avg_rating FROM reviews WHERE book_id = ?',
        (book_id,)
    ).fetchone()['avg_rating']
    
    db.execute(
        'UPDATE books SET rating = ? WHERE id = ?',
        (avg_rating, book_id)
    )
    db.commit()
    
    flash('Review added successfully!', 'success')
    return redirect(url_for('book_detail', book_id=book_id))

@app.route('/cart')
def cart():
    if 'user_id' not in session:
        flash('You need to login to view your cart', 'danger')
        return redirect(url_for('login'))
    
    db = get_db()
    cart_items = db.execute(
        '''SELECT c.id, c.quantity, b.id as book_id, b.title, b.author, b.price 
           FROM cart c JOIN books b ON c.book_id = b.id 
           WHERE c.user_id = ?''',
        (session['user_id'],)
    ).fetchall()
    
    return render_template('cart.html', cart_items=cart_items)

@app.route('/add_to_cart/<int:book_id>', methods=['POST'])
def add_to_cart(book_id):
    if 'user_id' not in session:
        if request.headers.get('X-Requested-With') == 'XMLHttpRequest':
            return jsonify({'success': False, 'message': 'You need to login to add items to your cart'})
        flash('You need to login to add items to your cart', 'danger')
        return redirect(url_for('login'))
    
    db = get_db()
    
    # Check if book is already in cart
    cart_item = db.execute(
        'SELECT * FROM cart WHERE user_id = ? AND book_id = ?',
        (session['user_id'], book_id)
    ).fetchone()
    
    if cart_item:
        # Update quantity
        db.execute(
            'UPDATE cart SET quantity = quantity + 1 WHERE user_id = ? AND book_id = ?',
            (session['user_id'], book_id)
        )
    else:
        # Add new item to cart
        db.execute(
            'INSERT INTO cart (user_id, book_id, quantity) VALUES (?, ?, 1)',
            (session['user_id'], book_id)
        )
    
    db.commit()
    
    # Get cart count for response
    cart_count = db.execute(
        'SELECT SUM(quantity) as count FROM cart WHERE user_id = ?',
        (session['user_id'],)
    ).fetchone()['count'] or 0
    
    if request.headers.get('X-Requested-With') == 'XMLHttpRequest':
        return jsonify({'success': True, 'cart_count': cart_count})
    
    flash('Book added to cart!', 'success')
    return redirect(url_for('cart'))

@app.route('/update_cart/<int:cart_id>', methods=['POST'])
def update_cart(cart_id):
    if 'user_id' not in session:
        flash('You need to login to update your cart', 'danger')
        return redirect(url_for('login'))
    
    quantity = request.form['quantity']
    
    if int(quantity) <= 0:
        return remove_from_cart(cart_id)
    
    db = get_db()
    db.execute(
        'UPDATE cart SET quantity = ? WHERE id = ? AND user_id = ?',
        (quantity, cart_id, session['user_id'])
    )
    db.commit()
    
    flash('Cart updated!', 'success')
    return redirect(url_for('cart'))

@app.route('/remove_from_cart/<int:cart_id>')
def remove_from_cart(cart_id):
    if 'user_id' not in session:
        flash('You need to login to update your cart', 'danger')
        return redirect(url_for('login'))
    
    db = get_db()
    db.execute(
        'DELETE FROM cart WHERE id = ? AND user_id = ?',
        (cart_id, session['user_id'])
    )
    db.commit()
    
    flash('Book removed from cart', 'info')
    return redirect(url_for('cart'))

@app.route('/wishlist')
def wishlist():
    if 'user_id' not in session:
        flash('You need to login to view your wishlist', 'danger')
        return redirect(url_for('login'))
    
    db = get_db()
    wishlist_items = db.execute(
        '''SELECT w.id, b.id as book_id, b.title, b.author, b.price, b.rating 
           FROM wishlist w JOIN books b ON w.book_id = b.id 
           WHERE w.user_id = ?''',
        (session['user_id'],)
    ).fetchall()
    
    return render_template('wishlist.html', wishlist_items=wishlist_items)

@app.route('/add_to_wishlist/<int:book_id>', methods=['POST'])
def add_to_wishlist(book_id):
    if 'user_id' not in session:
        if request.headers.get('X-Requested-With') == 'XMLHttpRequest':
            return jsonify({'success': False, 'message': 'You need to login to add items to your wishlist'})
        flash('You need to login to add items to your wishlist', 'danger')
        return redirect(url_for('login'))
    
    db = get_db()
    
    # Check if book is already in wishlist
    wishlist_item = db.execute(
        'SELECT * FROM wishlist WHERE user_id = ? AND book_id = ?',
        (session['user_id'], book_id)
    ).fetchone()
    
    if wishlist_item:
        # Remove from wishlist
        db.execute(
            'DELETE FROM wishlist WHERE user_id = ? AND book_id = ?',
            (session['user_id'], book_id)
        )
        message = 'Book removed from wishlist'
        in_wishlist = False
    else:
        # Add to wishlist
        db.execute(
            'INSERT INTO wishlist (user_id, book_id) VALUES (?, ?)',
            (session['user_id'], book_id)
        )
        message = 'Book added to wishlist'
        in_wishlist = True
    
    db.commit()
    
    # Get wishlist count for response
    wishlist_count = db.execute(
        'SELECT COUNT(*) as count FROM wishlist WHERE user_id = ?',
        (session['user_id'],)
    ).fetchone()['count']
    
    if request.headers.get('X-Requested-With') == 'XMLHttpRequest':
        return jsonify({
            'success': True, 
            'message': message,
            'in_wishlist': in_wishlist,
            'wishlist_count': wishlist_count
        })
    
    flash(message, 'success')
    return redirect(url_for('wishlist'))

@app.route('/remove_from_wishlist/<int:wishlist_id>')
def remove_from_wishlist(wishlist_id):
    if 'user_id' not in session:
        flash('You need to login to update your wishlist', 'danger')
        return redirect(url_for('login'))
    
    db = get_db()
    db.execute(
        'DELETE FROM wishlist WHERE id = ? AND user_id = ?',
        (wishlist_id, session['user_id'])
    )
    db.commit()
    
    flash('Book removed from wishlist', 'info')
    return redirect(url_for('wishlist'))

@app.route('/checkout', methods=['GET', 'POST'])
def checkout():
    if 'user_id' not in session:
        flash('You need to login to checkout', 'danger')
        return redirect(url_for('login'))
    
    db = get_db()
    cart_items = db.execute(
        '''SELECT c.id, c.quantity, b.id as book_id, b.title, b.author, b.price 
           FROM cart c JOIN books b ON c.book_id = b.id 
           WHERE c.user_id = ?''',
        (session['user_id'],)
    ).fetchall()
    
    if not cart_items:
        flash('Your cart is empty', 'info')
        return redirect(url_for('cart'))
    
    # Calculate total amount
    subtotal = sum(item['price'] * item['quantity'] for item in cart_items)
    shipping = 5.99
    tax = subtotal * 0.08  # 8% tax
    total = subtotal + shipping + tax
    
    if request.method == 'POST':
        payment_method = request.form.get('payment_method')
        
        if not payment_method:
            flash('Please select a payment method', 'danger')
            return render_template('checkout.html', cart_items=cart_items, subtotal=subtotal, shipping=shipping, tax=tax, total=total)
        
        # Get user details
        user = db.execute('SELECT * FROM users WHERE id = ?', (session['user_id'],)).fetchone()
        
        # Create order
        order_id = db.execute(
            'INSERT INTO orders (user_id, payment_method, status, subtotal, shipping, tax, total) VALUES (?, ?, ?, ?, ?, ?, ?)',
            (session['user_id'], payment_method, 'Processing', subtotal, shipping, tax, total)
        ).lastrowid
        
        # Add order items
        for item in cart_items:
            db.execute(
                'INSERT INTO order_items (order_id, book_id, quantity, price) VALUES (?, ?, ?, ?)',
                (order_id, item['book_id'], item['quantity'], item['price'])
            )
        
        # Clear cart
        db.execute('DELETE FROM cart WHERE user_id = ?', (session['user_id'],))
        db.commit()
        
        # FIXED: Show success message and redirect to home page
        flash('Order placed successfully!', 'success')
        return redirect(url_for('index'))
    
    return render_template('checkout.html', cart_items=cart_items, subtotal=subtotal, shipping=shipping, tax=tax, total=total)

@app.route('/generate_upi_qr')
def generate_upi_qr():
    # Calculate cart total
    db = get_db()
    
    # Check if user is logged in
    if 'user_id' not in session:
        return jsonify({'error': 'User not logged in'})
    
    # Get cart items
    cart_items = db.execute(
        '''SELECT c.quantity, b.price 
           FROM cart c JOIN books b ON c.book_id = b.id 
           WHERE c.user_id = ?''',
        (session['user_id'],)
    ).fetchall()
    
    # Calculate total amount
    subtotal = sum(item['price'] * item['quantity'] for item in cart_items)
    shipping = 5.99
    tax = subtotal * 0.08  # 8% tax
    total = subtotal + shipping + tax
    
    # Create UPI payment URL with the actual total
    upi_url = f"upi://pay?pa=yourupi@ybl&pn=BookStore&am={total:.2f}&cu=INR"
    
    # Generate QR code
    qr = qrcode.QRCode(
        version=1,
        error_correction=qrcode.constants.ERROR_CORRECT_L,
        box_size=10,
        border=4,
    )
    qr.add_data(upi_url)
    qr.make(fit=True)
    
    img = qr.make_image(fill_color="black", back_color="white")
    
    # Convert to base64 for display
    buffered = BytesIO()
    img.save(buffered, format="PNG")
    img_str = base64.b64encode(buffered.getvalue()).decode()
    
    return jsonify({'qr_code': img_str, 'total': total})

@app.route('/order_confirmation/<int:order_id>')
def order_confirmation(order_id):
    if 'user_id' not in session:
        flash('You need to login to view your order', 'danger')
        return redirect(url_for('index'))
    
    db = get_db()
    order = db.execute(
        '''SELECT o.*, u.username, u.email 
           FROM orders o JOIN users u ON o.user_id = u.id 
           WHERE o.id = ? AND o.user_id = ?''',
        (order_id, session['user_id'])
    ).fetchone()
    
    if order is None:
        flash('Order not found', 'danger')
        return redirect(url_for('index'))
    
    order_items = db.execute(
        '''SELECT oi.*, b.title, b.author 
           FROM order_items oi JOIN books b ON oi.book_id = b.id 
           WHERE oi.order_id = ?''',
        (order_id,)
    ).fetchall()
    
    return render_template('order_confirmation.html', order=order, order_items=order_items)

@app.route('/profile')
def profile():
    if 'user_id' not in session:
        flash('You need to login to view your profile', 'danger')
        return redirect(url_for('login'))
    
    db = get_db()
    user = db.execute('SELECT * FROM users WHERE id = ?', (session['user_id'],)).fetchone()
    
    # Get user's orders
    orders = db.execute(
        'SELECT * FROM orders WHERE user_id = ? ORDER BY created_at DESC',
        (session['user_id'],)
    ).fetchall()
    
    return render_template('profile.html', user=user, orders=orders)

if __name__ == '__main__':
    app.run(debug=True)