"""Run on a disposable GameVault installation only."""
import os
import unittest
from unittest.mock import patch
from bson import ObjectId
from pymongo.errors import ServerSelectionTimeoutError

from app import app, comments, get_mysql
from comments_page import read_posts, search_filter
from seed_comments import seed


class Filters(unittest.TestCase):
    def test_literal(self):
        query = search_filter(".*", "1", {1: "Post"})
        self.assertEqual(query["postID"], 1)
        self.assertEqual(query["$or"][0]["username"]["$regex"], r"\.\*")

    def test_invalid_filter(self):
        for term, post in [("a"*101, ""), ("", "-1"), ("", "9")]:
            with self.assertRaises(ValueError):
                search_filter(term, post, {1: "Post"})


@unittest.skipUnless(os.getenv("GAMEVAULT_TEST") == "1", "requires a disposable database")
class Integration(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        seed()
        cls.posts = list(read_posts(get_mysql))

    def setUp(self):
        self.web = app.test_client()
        self.assertEqual(self.web.get("/comments").status_code, 200)
        with self.web.session_transaction() as session:
            self.token = session["comment_token"]
        self.form = dict(username="test-" + str(ObjectId()), postID=str(self.posts[0]),
                         comment="Literal .* <script> demo", token=self.token)
        self.addCleanup(comments.delete_many, {"username": self.form["username"]})

    def send(self, path="add", **changes):
        return self.web.post("/comments/" + path, data={**self.form, **changes},
                             follow_redirects=True)

    def test_seed_repeated(self):
        before = comments.count_documents({})
        seed()
        self.assertGreaterEqual(before, 6)
        self.assertEqual(before, comments.count_documents({}))

    def test_crud_and_filter(self):
        page = self.send()
        self.assertIn(b"Comment added.", page.data)
        self.assertIn(b"&lt;script&gt;", page.data)
        doc = comments.find_one({"username": self.form["username"]})
        self.assertEqual(doc["postID"], self.posts[0])
        key = str(doc["_id"])
        for term in ("LITERAL", ".*", self.form["username"].upper()):
            found = self.web.get("/comments", query_string={"q": term, "postID": self.posts[0]})
            self.assertIn(key.encode(), found.data)
        self.assertNotIn(key.encode(), self.web.get(f"/comments?postID={self.posts[1]}").data)
        self.assertIn(b"Save changes", self.web.get("/comments?edit=" + key).data)
        self.assertIn(b"Comment updated.", self.send(key + "/edit", comment="Updated").data)
        changed = comments.find_one({"_id": doc["_id"]})
        self.assertEqual(changed["comment"], "Updated")
        self.assertEqual(changed["created_at"], doc["created_at"])
        self.assertEqual(self.web.get("/comments/" + key + "/delete").status_code, 405)
        self.assertIn(b"Comment deleted.", self.send(key + "/delete").data)
        self.assertIsNone(comments.find_one({"_id": doc["_id"]}))

    def test_invalid_inputs(self):
        for fields in ({"comment": "  "}, {"username": " "}, {"comment": "a"*1001},
                       {"username": "x"*81}, {"postID": "9999999999"}, {"token": "bad"}):
            self.assertIn(b"message error", self.send(**fields).data)
        self.assertIsNone(comments.find_one({"username": self.form["username"]}))
        self.assertEqual(self.web.get("/comments?postID=invalid").status_code, 400)

    def test_missing(self):
        for key in ("bad", str(ObjectId())):
            for action in ("edit", "delete"):
                self.assertIn(b"Comment not found.", self.send(key + "/" + action).data)

    def test_unavailable(self):
        with patch.object(comments, "find", side_effect=ServerSelectionTimeoutError("offline")):
            response = self.web.get("/comments")
            self.assertEqual(response.status_code, 503)
            self.assertIn(b"Check MySQL and MongoDB", response.data)
