import os
import re
from datetime import datetime

from flask import Flask, render_template, request, redirect, flash
import mysql.connector
from pymongo import MongoClient
from comments_page import register_comments

app = Flask(__name__)
app.secret_key = os.environ.get("FLASK_SECRET_KEY") or os.urandom(32)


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
client = MongoClient("mongodb://localhost:27017/", serverSelectionTimeoutMS=3000)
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
# COMMUNITIES PAGE (MySQL) - Mervan Temel
# Tables: Communities, Users (creator), Joins (members),
#         Posts and Discusses (games talked about in a community)
# =====================================================

MAX_INT = 2147483647          # largest value of a MySQL INT column
SORTS = {
    "id": "C.CID",
    "name": "C.name, C.CID",
    "members": "members DESC, C.CID",
}


def read_rows(sql, params=()):
    """Runs a SELECT statement and returns the rows as dictionaries."""
    conn = get_mysql()
    try:
        cursor = conn.cursor(dictionary=True)
        cursor.execute(sql, params)
        rows = cursor.fetchall()
        cursor.close()
        return rows
    finally:
        conn.close()


def get_users():
    return read_rows("SELECT UID, nickname FROM Users ORDER BY nickname")


def get_games():
    return read_rows("SELECT GID, name FROM Games ORDER BY name")


def is_whole_number(value):
    """True if value is written only with the digits 0-9 and fits in an INT column."""
    return re.fullmatch(r"[0-9]{1,10}", value) is not None and int(value) <= MAX_INT


def is_id(value):
    """True if value is a valid id (1 or more)."""
    return is_whole_number(value) and int(value) > 0


def like_pattern(text):
    """Makes a LIKE pattern that matches the text literally (% and _ are not wildcards)."""
    text = text.replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_")
    return "%" + text + "%"


def check_community_form(form):
    """Checks the community form. Returns the cleaned values, the game IDs and a list of errors."""
    errors = []
    community = {
        "creator_UID": form.get("creator_UID", "").strip(),
        "name": form.get("name", "").strip(),
        "description": form.get("description", "").strip(),
    }

    if community["name"] == "":
        errors.append("Community name cannot be empty.")
    elif len(community["name"]) > 200:
        errors.append("Community name can be at most 200 characters.")

    if not is_id(community["creator_UID"]):
        errors.append("Please select the user who created the community.")

    if len(community["description"]) > 2000:
        errors.append("Description can be at most 2000 characters.")

    games = []
    for gid in form.getlist("games"):
        if not is_id(gid):
            errors.append("Please select games from the list.")
            break
        if int(gid) not in games:
            games.append(int(gid))

    # An empty description is stored as NULL
    if community["description"] == "":
        community["description"] = None

    return community, games, errors


def name_taken(cursor, name, cid=None):
    """True if another community already uses this name (case is ignored)."""
    cursor.execute("SELECT CID FROM Communities WHERE LOWER(name) = LOWER(%s) AND CID <> %s",
                   (name, cid or 0))
    return cursor.fetchone() is not None


def show_communities_page(form=None, status=200):
    """Lists the communities. Search and filter values come from the URL."""
    search = request.args.get("search", "").strip()
    creator = request.args.get("creator", "").strip()
    game = request.args.get("game", "").strip()
    min_members = request.args.get("min_members", "").strip()
    sort = request.args.get("sort", "id").strip()

    sql = """SELECT C.CID, C.name, C.description, U.nickname AS creator,
                    (SELECT COUNT(*) FROM Joins J WHERE J.CID = C.CID) AS members,
                    (SELECT COUNT(*) FROM Posts P WHERE P.CID = C.CID) AS posts,
                    (SELECT GROUP_CONCAT(G.name ORDER BY G.name SEPARATOR ', ')
                       FROM Discusses D, Games G
                      WHERE D.CID = C.CID AND D.GID = G.GID) AS games
             FROM Communities C, Users U
             WHERE C.creator_UID = U.UID"""
    params = []

    if len(search) > 100:
        flash("Search text can be at most 100 characters.", "error")
    elif search != "":
        sql += " AND (C.name LIKE %s OR C.description LIKE %s)"
        params += [like_pattern(search), like_pattern(search)]
    if creator != "":
        if is_id(creator):
            sql += " AND C.creator_UID = %s"
            params.append(int(creator))
        else:
            flash("Please select a creator from the list.", "error")
    if game != "":
        if is_id(game):
            sql += " AND EXISTS (SELECT * FROM Discusses D WHERE D.CID = C.CID AND D.GID = %s)"
            params.append(int(game))
        else:
            flash("Please select a game from the list.", "error")
    if min_members != "":
        if is_whole_number(min_members):
            sql += " HAVING members >= %s"
            params.append(int(min_members))
        else:
            flash("Minimum members must be a whole number (0 or more).", "error")
    if sort not in SORTS:
        flash("Please choose a sort order from the list.", "error")
        sort = "id"

    sql += " ORDER BY " + SORTS[sort]

    communities, users, games, next_id = [], [], [], 1
    try:
        communities = read_rows(sql, params)
        users = get_users()
        games = get_games()
        next_id = read_rows("SELECT COALESCE(MAX(CID), 0) + 1 AS next_id FROM Communities")[0]["next_id"]
    except mysql.connector.Error as err:
        flash("Could not read from MySQL: " + err.msg, "error")
        status = 503

    if form is None:
        form = {"CID": str(next_id)}
        selected_games = []
    else:
        selected_games = form.getlist("games")

    return render_template("communities.html", communities=communities, users=users,
                           games=games, form=form, selected_games=selected_games,
                           search=search, creator=creator, game=game,
                           min_members=min_members, sort=sort), status


