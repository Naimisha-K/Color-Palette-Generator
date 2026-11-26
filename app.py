import os
from flask import Flask, render_template, request, redirect, url_for, flash, jsonify, send_from_directory
from flask_sqlalchemy import SQLAlchemy
from flask_login import LoginManager, login_user, login_required, logout_user, UserMixin, current_user
from werkzeug.utils import secure_filename
from PIL import Image
import requests
from io import BytesIO
from sklearn.cluster import KMeans
import numpy as np
from werkzeug.security import generate_password_hash, check_password_hash
import os

app.config['SECRET_KEY'] = os.environ.get('SECRET_KEY', 'dev-only-key')

# in register():
new_user = User(username=username, password=generate_password_hash(password))

# in login(): replace the filter_by(username=..., password=...) line with
user = User.query.filter_by(username=username).first()
if user and check_password_hash(user.password, password):

app = Flask(__name__)
app.config['SECRET_KEY'] = 'supersecret'
app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///users.db'
app.config['UPLOAD_FOLDER'] = 'static/uploads'

db = SQLAlchemy(app)
login_manager = LoginManager()
login_manager.init_app(app)
login_manager.login_view = 'login'

# User model
class User(UserMixin, db.Model):
    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(150), unique=True, nullable=False)
    password = db.Column(db.String(150), nullable=False)

@login_manager.user_loader
def load_user(user_id):
    return User.query.get(int(user_id))

# Home route (palette page)
@app.route('/')
@login_required
def index():
    return render_template("index.html", username=current_user.username)

# Register
@app.route('/register', methods=['GET', 'POST'])
def register():
    if request.method == 'POST':
        username = request.form['username']
        password = request.form['password']
        if User.query.filter_by(username=username).first():
            flash('Username already exists')
            return redirect(url_for('register'))
        new_user = User(username=username, password=password)
        db.session.add(new_user)
        db.session.commit()
        flash('Registered successfully! Please log in.')
        return redirect(url_for('login'))
    return render_template('register.html')

# Login
@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        username = request.form['username']
        password = request.form['password']
        user = User.query.filter_by(username=username, password=password).first()
        if user:
            login_user(user)
            return redirect(url_for('index'))
        else:
            flash('Invalid username or password')
            return redirect(url_for('login'))
    return render_template('login.html')

# Logout
@app.route('/logout')
@login_required
def logout():
    logout_user()
    return redirect(url_for('login'))

# Upload and generate palette
@app.route('/upload_image', methods=['POST'])
@login_required
def upload_image():
    file = request.files.get('image_file')
    image_url = request.form.get('image_url')
    print("UPLOAD endpoint hit")

    if file:
        filename = secure_filename(file.filename)
        filepath = os.path.join(app.config['UPLOAD_FOLDER'], filename)
        file.save(filepath)
        image = Image.open(filepath)
    elif image_url:
        try:
            response = requests.get(image_url)
            image = Image.open(BytesIO(response.content))
        except:
            return jsonify({"error": "Invalid image URL"}), 400
    else:
        return jsonify({"error": "No image provided"}), 400

    # Resize image
    image = image.resize((150, 150))
    pixels = np.array(image).reshape(-1, 3)

    kmeans = KMeans(n_clusters=5, n_init=10)
    kmeans.fit(pixels)
    colors = ['#%02x%02x%02x' % tuple(map(int, c)) for c in kmeans.cluster_centers_]

    return jsonify(colors)

# Serve uploaded images
@app.route('/uploads/<filename>')
def uploaded_file(filename):
    return send_from_directory(app.config['UPLOAD_FOLDER'], filename)

if __name__ == '__main__':
    with app.app_context():
        db.create_all()
    app.run(debug=True)
