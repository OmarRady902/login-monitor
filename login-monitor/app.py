
import os, time
from flask import Flask, request, render_template_string
import psycopg2

app = Flask(__name__)

def get_conn():
    return psycopg2.connect(
        host=os.environ.get("DB_HOST", "db"),
        dbname=os.environ.get("DB_NAME", "loginmonitor"),
        user=os.environ.get("DB_USER", "postgres"),
        password=os.environ.get("DB_PASSWORD", "postgres"),
    )

def init_db():
    conn = None
    for _ in range(20):
        try:
            conn = get_conn()
            break
        except Exception:
            time.sleep(2)
    cur = conn.cursor()
    cur.execute("""CREATE TABLE IF NOT EXISTS attempts (
        id SERIAL PRIMARY KEY,
        username TEXT,
        success BOOLEAN,
        at TIMESTAMP DEFAULT NOW())""")
    conn.commit(); conn.close()

LOGIN = """
<h2>Login</h2>
<form method="post">
  <input name="username" placeholder="username" required>
  <input name="password" type="password" placeholder="password">
  <button>Login</button>
</form>
<p>{{ msg }}</p>
<a href="/admin">Admin</a>
"""

ADMIN = """
<h2>Suspicious accounts (5 failures in a row)</h2>
<ul>{% for u in flagged %}<li>{{ u }}</li>{% else %}<li>none</li>{% endfor %}</ul>
<h2>All attempts</h2>
<table border="1">
{% for r in rows %}<tr><td>{{ r[0] }}</td><td>{{ 'OK' if r[1] else 'FAILED' }}</td><td>{{ r[2] }}</td></tr>{% endfor %}
</table>
"""

@app.route("/", methods=["GET", "POST"])
def login():
    msg = ""
    if request.method == "POST":
        u = request.form["username"]
        p = request.form["password"]
        ok = (u == "demo" and p == "demo123")
        conn = get_conn(); cur = conn.cursor()
        cur.execute("INSERT INTO attempts (username, success) VALUES (%s, %s)", (u, ok))
        conn.commit(); conn.close()
        msg = "Welcome!" if ok else "Wrong username or password"
    return render_template_string(LOGIN, msg=msg)

@app.route("/admin")
def admin():
    conn = get_conn(); cur = conn.cursor()
    cur.execute("""SELECT username FROM (
        SELECT username, success,
               ROW_NUMBER() OVER (PARTITION BY username ORDER BY id DESC) rn
        FROM attempts) t
        WHERE rn <= 5
        GROUP BY username
        HAVING COUNT(*) = 5 AND BOOL_OR(success) = false""")
    flagged = [r[0] for r in cur.fetchall()]
    cur.execute("SELECT username, success, at FROM attempts ORDER BY id DESC LIMIT 50")
    rows = cur.fetchall(); conn.close()
    return render_template_string(ADMIN, flagged=flagged, rows=rows)

init_db()
if __name__ == "__main__":
    app.run(host="0.0.0.0", port=8000)
