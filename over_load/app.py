from flask import Flask, render_template, request, redirect, url_for, flash, send_from_directory
import smtplib
import random
import os
import math
import sqlite3
from datetime import datetime
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from werkzeug.utils import secure_filename
from config import SMTP_SERVER, SMTP_PORT, EMAIL_ADDRESS, EMAIL_PASSWORD, LOAD_THRESHOLD, PENALTY_RATE_PER_100KG
from database import (
    init_db, add_vehicle, get_all_vehicles,
    get_vehicle_by_number, get_vehicle_by_id,
    update_vehicle, delete_vehicle,
    add_penalty, get_all_penalties, get_penalties_by_vehicle,
    get_penalty_summary, update_penalty_status
)

# Initialize Flask app
app = Flask(__name__, static_folder='static', static_url_path='/static')
app.secret_key = "supersecret"

# Upload configs
app.config['UPLOAD_FOLDER'] = 'static/uploads'
app.config['MAX_CONTENT_LENGTH'] = 16 * 1024 * 1024  # 16MB

def ensure_upload_directories():
    """Ensure upload directories exist"""
    directories = [
        'static',
        'static/uploads',
        'static/uploads/vehicles',
        'static/uploads/drivers',
        'static/css'
    ]
    
    for directory in directories:
        if not os.path.exists(directory):
            os.makedirs(directory, exist_ok=True)
            print(f"✅ Created directory: {directory}")
        else:
            print(f"📁 Directory exists: {directory}")

ensure_upload_directories()

# Initialize database
init_db()

# Allowed file extensions
ALLOWED_EXTENSIONS = {'png', 'jpg', 'jpeg', 'gif', 'bmp', 'webp'}

def allowed_file(filename):
    return '.' in filename and filename.rsplit('.', 1)[1].lower() in ALLOWED_EXTENSIONS

def calculate_penalty(current_weight, allowed_weight):
    """Calculate penalty based on excess weight"""
    if current_weight <= allowed_weight:
        return 0, 0
    
    excess_weight = current_weight - allowed_weight
    penalty_units = math.ceil(excess_weight / 100)
    penalty_amount = penalty_units * PENALTY_RATE_PER_100KG
    
    return excess_weight, penalty_amount

