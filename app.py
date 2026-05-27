from flask import Flask, render_template, request, redirect, session
import sqlite3
from datetime import datetime

app = Flask(__name__)
app.secret_key = "library_secret_key"

ADMIN_USERNAME = "admin"
ADMIN_PASSWORD = "admin123"

def create_tables():
    conn = sqlite3.connect("library.db")
    cur = conn.cursor()

    cur.execute("""
        CREATE TABLE IF NOT EXISTS books (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            title TEXT NOT NULL,
            author TEXT NOT NULL,
            category TEXT NOT NULL,
            quantity INTEGER NOT NULL
        )
    """)

    cur.execute("""
        CREATE TABLE IF NOT EXISTS issued_books (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            book_id INTEGER NOT NULL,
            student_name TEXT NOT NULL,
            issue_date TEXT NOT NULL
        )
    """)

    conn.commit()
    conn.close()

@app.route("/", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        username = request.form["username"]
        password = request.form["password"]

        if username == ADMIN_USERNAME and password == ADMIN_PASSWORD:
            session["admin"] = username
            return redirect("/dashboard")
        else:
            return render_template("login.html", error="Invalid username or password")

    return render_template("login.html")

@app.route("/dashboard")
def dashboard():

    conn = sqlite3.connect("library.db")
    cur = conn.cursor()

    cur.execute("SELECT * FROM books")
    books = cur.fetchall()

    total_books = len(books)

    available_books = 0

    for book in books:
        available_books += book[4]

    cur.execute("SELECT COUNT(*) FROM issued_books")
    issued_books = cur.fetchone()[0]

    current_date = datetime.now().strftime("%d %B %Y, %A")

    conn.close()

    return render_template(
        "dashboard.html",
        books=books,
        total_books=total_books,
        available_books=available_books,
        issued_books=issued_books,
        current_date=current_date
    )

@app.route("/add", methods=["GET", "POST"])
def add_book():
    if "admin" not in session:
        return redirect("/")

    if request.method == "POST":
        title = request.form["title"]
        author = request.form["author"]
        category = request.form["category"]
        quantity = request.form["quantity"]

        conn = sqlite3.connect("library.db")
        cur = conn.cursor()

        cur.execute("""
            INSERT INTO books (title, author, category, quantity)
            VALUES (?, ?, ?, ?)
        """, (title, author, category, quantity))

        conn.commit()
        conn.close()

        return redirect("/dashboard")

    return render_template("add_book.html")

@app.route("/edit/<int:id>", methods=["GET", "POST"])
def edit_book(id):
    if "admin" not in session:
        return redirect("/")

    conn = sqlite3.connect("library.db")
    cur = conn.cursor()

    if request.method == "POST":
        title = request.form["title"]
        author = request.form["author"]
        category = request.form["category"]
        quantity = request.form["quantity"]

        cur.execute("""
            UPDATE books
            SET title=?, author=?, category=?, quantity=?
            WHERE id=?
        """, (title, author, category, quantity, id))

        conn.commit()
        conn.close()

        return redirect("/dashboard")

    cur.execute("SELECT * FROM books WHERE id=?", (id,))
    book = cur.fetchone()
    conn.close()

    return render_template("edit_book.html", book=book)

@app.route("/delete/<int:id>")
def delete_book(id):
    if "admin" not in session:
        return redirect("/")

    conn = sqlite3.connect("library.db")
    cur = conn.cursor()

    cur.execute("DELETE FROM books WHERE id=?", (id,))
    conn.commit()
    conn.close()

    return redirect("/dashboard")

@app.route("/issue/<int:id>", methods=["GET", "POST"])
def issue_book(id):
    if "admin" not in session:
        return redirect("/")

    conn = sqlite3.connect("library.db")
    cur = conn.cursor()

    if request.method == "POST":
        student_name = request.form["customer_name"]
        issue_date = request.form["issue_date"]

        cur.execute("SELECT quantity FROM books WHERE id=?", (id,))
        book = cur.fetchone()

        if book and book[0] > 0:
            cur.execute("""
                INSERT INTO issued_books (book_id, student_name, issue_date)
                VALUES (?, ?, ?)
            """, (id, student_name, issue_date))

            cur.execute("UPDATE books SET quantity = quantity - 1 WHERE id=?", (id,))
            conn.commit()

        conn.close()
        return redirect("/dashboard")

    cur.execute("SELECT * FROM books WHERE id=?", (id,))
    book = cur.fetchone()
    conn.close()

    return render_template("issue_book.html", book=book)

@app.route("/return/<int:id>")
def return_book(id):
    if "admin" not in session:
        return redirect("/")

    conn = sqlite3.connect("library.db")
    cur = conn.cursor()

    cur.execute("UPDATE books SET quantity = quantity + 1 WHERE id=?", (id,))
    cur.execute("DELETE FROM issued_books WHERE book_id=? LIMIT 1", (id,))

    conn.commit()
    conn.close()

    return redirect("/dashboard")

@app.route("/logout")
def logout():
    session.clear()
    return redirect("/")

if __name__ == "__main__":
    create_tables()
    app.run(debug=True)