import sqlite3, os, base64, uuid, time
from flask import Flask, render_template, request, jsonify

app = Flask(__name__)
AUDIO_DIR = os.path.join('static', 'audios')
IMG_DIR = os.path.join('static', 'images')
os.makedirs(AUDIO_DIR, exist_ok=True)
os.makedirs(IMG_DIR, exist_ok=True)
DB = 'cars.db'

def db():
    conn = sqlite3.connect(DB)
    conn.row_factory = sqlite3.Row
    return conn

def init():
    with db() as c:
        c.execute('''CREATE TABLE IF NOT EXISTS cars(
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            marque TEXT, modele TEXT, annee TEXT, prix INTEGER,
            wilaya TEXT, km INTEGER, fuel TEXT, boite TEXT,
            tel TEXT, desc TEXT, audio TEXT, images TEXT, date INTEGER)''')
init()

@app.route('/')
def home():
    return render_template('index.html')

@app.route('/api/cars')
def get_cars():
    q = request.args.get('q', '').lower()
    w = request.args.get('wilaya', '')
    p = request.args.get('prix', '')
    sql, params = "SELECT * FROM cars WHERE 1=1", []
    if q:
        sql += " AND LOWER(marque||' '||modele) LIKE ?"
        params.append(f"%{q}%")
    if w:
        sql += " AND wilaya=?"; params.append(w)
    if p:
        sql += " AND prix<=?"; params.append(int(p))
    sql += " ORDER BY date DESC LIMIT 200"
    with db() as c:
        rows = [dict(r) for r in c.execute(sql, params)]
    for r in rows:
        r['images'] = r['images'].split(',') if r['images'] else []
    return jsonify(rows)

@app.route('/api/add', methods=['POST'])
def add():
    d = request.json
    audio_path = None
    img_paths = []

    if d.get('audio'):
        try:
            raw = base64.b64decode(d['audio'].split(',')[1])
            fname = f"{uuid.uuid4().hex}.webm"
            with open(os.path.join(AUDIO_DIR, fname), 'wb') as f:
                f.write(raw)
            audio_path = f"audios/{fname}"
        except Exception:
            pass

    for img in d.get('images', [])[:6]:
        try:
            raw = base64.b64decode(img.split(',')[1])
            fname = f"{uuid.uuid4().hex}.jpg"
            with open(os.path.join(IMG_DIR, fname), 'wb') as f:
                f.write(raw)
            img_paths.append(f"images/{fname}")
        except Exception:
            pass

    with db() as c:
        c.execute("""INSERT INTO cars(marque,modele,annee,prix,wilaya,km,
            fuel,boite,tel,desc,audio,images,date) VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?)""",
            (d['marque'], d['modele'], d['annee'], int(d['prix']), d['wilaya'],
             int(d['km']), d['fuel'], d['boite'], d['tel'],
             d.get('desc',''), audio_path, ','.join(img_paths), int(time.time()*1000)))
    return jsonify({'ok': True})

if __name__ == '__main__':
    app.run(host='0.0.0.0', port=int(os.environ.get('PORT', 5000)))
