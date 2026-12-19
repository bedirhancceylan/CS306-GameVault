"""Load sample comments without resetting either database."""
from contextlib import closing
from datetime import datetime, timezone

from bson import ObjectId
from app import comments, get_mysql
from comments_page import read_posts


def seed():
    posts = read_posts(get_mysql)
    if not posts:
        # Standalone demo before the Communities seed is integrated.
        with closing(get_mysql()) as conn, closing(conn.cursor()) as cursor:
            cursor.execute("SELECT CID FROM Communities ORDER BY CID LIMIT 1")
            row = cursor.fetchone()
            cid = row[0] if row else 1
            if not row:
                cursor.execute("INSERT INTO Communities (CID, creator_UID, name, description) "
                               "VALUES (1, 1, 'GameVault Club', 'Community discussions')")
            cursor.executemany(
                "INSERT INTO Posts (postID, author_UID, CID, title, content, created_at) "
                "VALUES (%s, %s, %s, %s, %s, '2026-11-30 12:00:00')",
                [(1, 1, cid, "First impressions", "What stood out to you?"),
                 (2, 2, cid, "Co-op weekend", "Who wants to play together?"),
                 (3, 3, cid, "New player tips", "Share your favourite tip.")])
            conn.commit()
        posts = read_posts(get_mysql)

    ids = list(posts)
    examples = [
        ("shadowfox", "The opening soundtrack is excellent."),
        ("pixelmaster", "Count me in for Saturday!"),
        ("nightowl", "Save your progress before the first boss."),
        ("nightowl", "The tutorial helped me learn the controls."),
        ("shadowfox", "I can join after eight."),
        ("pixelmaster", "Try the training area first."),
    ]
    added = 0
    for i, (name, body) in enumerate(examples):
        doc = {"postID": ids[i % min(3, len(ids))], "username": name, "comment": body,
               "created_at": datetime(2026, 12, 1, 17, i, tzinfo=timezone.utc)}
        result = comments.update_one({"_id": ObjectId(f"306048{i:018x}")},
                                     {"$setOnInsert": doc}, upsert=True)
        added += result.upserted_id is not None
    print(f"Inserted {added} sample comments.")


if __name__ == "__main__":
    seed()
