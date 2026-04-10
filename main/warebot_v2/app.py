from flask import Flask, request, jsonify, render_template, redirect, url_for, session, send_from_directory
from werkzeug.utils import secure_filename
import pandas as pd
import cv2
from pyzbar import pyzbar
from urllib.parse import quote
import os

app = Flask(__name__)
app.secret_key = 'warebot-secret-2024'

# YOUR EXACT CONFIG from 2nd code
app.config["UPLOAD_FOLDER"] = os.path.join(os.path.dirname(__file__), "static", "uploads")
app.config["MAX_CONTENT_LENGTH"] = 10 * 1024 * 1024  # 10MB
ALLOWED_EXTENSIONS = {"png", "jpg", "jpeg", "gif", "bmp"}
DATA_FILE = os.path.join(os.path.dirname(__file__), "datasets", "warehouse_dataset.xlsx")

os.makedirs(app.config["UPLOAD_FOLDER"], exist_ok=True)
os.makedirs(os.path.dirname(DATA_FILE), exist_ok=True)

def allowed_file(filename):
    return "." in filename and filename.rsplit(".", 1)[1].lower() in ALLOWED_EXTENSIONS

# ── YOUR EXACT functions from 2nd code ──────────────────────
def ensure_dataset_exists():
    if os.path.exists(DATA_FILE):
        return
    os.makedirs(os.path.dirname(DATA_FILE), exist_ok=True)
    sample_data = [
        {"Product_ID": "1001", "Product_Name": "Wireless Mouse", "Category": "Electronics",
         "Block": "B1", "Row": "R1", "Shelf": "S1", "Quantity": 25},
        {"Product_ID": "1002", "Product_Name": "Keyboard", "Category": "Electronics",
         "Block": "B1", "Row": "R2", "Shelf": "S2", "Quantity": 18},
        # ... your full sample data
    ]
    pd.DataFrame(sample_data).to_excel(DATA_FILE, index=False)

def barcode_scanner(image_path):
    image = cv2.imread(image_path)
    if image is None:
        return None
    gray = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)
    barcodes = pyzbar.decode(gray)
    if not barcodes:
        return None
    return barcodes[0].data.decode("utf-8")

def dataset_search(product_id):
    if not os.path.exists(DATA_FILE):
        return None
    df = pd.read_excel(DATA_FILE, dtype=str).fillna("")
    match = df.loc[df["Product_ID"] == str(product_id)]
    if match.empty:
        return None
    row = match.iloc[0]
    return {
        "product_id": row["Product_ID"],
        "product_name": row["Product_Name"],
        "category": row["Category"],
        "block": row["Block"],
        "row": row["Row"],
        "shelf": row["Shelf"],
        "quantity": int(row["Quantity"] if row["Quantity"] != "" else 0),
    }

def dataset_search_by_name(product_name):
    if not os.path.exists(DATA_FILE):
        return None
    df = pd.read_excel(DATA_FILE, dtype=str).fillna("")
    match = df.loc[df["Product_Name"].str.strip().str.lower() == str(product_name).strip().lower()]
    if match.empty:
        return None
    row = match.iloc[0]
    return {
        "product_id": row["Product_ID"],
        "product_name": row["Product_Name"],
        "category": row["Category"],
        "block": row["Block"],
        "row": row["Row"],
        "shelf": row["Shelf"],
        "quantity": int(row["Quantity"] if row["Quantity"] != "" else 0),
    }

# ── YOUR route computation (adapted for new field names) ─────
def compute_route(product_info):
    block = product_info['block']
    row   = product_info['row']
    shelf = product_info['shelf']

    block_num = int(block[1:])
    row_num   = int(row[1:])
    shelf_num = int(shelf[1:])

    BLOCK_WIDTH = 4
    ROW_DEPTH   = 3
    AISLE_WIDTH = 2

    block_x = (block_num - 1) * (BLOCK_WIDTH + AISLE_WIDTH) + BLOCK_WIDTH // 2
    block_z = row_num * ROW_DEPTH

    route = [
        {'x': 0,       'z': 0,       'label': 'ENTRY POINT',                'action': 'start'},
        {'x': block_x, 'z': 2,       'label': f'Navigate to {block} Aisle', 'action': 'move'},
        {'x': block_x, 'z': block_z, 'label': f'Move down {row}',            'action': 'move'},
        {'x': block_x, 'z': block_z, 'shelf': shelf_num,
         'label': f'PICK UP @ {block}/{row}/{shelf}',
         'action': 'pickup',
         'product': product_info['product_name'],
         'product_id': product_info['product_id']},
        {'x': block_x, 'z': 2,       'label': 'Return to main aisle',        'action': 'move'},
        {'x': 0,       'z': 0,       'label': 'DISPATCH / DELIVER',          'action': 'deliver'},
    ]

    total_dist = round(block_x + block_z + block_x + block_z, 1)
    return {
        'route': route,
        'block_x': block_x, 'block_z': block_z,
        'block_num': block_num, 'row_num': row_num, 'shelf_num': shelf_num,
        'total_distance': total_dist
    }

# ── YOUR ORIGINAL API ROUTES (now using 2nd code data) ───────
@app.route('/')
def index():
    return render_template('scan.html')

@app.route('/simulation')
def simulation():
    return render_template('simulation.html')

@app.route('/api/scan-image', methods=['POST'])
def scan_image():
    """Save file first (like your 2nd code), then scan"""
    if 'file' not in request.files:
        return jsonify({'success': False, 'error': 'No file uploaded'}), 400
    f = request.files['file']
    if f.filename == '' or not allowed_file(f.filename):
        return jsonify({'success': False, 'error': 'Invalid file'}), 400
    
    filename = secure_filename(f.filename)
    save_path = os.path.join(app.config["UPLOAD_FOLDER"], filename)
    f.save(save_path)
    
    barcode_value = barcode_scanner(save_path)
    if barcode_value is None:
        return jsonify({'success': False, 'error': 'No barcode detected'}), 400
    
    return jsonify({'success': True, 'product_id': barcode_value})

@app.route('/api/lookup', methods=['POST'])
def lookup():
    """YOUR original lookup - now uses your 2nd code dataset functions"""
    data = request.get_json()
    input_value = data.get('barcode', '').strip()
    if not input_value:
        return jsonify({'success': False, 'error': 'No input provided'}), 400

    # YOUR 2nd code logic: ID first, then NAME
    product = dataset_search(input_value)
    if not product:
        product = dataset_search_by_name(input_value)
    
    if not product:
        return jsonify({'success': False, 'error': f'"{input_value}" not found'}), 404

    route_data = compute_route(product)
    return jsonify({
        'success': True,
        'product': product,
        'route': route_data['route'],
        'block_x': route_data['block_x'],
        'block_z': route_data['block_z'],
        'block_num': route_data['block_num'],
        'row_num': route_data['row_num'],
        'shelf_num': route_data['shelf_num'],
        'total_distance': route_data['total_distance']
    })

@app.route('/simulator')
def simulator():
    return send_from_directory(
        os.path.join(os.path.dirname(__file__), 'static'),
        'last.html'
    )

if __name__ == "__main__":
    ensure_dataset_exists()
    app.run(debug=True, port=5000)