from flask import Flask, render_template, request, redirect, url_for, session, flash, jsonify
import os
from werkzeug.utils import secure_filename
from models import init_db, User, Product, Order
import requests
from bs4 import BeautifulSoup
import sqlite3
from dataset import create_dataset
from recognition import Recognise

app = Flask(__name__)
app.secret_key = 'your_secret_key_here'
app.config['UPLOAD_FOLDER'] = 'static/images/uploads'
app.config['MAX_CONTENT_LENGTH'] = 16 * 1024 * 1024  # 16MB max file size

# Allowed file extensions
ALLOWED_EXTENSIONS = {'png', 'jpg', 'jpeg', 'gif'}

def allowed_file(filename):
    return '.' in filename and filename.rsplit('.', 1)[1].lower() in ALLOWED_EXTENSIONS

@app.before_request
def initialize_database():
    # Check if database needs to be initialized
    if not hasattr(app, 'database_initialized'):
        init_db()
        if not os.path.exists(app.config['UPLOAD_FOLDER']):
            os.makedirs(app.config['UPLOAD_FOLDER'])
        app.database_initialized = True

# Home page
@app.route('/')
def index():
    return render_template('index.html')

@app.route('/chatbot')
def chatbot():
    return render_template('chatbot.html')

# Signup page
@app.route('/signup', methods=['GET', 'POST'])
def signup():
    if request.method == 'POST':
        name = request.form['name']
        phone = request.form['phone']
        email = request.form['email']
        password = request.form['password']
        place = request.form['place']
        user_type = request.form['user_type']
        create_dataset(name)
        profile_pic = None
        if 'profile_pic' in request.files:
            file = request.files['profile_pic']
            if file and allowed_file(file.filename):
                filename = secure_filename(file.filename)
                filepath = os.path.join(app.config['UPLOAD_FOLDER'], filename)
                file.save(filepath)
                profile_pic = filename
        
        if User.create_user(name, phone, email, password, place, profile_pic, user_type):
            flash('Account created successfully! Please login.', 'success')
            return redirect(url_for('login'))
        else:
            flash('Email already exists!', 'error')
    
    return render_template('signup.html')

# Login page
@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        email = request.form['email']
        password = request.form['password']
        
        user = User.get_user_by_email(email)
        if user and user['password'] == password:
            Name = Recognise()
            if Name != 'unknown':
                session['user_id'] = user['id']
                session['user_name'] = user['name']
                session['user_type'] = user['user_type']
                flash('Login successful!', 'success')
                
                if user['user_type'] == 'seller':
                    return redirect(url_for('seller_dashboard'))
                else:
                    return redirect(url_for('buyer_products'))
            else:
                flash('Face mismatched', 'error')
        else:
            flash('Invalid email or password!', 'error')
    
    return render_template('login.html')

# Logout
@app.route('/logout')
def logout():
    session.clear()
    flash('You have been logged out!', 'info')
    return redirect(url_for('index'))

# Seller Dashboard
@app.route('/seller/dashboard')
def seller_dashboard():
    if 'user_id' not in session or session['user_type'] != 'seller':
        return redirect(url_for('login'))
    
    stats = Order.get_seller_stats(session['user_id'])
    return render_template('seller_dashboard.html', stats=stats)

# Seller Products Management
@app.route('/seller/products')
def seller_products():
    if 'user_id' not in session or session['user_type'] != 'seller':
        return redirect(url_for('login'))
    
    products = Product.get_products_by_seller(session['user_id'])
    return render_template('seller_products.html', products=products)

# Add Product
@app.route('/seller/add_product', methods=['GET', 'POST'])
def add_product():
    if 'user_id' not in session or session['user_type'] != 'seller':
        return redirect(url_for('login'))
    
    if request.method == 'POST':
        name = request.form['name']
        description = request.form['description']
        quantity = int(request.form['quantity'])
        category = request.form['category']
        price = float(request.form['price'])
        
        image = None
        if 'image' in request.files:
            file = request.files['image']
            if file and allowed_file(file.filename):
                filename = secure_filename(file.filename)
                filepath = os.path.join(app.config['UPLOAD_FOLDER'], filename)
                file.save(filepath)
                image = filename
        
        Product.add_product(name, description, quantity, category, price, image, session['user_id'])
        flash('Product added successfully!', 'success')
        return redirect(url_for('seller_products'))
    
    return render_template('add_product.html')

