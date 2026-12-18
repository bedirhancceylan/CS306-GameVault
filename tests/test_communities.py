"""Communities page tests. The Integration class needs a disposable GameVault database."""
import os
import re
import unittest
from unittest.mock import patch

import mysql.connector
from werkzeug.datastructures import MultiDict

import app as gamevault
from app import app, check_community_form, is_id, like_pattern, read_rows

TEST_ID = 900001          # test communities use IDs from 900001 so they never clash with sample data
TEST_POST = 900001


class FormChecks(unittest.TestCase):
    def check(self, **fields):
        form = MultiDict({"name": "Racers", "creator_UID": "1", "description": "", **fields})
        return check_community_form(form)

    def test_valid_form(self):
        form = MultiDict([("name", "  Racers "), ("creator_UID", "4"), ("description", " "),
                          ("games", "4"), ("games", "11"), ("games", "4")])
        community, games, errors = check_community_form(form)
        self.assertEqual(errors, [])
        self.assertEqual(community["name"], "Racers")
        self.assertIsNone(community["description"])
        self.assertEqual(games, [4, 11])

    def test_invalid_form(self):
        cases = [{"name": "  "}, {"name": "x" * 201}, {"creator_UID": ""},
                 {"creator_UID": "abc"}, {"creator_UID": "0"}, {"description": "d" * 2001}]
        for fields in cases:
            with self.subTest(fields=fields):
                self.assertEqual(len(self.check(**fields)[2]), 1)
        form = MultiDict([("name", "Racers"), ("creator_UID", "1"), ("games", "-3")])
        self.assertEqual(len(check_community_form(form)[2]), 1)

    def test_ids(self):
        for value in ("1", "2147483647"):
            self.assertTrue(is_id(value))
        for value in ("", "0", "-1", "1.5", "abc", "²", "2147483648", "99999999999"):
            self.assertFalse(is_id(value), value)

    def test_like_is_literal(self):
        self.assertEqual(like_pattern("50%_a\\b"), "%50\\%\\_a\\\\b%")


