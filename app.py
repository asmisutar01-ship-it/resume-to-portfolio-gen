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
        profile_img_file = request.files.get("profile_image")
        theme = request.form.get("theme", "dark")

        if file and file.filename:
            slug = str(uuid.uuid4())[:8]
            filepath = os.path.join(app.config["UPLOAD_FOLDER"], file.filename)
            file.save(filepath)

            text = extract_text(filepath)
            
            if profile_img_file and profile_img_file.filename:
                prof_filename = profile_img_file.filename
                prof_filepath = os.path.join(app.config["UPLOAD_FOLDER"], prof_filename)
                profile_img_file.save(prof_filepath)
                final_image = f"/static/uploads/{prof_filename}"
            else:
                final_image = extract_profile_image(filepath)

            from generator import generate_analytics
            
            data = parse_resume_data(text)
            data["settings"] = {
                "theme": theme,
                "font": "outfit",
                "show_projects": True,
                "show_skills": True,
                "show_jobs": True,
                "custom_bg": "#0f172a",
                "custom_text": "#f8fafc",
                "custom_accent": "#3b82f6"
            }
            data["image"] = final_image
            data["jobs"] = map_jobs(data.get("skills", []))
            data["review"] = score_resume(data)
            data["analytics"] = generate_analytics(data)

            # Persist to SQLite
            conn = sqlite3.connect(DB_PATH)
            conn.execute(
                "INSERT INTO portfolios (id, data) VALUES (?, ?)",
                (slug, json.dumps(data))
            )
            conn.commit()
            conn.close()

            return redirect(url_for("dashboard", slug=slug))

    return render_template("index.html")

@app.route("/dashboard/<slug>", methods=["GET", "POST"])
def dashboard(slug):
    conn = sqlite3.connect(DB_PATH)
    row = conn.execute("SELECT data, created_at FROM portfolios WHERE id = ?", (slug,)).fetchone()
    if not row:
        conn.close()
        return render_template("404.html"), 404
        
    data = json.loads(row[0])
    created_at = row[1]
    
    if request.method == "POST":
        if request.is_json:
            req_data = request.get_json()
            data["settings"]["theme"] = req_data.get("theme", data["settings"]["theme"])
            data["settings"]["font"] = req_data.get("font", data["settings"]["font"])
            data["settings"]["show_projects"] = req_data.get("show_projects", data["settings"]["show_projects"])
            data["settings"]["show_skills"] = req_data.get("show_skills", data["settings"]["show_skills"])
            data["settings"]["show_jobs"] = req_data.get("show_jobs", data["settings"]["show_jobs"])
            
            if data["settings"]["theme"] == "custom":
                data["settings"]["custom_bg"] = req_data.get("custom_bg", data["settings"].get("custom_bg", "#0f172a"))
                data["settings"]["custom_text"] = req_data.get("custom_text", data["settings"].get("custom_text", "#f8fafc"))
                data["settings"]["custom_accent"] = req_data.get("custom_accent", data["settings"].get("custom_accent", "#3b82f6"))
            
            conn.execute("UPDATE portfolios SET data = ? WHERE id = ?", (json.dumps(data), slug))
            conn.commit()
            conn.close()
            return {"status": "success"}
            
        data["settings"]["theme"] = request.form.get("theme", data["settings"]["theme"])
        data["settings"]["font"] = request.form.get("font", data["settings"]["font"])
        data["settings"]["show_projects"] = request.form.get("show_projects") == "on"
        data["settings"]["show_skills"] = request.form.get("show_skills") == "on"
        data["settings"]["show_jobs"] = request.form.get("show_jobs") == "on"
        
        conn.execute("UPDATE portfolios SET data = ? WHERE id = ?", (json.dumps(data), slug))
        conn.commit()
        conn.close()
        return redirect(url_for("dashboard", slug=slug))
        
    conn.close()
    return render_template("dashboard.html", data=data, slug=slug, created_at=created_at)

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