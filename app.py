from flask import Flask, render_template, request, jsonify, send_from_directory, session, redirect, url_for
import os
import json
import time

from backend.nlp_processor import SketchNLP
from backend.config_manager import ElementConfigManager
from backend.face_recognizer import FaceRecognizer
from backend.nlp_core import OfflineNLPProcessor  # New Offline NLP Module

app = Flask(__name__)
# app.secret_key = os.urandom(32) # Sessions not strictly needed without auth, but useful for flash messages if used. Keeping or removing is fine. Let's keep it just in case.
app.secret_key = os.urandom(32) 
app.config['UPLOAD_FOLDER'] = 'data/uploads'
app.config['ASSETS_FOLDER'] = 'assets'

# Ensure directories exist
os.makedirs(app.config['UPLOAD_FOLDER'], exist_ok=True)

# Initialize Managers
config_mgr = ElementConfigManager()
# FaceRecognizer initializes its own paths, might need check
face_recognizer = FaceRecognizer()
offline_nlp = OfflineNLPProcessor() # Initialize Offline Processo

@app.route('/')
def index():
    return render_template('index.html')

@app.route('/sketch')
def sketch_tool():
    return render_template('sketch_tool.html')

@app.route('/recognize')
def recognize_page():
    return render_template('recognize.html')

@app.route('/nlp-landing')
def nlp_landing():
    return redirect(url_for('nlp_description'))

@app.route('/nlp-description')
def nlp_description():
    return render_template('nlp_description.html')



# API Endpoints



@app.route('/api/offline-chat', methods=['POST'])
def offline_chat_api():
    """
    API endpoint for offline NLP processing.
    """
    data = request.json
    message = data.get('message', '')
    
    try:
        # Use our offline processor
        features, steps = offline_nlp.process_description(message)
        components = offline_nlp.get_component_ids(features)
        
        # Check for errors
        if "error" in features and features["error"]:
             return jsonify({"error": features["error"]}), 500

        # Return features with ORIGINAL key names from NLP processor
        return jsonify({
            "response": "Here is what I extracted from your description (Offline Mode).",
            "features": features,  # Use original keys: head_shape, hair_style, eye_type, etc.
            "components": components,
            "steps": steps
        })
    except Exception as e:
        return jsonify({"error": str(e)}), 500

@app.route('/api/save-sketch', methods=['POST'])
def save_sketch_api():
    """
    API endpoint to save generated forensic sketch to server.
    """
    try:
        # Get the image data from request
        if 'image' not in request.files:
            return jsonify({"error": "No image data provided"}), 400
        
        image_file = request.files['image']
        if image_file.filename == '':
            return jsonify({"error": "No file selected"}), 400
        
        # Create sketches directory if it doesn't exist
        sketches_dir = os.path.join('data', 'sketches')
        os.makedirs(sketches_dir, exist_ok=True)
        
        # Save with timestamp to make it unique
        timestamp = str(int(time.time() * 1000))
        filename = f"forensic_sketch_{timestamp}.png"
        filepath = os.path.join(sketches_dir, filename)
        
        image_file.save(filepath)
        
        return jsonify({
            "success": True,
            "message": f"Sketch saved successfully as {filename}",
            "filename": filename,
            "filepath": f"/data/sketches/{filename}"
        })
    except Exception as e:
        return jsonify({"error": str(e)}), 500