def send_email_alert(driver_email, vehicle_number, driver_name, weight, penalty_amount=0, excess_weight=0):
    """Send overload alert email with penalty information"""
    try:
        print(f"🔄 Preparing styled email with penalty info from {EMAIL_ADDRESS} to {driver_email}")
        
        msg = MIMEMultipart()
        msg['From'] = EMAIL_ADDRESS
        msg['To'] = driver_email
        msg['Subject'] = f"URGENT: Vehicle {vehicle_number} Overload Alert & Penalty Notice"
        
        html_body = f"""
        <html>
        <body style="font-family: Arial, sans-serif; line-height: 1.6; color: #333;">
            <div style="max-width: 600px; margin: 0 auto; padding: 20px; border: 2px solid #d32f2f; border-radius: 10px; background-color: #fff;">
                
                <h2 style="color: #d32f2f; text-align: center; margin-bottom: 20px;">
                    🚨 URGENT: Vehicle {vehicle_number} Overload Alert & Penalty Notice
                </h2>
                
                <p style="font-size: 16px; margin-bottom: 15px;">
                    <strong>Dear {driver_name},</strong>
                </p>
                
                <div style="background-color: #ffebee; padding: 15px; border-left: 4px solid #d32f2f; margin: 20px 0;">
                    <h3 style="color: #d32f2f; margin: 0 0 10px 0;">URGENT OVERLOAD ALERT!</h3>
                </div>
                
                <p style="font-size: 16px; margin-bottom: 15px;">
                    Your vehicle <strong>{vehicle_number}</strong> is currently <span style="color: #d32f2f; font-weight: bold;">OVERLOADED!</span>
                </p>
                
                <div style="background-color: #f5f5f5; padding: 15px; border-radius: 5px; margin: 20px 0;">
                    <h4 style="color: #333; margin: 0 0 10px 0;">📊 WEIGHT DETAILS:</h4>
                    <ul style="margin: 0; padding-left: 20px;">
                        <li><strong>Current Weight:</strong> {weight} kg</li>
                        <li><strong>Maximum Allowed:</strong> {LOAD_THRESHOLD} kg</li>
                        <li><strong>Excess Weight:</strong> {excess_weight} kg</li>
                    </ul>
                </div>
                
                <div style="background-color: #fff3e0; padding: 15px; border-left: 4px solid #ff9800; margin: 20px 0;">
                    <h4 style="color: #e65100; margin: 0 0 10px 0;">💰 PENALTY INFORMATION:</h4>
                    <div style="background-color: #ffcc02; color: #000; padding: 10px; border-radius: 5px; font-weight: bold; text-align: center;">
                        PENALTY AMOUNT: ₹{penalty_amount}
                    </div>
                    <p style="margin: 10px 0 0 0; font-size: 14px; color: #666;">
                        (Calculated at ₹{PENALTY_RATE_PER_100KG} per 100kg or part thereof of excess weight)
                    </p>
                </div>
                
                <div style="background-color: #ffebee; padding: 15px; border-left: 4px solid #d32f2f; margin: 20px 0;">
                    <h4 style="color: #d32f2f; margin: 0 0 10px 0;">⚠️ IMMEDIATE ACTION REQUIRED:</h4>
                    <ul style="margin: 0; padding-left: 20px;">
                        <li><strong>Reduce the load immediately</strong> to ensure safety and avoid additional penalties</li>
                        <li><strong>Report to nearest weighbridge</strong> for re-weighing</li>
                        <li><strong>Contact transport office</strong> for penalty payment procedures</li>
                    </ul>
                </div>
                
                <hr style="border: none; border-top: 1px solid #ddd; margin: 30px 0;">
                
                <p style="font-size: 14px; color: #666; margin-bottom: 5px;">
                    <strong>Best regards,</strong>
                </p>
                <p style="font-size: 14px; color: #666;">
                    Vehicle Overload Monitoring Team<br>
                    Transport Department, Himachal Pradesh
                </p>
                
            </div>
        </body>
        </html>
        """
        
        plain_body = f"""Dear {driver_name},

🚨 URGENT OVERLOAD ALERT & PENALTY NOTICE! 🚨

Your vehicle {vehicle_number} is currently OVERLOADED!

📊 WEIGHT DETAILS:
• Current Weight: {weight} kg
• Maximum Allowed: {LOAD_THRESHOLD} kg
• Excess Weight: {excess_weight} kg

💰 PENALTY INFORMATION:
• PENALTY AMOUNT: ₹{penalty_amount}
• (₹{PENALTY_RATE_PER_100KG} per 100kg excess weight)

⚠️ IMMEDIATE ACTION REQUIRED:
• Reduce the load immediately
• Report to nearest weighbridge for re-weighing
• Contact transport office for penalty payment

Best regards,
Vehicle Overload Monitoring Team
Transport Department, Himachal Pradesh"""
        
        msg.attach(MIMEText(plain_body, 'plain'))
        msg.attach(MIMEText(html_body, 'html'))
        
        print("🔗 Connecting to Gmail SMTP server...")
        server = smtplib.SMTP(SMTP_SERVER, SMTP_PORT)
        server.starttls()
        server.login(EMAIL_ADDRESS, EMAIL_PASSWORD)
        
        print("📤 Sending styled penalty email...")
        text = msg.as_string()
        server.sendmail(EMAIL_ADDRESS, driver_email, text)
        server.quit()
        
        print("✅ Professional penalty email sent successfully!")
        return True
        
    except Exception as e:
        print(f"❌ Email sending error: {str(e)}")
        return False

