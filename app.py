
from flask import Flask, render_template, request, redirect
import sqlite3
import random
import string
import re

app = Flask(__name__)

# Create database and table automatically
def init_db():
    conn = sqlite3.connect("urls.db")
    cursor = conn.cursor()

    cursor.execute("""
    CREATE TABLE IF NOT EXISTS urls (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        original_url TEXT NOT NULL,
        short_code TEXT UNIQUE NOT NULL,
        clicks INTEGER DEFAULT 0
    )
    """)

    conn.commit()
    conn.close()


# Generate random short code
def generate_code():
    return ''.join(
        random.choices(
            string.ascii_letters + string.digits,
            k=6
        )
    )


@app.route('/', methods=['GET', 'POST'])
def home():

    short_url = None
    error = None

    if request.method == 'POST':

        original_url = request.form['url']
        alias = request.form.get('alias', '').strip()

        conn = sqlite3.connect("urls.db")
        cursor = conn.cursor()

        # User entered custom alias
        if alias:

            if not re.match(r'^[a-zA-Z0-9_-]+$', alias):
                conn.close()

                return render_template(
                    'index.html',
                    error='Alias can only contain letters, numbers, _ and -'
                )

            short_code = alias

            cursor.execute(
                "SELECT id FROM urls WHERE short_code=?",
                (short_code,)
            )

            existing = cursor.fetchone()

            if existing:
                conn.close()

                return render_template(
                    'index.html',
                    error='Alias already taken. Choose another one.'
                )

        else:
            # Generate random code
            short_code = generate_code()

            while True:

                cursor.execute(
                    "SELECT id FROM urls WHERE short_code=?",
                    (short_code,)
                )

                if not cursor.fetchone():
                    break

                short_code = generate_code()

        cursor.execute(
            "INSERT INTO urls (original_url, short_code) VALUES (?, ?)",
            (original_url, short_code)
        )

        conn.commit()
        conn.close()

        short_url = request.host_url + short_code

    return render_template(
        'index.html',
        short_url=short_url,
        error=error
    )


@app.route('/<short_code>')
def redirect_url(short_code):

    conn = sqlite3.connect("urls.db")
    cursor = conn.cursor()

    cursor.execute(
        "SELECT original_url, clicks FROM urls WHERE short_code=?",
        (short_code,)
    )

    result = cursor.fetchone()

    if result:

        original_url, clicks = result

        cursor.execute(
            "UPDATE urls SET clicks=? WHERE short_code=?",
            (clicks + 1, short_code)
        )

        conn.commit()
        conn.close()

        return redirect(original_url)

    conn.close()
    return "URL not found"


if __name__ == '__main__':
    init_db()
    app.run(debug=True)