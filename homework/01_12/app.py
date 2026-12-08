import hashlib
import os
import sqlite3

from flask import (
    Flask,
    flash,
    redirect,
    render_template,
    request,
    session,
    url_for,
)

BASE_DIR = os.path.abspath(os.path.dirname(__file__))
DB_PATH = os.path.join(BASE_DIR, "movies.db")

app = Flask(__name__)
app.secret_key = "my-secret-key-for-movies-app"


def hash_password(password):
    return hashlib.sha256(password.encode("utf-8")).hexdigest()


def lower_text(value):
    """Приведение к нижнему регистру для поиска и сортировки.

    Встроенная функция SQLite LOWER() работает только с латиницей,
    поэтому кириллица остаётся без изменений. Свой python-функционал
    регистрируется в БД и корректно понижает регистр для любых языков.
    """
    if isinstance(value, str):
        return value.casefold()
    return value


def get_db():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    conn.create_function("lower_text", 1, lower_text, deterministic=True)
    return conn


def init_db():
    conn = get_db()
    conn.executescript(
        """
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            username TEXT NOT NULL UNIQUE,
            password_hash TEXT NOT NULL
        );

        CREATE TABLE IF NOT EXISTS directors (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL UNIQUE,
            country TEXT NOT NULL DEFAULT 'Не указана'
        );

        CREATE TABLE IF NOT EXISTS movies (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            title TEXT NOT NULL,
            genre TEXT NOT NULL,
            year INTEGER NOT NULL,
            description TEXT NOT NULL,
            director_id INTEGER,
            user_id INTEGER NOT NULL,
            FOREIGN KEY (director_id) REFERENCES directors(id) ON DELETE SET NULL,
            FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
        );
        """
    )

    directors_count = conn.execute("SELECT COUNT(*) FROM directors").fetchone()[0]
    if directors_count == 0:
        conn.executemany(
            "INSERT INTO directors (name, country) VALUES (?, ?)",
            [
                ("Кристофер Нолан", "Великобритания / США"),
                ("Фрэнк Дарабонт", "США"),
                ("Дени Вильнёв", "Канада"),
                ("Квентин Тарантино", "США"),
                ("Хаяо Миядзаки", "Япония"),
            ],
        )

    users_count = conn.execute("SELECT COUNT(*) FROM users").fetchone()[0]
    if users_count == 0:
        cursor = conn.execute(
            "INSERT INTO users (username, password_hash) VALUES (?, ?)",
            ("demo", hash_password("demo123")),
        )
        demo_user_id = cursor.lastrowid

        nolan = conn.execute(
            "SELECT id FROM directors WHERE name = ?", ("Кристофер Нолан",)
        ).fetchone()
        darabont = conn.execute(
            "SELECT id FROM directors WHERE name = ?", ("Фрэнк Дарабонт",)
        ).fetchone()

        nolan_id = nolan["id"] if nolan else None
        darabont_id = darabont["id"] if darabont else None

        conn.executemany(
            """
            INSERT INTO movies (title, genre, year, description, director_id, user_id)
            VALUES (?, ?, ?, ?, ?, ?)
            """,
            [
                (
                    "Интерстеллар",
                    "Фантастика",
                    2014,
                    "Команда исследователей отправляется сквозь червоточину в поисках нового дома для человечества.",
                    nolan_id,
                    demo_user_id,
                ),
                (
                    "Начало",
                    "Фантастический боевик",
                    2010,
                    "Профессиональные воры внедряют идею в подсознание человека через мир сновидений.",
                    nolan_id,
                    demo_user_id,
                ),
                (
                    "Зелёная миля",
                    "Драма",
                    1999,
                    "История надзирателя блока смертников и необычного заключённого с даром исцеления.",
                    darabont_id,
                    demo_user_id,
                ),
            ],
        )

    conn.commit()
    conn.close()