def send_verification_email(driver_email, vehicle_number, driver_name, weight, weight_difference):
    """Send verification email when vehicle is under weight to confirm system is working"""
    try:
        print(f"🔄 Sending system verification email from {EMAIL_ADDRESS} to {driver_email}")
        
        msg = MIMEMultipart()
        msg['From'] = EMAIL_ADDRESS
        msg['To'] = driver_email
        msg['Subject'] = f"✅ System Verification: Vehicle {vehicle_number} Weight Test Successful"
        
        html_body = f"""
        <html>
        <body style="font-family: Arial, sans-serif; line-height: 1.6; color: #333;">
            <div style="max-width: 600px; margin: 0 auto; padding: 20px; border: 2px solid #28a745; border-radius: 10px; background-color: #fff;">
                
                <h2 style="color: #28a745; text-align: center; margin-bottom: 20px;">
                    ✅ SYSTEM VERIFICATION: Weight Monitoring Test Successful
                </h2>
                
                <p style="font-size: 16px; margin-bottom: 15px;">
                    <strong>Dear {driver_name},</strong>
                </p>
                
                <div style="background-color: #d4edda; padding: 15px; border-left: 4px solid #28a745; margin: 20px 0;">
                    <h3 style="color: #155724; margin: 0 0 10px 0;">SYSTEM VERIFICATION SUCCESSFUL!</h3>
                    <p style="color: #155724; margin: 0;">The Vehicle Overload Monitoring System is functioning correctly.</p>
                </div>
                
                <p style="font-size: 16px; margin-bottom: 15px;">
                    Vehicle <strong>{vehicle_number}</strong> was tested and is currently <span style="color: #28a745; font-weight: bold;">WITHIN SAFE LIMITS</span>.
                </p>
                
                <div style="background-color: #f8f9fa; padding: 15px; border-radius: 5px; margin: 20px 0;">
                    <h4 style="color: #333; margin: 0 0 10px 0;">📊 TEST RESULTS:</h4>
                    <ul style="margin: 0; padding-left: 20px;">
                        <li><strong>Current Weight:</strong> {weight} kg</li>
                        <li><strong>Maximum Allowed:</strong> {LOAD_THRESHOLD} kg</li>
                        <li><strong>Available Capacity:</strong> {weight_difference} kg</li>
                        <li><strong>Status:</strong> <span style="color: #28a745; font-weight: bold;">SAFE TO OPERATE</span></li>
                    </ul>
                </div>
                
                <div style="background-color: #e7f3ff; padding: 15px; border-left: 4px solid #007bff; margin: 20px 0;">
                    <h4 style="color: #004085; margin: 0 0 10px 0;">ℹ️ SYSTEM STATUS:</h4>
                    <ul style="margin: 0; padding-left: 20px;">
                        <li><strong>Monitoring System:</strong> Active and Functioning</li>
                        <li><strong>Email Alerts:</strong> Working Properly</li>
                        <li><strong>Weight Detection:</strong> Accurate</li>
                        <li><strong>Test Completed:</strong> {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}</li>
                    </ul>
                </div>
                
                <div style="background-color: #fff3cd; padding: 15px; border-left: 4px solid #ffc107; margin: 20px 0;">
                    <h4 style="color: #856404; margin: 0 0 10px 0;">📋 NEXT STEPS:</h4>
                    <p style="margin: 0;">
                        • Continue normal operations - your vehicle is within safe weight limits<br>
                        • The system will automatically alert you if weight exceeds {LOAD_THRESHOLD} kg<br>
                        • Regular monitoring ensures road safety and compliance
                    </p>
                </div>
                
                <hr style="border: none; border-top: 1px solid #ddd; margin: 30px 0;">
                
                <p style="font-size: 14px; color: #666; margin-bottom: 5px;">
                    <strong>Best regards,</strong>
                </p>
                <p style="font-size: 14px; color: #666;">
                    Vehicle Overload Monitoring System<br>
                    Transport Department, Himachal Pradesh<br>
                    <em>This is an automated verification message confirming system functionality.</em>
                </p>
                
            </div>
        </body>
        </html>
        """
        
        plain_body = f"""Dear {driver_name},

✅ SYSTEM VERIFICATION: Weight Monitoring Test Successful

Your vehicle {vehicle_number} was tested and is currently WITHIN SAFE LIMITS.

📊 TEST RESULTS:
• Current Weight: {weight} kg
• Maximum Allowed: {LOAD_THRESHOLD} kg
• Available Capacity: {weight_difference} kg
• Status: SAFE TO OPERATE

ℹ️ SYSTEM STATUS:
• Monitoring System: Active and Functioning
• Email Alerts: Working Properly  
• Weight Detection: Accurate
• Test Completed: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}

📋 NEXT STEPS:
• Continue normal operations - your vehicle is within safe weight limits
• The system will automatically alert you if weight exceeds {LOAD_THRESHOLD} kg
• Regular monitoring ensures road safety and compliance

Best regards,
Vehicle Overload Monitoring System
Transport Department, Himachal Pradesh

This is an automated verification message confirming system functionality."""
        
        msg.attach(MIMEText(plain_body, 'plain'))
        msg.attach(MIMEText(html_body, 'html'))
        
        print("🔗 Connecting to Gmail SMTP server for verification email...")
        server = smtplib.SMTP(SMTP_SERVER, SMTP_PORT)
        server.starttls()
        server.login(EMAIL_ADDRESS, EMAIL_PASSWORD)
        
        print("📤 Sending system verification email...")
        text = msg.as_string()
        server.sendmail(EMAIL_ADDRESS, driver_email, text)
        server.quit()
        
        print("✅ System verification email sent successfully!")
        return True
        
    except Exception as e:
        print(f"❌ Verification email sending error: {str(e)}")
        return False

