import os
from datetime import datetime

from flask import Flask, render_template, request, redirect, flash
import mysql.connector
from pymongo import MongoClient

app = Flask(__name__)
app.secret_key = "cs306-group48"  # needed for flash messages


# -----------------------------------------------------
# MySQL connection
# The password is read from the MYSQL_PASSWORD environment variable
# so that no real password is written in the code (see README).
# -----------------------------------------------------
def get_mysql():
    return mysql.connector.connect(
        host="localhost",
        user="root",
        password=os.environ.get("MYSQL_PASSWORD", ""),
        database="gamevault"
    )


# -----------------------------------------------------
# MongoDB connection (same as Recitation 10)
# -----------------------------------------------------
client = MongoClient("mongodb://localhost:27017/")
mongo_db = client["gamevault"]
comments = mongo_db["comments"]


@app.route("/")
def home():
    return redirect("/games")


# =====================================================
# GAMES PAGE (MySQL) - Alp Pişkin
# =====================================================

STATUSES = ["Released", "Early Access", "Coming Soon"]


def get_publishers():
    conn = get_mysql()
    cursor = conn.cursor(dictionary=True)
    cursor.execute("SELECT PID, name FROM Publishers ORDER BY name")
    publishers = cursor.fetchall()
    cursor.close()
    conn.close()
    return publishers


def check_game_form(form):
    """Checks the game form. Returns the cleaned values and a list of errors."""
    errors = []
    game = {
        "PID": form.get("PID", "").strip(),
        "name": form.get("name", "").strip(),
        "price": form.get("price", "").strip(),
        "release_date": form.get("release_date", "").strip(),
        "description": form.get("description", "").strip(),
        "publish_status": form.get("publish_status", "").strip(),
    }

    if game["name"] == "":
        errors.append("Game name cannot be empty.")
    elif len(game["name"]) > 200:
        errors.append("Game name can be at most 200 characters.")

    if game["PID"] == "" or not game["PID"].isdigit():
        errors.append("Please select a publisher.")

    try:
        price = float(game["price"])
        if price < 0:
            errors.append("Price cannot be negative.")
    except ValueError:
        errors.append("Price must be a number (for example 19.99).")

    if game["release_date"] != "":
        try:
            datetime.strptime(game["release_date"], "%Y-%m-%d")
        except ValueError:
            errors.append("Release date must be a valid date.")

    if game["publish_status"] not in STATUSES:
        errors.append("Please select a publish status.")

    # Empty optional fields are stored as NULL
    if game["release_date"] == "":
        game["release_date"] = None
    if game["description"] == "":
        game["description"] = None

    return game, errors


def show_games_page(form=None):
    """Lists the games. Search and filter values come from the URL."""
    search = request.args.get("search", "").strip()
    status = request.args.get("status", "").strip()
    publisher = request.args.get("publisher", "").strip()
    min_price = request.args.get("min_price", "").strip()
    max_price = request.args.get("max_price", "").strip()

    sql = """SELECT G.GID, G.name, G.price, G.release_date, G.publish_status,
                    P.name AS publisher
             FROM Games G, Publishers P
             WHERE G.PID = P.PID"""
    params = []

    if search != "":
        sql += " AND G.name LIKE %s"
        params.append("%" + search + "%")
    if status != "":
        sql += " AND G.publish_status = %s"
        params.append(status)
    if publisher != "":
        sql += " AND G.PID = %s"
        params.append(publisher)
    if min_price != "":
        try:
            value = float(min_price)
            sql += " AND G.price >= %s"
            params.append(value)
        except ValueError:
            flash("Minimum price must be a number.", "error")
    if max_price != "":
        try:
            value = float(max_price)
            sql += " AND G.price <= %s"
            params.append(value)
        except ValueError:
            flash("Maximum price must be a number.", "error")

    sql += " ORDER BY G.GID"

    games = []
    publishers = []
    try:
        conn = get_mysql()
        cursor = conn.cursor(dictionary=True)
        cursor.execute(sql, params)
        games = cursor.fetchall()
        cursor.close()
        conn.close()
        publishers = get_publishers()
    except mysql.connector.Error as err:
        flash("Could not read from MySQL: " + err.msg, "error")

    return render_template("games.html", games=games, publishers=publishers,
                           statuses=STATUSES, form=form or {},
                           search=search, status=status, publisher=publisher,
                           min_price=min_price, max_price=max_price)


# READ: list, search and filter games
@app.route("/games")
def games():
    return show_games_page()