@app.route("/register", methods=["GET", "POST"])
def register():
    if "user_id" in session:
        return redirect(url_for("index"))

    if request.method == "POST":
        username = request.form.get("username", "").strip()
        password = request.form.get("password", "")
        confirm_password = request.form.get("confirm_password", "")

        errors = []
        if not username:
            errors.append("Введите имя пользователя.")
        elif len(username) < 3 or len(username) > 50:
            errors.append("Имя пользователя должно содержать от 3 до 50 символов.")

        if not password:
            errors.append("Введите пароль.")
        elif len(password) < 4:
            errors.append("Пароль должен содержать минимум 4 символа.")

        if password != confirm_password:
            errors.append("Пароли не совпадают.")

        if errors:
            return render_template("register.html", errors=errors, username=username)

        conn = get_db()
        try:
            cursor = conn.execute(
                "INSERT INTO users (username, password_hash) VALUES (?, ?)",
                (username, hash_password(password)),
            )
            conn.commit()
            user_id = cursor.lastrowid
        except sqlite3.IntegrityError:
            conn.close()
            errors.append("Пользователь с таким именем уже существует.")
            return render_template("register.html", errors=errors, username=username)
        except sqlite3.Error:
            conn.close()
            errors.append("Ошибка базы данных при регистрации.")
            return render_template("register.html", errors=errors, username=username)
        conn.close()

        session.clear()
        session["user_id"] = user_id
        session["username"] = username
        flash("Регистрация прошла успешно!", "success")
        return redirect(url_for("index"))

    return render_template("register.html")


@app.route("/login", methods=["GET", "POST"])
def login():
    if "user_id" in session:
        return redirect(url_for("index"))

    if request.method == "POST":
        username = request.form.get("username", "").strip()
        password = request.form.get("password", "")

        errors = []
        if not username or not password:
            errors.append("Введите имя пользователя и пароль.")
            return render_template("login.html", errors=errors, username=username)

        conn = get_db()
        user = conn.execute(
            "SELECT id, username, password_hash FROM users WHERE username = ?",
            (username,),
        ).fetchone()
        conn.close()

        if user is None or user["password_hash"] != hash_password(password):
            errors.append("Неверное имя пользователя или пароль.")
            return render_template("login.html", errors=errors, username=username)

        session.clear()
        session["user_id"] = user["id"]
        session["username"] = user["username"]
        flash(f"Добро пожаловать, {user['username']}!", "success")
        return redirect(url_for("index"))

    return render_template("login.html")


@app.route("/logout", methods=["POST"])
def logout():
    session.clear()
    flash("Вы вышли из аккаунта.", "info")
    return redirect(url_for("login"))


@app.route("/")
def index():
    if "user_id" not in session:
        return redirect(url_for("login"))

    user_id = session["user_id"]
    search = request.args.get("q", "").strip()
    genre_filter = request.args.get("genre", "").strip()
    year_filter = request.args.get("year", "").strip()
    sort = request.args.get("sort", "id_desc").strip()

    if year_filter.isdigit():
        year_value = int(year_filter)
    else:
        year_value = None

    sort_options = {
        "id_desc": "movies.id DESC",
        "id_asc": "movies.id ASC",
        "title_asc": "lower_text(movies.title) ASC",
        "title_desc": "lower_text(movies.title) DESC",
        "year_desc": "movies.year DESC, lower_text(movies.title) ASC",
        "year_asc": "movies.year ASC, lower_text(movies.title) ASC",
    }
    if sort not in sort_options:
        sort = "id_desc"
    order_by = sort_options[sort]

    query = """
        SELECT
            movies.id,
            movies.title,
            movies.genre,
            movies.year,
            movies.description,
            movies.director_id,
            directors.name AS director_name,
            directors.country AS director_country
        FROM movies
        LEFT JOIN directors ON movies.director_id = directors.id
        WHERE movies.user_id = ?
    """
    params = [user_id]

    if search:
        query += (
            " AND (lower_text(movies.title) LIKE ?"
            " OR lower_text(movies.description) LIKE ?)"
        )
        pattern = f"%{search.casefold()}%"
        params.append(pattern)
        params.append(pattern)

    if genre_filter:
        query += " AND movies.genre = ?"
        params.append(genre_filter)

    if year_value:
        query += " AND movies.year = ?"
        params.append(year_value)

    query += f" ORDER BY {order_by}"

    conn = get_db()
    movies = conn.execute(query, params).fetchall()
    genre_rows = conn.execute(
        "SELECT DISTINCT genre FROM movies WHERE user_id = ? ORDER BY genre ASC",
        (user_id,),
    ).fetchall()
    conn.close()

    genres = [row["genre"] for row in genre_rows]

    return render_template(
        "index.html",
        movies=movies,
        genres=genres,
        search=search,
        genre_filter=genre_filter,
        sort=sort,
        year_filter=year_filter,
    )