@app.route('/api/elements/<category>', methods=['GET'])
def get_elements(category):
    gender = request.args.get('gender', 'man')
    
    # Map category keys to actual directory names
    DIR_MAP = {
        'head': 'head',
        'hair': 'hair',
        'eyebrows': 'eyebrows',
        'eyes': 'eyes',
        'nose': 'nose',
        'lips': 'lips',
        'facialHair': 'mustach',
        'ears': 'more',
        'glasses': 'more'
    }
    
    # Default positions/sizes for each category on the 500x600 canvas
    DEFAULT_POS = {
        'head':      {'x': 165, 'y': 60,  'width': 320, 'height': 480},
        'hair':      {'x': 90,  'y': -30, 'width': 470, 'height': 500},
        'eyebrows':  {'x': 215, 'y': 210, 'width': 220, 'height': 50},
        'eyes':      {'x': 215, 'y': 250, 'width': 220, 'height': 80},
        'nose':      {'x': 285, 'y': 320, 'width': 80,  'height': 100},
        'lips':      {'x': 265, 'y': 410, 'width': 120, 'height': 60},
        'facialHair':{'x': 255, 'y': 390, 'width': 140, 'height': 80},
        'ears':      {'x': 180, 'y': 210, 'width': 50,  'height': 120},
        'glasses':   {'x': 200, 'y': 230, 'width': 250, 'height': 80}
    }
    
    dir_name = DIR_MAP.get(category, category)
    base_dir = os.path.join(app.config['ASSETS_FOLDER'], 'elements', 'sketch elements', dir_name)
    
    # Some categories (like eyes) have gender sub-folders
    gender_dir = os.path.join(base_dir, gender)
    scan_dir = gender_dir if os.path.isdir(gender_dir) else base_dir
    
    elements = []
    if os.path.isdir(scan_dir):
        for fname in sorted(os.listdir(scan_dir)):
            # Only numbered PNGs (01.png, 02.png, ...), skip Group thumbnails and subdirectories  
            if fname.lower().endswith('.png') and not fname.startswith('Group') and not os.path.isdir(os.path.join(scan_dir, fname)):
                eid = fname.replace('.png', '')
                
                # Build relative path from assets folder
                rel_path = os.path.relpath(os.path.join(scan_dir, fname), app.config['ASSETS_FOLDER']).replace('\\', '/')
                
                # Try to get config from element_config.json first
                conf = config_mgr.get_element_config(category, eid, gender)
                if conf:
                    config_dict = conf.to_dict()
                else:
                    # Use default position for this category
                    dpos = DEFAULT_POS.get(category, {'x': 200, 'y': 200, 'width': 150, 'height': 150})
                    config_dict = {
                        'file': 'elements/sketch elements/' + dir_name + ('/' + gender + '/' if os.path.isdir(gender_dir) else '/') + fname,
                        'x': dpos['x'], 'y': dpos['y'],
                        'width': dpos['width'], 'height': dpos['height'],
                        'scale': 1.0, 'rotation': 0.0
                    }
                
                elements.append({
                    "id": eid,
                    "file": 'elements/sketch elements/' + dir_name + ('/' + gender + '/' if os.path.isdir(gender_dir) else '/') + fname,
                    "config": config_dict
                })
    
    return jsonify(elements)

@app.route('/api/recognize', methods=['POST'])
def recognize_api():
    if 'file' not in request.files:
        return jsonify({"error": "No file uploaded"}), 400
        
    file = request.files['file']
    if file.filename == '':
        return jsonify({"error": "No file selected"}), 400
        
    filepath = os.path.join(app.config['UPLOAD_FOLDER'], file.filename)
    file.save(filepath)
    
    try:
        matches = face_recognizer.find_matches(filepath)
        return jsonify({"matches": matches})
    except Exception as e:
        return jsonify({"error": str(e)}), 500

# Serve Assets
@app.route('/assets/<path:filename>')
def serve_assets(filename):
    return send_from_directory(app.config['ASSETS_FOLDER'], filename)

@app.route('/db_images/<path:filename>')
def serve_db_images(filename):
    return send_from_directory(os.path.join('data', 'images'), filename)

@app.route('/sketches/<path:filename>')
def serve_sketches(filename):
    return send_from_directory(os.path.join('data', 'sketches'), filename)

# Serve Static Files (for 3D models)
@app.route('/static/<path:filename>')
def serve_static(filename):
    return send_from_directory('static', filename)

# ========== ADMIN AUTH SYSTEM ==========
import random
import smtplib
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from functools import wraps

# Admin credentials config - keyed by email
# Add/update team member emails and passwords here
ADMIN_CREDENTIALS = {
    "shrikantchavan0003@gmail.com": {
        "password": "admin123"
    },
    "veeresh1826@gmail.com": {
        "password": "admin123"
    },
    "naveengudennavar92@gmail.com": {
        "password": "admin123"
    },
    "abvpatil2003@gmail.com": {
        "password": "admin123"
    }
}

# Email SMTP config
SMTP_CONFIG = {
    "server": "smtp.gmail.com",
    "port": 587,
    "email": "shrikantchavan0003@gmail.com",
    "password": "mohl hbgt kzus kwhr"
}

# Store OTPs temporarily in memory
active_otps = {}

