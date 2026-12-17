import os, sqlite3
from flask import Flask, request, redirect, render_template_string, g

app = Flask(__name__)
DB = os.path.join(os.path.dirname(os.path.abspath(__file__)), "students.db")

def db():
    if "db" not in g:
        g.db = sqlite3.connect(DB)
        g.db.row_factory = sqlite3.Row
        g.db.execute("CREATE TABLE IF NOT EXISTS students (id INTEGER PRIMARY KEY, roll TEXT UNIQUE NOT NULL, "
                     "name TEXT NOT NULL, email TEXT, dept TEXT, semester INTEGER, gpa REAL)")
    return g.db

@app.teardown_appcontext
def close_db(_):
    d = g.pop("db", None)
    if d: d.close()

@app.route("/")
def index():
    q, eid = request.args.get("q", ""), request.args.get("edit")
    rows = db().execute("SELECT * FROM students WHERE name LIKE ? OR roll LIKE ? OR dept LIKE ? ORDER BY roll", [f"%{q}%"] * 3).fetchall()
    s = db().execute("SELECT * FROM students WHERE id=?", [eid]).fetchone() if eid else None
    return render_template_string(PAGE, rows=rows, q=q, s=s, error=request.args.get("error"))

@app.post("/save")
def save():
    f = request.form
    v = [f["roll"].strip(), f["name"].strip(), f["email"], f["dept"], f["semester"], f["gpa"] or None]
    try:
        if f.get("id"):
            db().execute("UPDATE students SET roll=?,name=?,email=?,dept=?,semester=?,gpa=? WHERE id=?", v + [f["id"]])
        else:
            db().execute("INSERT INTO students (roll,name,email,dept,semester,gpa) VALUES (?,?,?,?,?,?)", v)
        db().commit()
    except sqlite3.IntegrityError:
        return redirect("/?error=That roll number already exists")
    return redirect("/")

@app.post("/delete/<int:sid>")
def delete(sid):
    db().execute("DELETE FROM students WHERE id=?", [sid]); db().commit()
    return redirect("/")

PAGE = """<!doctype html><html><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>Student Records</title>
<style>
body{font:16px system-ui,sans-serif;max-width:960px;margin:30px auto;padding:0 16px;color:#1d2433;background:#f5f6f8}
h1{margin:0 0 16px}form.f{display:grid;grid-template-columns:repeat(auto-fit,minmax(170px,1fr));gap:10px;background:#fff;padding:16px;border:1px solid #d9dde5;border-radius:8px}
input{padding:8px;border:1px solid #c5cad4;border-radius:6px;font:inherit}button{padding:8px 14px;border:0;border-radius:6px;background:#1f4e9e;color:#fff;font:inherit;cursor:pointer}
table{width:100%;border-collapse:collapse;background:#fff;margin-top:16px}th,td{padding:10px;border-bottom:1px solid #e3e6ec;text-align:left}
.err{color:#b3342a}.row{display:flex;gap:8px;align-items:center}.row form{margin:0}.link{background:none;color:#b3342a;padding:0}
</style></head><body>
<h1>Student Records</h1>
{% if error %}<p class="err">{{ error }}</p>{% endif %}
<form class="f" method="post" action="/save">
  <input type="hidden" name="id" value="{{ s.id if s else '' }}">
  <input name="roll" placeholder="Roll no." required value="{{ s.roll if s else '' }}">
  <input name="name" placeholder="Full name" required value="{{ s.name if s else '' }}">
  <input name="email" type="email" placeholder="Email" value="{{ s.email if s else '' }}">
  <input name="dept" placeholder="Department" value="{{ s.dept if s else '' }}">
  <input name="semester" type="number" min="1" max="12" placeholder="Semester" value="{{ s.semester if s else '' }}">
  <input name="gpa" type="number" step="0.01" min="0" max="4" placeholder="GPA" value="{{ s.gpa if s and s.gpa is not none else '' }}">
  <button>{{ 'Save changes' if s else 'Add student' }}</button>
  {% if s %}<a href="/">Cancel</a>{% endif %}
</form>
<form method="get" style="margin-top:16px"><input name="q" value="{{ q }}" placeholder="Search name, roll or department"> <button>Search</button></form>
{% if rows %}<table><tr><th>Roll</th><th>Name</th><th>Dept</th><th>Sem</th><th>GPA</th><th>Email</th><th></th></tr>
{% for r in rows %}<tr><td>{{ r.roll }}</td><td>{{ r.name }}</td><td>{{ r.dept }}</td><td>{{ r.semester }}</td><td>{{ r.gpa if r.gpa is not none else '-' }}</td><td>{{ r.email }}</td>
<td class="row"><a href="/?edit={{ r.id }}">Edit</a>
<form method="post" action="/delete/{{ r.id }}" onsubmit="return confirm('Delete this student?')"><button class="link">Delete</button></form></td></tr>{% endfor %}</table>
{% else %}<p>No students found.</p>{% endif %}
</body></html>"""

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=int(os.environ.get("PORT", 5000)), debug=True)