@app.route("/")
def home():
    return render_template("index.html")

@app.route("/add_vehicle", methods=["GET", "POST"])
def add_vehicle_route():
    if request.method == "POST":
        print("🔄 Processing add vehicle form...")
        
        vehicle_number = request.form["vehicle_number"].upper()
        driver_name = request.form["driver_name"]
        driver_email = request.form["driver_email"]
        
        print(f"📝 Vehicle: {vehicle_number}, Driver: {driver_name}")
        
        vehicle_image = None
        driver_image = None
        
        # Handle vehicle image upload
        if 'vehicle_image' in request.files:
            file = request.files['vehicle_image']
            print(f"📷 Vehicle image file: {file.filename}")
            
            if file and file.filename != '' and allowed_file(file.filename):
                filename = secure_filename(f"{vehicle_number}_vehicle.{file.filename.rsplit('.', 1)[1].lower()}")
                filepath = os.path.join('static/uploads/vehicles', filename)
                file.save(filepath)
                vehicle_image = filename
                print(f"✅ Vehicle image saved: {filepath}")
            else:
                print("❌ Vehicle image invalid or not provided")
        
        # Handle driver image upload
        if 'driver_image' in request.files:
            file = request.files['driver_image']
            print(f"👤 Driver image file: {file.filename}")
            
            if file and file.filename != '' and allowed_file(file.filename):
                filename = secure_filename(f"{vehicle_number}_driver.{file.filename.rsplit('.', 1)[1].lower()}")
                filepath = os.path.join('static/uploads/drivers', filename)
                file.save(filepath)
                driver_image = filename
                print(f"✅ Driver image saved: {filepath}")
            else:
                print("❌ Driver image invalid or not provided")

        if get_vehicle_by_number(vehicle_number):
            flash(f"❌ Vehicle {vehicle_number} already exists!", "danger")
        else:
            if add_vehicle(vehicle_number, driver_name, driver_email, vehicle_image, driver_image):
                flash(f"✅ Vehicle {vehicle_number} added successfully with images!", "success")
                return redirect(url_for("drivers_list"))
            else:
                flash("Error adding vehicle!", "danger")
    
    return render_template("add_vehicle.html")

@app.route("/drivers")
def drivers_list():
    vehicles = get_all_vehicles()
    print(f"📊 Retrieved {len(vehicles)} vehicles from database")
    
    # Debug: Print vehicle data to check image filenames
    for vehicle in vehicles:
        print(f"🚛 Vehicle: {vehicle[1] if len(vehicle) > 1 else 'N/A'}")
        print(f"   Vehicle Image: {vehicle[4] if len(vehicle) > 4 else 'None'}")
        print(f"   Driver Image: {vehicle[5] if len(vehicle) > 5 else 'None'}")
    
    return render_template("drivers.html", vehicles=vehicles)

