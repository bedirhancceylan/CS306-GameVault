"""Use the Communities page in a real browser and save screenshots plus MySQL query results.

Run on a fresh database that has the schema and sql/seed.sql loaded (see docs/communities.md).
"""
import json
import os
from pathlib import Path
from threading import Thread

from playwright.sync_api import sync_playwright
from werkzeug.serving import make_server

from app import app, read_rows

OUT = Path("docs/communities")
NEW_ID = 7

LIST_SQL = """SELECT C.CID, C.name, U.nickname AS creator,
                     (SELECT COUNT(*) FROM Joins J WHERE J.CID = C.CID) AS members,
                     (SELECT COUNT(*) FROM Posts P WHERE P.CID = C.CID) AS posts,
                     (SELECT GROUP_CONCAT(G.name ORDER BY G.name SEPARATOR ', ')
                        FROM Discusses D, Games G WHERE D.CID = C.CID AND D.GID = G.GID) AS games
              FROM Communities C, Users U
              WHERE C.creator_UID = U.UID"""
ROW_SQL = "SELECT * FROM Communities WHERE CID = %s"
GAMES_SQL = """SELECT D.CID, D.GID, G.name FROM Discusses D, Games G
               WHERE D.GID = G.GID AND D.CID = %s ORDER BY D.GID"""


def capture():
    if os.getenv("GAMEVAULT_TEST") != "1":
        raise SystemExit("Use a fresh test database and set GAMEVAULT_TEST=1.")
    if read_rows(ROW_SQL, (NEW_ID,)):
        raise SystemExit("Community 7 already exists. Reload the schema and sql/seed.sql first.")
    OUT.mkdir(parents=True, exist_ok=True)
    server = make_server("127.0.0.1", 0, app)
    Thread(target=server.serve_forever, daemon=True).start()
    base = f"http://127.0.0.1:{server.server_port}"

    with sync_playwright() as pw:
        # BROWSER_CHANNEL=chrome uses an installed Google Chrome instead of Playwright's Chromium
        browser = pw.chromium.launch(channel=os.getenv("BROWSER_CHANNEL") or None)
        page = browser.new_page(viewport={"width": 1240, "height": 950})
        page.set_default_timeout(6000)

        def snapshot(name, queries):
            results = {label: read_rows(sql, params) for label, (sql, params) in queries.items()}
            sql = {label: {"sql": " ".join(q.split()), "params": list(params)}
                   for label, (q, params) in queries.items()}
            text = json.dumps({"queries": sql, "results": results},
                              indent=2, default=str, ensure_ascii=False)
            (OUT / (name + ".json")).write_text(text + "\n")
            page.screenshot(path=OUT / (name + ".png"), full_page=True)
            return results

        def message(text):
            page.locator(".message", has_text=text).wait_for()

        new_row = {"community": (ROW_SQL, (NEW_ID,)), "discusses": (GAMES_SQL, (NEW_ID,))}

        # Read: the sample communities
        page.goto(base + "/communities")
        listed = snapshot("02-read", {"communities": (LIST_SQL + " ORDER BY C.CID", ())})
        assert len(listed["communities"]) == 6 and page.locator("table tr").count() == 7

        # Create
        page.fill("#cid", str(NEW_ID))
        page.fill("#name", "Puzzle Solvers")
        page.select_option("#creator", label="luckycat")
        page.fill("#description", "Daily puzzle hints and level walkthroughs.")
        page.get_by_label("Puzzle Lab").first.check()
        page.get_by_role("button", name="Add Community").click()
        message("Community 'Puzzle Solvers' was added.")
        created = snapshot("01-create", new_row)
        assert created["community"][0]["creator_UID"] == 7
        assert [g["name"] for g in created["discusses"]] == ["Puzzle Lab"]

        # Search and filter: text in the name or description plus a discussed game
        page.fill("#search", "PUZZLE")
        page.select_option("#f-game", label="Puzzle Lab")
        page.get_by_role("button", name="Search").click()
        page.wait_for_url("**search=PUZZLE**")
        filtered = snapshot("03-filter", {"communities": (
            LIST_SQL + """ AND (C.name LIKE %s OR C.description LIKE %s)
                           AND EXISTS (SELECT * FROM Discusses D WHERE D.CID = C.CID AND D.GID = 9)
                           ORDER BY C.CID""", ("%PUZZLE%", "%PUZZLE%"))})
        assert [r["CID"] for r in filtered["communities"]] == [2, NEW_ID]
        assert page.locator("table tr").count() == 3

        # Update
        page.goto(base + "/communities")
        page.locator("tr", has_text="Puzzle Solvers").get_by_role("link", name="Edit").click()
        page.fill("#name", "Puzzle Lab Solvers")
        page.fill("#description", "Hints for Puzzle Lab and other short indie games.")
        page.get_by_label("Desert Runner").check()
        page.get_by_role("button", name="Save Changes").click()
        message(f"Community {NEW_ID} was updated.")
        updated = snapshot("04-update", new_row)
        assert updated["community"][0]["name"] == "Puzzle Lab Solvers"
        assert [g["name"] for g in updated["discusses"]] == ["Puzzle Lab", "Desert Runner"]

        # Delete: the confirmation page lists what will change. Cancel keeps the record.
        page.locator("tr", has_text="Speed Demons").get_by_role("link", name="Delete").click()
        page.get_by_text("3 memberships (Joins) will be removed.").wait_for()
        page.screenshot(path=OUT / "05-delete-confirm.png", full_page=True)
        page.get_by_role("link", name="Cancel").click()
        assert read_rows(ROW_SQL, (3,))
        page.locator("tr", has_text="Puzzle Lab Solvers").get_by_role("link", name="Delete").click()
        page.get_by_role("button", name="Yes, delete this community").click()
        message("Community 'Puzzle Lab Solvers' was deleted.")
        deleted = snapshot("05-delete", {**new_row, "cancelled_community_3": (ROW_SQL, (3,))})
        assert deleted["community"] == [] and deleted["discusses"] == []
        assert deleted["cancelled_community_3"][0]["name"] == "Speed Demons"

        # Invalid input: a name that is already used (case is ignored)
        page.fill("#cid", str(NEW_ID))
        page.fill("#name", "speed demons")
        page.select_option("#creator", label="luckycat")
        page.get_by_role("button", name="Add Community").click()
        message("A community named 'speed demons' already exists.")
        invalid = snapshot("06-invalid", {"community": (ROW_SQL, (NEW_ID,)),
                                          "same_name": ("SELECT CID, name FROM Communities "
                                                        "WHERE LOWER(name) = LOWER(%s)",
                                                        ("speed demons",))})
        assert invalid["community"] == [] and len(invalid["same_name"]) == 1
        browser.close()
    server.shutdown()
    print("Six Communities scenarios verified with separate MySQL queries.")


if __name__ == "__main__":
    capture()