def admin_required(f):
    """Decorator to protect admin routes"""
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if not session.get('admin_logged_in'):
            return redirect(url_for('admin_login'))
        return f(*args, **kwargs)
    return decorated_function

@app.route('/admin/login')
def admin_login():
    if session.get('admin_logged_in'):
        return redirect(url_for('admin_page'))
    return render_template('admin_login.html')

# Step 1: Verify Email exists
@app.route('/api/admin/verify-email', methods=['POST'])
def verify_email_api():
    data = request.json
    email = data.get('email', '').strip().lower()
    
    if email in ADMIN_CREDENTIALS:
        return jsonify({"success": True})
    else:
        return jsonify({"error": "This email is not registered as admin."}), 401

# Step 2: Verify Password + Auto-send OTP
@app.route('/api/admin/verify-password', methods=['POST'])
def verify_password_api():
    data = request.json
    email = data.get('email', '').strip().lower()
    password = data.get('password', '')
    
    admin = ADMIN_CREDENTIALS.get(email)
    if not admin or admin['password'] != password:
        return jsonify({"error": "Incorrect password."}), 401
    
    # Generate 6-digit OTP
    otp = str(random.randint(100000, 999999))
    active_otps[email] = otp
    
    # Send OTP email
    try:
        msg = MIMEMultipart()
        msg['From'] = f"Hawk-Eye <{SMTP_CONFIG['email']}>"
        msg['To'] = email
        msg['Subject'] = 'Hawkeye Forensic - Admin Login OTP'
        
        body = f"""
        <html>
        <body style="font-family: Arial; background: #1a1a2e; padding: 30px;">
            <div style="max-width: 400px; margin: auto; background: #16213e; padding: 30px; border-radius: 15px; border: 1px solid #00e5ff;">
                <h2 style="color: #00e5ff; text-align: center;">🛡️ Hawkeye - Forensic Department</h2>
                <p style="color: white; text-align: center;">Your login OTP is:</p>
                <h1 style="color: #00f3ff; text-align: center; letter-spacing: 10px; font-size: 36px;">{otp}</h1>
                <p style="color: #888; text-align: center; font-size: 12px;">This OTP expires in 60 seconds. Do not share it.</p>
                <br>
                <div style="text-align: center; color: white; font-size: 14px; margin-top: 20px;">
                    <p>Regards,</p>
                    <p style="font-weight: bold; color: #00e5ff;">CEO of Hawk-Eye</p>
                    <p>Mr. Shrikant</p>
                </div>
            </div>
        </body>
        </html>
        """
        msg.attach(MIMEText(body, 'html'))
        
        server = smtplib.SMTP(SMTP_CONFIG['server'], SMTP_CONFIG['port'])
        server.starttls()
        server.login(SMTP_CONFIG['email'], SMTP_CONFIG['password'])
        server.sendmail(SMTP_CONFIG['email'], email, msg.as_string())
        server.quit()
        
        # Mask email for display
        at_idx = email.index('@')
        email_hint = email[:2] + "***" + email[at_idx:]
        
        return jsonify({"success": True, "email_hint": email_hint})
    except Exception as e:
        print(f"OTP Email Error: {e}")
        # Fallback: show OTP in console
        print(f"\n{'='*40}")
        print(f"  OTP FOR {email}: {otp}")
        print(f"{'='*40}\n")
        return jsonify({"success": True, "email_hint": "console (check server terminal)"})

# Step 3: Verify OTP + Grant Access
@app.route('/api/admin/verify-otp', methods=['POST'])
def verify_otp_api():
    data = request.json
    email = data.get('email', '').strip().lower()
    otp = data.get('otp', '')
    
    stored_otp = active_otps.get(email)
    if not stored_otp or stored_otp != otp:
        return jsonify({"error": "Invalid OTP. Please try again."}), 401
    
    # Clear used OTP
    del active_otps[email]
    
    # Grant session access
    session['admin_logged_in'] = True
    session['admin_user'] = email
    return jsonify({"success": True})

@app.route('/admin/logout')
def admin_logout():
    session.pop('admin_logged_in', None)
    session.pop('admin_user', None)
    return redirect(url_for('admin_login'))

# Admin Routes (Protected)
@app.route('/admin')
@admin_required
def admin_page():
    return render_template('admin.html')

