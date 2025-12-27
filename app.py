from flask import Flask, render_template, request, redirect, session, send_file
import sqlite3, os
from werkzeug.security import generate_password_hash, check_password_hash
from cryptography.fernet import Fernet

app = Flask(__name__)
app.secret_key = "secret123"

UPLOAD_FOLDER = "uploads/encrypted"
os.makedirs(UPLOAD_FOLDER, exist_ok=True)

key = open("secret.key", "rb").read()
cipher = Fernet(key)

@app.route("/register", methods=["GET","POST"])
def register():
    if request.method == "POST":
        username = request.form["username"]
        password = generate_password_hash(request.form["password"])

        conn = sqlite3.connect("database.db")
        cur = conn.cursor()
        cur.execute("INSERT INTO users (username,password) VALUES (?,?)",
                    (username,password))
        conn.commit()
        conn.close()

        return redirect("/login")
    return render_template("register.html")

@app.route("/login", methods=["GET","POST"])
def login():
    if request.method == "POST":
        username = request.form["username"]
        password = request.form["password"]

        conn = sqlite3.connect("database.db")
        cur = conn.cursor()
        cur.execute("SELECT * FROM users WHERE username=?", (username,))
        user = cur.fetchone()
        conn.close()

        if user and check_password_hash(user[2], password):
            session["user_id"] = user[0]
            return redirect("/dashboard")
    return render_template("login.html")

@app.route("/dashboard", methods=["GET","POST"])
def dashboard():
    if "user_id" not in session:
        return redirect("/login")

    if request.method == "POST":
        file = request.files["file"]
        data = file.read()
        encrypted = cipher.encrypt(data)

        path = os.path.join(UPLOAD_FOLDER, file.filename)
        with open(path, "wb") as f:
            f.write(encrypted)

        conn = sqlite3.connect("database.db")
        cur = conn.cursor()
        cur.execute("INSERT INTO files (filename,owner,path) VALUES (?,?,?)",
                    (file.filename, session["user_id"], path))
        conn.commit()
        conn.close()

    conn = sqlite3.connect("database.db")
    cur = conn.cursor()
    cur.execute("SELECT id,filename FROM files WHERE owner=?", (session["user_id"],))
    files = cur.fetchall()
    conn.close()

    return render_template("dashboard.html", files=files)

@app.route("/download/<int:file_id>")
def download(file_id):
    conn = sqlite3.connect("database.db")
    cur = conn.cursor()
    cur.execute("SELECT filename,path FROM files WHERE id=? AND owner=?",
                (file_id, session["user_id"]))
    file = cur.fetchone()
    conn.close()

    if file:
        with open(file[1], "rb") as f:
            decrypted = cipher.decrypt(f.read())

        temp_path = "temp_" + file[0]
        with open(temp_path, "wb") as f:
            f.write(decrypted)

        return send_file(temp_path, as_attachment=True)

    return "Access Denied"

if __name__ == "__main__":
    app.run(debug=True)