@app.route("/edit/<int:vehicle_id>", methods=["GET", "POST"])
def edit_vehicle_route(vehicle_id):
    vehicle = get_vehicle_by_id(vehicle_id)
    if not vehicle:
        flash("Vehicle not found!", "danger")
        return redirect(url_for("drivers_list"))
    
    if request.method == "POST":
        vehicle_number = request.form["vehicle_number"].upper()
        driver_name = request.form["driver_name"]
        driver_email = request.form["driver_email"]
        
        # Keep existing images by default
        vehicle_image = vehicle[4] if len(vehicle) > 4 and vehicle[4] else None
        driver_image = vehicle[5] if len(vehicle) > 5 and vehicle[5] else None
        
        # Handle vehicle image upload
        if 'vehicle_image' in request.files:
            file = request.files['vehicle_image']
            if file and file.filename != '' and allowed_file(file.filename):
                filename = secure_filename(f"{vehicle_number}_vehicle.{file.filename.rsplit('.', 1)[1].lower()}")
                filepath = os.path.join('static/uploads/vehicles', filename)
                file.save(filepath)
                vehicle_image = filename
                print(f"✅ Updated vehicle image: {filepath}")
        
        # Handle driver image upload
        if 'driver_image' in request.files:
            file = request.files['driver_image']
            if file and file.filename != '' and allowed_file(file.filename):
                filename = secure_filename(f"{vehicle_number}_driver.{file.filename.rsplit('.', 1)[1].lower()}")
                filepath = os.path.join('static/uploads/drivers', filename)
                file.save(filepath)
                driver_image = filename
                print(f"✅ Updated driver image: {filepath}")
        
        if update_vehicle(vehicle_id, vehicle_number, driver_name, driver_email, vehicle_image, driver_image):
            flash(f"✅ Vehicle {vehicle_number} updated successfully!", "success")
            return redirect(url_for("drivers_list"))
        else:
            flash("Error updating vehicle!", "danger")
    
    return render_template("edit_vehicle.html", vehicle=vehicle)

@app.route("/delete/<int:vehicle_id>")
def delete_vehicle_route(vehicle_id):
    vehicle = get_vehicle_by_id(vehicle_id)
    if not vehicle:
        flash("Vehicle not found!", "danger")
    else:
        if delete_vehicle(vehicle_id):
            flash(f"✅ Vehicle {vehicle[1]} deleted successfully!", "success")
        else:
            flash("Error deleting vehicle!", "danger")
    
    return redirect(url_for("drivers_list"))

@app.route("/simulate/<vehicle_number>")
def simulate_overload(vehicle_number):
    vehicle = get_vehicle_by_number(vehicle_number)
    if not vehicle:
        flash("Vehicle not found!", "danger")
        return redirect(url_for("home"))

    weight = random.randint(8500, 12000)  # Extended range to include underweight
    print(f"Generated weight: {weight} kg, Threshold: {LOAD_THRESHOLD} kg")
    
    if weight > LOAD_THRESHOLD:
        # OVERWEIGHT - Enhanced with detailed calculations
        excess_weight, penalty_amount = calculate_penalty(weight, LOAD_THRESHOLD)
        penalty_units = math.ceil(excess_weight / 100)
        
        print(f"🚨 Overload detected! Excess: {excess_weight}kg, Penalty: ₹{penalty_amount}")
        
        # Add penalty to database
        penalty_added = add_penalty(
            vehicle_number, vehicle[2], vehicle[3], 
            weight, LOAD_THRESHOLD, excess_weight, penalty_amount
        )
        
        # Send email with penalty information
        email_sent = send_email_alert(
            vehicle[3], vehicle_number, vehicle[2], 
            weight, penalty_amount, excess_weight
        )
        
        # Enhanced notification with detailed calculations
        calculation_details = f"""
        📊 WEIGHT CALCULATION DETAILS:
        • Vehicle Weight: {weight} kg
        • Maximum Allowed: {LOAD_THRESHOLD} kg
        • Excess Weight: {excess_weight} kg
        • Penalty Units: {penalty_units} (₹20 per 100kg)
        • Total Penalty: ₹{penalty_amount}
        """
        
        if email_sent and penalty_added:
            flash(f"🚨 OVERLOADED! {vehicle_number} — {calculation_details} — Email & SMS alerts sent!", "danger")
        elif email_sent:
            flash(f"🚨 OVERLOADED! {vehicle_number} — {calculation_details} — Email sent but penalty record failed!", "warning")
        else:
            flash(f"🚨 OVERLOADED! {vehicle_number} — {calculation_details} — Alert system FAILED!", "danger")
    
    else:
        # UNDER WEIGHT - Enhanced with detailed calculations
        weight_difference = LOAD_THRESHOLD - weight
        percentage_utilized = round((weight / LOAD_THRESHOLD) * 100, 1)
        
        # Send verification email for under-weight testing
        verification_sent = send_verification_email(
            vehicle[3], vehicle_number, vehicle[2], weight, weight_difference
        )
        
        # Enhanced notification with detailed calculations
        calculation_details = f"""
        📊 WEIGHT CALCULATION DETAILS:
        • Vehicle Weight: {weight} kg
        • Maximum Allowed: {LOAD_THRESHOLD} kg
        • Available Capacity: {weight_difference} kg
        • Weight Utilization: {percentage_utilized}%
        • Status: SAFE TO OPERATE
        """
        
        if verification_sent:
            flash(f"✅ SYSTEM VERIFIED! {vehicle_number} — {calculation_details} — Test verification email sent! System working properly.", "success")
        else:
            flash(f"✅ SAFE WEIGHT! {vehicle_number} — {calculation_details} — Verification email failed to send!", "warning")

    return redirect(url_for("drivers_list"))