@app.route("/movie/<int:movie_id>")
def movie_detail(movie_id):
    if "user_id" not in session:
        return redirect(url_for("login"))

    conn = get_db()
    movie = conn.execute(
        """
        SELECT
            movies.id,
            movies.title,
            movies.genre,
            movies.year,
            movies.description,
            movies.director_id,
            movies.user_id,
            directors.name AS director_name,
            directors.country AS director_country
        FROM movies
        LEFT JOIN directors ON movies.director_id = directors.id
        WHERE movies.id = ?
        """,
        (movie_id,),
    ).fetchone()
    conn.close()

    if movie is None:
        return render_template("404.html", message="Фильм не найден или нет доступа."), 404
    elif movie["user_id"] != session["user_id"]:
        return render_template("404.html", heading="Доступ запрещён", message="Этот фильм принадлежит другому пользователю."), 403
    return render_template("detail.html", movie=movie)


@app.route("/add", methods=["GET", "POST"])
def add_movie():
    if "user_id" not in session:
        return redirect(url_for("login"))

    conn = get_db()
    directors = conn.execute(
        "SELECT id, name, country FROM directors ORDER BY name ASC"
    ).fetchall()
    valid_director_ids = [d["id"] for d in directors]

    if request.method == "POST":
        title = request.form.get("title", "").strip()
        genre = request.form.get("genre", "").strip()
        year_raw = request.form.get("year", "").strip()
        description = request.form.get("description", "").strip()
        director_id_raw = request.form.get("director_id", "").strip()

        errors = []
        year_value = None
        director_id_value = None

        if not title:
            errors.append("Название фильма обязательно.")
        if not genre:
            errors.append("Жанр обязателен.")
        if not year_raw:
            errors.append("Год выхода обязателен.")
        else:
            try:
                year_value = int(year_raw)
                if year_value < 1888 or year_value > 2100:
                    errors.append("Год выхода должен быть от 1888 до 2100.")
            except ValueError:
                errors.append("Год выхода должен быть целым числом.")
        if not description:
            errors.append("Описание обязательно.")

        if director_id_raw:
            try:
                director_id_value = int(director_id_raw)
                if director_id_value not in valid_director_ids:
                    errors.append("Выбранный режиссёр не найден.")
            except ValueError:
                errors.append("Некорректный режиссёр.")

        form_data = {
            "title": title,
            "genre": genre,
            "year": year_raw,
            "description": description,
            "director_id": director_id_raw,
        }

        if errors:
            conn.close()
            return render_template(
                "add.html",
                errors=errors,
                form_data=form_data,
                directors=directors,
            )

        try:
            conn.execute(
                """
                INSERT INTO movies (title, genre, year, description, director_id, user_id)
                VALUES (?, ?, ?, ?, ?, ?)
                """,
                (
                    title,
                    genre,
                    year_value,
                    description,
                    director_id_value,
                    session["user_id"],
                ),
            )
            conn.commit()
        except sqlite3.Error:
            conn.close()
            errors.append("Не удалось сохранить фильм в базу данных.")
            return render_template(
                "add.html",
                errors=errors,
                form_data=form_data,
                directors=directors,
            )

        conn.close()
        flash("Фильм успешно добавлен!", "success")
        return redirect(url_for("index"))

    conn.close()
    return render_template("add.html", form_data={}, directors=directors)


