import string
import random
from datetime import datetime
from flask import Flask, render_template, redirect, url_for, request, flash
from flask_sqlalchemy import SQLAlchemy
from flask_login import LoginManager, UserMixin, login_user, login_required, logout_user, current_user
from werkzeug.security import generate_password_hash, check_password_hash

app = Flask(__name__)
app.config['SECRET_KEY'] = 'uretim-planlama-gizli-anahtar-12345'
app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///uretim_takip.db'
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False

db = SQLAlchemy(app)
login_manager = LoginManager(app)
login_manager.login_view = 'login'

# --- VERİTABANI MODELLERİ ---

class User(UserMixin, db.Model):
    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(50), unique=True, nullable=False)
    password_hash = db.Column(db.String(255), nullable=False)
    role = db.Column(db.String(20), default='Operator')

    def set_password(self, password):
        self.password_hash = generate_password_hash(password)

    def check_password(self, password):
        return check_password_hash(self.password_hash, password)

class Order(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    order_number = db.Column(db.String(9), unique=True, nullable=False)
    description = db.Column(db.Text, nullable=False)
    production_date = db.Column(db.Date, nullable=False)
    due_date = db.Column(db.Date, nullable=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    status = db.Column(db.String(30), default='Beklemede')

@login_manager.user_loader
def load_user(user_id):
    return User.query.get(int(user_id))

# --- YARDIMCI FONKSİYONLAR ---

def generate_order_number():
    """9 Haneli rastgele harf ve rakam kombinasyonu üretir"""
    characters = string.ascii_uppercase + string.digits
    while True:
        code = ''.join(random.choices(characters, k=9))
        if not Order.query.filter_by(order_number=code).first():
            return code

# --- ROTATLAR (ROUTES) ---

@app.route('/')
@login_required
def dashboard():
    orders = Order.query.order_by(Order.created_at.desc()).all()
    return render_template('dashboard.html', orders=orders)

@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        username = request.form.get('username')
        password = request.form.get('password')
        user = User.query.filter_by(username=username).first()
        
        if user and user.check_password(password):
            login_user(user)
            return redirect(url_for('dashboard'))
        flash('Hatalı kullanıcı adı veya şifre!', 'danger')
    return render_template('login.html')

@app.route('/logout')
@login_required
def logout():
    logout_user()
    return redirect(url_for('login'))

@app.route('/order/new', methods=['GET', 'POST'])
@login_required
def new_order():
    if request.method == 'POST':
        description = request.form.get('description')
        production_date_str = request.form.get('production_date')
        due_date_str = request.form.get('due_date')

        production_date = datetime.strptime(production_date_str, '%Y-%m-%d').date()
        due_date = datetime.strptime(due_date_str, '%Y-%m-%d').date()

        order_no = generate_order_number()

        new_ord = Order(
            order_number=order_no,
            description=description,
            production_date=production_date,
            due_date=due_date
        )
        db.session.add(new_ord)
        db.session.commit()

        flash(f'Sipariş #{order_no} başarıyla oluşturuldu.', 'success')
        return redirect(url_for('dashboard'))

    return render_template('new_order.html', generated_code=generate_order_number())

if __name__ == '__main__':
    with app.app_context():
        db.create_all()
        # Varsayılan admin kullanıcısı yoksa oluştur
        if not User.query.filter_by(username='admin').first():
            admin = User(username='admin')
            admin.set_password('admin123')
            db.session.add(admin)
            db.session.commit()
    app.run(debug=True)
