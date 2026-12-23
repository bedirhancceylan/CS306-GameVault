"""Community post comments. Posts live in MySQL, comments in MongoDB."""
import re
import secrets
from contextlib import closing
from datetime import datetime, timezone

import mysql.connector
from bson import ObjectId
from flask import flash, redirect, render_template, request, session, url_for
from pymongo.errors import PyMongoError


def read_posts(get_mysql):
    with closing(get_mysql()) as conn, closing(conn.cursor()) as cursor:
        cursor.execute("SELECT postID, title FROM Posts ORDER BY postID")
        return dict(cursor.fetchall())


def selected_post(value, posts):
    if re.fullmatch(r"[0-9]{1,10}", value) and int(value) in posts:
        return int(value)
    raise ValueError("Select an existing post.")


def comment_values(form, posts):
    post_id = selected_post(form.get("postID", ""), posts)
    username = form.get("username", "").strip()
    body = form.get("comment", "").strip()
    if not 1 <= len(username) <= 80:
        raise ValueError("Enter a username of 1 to 80 characters.")
    if not 1 <= len(body) <= 1000:
        raise ValueError("Enter a comment of 1 to 1000 characters.")
    return {"postID": post_id, "username": username, "comment": body}


def search_filter(term, post, posts):
    query = {}
    if post:
        query["postID"] = selected_post(post, posts)
    if len(term) > 100:
        raise ValueError("Search terms can contain at most 100 characters.")
    if term:
        literal = {"$regex": re.escape(term), "$options": "i"}
        query["$or"] = [{"username": literal}, {"comment": literal}]
    return query


def register_comments(app, get_mysql, collection):
    @app.get("/comments")
    def comments_page():
        token = session.setdefault("comment_token", secrets.token_hex(24))
        term = request.args.get("q", "").strip()
        post = request.args.get("postID", "")
        edit = request.args.get("edit", "")
        posts, rows, current = {}, [], None
        status = 200
        try:
            posts = read_posts(get_mysql)
            query = search_filter(term, post, posts)
            rows = list(collection.find(query).sort([("created_at", -1), ("_id", -1)]))
            if edit:
                if ObjectId.is_valid(edit):
                    current = collection.find_one({"_id": ObjectId(edit)})
                if current is None:
                    flash("Comment not found.", "error")
        except ValueError as exc:
            flash(str(exc), "error")
            status = 400
        except (mysql.connector.Error, PyMongoError):
            flash("Could not load comments. Check MySQL and MongoDB, then retry.", "error")
            status = 503
        return render_template("comments.html", rows=rows, posts=posts, current=current,
                               term=term, post=post, token=token, available=status == 200), status

    @app.post("/comments/add", defaults={"action": "add", "cid": None})
    @app.post("/comments/<cid>/<any(edit,delete):action>")
    def save_comment(action, cid):
        token = session.get("comment_token")
        if not token or request.form.get("token") != token:
            flash("Your form expired. Please try again.", "error")
            return redirect(url_for("comments_page"))
        try:
            if cid is not None:
                if not ObjectId.is_valid(cid):
                    raise ValueError("Comment not found.")
                key = {"_id": ObjectId(cid)}
            if action == "delete":
                if not collection.delete_one(key).deleted_count:
                    raise ValueError("Comment not found.")
                message = "Comment deleted."
            else:
                data = comment_values(request.form, read_posts(get_mysql))
                now = datetime.now(timezone.utc)
                if action == "add":
                    collection.insert_one({**data, "created_at": now})
                    message = "Comment added."
                else:
                    result = collection.update_one(key, {"$set": {**data, "edited_at": now}})
                    if not result.matched_count:
                        raise ValueError("Comment not found.")
                    message = "Comment updated."
            flash(message, "success")
        except ValueError as exc:
            flash(str(exc), "error")
        except (mysql.connector.Error, PyMongoError):
            flash("Database unavailable. Refresh and check the record before retrying.", "error")
        return redirect(url_for("comments_page"))