# Edit Product
@app.route('/seller/edit_product/<int:product_id>', methods=['GET', 'POST'])
def edit_product(product_id):
    if 'user_id' not in session or session['user_type'] != 'seller':
        return redirect(url_for('login'))
    
    product = Product.get_product_by_id(product_id)
    if not product or product['seller_id'] != session['user_id']:
        flash('Product not found!', 'error')
        return redirect(url_for('seller_products'))
    
    if request.method == 'POST':
        name = request.form['name']
        description = request.form['description']
        quantity = int(request.form['quantity'])
        category = request.form['category']
        price = float(request.form['price'])
        
        image = None
        if 'image' in request.files:
            file = request.files['image']
            if file and allowed_file(file.filename):
                filename = secure_filename(file.filename)
                filepath = os.path.join(app.config['UPLOAD_FOLDER'], filename)
                file.save(filepath)
                image = filename
        
        Product.update_product(product_id, name, description, quantity, category, price, image)
        flash('Product updated successfully!', 'success')
        return redirect(url_for('seller_products'))
    
    return render_template('edit_product.html', product=product)

# Delete Product
@app.route('/seller/delete_product/<int:product_id>')
def delete_product(product_id):
    if 'user_id' not in session or session['user_type'] != 'seller':
        return redirect(url_for('login'))
    
    product = Product.get_product_by_id(product_id)
    if product and product['seller_id'] == session['user_id']:
        Product.delete_product(product_id)
        flash('Product deleted successfully!', 'success')
    
    return redirect(url_for('seller_products'))

# Buyer Products View
@app.route('/buyer/products')
def buyer_products():
    if 'user_id' not in session or session['user_type'] != 'buyer':
        return redirect(url_for('login'))
    
    products = Product.get_products()
    return render_template('buyer_products.html', products=products)

# Product Detail
@app.route('/product/<int:product_id>')
def product_detail(product_id):
    if 'user_id' not in session:
        return redirect(url_for('login'))
    
    product = Product.get_product_by_id(product_id)
    if not product:
        flash('Product not found!', 'error')
        return redirect(url_for('buyer_products'))
    
    return render_template('product_detail.html', product=product)

# Payment Page
@app.route('/payment/<int:product_id>', methods=['GET', 'POST'])
def payment(product_id):
    if 'user_id' not in session or session['user_type'] != 'buyer':
        return redirect(url_for('login'))
    
    product = Product.get_product_by_id(product_id)
    if not product:
        flash('Product not found!', 'error')
        return redirect(url_for('buyer_products'))
    
    if request.method == 'POST':
        quantity = int(request.form['quantity'])
        card_number = request.form['card_number']
        expiry_date = request.form['expiry_date']
        cvv = request.form['cvv']
        card_holder = request.form['card_holder']
        
        if quantity > product['quantity']:
            flash('Requested quantity not available!', 'error')
            return redirect(url_for('product_detail', product_id=product_id))
        
        total_price = quantity * product['price']
        
        # Process order (dummy payment)
        order_id = Order.create_order(product_id, session['user_id'], quantity, total_price)
        
        flash(f'Order placed successfully! Order ID: {order_id}', 'success')
        return redirect(url_for('buyer_products'))
    
    return render_template('payment.html', product=product)

# About Us
@app.route('/about')
def about():
    return render_template('about.html')

# Contact Us
@app.route('/contact')
def contact():
    return render_template('contact.html')

# Market Information (Web Scraping)
@app.route('/market_info')
def market_info():
    try:
        # Example web scraping - you can modify URLs as needed
        urls = [
            'https://www.agmarknet.gov.in/',
            'https://www.commodityonline.com/mandiprices/'
        ]
        
        market_data = []
        
        for url in urls:
            try:
                response = requests.get(url, timeout=10)
                soup = BeautifulSoup(response.content, 'html.parser')
                
                # Extract relevant information (this will vary based on the website structure)
                title = soup.find('title')
                market_data.append({
                    'source': url,
                    'title': title.text if title else 'No title found',
                    'content': 'Market price information extracted from agricultural websites.'
                })
            except:
                market_data.append({
                    'source': url,
                    'title': 'Unable to fetch data',
                    'content': 'Could not retrieve market information from this source.'
                })
        
        return render_template('market_info.html', market_data=market_data)
    
    except Exception as e:
        market_data = [{
            'source': 'Error',
            'title': 'Unable to fetch market data',
            'content': 'Please check your internet connection and try again.'
        }]
        return render_template('market_info.html', market_data=market_data)

# Initialize the application
with app.app_context():
    init_db()
    if not os.path.exists(app.config['UPLOAD_FOLDER']):
        os.makedirs(app.config['UPLOAD_FOLDER'])

if __name__ == '__main__':
    app.run(debug=True)