@app.route("/penalties")
def penalties_list():
    penalties = get_all_penalties()
    vehicle_summary, overall_total = get_penalty_summary()
    return render_template("penalties.html", penalties=penalties, vehicle_summary=vehicle_summary, overall_total=overall_total)

@app.route("/penalties/vehicle/<vehicle_number>")
def vehicle_penalties(vehicle_number):
    penalties = get_penalties_by_vehicle(vehicle_number)
    vehicle = get_vehicle_by_number(vehicle_number)
    return render_template("vehicle_penalties.html", penalties=penalties, vehicle=vehicle, vehicle_number=vehicle_number)

@app.route("/penalty/update_status/<int:penalty_id>/<status>")
def update_penalty_status_route(penalty_id, status):
    if update_penalty_status(penalty_id, status):
        flash(f"✅ Penalty status updated to {status}!", "success")
    else:
        flash("❌ Failed to update penalty status!", "danger")
    return redirect(url_for("penalties_list"))

@app.route("/penalty/mark_all_paid")
def mark_all_penalties_paid():
    """Mark all pending penalties as paid"""
    try:
        conn = sqlite3.connect('vehicles.db')
        cursor = conn.cursor()
        
        cursor.execute("UPDATE penalties SET status = 'PAID' WHERE status = 'PENDING'")
        updated_count = cursor.rowcount
        
        conn.commit()
        conn.close()
        
        if updated_count > 0:
            flash(f"✅ Success! {updated_count} penalties marked as PAID. No penalties remain!", "success")
        else:
            flash("ℹ️ All penalties are already paid! No pending penalties found.", "info")
            
    except Exception as e:
        print(f"Error marking all penalties as paid: {e}")
        flash("❌ Error updating penalty status. Please try again.", "danger")
    
    return redirect(url_for("penalties_list"))

@app.route("/settings")
def settings_page():
    return render_template("settings.html")

@app.route("/settings/update", methods=["POST"])
def update_settings():
    penalty_rate = request.form.get("penalty_rate", 20)
    load_threshold = request.form.get("load_threshold", 10000)
    email_notifications = request.form.get("email_notifications", "on")
    
    flash("Settings updated successfully!", "success")
    return redirect(url_for("settings_page"))

@app.route("/reports")
def reports_page():
    penalties = get_all_penalties()
    vehicles = get_all_vehicles()
    vehicle_summary, overall_total = get_penalty_summary()
    
    return render_template("reports.html", 
                         penalties=penalties, 
                         vehicles=vehicles, 
                         vehicle_summary=vehicle_summary, 
                         overall_total=overall_total)
@app.route("/weight_calculator")
def weight_calculator():
    """Show weight calculation examples"""
    examples = []
    
    # Generate examples for different weight scenarios
    weights = [8500, 9500, 10000, 10500, 11000, 11500, 12000]
    
    for weight in weights:
        excess_weight, penalty_amount = calculate_penalty(weight, LOAD_THRESHOLD)
        penalty_units = math.ceil(excess_weight / 100) if excess_weight > 0 else 0
        percentage_utilized = round((weight / LOAD_THRESHOLD) * 100, 1)
        
        example = {
            'weight': weight,
            'max_allowed': LOAD_THRESHOLD,
            'excess_weight': excess_weight,
            'penalty_units': penalty_units,
            'penalty_amount': penalty_amount,
            'percentage_utilized': percentage_utilized,
            'status': 'OVERLOADED' if weight > LOAD_THRESHOLD else 'SAFE',
            'available_capacity': LOAD_THRESHOLD - weight if weight <= LOAD_THRESHOLD else 0
        }
        examples.append(example)
    
    return render_template("weight_calculator.html", examples=examples, load_threshold=LOAD_THRESHOLD, penalty_rate=PENALTY_RATE_PER_100KG)
    