def save_discussed_games(cursor, cid, games):
    """Replaces the games that a community discusses."""
    cursor.execute("DELETE FROM Discusses WHERE CID = %s", (cid,))
    if games:
        cursor.executemany("INSERT INTO Discusses (CID, GID) VALUES (%s, %s)",
                           [(cid, gid) for gid in games])


def integrity_message(err, cid):
    if err.errno == 1062:
        return "A community with ID " + str(cid) + " already exists. Please use another ID."
    if err.errno == 1452:
        return "The selected creator or game does not exist any more. Please reload the page."
    return "MySQL rejected the change: " + err.msg


# READ: list, search and filter communities
@app.route("/communities")
def communities():
    return show_communities_page()


# CREATE: add a new community
@app.route("/communities/add", methods=["POST"])
def add_community():
    cid = request.form.get("CID", "").strip()
    community, games, errors = check_community_form(request.form)

    if not is_id(cid):
        errors.insert(0, "Community ID must be a whole number between 1 and 2147483647.")

    if errors:
        for e in errors:
            flash(e, "error")
        return show_communities_page(form=request.form, status=400)

    conn = None
    try:
        conn = get_mysql()
        cursor = conn.cursor()
        if name_taken(cursor, community["name"]):
            flash("A community named '" + community["name"] + "' already exists.", "error")
            return show_communities_page(form=request.form, status=400)
        cursor.execute(
            """INSERT INTO Communities (CID, creator_UID, name, description)
               VALUES (%s, %s, %s, %s)""",
            (cid, community["creator_UID"], community["name"], community["description"])
        )
        save_discussed_games(cursor, cid, games)
        conn.commit()
        cursor.close()
    except mysql.connector.IntegrityError as err:
        conn.rollback()
        flash(integrity_message(err, cid), "error")
        return show_communities_page(form=request.form, status=400)
    except mysql.connector.Error as err:
        if conn is not None and conn.is_connected():
            conn.rollback()
        flash("Could not add the community: " + err.msg, "error")
        return show_communities_page(form=request.form, status=503)
    finally:
        if conn is not None:
            conn.close()

    flash("Community '" + community["name"] + "' was added.", "success")
    return redirect("/communities")


def find_community(cid):
    """Returns the community with its creator, or None if it does not exist."""
    rows = read_rows("""SELECT C.CID, C.creator_UID, C.name, C.description, U.nickname AS creator,
                               (SELECT COUNT(*) FROM Joins J WHERE J.CID = C.CID) AS members,
                               (SELECT COUNT(*) FROM Posts P WHERE P.CID = C.CID) AS posts,
                               (SELECT COUNT(*) FROM Discusses D WHERE D.CID = C.CID) AS game_count
                        FROM Communities C, Users U
                        WHERE C.creator_UID = U.UID AND C.CID = %s""", (cid,))
    return rows[0] if rows else None


def show_edit_page(cid, form=None, status=200):
    try:
        community = find_community(cid)
        if community is None:
            flash("Community " + str(cid) + " was not found.", "error")
            return redirect("/communities")
        members = read_rows("""SELECT U.nickname, J.role, J.join_date
                               FROM Joins J, Users U
                               WHERE J.UID = U.UID AND J.CID = %s
                               ORDER BY J.join_date""", (cid,))
        posts = read_rows("""SELECT P.postID, P.title, P.created_at, U.nickname AS author
                             FROM Posts P LEFT JOIN Users U ON P.author_UID = U.UID
                             WHERE P.CID = %s
                             ORDER BY P.postID""", (cid,))
        users = get_users()
        games = get_games()
        discussed = [str(r["GID"]) for r in
                     read_rows("SELECT GID FROM Discusses WHERE CID = %s", (cid,))]
    except mysql.connector.Error as err:
        flash("Could not read from MySQL: " + err.msg, "error")
        return redirect("/communities")

    if form is None:
        form = {"name": community["name"],
                "creator_UID": str(community["creator_UID"]),
                "description": community["description"] or ""}
        selected_games = discussed
    else:
        selected_games = form.getlist("games")

    return render_template("community_edit.html", community=community, form=form,
                           users=users, games=games, selected_games=selected_games,
                           members=members, posts=posts), status


