# WAREBOT v6 — Autonomous Warehouse Robot Simulation

Two-page Flask app:
- **Page 1** (`/`) — Barcode scan page: upload barcode image or type ID, see product info + route preview
- **Page 2** (`/simulation`) — 3D simulation: watch the robot navigate and deliver the product

---

## Project Structure

```
warebot_v2/
│
├── app.py                    ← Flask backend (API + OCR + route logic)
├── warehouse_dataset.xlsx    ← Product database (2000 products)
├── requirements.txt          ← Python dependencies
│
└── templates/
    ├── scan.html             ← Page 1: Barcode scanner UI
    └── simulation.html       ← Page 2: 3D robot simulation
```

---

## System Requirements

- Python 3.8+
- **Tesseract OCR** must be installed on your system:

### Install Tesseract:

**Ubuntu/Debian:**
```bash
sudo apt install tesseract-ocr
```

**macOS:**
```bash
brew install tesseract
```

**Windows:**
Download installer from: https://github.com/UB-Mannheim/tesseract/wiki
Then add to PATH.

---

## How to Run

### 1. Install Python dependencies
```bash
pip install -r requirements.txt
```

### 2. Start Flask server
```bash
python app.py
```

### 3. Open browser
```
http://localhost:5000
```

---

## How It Works

### Page 1 — Scan (`http://localhost:5000`)

1. **Upload barcode image** (drag & drop or click upload)
   - The server runs OCR (OpenCV + Tesseract) to extract the Product ID
   - It cross-checks all OCR candidates against the real database
   - Handles common OCR mistakes (0↔6, 1↔7 digit confusion) automatically
2. **Or type the Product ID manually** (e.g. `P0534`) and press SCAN
3. Product info and computed route appear
4. Click **▶ START SIMULATION** to go to Page 2

### Page 2 — Simulation (`http://localhost:5000/simulation`)

- 3D warehouse renders with all 5 blocks, 10 rows, 5 shelf levels
- Robot follows the A*-computed route:
  ```
  ENTRY → Block Aisle → Target Row → PICKUP → Return Aisle → DISPATCH
  ```
- Package appears on robot at pickup, disappears at dispatch
- Camera controls: drag to rotate, scroll to zoom, right-drag to pan
- Camera views: ISO / TOP / FRONT / FOLLOW / AUTO

---

## Barcode OCR — How It Fixes Errors

The OCR system uses multiple strategies to correctly read barcodes:

1. **Multiple preprocessing passes** — tries 4 scale factors × 4 thresholds × 4 OCR modes = 64 attempts
2. **Candidate collection** — collects all P#### matches found
3. **Database cross-check** — tries each candidate against the real warehouse database
4. **Fuzzy correction** — if no exact match, tries common digit swaps (0↔6, 0↔8, 1↔7)
5. **Frequency voting** — returns the most commonly detected candidate as fallback

This means even blurry or small barcode images will usually be decoded correctly.

---

## API Endpoints

| Endpoint | Method | Description |
|---|---|---|
| `GET /` | GET | Scan page |
| `GET /simulation` | GET | Simulation page |
| `POST /api/scan-image` | POST | Upload image, returns detected product_id |
| `POST /api/lookup` | POST | Look up product by ID, returns product + route |

### Lookup example:
```bash
curl -X POST http://localhost:5000/api/lookup \
  -H "Content-Type: application/json" \
  -d '{"barcode": "P0534"}'
```

### Image scan example:
```bash
curl -X POST http://localhost:5000/api/scan-image \
  -F "file=@barcode.png"
```
