from flask import Flask, request, render_template, redirect, url_for, session, send_from_directory
import joblib
import numpy as np
import json
from werkzeug.security import generate_password_hash, check_password_hash
import os
from tensorflow.keras.models import load_model
from flask_sqlalchemy import SQLAlchemy
import tensorflow as tf
SCALER_PATH = "standard_scaler.save"
MODEL_PATH = "insider_dcnn_model.h5"
scaler = joblib.load(SCALER_PATH)
model = tf.keras.models.load_model(MODEL_PATH)
app = Flask(__name__)
app.secret_key = 'your_secret_key'
app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///site.db'
db = SQLAlchemy(app)
class User(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(100), unique=True, nullable=False)
    password = db.Column(db.String(200), nullable=False)
    mailid = db.Column(db.String(100))
    location = db.Column(db.String(100))
    mobile = db.Column(db.String(20))
class Prediction(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(100))
    filename = db.Column(db.String(100))
    result = db.Column(db.String(100))
    input_data = db.Column(db.Text)  # <-- NEW COLUMN for input details
@app.route('/', methods=['GET', 'POST'])
def register():
    if request.method == 'POST':
        username = request.form['username']
        if User.query.filter_by(username=username).first():
            return "User already exists! Please log in."
        user = User(
            username=username,
            password=generate_password_hash(request.form['password']),
            mailid=request.form['mailid'],
            location=request.form['location'],
            mobile=request.form['mobile']
        )
        db.session.add(user)
        db.session.commit()
        return redirect(url_for('login'))
    return render_template('register.html')
@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        username = request.form['username']
        password = request.form['password']
        user = User.query.filter_by(username=username).first()
        if user and check_password_hash(user.password, password):
            session['username'] = username
            return redirect(url_for('dashboard'))
        else:
            return "Invalid username or password."
    return render_template('login.html')
@app.route('/dashboard')
def dashboard():
    if 'username' not in session:
        return redirect(url_for('login'))
    return render_template('dashboard.html', username=session['username'])
from sklearn.preprocessing import StandardScaler
import json  # To store input as JSON string
@app.route('/predict', methods=['GET', 'POST'])
def predict():
    prediction_result = None
    probability = None
    if request.method == 'POST':
        try:
            # Collect form input
            user_input = [
                int(request.form['user_id']),
                int(request.form['logon_count']),
                int(request.form['file_access_count']),
                int(request.form['email_sent']),
                int(request.form['usb_usage']),
                int(request.form['websites_visited']),
                float(request.form['time_of_day']),
                int(request.form['is_weekend'])
            ]
            # Process the input
            input_array = np.array(user_input).reshape(1, -1)
            input_scaled = scaler.transform(input_array)
            input_scaled = input_scaled.reshape((1, input_scaled.shape[1], 1))  
            # Predict
            prediction = model.predict(input_scaled)
            predicted_class = int(prediction[0][0] > 0.5)
            probability = f"{prediction[0][0]:.4f}"
            prediction_result = "Insider Threat" if predicted_class == 1 else "Normal User"
            # Save prediction to the database
            if 'username' in session:
                new_prediction = Prediction(
                    username=session['username'],
                    filename=None,  # or provide actual filename if applicable
                    result=prediction_result,
                    input_data=json.dumps(user_input)
                )
                db.session.add(new_prediction)
                db.session.commit()
        except Exception as e:
            prediction_result = f"Error during prediction: {str(e)}"
    return render_template(
        'predict.html',
        prediction_result=prediction_result,
        probability=probability
    )
@app.route('/analysis')
def analysis():
    if 'username' not in session:
        return redirect(url_for('login'))
    # Add your image file names here
    image_filenames = ["class.png", "accuracy.png", "confusion.png", "corr.png"]
        # Get the username from the session
    username = session.get('username')
    return render_template('analysis.html', images=image_filenames, username=username)
@app.route('/user_details')
def user_details():
    if 'username' not in session:
        return redirect(url_for('login'))
    user = User.query.filter_by(username=session['username']).first()
    if not user:
        return "User not found."
    return render_template('user_details.html', user=user)
@app.route('/static/images/<filename>')
def display_image(filename):
    return send_from_directory('static/images', filename)
###################################################################
@app.route('/admin_login', methods=['GET', 'POST'])
def admin_login():
    if request.method == 'POST':
        username = request.form['username']
        password = request.form['password']
        # Hardcoded admin login
        if username == 'Admin' and password == 'Admin':
            session['username'] = 'Admin'
            return redirect(url_for('admin_dashboard'))
        user = User.query.filter_by(username=username).first()
        if user and check_password_hash(user.password, password):
            session['username'] = username
            return redirect(url_for('dashboard'))
        else:
            return "Invalid username or password."
    return render_template('admin_login.html')
@app.route('/admin_dashboard')
def admin_dashboard():
    if 'username' in session and session['username'] == 'Admin':
        users = User.query.all()
        predictions = Prediction.query.all()
        return render_template('admin_dashboard.html', users=users, predictions=predictions)
    else:
        return redirect(url_for('login'))
@app.route('/logout')
def logout():
    session.pop('username', None)
    return redirect(url_for('login'))
# Create tables if not exist
if __name__ == "__main__":
    with app.app_context():
        db.create_all()  # Create the tables before running the app
    app.run(debug=False)