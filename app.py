from flask import Flask, render_template, request, redirect, url_for
import os
import sqlite3
import uuid
import json
from parser import extract_text, extract_profile_image
from generator import parse_resume_data, map_jobs, score_resume

app = Flask(__name__)
UPLOAD_FOLDER = "static/uploads"
app.config["UPLOAD_FOLDER"] = UPLOAD_FOLDER
DB_PATH = "portfolios.db"

os.makedirs(UPLOAD_FOLDER, exist_ok=True)


def init_db():
    conn = sqlite3.connect(DB_PATH)
    conn.execute("""
        CREATE TABLE IF NOT EXISTS portfolios (
            id TEXT PRIMARY KEY,
            data TEXT NOT NULL,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    """)
    conn.commit()
    conn.close()


init_db()


@app.route("/", methods=["GET", "POST"])
def index():
    if request.method == "POST":
        file = request.files.get("resume")
        theme = request.form.get("theme", "dark")

        if file and file.filename:
            slug = str(uuid.uuid4())[:8]
            filepath = os.path.join(app.config["UPLOAD_FOLDER"], file.filename)
            file.save(filepath)

            text = extract_text(filepath)
            profile_image = extract_profile_image(filepath, slug)
            data = parse_resume_data(text)
            data["theme"] = theme
            data["profile_image"] = profile_image
            data["jobs"] = map_jobs(data.get("skills", []))
            data["review"] = score_resume(data)

            # Persist to SQLite
            conn = sqlite3.connect(DB_PATH)
            conn.execute(
                "INSERT INTO portfolios (id, data) VALUES (?, ?)",
                (slug, json.dumps(data))
            )
            conn.commit()
            conn.close()

            return redirect(url_for("portfolio", slug=slug))

    return render_template("index.html")


@app.route("/portfolio/<slug>")
def portfolio(slug):
    conn = sqlite3.connect(DB_PATH)
    row = conn.execute(
        "SELECT data FROM portfolios WHERE id = ?", (slug,)
    ).fetchone()
    conn.close()

    if not row:
        return render_template("404.html"), 404

    data = json.loads(row[0])
    return render_template("portfolio.html", data=data, slug=slug)


if __name__ == "__main__":
    app.run(debug=True)