# UPDATE: show the edit form
@app.route("/communities/edit/<int:cid>")
def edit_community(cid):
    return show_edit_page(cid)


# UPDATE: save the changes
@app.route("/communities/edit/<int:cid>", methods=["POST"])
def update_community(cid):
    community, games, errors = check_community_form(request.form)

    if errors:
        for e in errors:
            flash(e, "error")
        return show_edit_page(cid, form=request.form, status=400)

    conn = None
    try:
        conn = get_mysql()
        cursor = conn.cursor()
        cursor.execute("SELECT CID FROM Communities WHERE CID = %s FOR UPDATE", (cid,))
        if cursor.fetchone() is None:
            conn.rollback()
            flash("Community " + str(cid) + " was not found.", "error")
            return redirect("/communities")
        if name_taken(cursor, community["name"], cid):
            conn.rollback()
            flash("A community named '" + community["name"] + "' already exists.", "error")
            return show_edit_page(cid, form=request.form, status=400)
        cursor.execute(
            """UPDATE Communities
               SET creator_UID = %s, name = %s, description = %s
               WHERE CID = %s""",
            (community["creator_UID"], community["name"], community["description"], cid)
        )
        save_discussed_games(cursor, cid, games)
        conn.commit()
        cursor.close()
    except mysql.connector.IntegrityError as err:
        conn.rollback()
        flash(integrity_message(err, cid), "error")
        return show_edit_page(cid, form=request.form, status=400)
    except mysql.connector.Error as err:
        if conn is not None and conn.is_connected():
            conn.rollback()
        flash("Could not update the community: " + err.msg, "error")
        return show_edit_page(cid, form=request.form, status=503)
    finally:
        if conn is not None:
            conn.close()

    flash("Community " + str(cid) + " was updated.", "success")
    return redirect("/communities")


# DELETE: ask for confirmation and show what will change
@app.route("/communities/delete/<int:cid>")
def confirm_delete_community(cid):
    try:
        community = find_community(cid)
    except mysql.connector.Error as err:
        flash("Could not read from MySQL: " + err.msg, "error")
        return redirect("/communities")

    if community is None:
        flash("Community " + str(cid) + " was not found.", "error")
        return redirect("/communities")

    return render_template("community_delete.html", community=community)


# DELETE: remove the community after confirmation.
# Memberships (Joins) and game links (Discusses) of the community are removed.
# Its posts are kept with an empty community (Posts.CID may be NULL), so the
# MongoDB comments of those posts stay valid.
@app.route("/communities/delete/<int:cid>", methods=["POST"])
def delete_community(cid):
    if request.form.get("confirm") != "yes":
        flash("Deletion was not confirmed. Community " + str(cid) + " was kept.", "error")
        return redirect("/communities")

    conn = None
    try:
        conn = get_mysql()
        cursor = conn.cursor()
        cursor.execute("SELECT name FROM Communities WHERE CID = %s FOR UPDATE", (cid,))
        row = cursor.fetchone()
        if row is None:
            conn.rollback()
            flash("Community " + str(cid) + " was not found.", "error")
            return redirect("/communities")
        cursor.execute("UPDATE Posts SET CID = NULL WHERE CID = %s", (cid,))
        cursor.execute("DELETE FROM Joins WHERE CID = %s", (cid,))
        cursor.execute("DELETE FROM Discusses WHERE CID = %s", (cid,))
        cursor.execute("DELETE FROM Communities WHERE CID = %s", (cid,))
        conn.commit()
        cursor.close()
    except mysql.connector.Error as err:
        if conn is not None and conn.is_connected():
            conn.rollback()
        flash("Could not delete the community: " + err.msg, "error")
        return redirect("/communities")
    finally:
        if conn is not None:
            conn.close()

    flash("Community '" + row[0] + "' was deleted.", "success")
    return redirect("/communities")


# =====================================================
# COMMENTS PAGE (MongoDB) - Bedirhan Ceylan
# =====================================================

register_comments(app, get_mysql, comments)


if __name__ == "__main__":
    app.run(host="127.0.0.1", port=5000)