@app.route('/api/admin/add_person', methods=['POST'])
def add_person_api():
    name = request.form.get('name')
    if not name or 'file' not in request.files:
        return jsonify({"error": "Missing name or file"}), 400
    
    file = request.files['file']
    if file.filename == '':
        return jsonify({"error": "No file selected"}), 400
        
    temp_path = os.path.join(app.config['UPLOAD_FOLDER'], file.filename)
    file.save(temp_path)
    
    try:
        # Use FaceRecognizer to add to DB
        face_recognizer.add_person_image(temp_path, name)
        
        # Get the saved filename from the images directory
        images_dir = os.path.join("data", "images")
        saved_files = os.listdir(images_dir) if os.path.exists(images_dir) else []
        # Find the file that was just saved (matches the name)
        saved_filename = None
        for f in saved_files:
            if name.lower().replace(' ', '_') in f.lower() or name.lower() in f.lower():
                saved_filename = f
        if not saved_filename:
            saved_filename = saved_files[-1] if saved_files else file.filename
        
        # Save metadata
        person_meta = {
            "filename": saved_filename,
            "name": name,
            "age": request.form.get('age', ''),
            "gender": request.form.get('gender', ''),
            "status": request.form.get('status', ''),
            "address": request.form.get('address', ''),
            "criminal_history": request.form.get('criminal_history', ''),
            "notes": request.form.get('notes', '')
        }
        save_person_metadata(person_meta)
        
        # Clean up temp file
        if os.path.exists(temp_path):
            os.remove(temp_path)
        return jsonify({"success": True, "message": f"Person '{name}' added successfully."})

    except Exception as e:
        print(f"Error adding person: {e}")
        return jsonify({"success": False, "error": str(e)}), 500

@app.route('/api/admin/edit_person', methods=['POST'])
def edit_person_api():
    if 'admin_user' not in session:
        return jsonify({"success": False, "error": "Unauthorized"}), 401
    
    try:
        data = request.form
        original_filename = data.get('original_filename')
        
        if not original_filename:
            return jsonify({"success": False, "error": "Original filename is required."}), 400
            
        # Load existing persons
        # Assuming PERSONS_JSON is defined elsewhere, or using load_all_metadata/save_person_metadata
        # For now, let's adapt to existing metadata helpers
        
        all_metadata = load_all_metadata()
        
        person = all_metadata.get(original_filename)
        
        if not person:
            return jsonify({"success": False, "error": "Person not found."}), 404
            
        # Update metadata
        person['name'] = data.get('name', person['name'])
        person['age'] = data.get('age', person['age'])
        person['gender'] = data.get('gender', person['gender'])
        person['status'] = data.get('status', person['status'])
        person['address'] = data.get('address', person['address'])
        person['criminal_history'] = data.get('criminal_history', person['criminal_history'])
        person['notes'] = data.get('notes', person['notes'])
        
        # Handle file update if provided
        if 'file' in request.files:
            file = request.files['file']
            if file and file.filename:
                # remove old image
                old_image_path = os.path.join("data", "images", original_filename)
                if os.path.exists(old_image_path):
                    os.remove(old_image_path)
                    
                # Save new image
                # We can keep the same filename or generate new one. 
                # Simplest is to generate new safe filename based on new name or just keep random
                # But face_recognizer.add_person_image generates a name based on person name.
                # Let's save manually to control filename or use recognizer
                
                # Save to temp to let recognizer handle it? 
                # recognizer.add_person_image copies file. 
                
                # Let's save directly to DB folder
                filename = secure_filename(file.filename)
                base, ext = os.path.splitext(filename)
                ts = int(time.time())
                new_filename = f"{base}_{ts}{ext}"
                target_path = os.path.join("data", "images", new_filename) # Changed UPLOAD_FOLDER to data/images
                file.save(target_path)
                
                person['filename'] = new_filename
                
                # Trigger re-indexing
                # We need to access FaceRecognizer instance. 
                # It is instantiated in nlp_core.py as NLP_PROCESSOR.recognizer 
                # But here we don't have direct access easily unless we import.
                # simpler: just remove pkl files manually here
                for pkl in ["representations_arcface.pkl", "representations_facenet512.pkl", "representations_vgg_face.pkl"]:
                    pkl_path = os.path.join(app.config['UPLOAD_FOLDER'], pkl) 
                    if os.path.exists(pkl_path):
                        os.remove(pkl_path)
        
        # Save updated list
        if person['filename'] != original_filename:
            delete_person_metadata(original_filename)
            
        save_person_metadata(person) 
            
        return jsonify({"success": True, "message": "Person updated successfully."})
        
    except Exception as e:
        print(f"Error editing person: {e}")
        return jsonify({"success": False, "error": str(e)}), 500