@unittest.skipUnless(os.getenv("GAMEVAULT_TEST") == "1", "requires a disposable database")
class Integration(unittest.TestCase):
    def setUp(self):
        self.web = app.test_client()
        self.addCleanup(self.remove_test_rows)

    @staticmethod
    def remove_test_rows():
        conn = gamevault.get_mysql()
        cursor = conn.cursor()
        cursor.execute("DELETE FROM Posts WHERE postID >= %s", (TEST_POST,))
        for table in ("Joins", "Discusses", "Communities"):
            cursor.execute("DELETE FROM " + table + " WHERE CID >= %s", (TEST_ID,))
        conn.commit()
        conn.close()

    def community(self, cid=TEST_ID):
        rows = read_rows("SELECT * FROM Communities WHERE CID = %s", (cid,))
        return rows[0] if rows else None

    def games_of(self, cid=TEST_ID):
        return [r["GID"] for r in read_rows("SELECT GID FROM Discusses WHERE CID = %s ORDER BY GID", (cid,))]

    def add(self, **changes):
        data = {"CID": str(TEST_ID), "name": "Test Racers 50%", "creator_UID": "4",
                "description": "Weekly <b>time trials</b>", "games": ["4", "11"], **changes}
        return self.web.post("/communities/add", data=data, follow_redirects=True)

    def ids_on(self, query):
        page = self.web.get("/communities", query_string=query)
        self.assertEqual(page.status_code, 200)
        return [int(cid) for cid in re.findall(rb'href="/communities/edit/([0-9]+)"', page.data)]

    def test_sample_data(self):
        page = self.web.get("/communities")
        self.assertEqual(page.status_code, 200)
        for name in (b"Starfall Strategists", b"Speed Demons", b"Iron Valley Planners"):
            self.assertIn(name, page.data)
        posts = read_rows("SELECT postID, CID FROM Posts WHERE postID IN (1, 2, 3) ORDER BY postID")
        self.assertEqual([p["postID"] for p in posts], [1, 2, 3])
        self.assertTrue(all(p["CID"] is not None for p in posts))
        # every post author is a member of the post's community
        self.assertEqual(read_rows("""SELECT COUNT(*) AS n FROM Posts P WHERE P.CID IS NOT NULL
                                      AND P.postID < %s AND NOT EXISTS (SELECT * FROM Joins J
                                      WHERE J.UID = P.author_UID AND J.CID = P.CID)""",
                                   (TEST_POST,))[0]["n"], 0)

    def test_crud_search_and_filter(self):
        page = self.add()
        self.assertIn(b"Community &#39;Test Racers 50%&#39; was added.", page.data)
        self.assertIn(b"Weekly &lt;b&gt;time trials&lt;/b&gt;", page.data)
        saved = self.community()
        self.assertEqual((saved["name"], saved["creator_UID"]), ("Test Racers 50%", 4))
        self.assertEqual(self.games_of(), [4, 11])

        self.assertEqual(self.ids_on({"search": "test RACERS"}), [TEST_ID])
        self.assertEqual(self.ids_on({"search": "50%"}), [TEST_ID])
        self.assertEqual(self.ids_on({"search": "%"}), [TEST_ID])
        self.assertIn(TEST_ID, self.ids_on({"search": "TIME TRIAL"}))
        self.assertEqual(self.ids_on({"creator": "4"}), [3, TEST_ID])
        self.assertEqual(self.ids_on({"game": "11"}), [3, TEST_ID])
        self.assertEqual(self.ids_on({"game": "11", "search": "speed"}), [3])
        self.assertEqual(self.ids_on({"min_members": "3"}), [1, 2, 3])
        self.assertNotIn(TEST_ID, self.ids_on({"min_members": "1"}))
        page = self.web.get("/communities?sort=name")
        self.assertLess(page.data.index(b"Cozy Farmers"), page.data.index(b"Starfall Strategists"))
        self.assertEqual(self.ids_on({"sort": "members"})[-2:], [6, TEST_ID])

        edit = self.web.get("/communities/edit/" + str(TEST_ID))
        self.assertIn(b"Save Changes", edit.data)
        page = self.web.post("/communities/edit/" + str(TEST_ID), follow_redirects=True,
                             data={"name": "Test Drifters", "creator_UID": "6",
                                   "description": "", "games": ["4"]})
        self.assertIn(b"Community 900001 was updated.", page.data)
        changed = self.community()
        self.assertEqual((changed["name"], changed["creator_UID"], changed["description"]),
                         ("Test Drifters", 6, None))
        self.assertEqual(self.games_of(), [4])

        self.assertEqual(self.web.get("/communities/delete/" + str(TEST_ID)).status_code, 200)
        self.assertIsNotNone(self.community())
        page = self.web.post("/communities/delete/" + str(TEST_ID), follow_redirects=True)
        self.assertIn(b"Deletion was not confirmed", page.data)
        self.assertIsNotNone(self.community())
        page = self.web.post("/communities/delete/" + str(TEST_ID), data={"confirm": "yes"},
                             follow_redirects=True)
        self.assertIn(b"Community &#39;Test Drifters&#39; was deleted.", page.data)
        self.assertIsNone(self.community())
        self.assertEqual(self.games_of(), [])

    def test_delete_keeps_posts(self):
        self.add(games=[])
        conn = gamevault.get_mysql()
        cursor = conn.cursor()
        cursor.execute("INSERT INTO Joins VALUES (5, %s, 'Member', NOW())", (TEST_ID,))
        cursor.execute("""INSERT INTO Posts (postID, author_UID, CID, title, content, created_at)
                          VALUES (%s, 5, %s, 'Test post', 'Hello', NOW())""", (TEST_POST, TEST_ID))
        conn.commit()
        conn.close()
        page = self.web.get("/communities/delete/" + str(TEST_ID))
        self.assertIn(b"1 membership (Joins) will be removed.", page.data)
        self.assertIn(b"1 post will be kept", page.data)
        self.web.post("/communities/delete/" + str(TEST_ID), data={"confirm": "yes"})
        self.assertIsNone(self.community())
        self.assertEqual(read_rows("SELECT COUNT(*) AS n FROM Joins WHERE CID = %s", (TEST_ID,))[0]["n"], 0)
        post = read_rows("SELECT CID FROM Posts WHERE postID = %s", (TEST_POST,))
        self.assertEqual(post, [{"CID": None}])

    def test_invalid_inputs(self):
        cases = [
            ({"name": "   "}, b"Community name cannot be empty."),
            ({"name": "x" * 201}, b"at most 200 characters"),
            ({"creator_UID": ""}, b"Please select the user"),
            ({"CID": "0"}, b"Community ID must be a whole number"),
            ({"CID": "abc"}, b"Community ID must be a whole number"),
            ({"description": "d" * 2001}, b"at most 2000 characters"),
            ({"CID": "1"}, b"A community with ID 1 already exists."),
            ({"name": "starfall STRATEGISTS"}, b"already exists."),
            ({"creator_UID": "99999"}, b"does not exist any more"),
            ({"games": ["99999"]}, b"does not exist any more"),
        ]
        for fields, message in cases:
            with self.subTest(fields=fields):
                page = self.add(**fields)
                self.assertEqual(page.status_code, 400)
                self.assertIn(b"message error", page.data)
                self.assertIn(message, page.data)
        self.assertIsNone(self.community())
        self.assertEqual(read_rows("SELECT name FROM Communities WHERE CID = 1")[0]["name"],
                         "Starfall Strategists")

        self.add()
        page = self.web.post("/communities/edit/" + str(TEST_ID), follow_redirects=True,
                             data={"name": "", "creator_UID": "4"})
        self.assertEqual(page.status_code, 400)
        self.assertIn(b"Community name cannot be empty.", page.data)
        self.assertEqual(self.community()["name"], "Test Racers 50%")

        for query in ({"min_members": "-1"}, {"creator": "x"}, {"game": "1.5"}, {"sort": "CID; DROP"},
                      {"search": "s" * 101}):
            with self.subTest(query=query):
                page = self.web.get("/communities", query_string=query)
                self.assertEqual(page.status_code, 200)
                self.assertIn(b"message error", page.data)

    def test_missing(self):
        for path in ("/communities/edit/899999", "/communities/delete/899999"):
            self.assertIn(b"Community 899999 was not found.",
                          self.web.get(path, follow_redirects=True).data)
        page = self.web.post("/communities/edit/899999", follow_redirects=True,
                             data={"name": "Ghost", "creator_UID": "1"})
        self.assertIn(b"was not found.", page.data)
        page = self.web.post("/communities/delete/899999", data={"confirm": "yes"},
                             follow_redirects=True)
        self.assertIn(b"was not found.", page.data)

    def test_unavailable(self):
        error = mysql.connector.Error(msg="Can't connect to MySQL server")
        with patch.object(gamevault, "get_mysql", side_effect=error):
            page = self.web.get("/communities")
            self.assertEqual(page.status_code, 503)
            self.assertIn(b"Could not read from MySQL", page.data)
            page = self.add()
            self.assertEqual(page.status_code, 503)
            self.assertIn(b"Could not add the community", page.data)
