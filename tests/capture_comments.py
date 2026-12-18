"""Exercise the real web form and save UI screenshots plus independent database reads."""
import os
from pathlib import Path
from threading import Thread
from bson import json_util
from playwright.sync_api import sync_playwright
from werkzeug.serving import make_server

from app import app, comments, get_mysql
from comments_page import read_posts
from seed_comments import seed


def capture():
    if os.getenv("GAMEVAULT_TEST") != "1":
        raise SystemExit("Use a disposable database and set GAMEVAULT_TEST=1.")
    seed()
    out = Path("docs/comments")
    out.mkdir(parents=True, exist_ok=True)
    server = make_server("127.0.0.1", 0, app)
    Thread(target=server.serve_forever, daemon=True).start()
    user = "demo_cedar48"
    if comments.find_one({"username": user}):
        raise RuntimeError("Demo username already exists. Use a fresh test database.")
    with sync_playwright() as pw:
        browser = pw.chromium.launch()
        page = browser.new_page(viewport={"width": 1240, "height": 950})
        page.set_default_timeout(6000)
        page.goto(f"http://127.0.0.1:{server.server_port}/comments")

        def snapshot(name, query):
            docs = list(comments.find(query).sort("created_at", -1))
            (out / (name + ".json")).write_text(json_util.dumps(docs, indent=2))
            page.screenshot(path=out / (name + ".png"), full_page=True)
            return docs

        key = {"username": user}
        post = next(iter(read_posts(get_mysql)))
        assert len(snapshot("02-read", {})) >= 6
        page.select_option("#post", str(post))
        page.fill("#username", user)
        page.fill("#body", "Anyone playing the new map tonight?")
        page.get_by_text("Add comment", exact=True).click()
        page.get_by_text("Comment added.", exact=True).wait_for()
        inserted = snapshot("01-create", key)
        assert len(inserted) == 1 and inserted[0]["postID"] == post
        record = {"_id": inserted[0]["_id"]}
        page.fill("#q", "NEW MAP")
        page.select_option("#filter", str(post))
        page.get_by_role("button", name="Search").click()
        assert page.locator("tbody tr").count() == 1
        assert snapshot("03-filter", {"postID": post, "comment": {"$regex": "NEW MAP", "$options": "i"}}) == inserted
        page.get_by_text("Edit", exact=True).click()
        page.fill("#body", "Lobby opens at 20:00 UTC.")
        page.get_by_text("Save changes", exact=True).click()
        page.get_by_text("Comment updated.", exact=True).wait_for()
        assert snapshot("04-update", record)[0]["comment"] == "Lobby opens at 20:00 UTC."
        delete = page.locator("tr").filter(has_text=user).get_by_text("Delete", exact=True)
        page.once("dialog", lambda dialog: dialog.dismiss())
        delete.click()
        assert comments.find_one(record)
        page.once("dialog", lambda dialog: dialog.accept())
        delete.click()
        page.get_by_text("Comment deleted.", exact=True).wait_for()
        assert snapshot("05-delete", record) == []
        page.select_option("#post", str(post))
        page.fill("#username", user)
        page.fill("#body", "   ")
        page.get_by_text("Add comment", exact=True).click()
        page.get_by_text("Enter a comment of 1 to 1000 characters.", exact=True).wait_for()
        assert snapshot("06-invalid", key) == []
        browser.close()
    server.shutdown()
    print("Six UI scenarios verified with independent reads of gamevault.comments.")


if __name__ == "__main__":
    capture()