@app.route('/api/admin/delete_person/<path:filename>', methods=['DELETE'])
def delete_person_api(filename):
    try:
        images_dir = os.path.join("data", "images")
        file_path = os.path.join(images_dir, filename)
        
        if os.path.exists(file_path):
            os.remove(file_path)
        
        # Remove metadata
        delete_person_metadata(filename)
        
        return jsonify({"success": True, "message": f"Deleted {filename} from database."})
    except Exception as e:
        return jsonify({"error": str(e)}), 500

@app.route('/api/admin/list_people', methods=['GET'])
def list_people_api():
    try:
        images_dir = os.path.join("data", "images")
        metadata = load_all_metadata()
        
        people = []
        if os.path.exists(images_dir):
            files = os.listdir(images_dir)
            image_files = [f for f in files if f.lower().endswith(('.png', '.jpg', '.jpeg'))]
            
            for img_file in image_files:
                # Find metadata for this file, or create basic entry
                meta = metadata.get(img_file, {})
                people.append({
                    "filename": img_file,
                    "name": meta.get("name", os.path.splitext(img_file)[0]),
                    "age": meta.get("age", ""),
                    "gender": meta.get("gender", ""),
                    "status": meta.get("status", ""),
                    "address": meta.get("address", ""),
                    "criminal_history": meta.get("criminal_history", ""),
                    "notes": meta.get("notes", "")
                })
            
        return jsonify({"people": people})
    except Exception as e:
        return jsonify({"error": str(e)}), 500

@app.route('/api/admin/reset_system', methods=['POST'])
def reset_system_api():
    try:
        images_dir = os.path.join("data", "images")
        if os.path.exists(images_dir):
            for f in os.listdir(images_dir):
                fp = os.path.join(images_dir, f)
                if os.path.isfile(fp):
                    os.remove(fp)
        
        # Clear metadata
        meta_path = os.path.join("data", "persons.json")
        if os.path.exists(meta_path):
            os.remove(meta_path)
        
        return jsonify({"success": True, "message": "System reset complete."})
    except Exception as e:
        return jsonify({"error": str(e)}), 500

# ---- Person Details API ----
@app.route('/api/person/<path:filename>', methods=['GET'])
def get_person_details(filename):
    meta = load_all_metadata()
    person = meta.get(filename)
    if person:
        return jsonify(person)
    return jsonify({"error": "Person not found"}), 404

# ---- Metadata helpers ----
def load_all_metadata():
    meta_path = os.path.join("data", "persons.json")
    if os.path.exists(meta_path):
        with open(meta_path, 'r') as f:
            return json.load(f)
    return {}

def save_person_metadata(person):
    meta_path = os.path.join("data", "persons.json")
    data = load_all_metadata()
    data[person['filename']] = person
    with open(meta_path, 'w') as f:
        json.dump(data, f, indent=2)

def delete_person_metadata(filename):
    meta_path = os.path.join("data", "persons.json")
    data = load_all_metadata()
    if filename in data:
        del data[filename]
        with open(meta_path, 'w') as f:
            json.dump(data, f, indent=2)


import socket

def get_local_ip():
    try:
        # Connect to a public DNS server (doesn't actually send data) to get the local interface IP
        s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        s.connect(("8.8.8.8", 80))
        local_ip = s.getsockname()[0]
        s.close()
        return local_ip
    except Exception:
        return "127.0.0.1"

if __name__ == '__main__':
    local_ip = get_local_ip()
    port = 5000
    print(f"\n{'='*40}")
    print(f" SERVER RUNNING - ADAPTABLE NETWORK MODE")
    print(f"{'='*40}")
    print(f" Local Access:   http://127.0.0.1:{port}")
    print(f" Network Access: http://{local_ip}:{port}")
    print(f"{'='*40}\n")
    
    app.run(debug=True, host='0.0.0.0', port=port)