@app.route("/movie/<int:movie_id>/edit", methods=["GET", "POST"])
def edit_movie(movie_id):
    if "user_id" not in session:
        return redirect(url_for("login"))

    conn = get_db()
    movie = conn.execute(
        "SELECT * FROM movies WHERE id = ?",
        (movie_id,),
    ).fetchone()

    if movie is None:
        conn.close()
        return render_template("404.html", message="Фильм не найден или нет доступа."), 404
    elif movie["user_id"] != session["user_id"]:
        conn.close()
        return render_template("404.html", heading="Доступ запрещён", message="Редактировать можно только свои фильмы."), 403

    directors = conn.execute(
        "SELECT id, name, country FROM directors ORDER BY name ASC"
    ).fetchall()
    valid_director_ids = [d["id"] for d in directors]

    if request.method == "POST":
        title = request.form.get("title", "").strip()
        genre = request.form.get("genre", "").strip()
        year_raw = request.form.get("year", "").strip()
        description = request.form.get("description", "").strip()
        director_id_raw = request.form.get("director_id", "").strip()

        errors = []
        year_value = None
        director_id_value = None

        if not title:
            errors.append("Название фильма обязательно.")
        if not genre:
            errors.append("Жанр обязателен.")
        if not year_raw:
            errors.append("Год выхода обязателен.")
        else:
            try:
                year_value = int(year_raw)
                if year_value < 1888 or year_value > 2100:
                    errors.append("Год выхода должен быть от 1888 до 2100.")
            except ValueError:
                errors.append("Год выхода должен быть целым числом.")
        if not description:
            errors.append("Описание обязательно.")

        if director_id_raw:
            try:
                director_id_value = int(director_id_raw)
                if director_id_value not in valid_director_ids:
                    errors.append("Выбранный режиссёр не найден.")
            except ValueError:
                errors.append("Некорректный режиссёр.")

        form_data = {
            "title": title,
            "genre": genre,
            "year": year_raw,
            "description": description,
            "director_id": director_id_raw,
        }

        if errors:
            conn.close()
            return render_template(
                "edit.html",
                movie_id=movie_id,
                errors=errors,
                form_data=form_data,
                directors=directors,
            )

        try:
            conn.execute(
                """
                UPDATE movies
                SET title = ?, genre = ?, year = ?, description = ?, director_id = ?
                WHERE id = ? AND user_id = ?
                """,
                (
                    title,
                    genre,
                    year_value,
                    description,
                    director_id_value,
                    movie_id,
                    session["user_id"],
                ),
            )
            conn.commit()
        except sqlite3.Error:
            conn.close()
            errors.append("Не удалось обновить фильм в базе данных.")
            return render_template(
                "edit.html",
                movie_id=movie_id,
                errors=errors,
                form_data=form_data,
                directors=directors,
            )

        conn.close()
        flash("Изменения сохранены!", "success")
        return redirect(url_for("movie_detail", movie_id=movie_id))

    conn.close()
    form_data = {
        "title": movie["title"],
        "genre": movie["genre"],
        "year": str(movie["year"]),
        "description": movie["description"],
        "director_id": str(movie["director_id"]) if movie["director_id"] is not None else "",
    }
    return render_template(
        "edit.html",
        movie_id=movie_id,
        form_data=form_data,
        directors=directors,
    )


@app.route("/movie/<int:movie_id>/delete", methods=["POST"])
def delete_movie(movie_id):
    if "user_id" not in session:
        return redirect(url_for("login"))

    conn = get_db()
    movie = conn.execute(
        "SELECT id, user_id FROM movies WHERE id = ?",
        (movie_id,),
    ).fetchone()

    if movie is None:
        conn.close()
        return render_template("404.html", message="Фильм не найден или нет доступа."), 404
    elif movie["user_id"] != session["user_id"]:
        conn.close()
        return render_template("404.html", heading="Доступ запрещён", message="Удалять можно только свои фильмы."), 403

    try:
        conn.execute(
            "DELETE FROM movies WHERE id = ?",
            (movie_id,),
        )
        conn.commit()
        flash("Фильм удалён.", "info")
    except sqlite3.Error:
        flash("Ошибка при удалении фильма.", "error")

    conn.close()
    return redirect(url_for("index"))


@app.route("/directors", methods=["GET", "POST"])
def directors_page():
    if "user_id" not in session:
        return redirect(url_for("login"))

    conn = get_db()
    errors = []
    name = ""
    country = ""

    if request.method == "POST":
        name = request.form.get("name", "").strip()
        country = request.form.get("country", "").strip()

        if not name:
            errors.append("Имя режиссёра обязательно.")
        if not country:
            country = "Не указана"

        if not errors:
            try:
                conn.execute(
                    "INSERT INTO directors (name, country) VALUES (?, ?)",
                    (name, country),
                )
                conn.commit()
                conn.close()
                flash("Режиссёр добавлен!", "success")
                return redirect(url_for("directors_page"))
            except sqlite3.IntegrityError:
                errors.append("Такой режиссёр уже есть в базе данных.")
            except sqlite3.Error:
                errors.append("Ошибка базы данных при добавлении режиссёра.")

    directors = conn.execute(
        """
        SELECT
            directors.id,
            directors.name,
            directors.country,
            COUNT(movies.id) AS movie_count
        FROM directors
        LEFT JOIN movies
            ON movies.director_id = directors.id
            AND movies.user_id = ?
        GROUP BY directors.id
        ORDER BY directors.name ASC
        """,
        (session["user_id"],),
    ).fetchall()
    conn.close()

    return render_template(
        "directors.html",
        directors=directors,
        errors=errors,
        name=name,
        country=country,
    )


@app.errorhandler(404)
def page_not_found(error):
    return render_template("404.html", message="Запрошенная страница не найдена."), 404


@app.errorhandler(405)
def method_not_allowed(error):
    return (
        render_template(
            "404.html",
            heading="Метод не поддерживается",
            message="Метод запроса не поддерживается.",
        ),
        405,
    )


init_db()

if __name__ == "__main__":
    app.run(debug=True)
