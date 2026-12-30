import os
import sqlite3
from flask import Flask, Response, request, render_template_string

app = Flask(__name__)
DB_PATH = os.getenv("DB_PATH", "orders.db")

COMMUNES_FEES = {
    "cocody": 1000,
    "plateau": 800,
    "treichville": 500,
    "marcory": 700,
    "yopougon": 1500,
}

def get_db():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    conn.execute("""
        CREATE TABLE IF NOT EXISTS orders (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            caller TEXT,
            commune TEXT,
            items TEXT,
            delivery_fee INTEGER,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    """)
    return conn

def xml_resp(body: str) -> Response:
    return Response(body, mimetype="text/xml")

@app.route("/voice", methods=["POST", "GET"])
def voice():
    twiml = """<?xml version="1.0" encoding="UTF-8"?>
<Response>
  <Say language="fr-FR">Bonjour sur Abidjan Voice Order. Dites votre commande et votre commune, par exemple : deux garba a Treichville.</Say>
  <Gather input="speech" language="fr-FR" action="/order" method="POST" timeout="5"/>
  <Say language="fr-FR">Je n'ai rien entendu. Rappelez quand vous etes pret.</Say>
</Response>"""
    return xml_resp(twiml)

@app.route("/order", methods=["POST"])
def order():
    caller = request.form.get("From", "inconnu")
    speech = (request.form.get("SpeechResult") or "").strip()
    lower = speech.lower()

    commune = "autre"
    fee = 1200
    for name, price in COMMUNES_FEES.items():
        if name in lower:
            commune = name
            fee = price
            break

    with get_db() as conn:
        conn.execute(
            "INSERT INTO orders (caller, commune, items, delivery_fee) VALUES (?, ?, ?, ?)",
            (caller, commune, speech or "non transcrit", fee),
        )

    msg = (
        f"Commande enregistree pour {commune}, frais de livraison {fee} francs CFA. Merci."
        if speech
        else "Desole, je n'ai pas pu transcrire votre commande."
    )
    twiml = f"""<?xml version="1.0" encoding="UTF-8"?>
<Response>
  <Say language="fr-FR">{msg}</Say>
  <Hangup/>
</Response>"""
    return xml_resp(twiml)

@app.route("/orders")
def orders():
    with get_db() as conn:
        rows = conn.execute("SELECT * FROM orders ORDER BY id DESC LIMIT 50").fetchall()
    html = """<!doctype html><html lang="fr"><head><meta charset="utf-8">
    <title>Commandes Vocales</title>
    <style>body{background:#090b10;color:#e6edf3;font-family:system-ui;padding:24px}
    table{width:100%;border-collapse:collapse}th,td{padding:10px;border-bottom:1px solid #222;text-align:left}</style>
    </head><body><h2>Abidjan Voice Order — Commandes</h2><table>
    <tr><th>#</th><th>Appelant</th><th>Commune</th><th>Commande</th><th>Livraison (FCFA)</th><th>Date</th></tr>
    {% for r in rows %}<tr><td>{{r.id}}</td><td>{{r.caller}}</td><td>{{r.commune}}</td>
    <td>{{r.items}}</td><td>{{r.delivery_fee}}</td><td>{{r.created_at}}</td></tr>{% endfor %}
    </table></body></html>"""
    return render_template_string(html, rows=rows)

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000, debug=True)
