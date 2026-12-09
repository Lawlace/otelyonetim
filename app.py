from flask import Flask, render_template
from db import init_db
from routes_kullanici import bp_kullanici
from routes_oda import bp_oda
from routes_arama_fiyat import bp_arama_fiyat
from routes_rezervasyon import bp_rezervasyon

app = Flask(__name__)
app.secret_key = "otel-anahtar"
app.json.ensure_ascii = False
app.config["DATABASE"] = "otel.db"

app.register_blueprint(bp_kullanici)
app.register_blueprint(bp_oda)
app.register_blueprint(bp_arama_fiyat)
app.register_blueprint(bp_rezervasyon)


@app.get("/")
def ana_sayfa():
    return render_template("anasayfa.html")


@app.get("/hakkinda")
def hakkinda():
    return render_template("hakkinda.html")


if __name__ == "__main__":
    init_db()
    app.run(host="0.0.0.0", port=5000, debug=True)