# CREATE: add a new game
@app.route("/games/add", methods=["POST"])
def add_game():
    gid = request.form.get("GID", "").strip()
    game, errors = check_game_form(request.form)

    if gid == "" or not gid.isdigit() or int(gid) == 0:
        errors.insert(0, "Game ID must be a positive whole number.")

    if errors:
        for e in errors:
            flash(e, "error")
        return show_games_page(form=request.form)

    try:
        conn = get_mysql()
        cursor = conn.cursor()
        cursor.execute(
            """INSERT INTO Games (GID, PID, name, price, release_date, description, publish_status)
               VALUES (%s, %s, %s, %s, %s, %s, %s)""",
            (gid, game["PID"], game["name"], game["price"],
             game["release_date"], game["description"], game["publish_status"])
        )
        conn.commit()
        cursor.close()
        conn.close()
    except mysql.connector.IntegrityError as err:
        if err.errno == 1062:
            flash("A game with ID " + gid + " already exists. Please use another ID.", "error")
        elif err.errno == 1452:
            flash("The selected publisher does not exist.", "error")
        else:
            flash("Could not add the game: " + err.msg, "error")
        return show_games_page(form=request.form)
    except mysql.connector.Error as err:
        flash("Could not add the game: " + err.msg, "error")
        return show_games_page(form=request.form)

    flash("Game '" + game["name"] + "' was added.", "success")
    return redirect("/games")


# UPDATE: show the edit form
@app.route("/games/edit/<int:gid>")
def edit_game(gid):
    try:
        conn = get_mysql()
        cursor = conn.cursor(dictionary=True)
        cursor.execute("SELECT * FROM Games WHERE GID = %s", (gid,))
        game = cursor.fetchone()
        cursor.close()
        conn.close()
        publishers = get_publishers()
    except mysql.connector.Error as err:
        flash("Could not read from MySQL: " + err.msg, "error")
        return redirect("/games")

    if game is None:
        flash("Game " + str(gid) + " was not found.", "error")
        return redirect("/games")

    return render_template("game_edit.html", game=game,
                           publishers=publishers, statuses=STATUSES)


# UPDATE: save the changes
@app.route("/games/edit/<int:gid>", methods=["POST"])
def update_game(gid):
    game, errors = check_game_form(request.form)

    if errors:
        for e in errors:
            flash(e, "error")
        return redirect("/games/edit/" + str(gid))

    try:
        conn = get_mysql()
        cursor = conn.cursor()
        cursor.execute(
            """UPDATE Games
               SET PID = %s, name = %s, price = %s, release_date = %s,
                   description = %s, publish_status = %s
               WHERE GID = %s""",
            (game["PID"], game["name"], game["price"], game["release_date"],
             game["description"], game["publish_status"], gid)
        )
        conn.commit()
        cursor.close()
        conn.close()
    except mysql.connector.Error as err:
        flash("Could not update the game: " + err.msg, "error")
        return redirect("/games/edit/" + str(gid))

    flash("Game " + str(gid) + " was updated.", "success")
    return redirect("/games")


# DELETE: remove a game
@app.route("/games/delete/<int:gid>", methods=["POST"])
def delete_game(gid):
    try:
        conn = get_mysql()
        cursor = conn.cursor()
        cursor.execute("DELETE FROM Games WHERE GID = %s", (gid,))
        deleted = cursor.rowcount
        conn.commit()
        cursor.close()
        conn.close()
    except mysql.connector.IntegrityError as err:
        if err.errno == 1451:
            flash("Game " + str(gid) + " cannot be deleted because other records "
                  "(for example purchases or reviews) refer to it.", "error")
        else:
            flash("Could not delete the game: " + err.msg, "error")
        return redirect("/games")
    except mysql.connector.Error as err:
        flash("Could not delete the game: " + err.msg, "error")
        return redirect("/games")

    if deleted == 0:
        flash("Game " + str(gid) + " was not found.", "error")
    else:
        flash("Game " + str(gid) + " was deleted.", "success")
    return redirect("/games")


# =====================================================
# COMMUNITIES PAGE (MySQL) - write your name here
# Add the Create, Read, Update and Delete routes for this page below.
# =====================================================

@app.route("/communities")
def communities():
    return render_template("communities.html")


# =====================================================
# COMMENTS PAGE (MongoDB) - write your name here
# Use the "comments" collection defined at the top of this file.
# Add the Create, Read, Update and Delete routes for this page below.
# =====================================================

@app.route("/comments")
def comments_page():
    return render_template("comments.html")


if __name__ == "__main__":
    app.run(host="127.0.0.1", port=5000)