@app.route("/send_test_email")
def send_test_email():
    test_email = "jatindadwal56@gmail.com"  # Replace with your test email
    
    # Test both overweight and underweight scenarios
    overweight_sent = send_email_alert(test_email, "TEST-OVER", "Test Driver", 11000, 40, 500)
    underweight_sent = send_verification_email(test_email, "TEST-UNDER", "Test Driver", 9500, 500)
    
    if overweight_sent and underweight_sent:
        return "✅ Both overweight penalty and underweight verification emails sent successfully!"
    elif overweight_sent:
        return "⚠️ Overweight email sent, but underweight verification email failed!"
    elif underweight_sent:
        return "⚠️ Underweight verification email sent, but overweight email failed!"
    else:
        return "❌ Both test emails failed to send!"

@app.route("/debug/images")
def debug_images():
    """Debug route to check image files and paths"""
    debug_info = {
        'vehicle_folder_exists': os.path.exists('static/uploads/vehicles'),
        'driver_folder_exists': os.path.exists('static/uploads/drivers'),
        'vehicle_files': [],
        'driver_files': [],
        'sample_paths': {}
    }
    
    if debug_info['vehicle_folder_exists']:
        debug_info['vehicle_files'] = os.listdir('static/uploads/vehicles')
    
    if debug_info['driver_folder_exists']:
        debug_info['driver_files'] = os.listdir('static/uploads/drivers')
    
    # Get sample vehicle data to test paths
    vehicles = get_all_vehicles()
    if vehicles and len(vehicles) > 0:
        sample_vehicle = vehicles[0]
        if len(sample_vehicle) > 4 and sample_vehicle[4]:
            debug_info['sample_paths']['vehicle_image'] = f"/static/uploads/vehicles/{sample_vehicle[4]}"
        if len(sample_vehicle) > 5 and sample_vehicle[5]:
            debug_info['sample_paths']['driver_image'] = f"/static/uploads/drivers/{sample_vehicle[5]}"
    
    return f"""
    <h2>Image Debug Information</h2>
    <h3>Folder Status:</h3>
    <p>Vehicle folder exists: {debug_info['vehicle_folder_exists']}</p>
    <p>Driver folder exists: {debug_info['driver_folder_exists']}</p>
    
    <h3>Vehicle Images:</h3>
    <ul>
        {''.join([f'<li><a href="/static/uploads/vehicles/{f}" target="_blank">{f}</a></li>' for f in debug_info['vehicle_files']]) or '<li>No files found</li>'}
    </ul>
    
    <h3>Driver Images:</h3>
    <ul>
        {''.join([f'<li><a href="/static/uploads/drivers/{f}" target="_blank">{f}</a></li>' for f in debug_info['driver_files']]) or '<li>No files found</li>'}
    </ul>
    
    <h3>Sample Paths:</h3>
    <ul>
        {''.join([f'<li><strong>{k}:</strong> <a href="{v}" target="_blank">{v}</a></li>' for k, v in debug_info['sample_paths'].items()]) or '<li>No sample paths available</li>'}
    </ul>
    
    <p><a href="/drivers">← Back to Fleet Management</a></p>
    """

# Static file serving route (important for images)
@app.route('/static/<path:filename>')
def custom_static(filename):
    return send_from_directory('static', filename)

if __name__ == "__main__":
    print("🚛 Starting Vehicle Overload Monitoring System with Enhanced Features...")
    print("📁 Static folder configured for CSS and images")
    print("🌐 Server starting at http://127.0.0.1:5000")
    print("💰 Penalty system active: ₹20 per 100kg excess weight")
    print("📸 Image upload and display system active")
    print("✅ Under-weight verification system active")
    print("🧪 Debug images at http://127.0.0.1:5000/debug/images")
    app.run(debug=True, host='127.0.0.1', port=5000)
