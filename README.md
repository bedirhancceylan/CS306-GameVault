# CS306 — GameVault

**CS306 Database Systems · Group 48 · Fall 2026**

GameVault models an online game platform with game purchases, downloadable content, achievements and community features. Step 3 builds a Flask web application on the Phase 2 MySQL schema and adds a MongoDB discussion feature.

The schema contains 26 tables. It was run on MySQL 9.7.1 and checked against the final ER drawing.

## Step 3, Part 1: Web Application (MySQL + MongoDB)

A Flask web application that lets users manage GameVault data stored in MySQL and MongoDB.

### Database design (NoSQL component)

MongoDB database: `gamevault`, collection: `comments`.

Users can write comments under community posts. A comment is stored as one document. `postID` refers to a post in the MySQL `Posts` table.

```javascript
{
  "_id": ObjectId("306048000000000000000002"),
  "postID": 3,
  "username": "shadowfox",
  "comment": "Great tips, thanks!",
  "created_at": ISODate("2026-12-01T18:30:00Z")
}
```

Each reply has its own ObjectId so it can be edited or deleted independently. The application checks the integer post ID against MySQL when a comment is created or edited. A username is a display name, not a login. Comments have a UTC creation date and an optional `edited_at` date. The post title is read directly from MySQL. If the post goes away, the reply stays visible as “Post unavailable” until reassigned or deleted. There is no automatic cascade between the databases.

### Implementation

| Part | Technology |
| --- | --- |
| Web interface | HTML and CSS (Flask / Jinja templates) |
| Backend | Python, Flask |
| Relational database | MySQL 8.0, connected with `mysql-connector-python` |
| NoSQL database | MongoDB Community Server, connected with PyMongo |

The browser sends requests to Flask (`app.py`). For the MySQL pages, Flask runs SQL statements (`SELECT`, `INSERT`, `UPDATE`, `DELETE`) on the `gamevault` database, which uses the Phase 2 schema. For the MongoDB page, Flask uses PyMongo (`insert_one`, `find`, `update_one`, `delete_one`) on the `comments` collection. The browser never connects to a database directly.

| Page | URL | Database |
| --- | --- | --- |
| Games | `/games` (add, list, search, filter, delete), `/games/edit/<id>` | MySQL |
| Communities | `/communities` (add, list, search, filter, sort), `/communities/edit/<id>`, `/communities/delete/<id>` (confirmation) | MySQL |
| Comments | `/comments` | MongoDB |

### Setup instructions

1. Install Python 3.10 or later, MySQL Server 8.0 (with MySQL Workbench) and MongoDB Community Server (with MongoDB Compass). MongoDB should run on `mongodb://localhost:27017`.

2. Install the Python libraries from the project folder:

   ```sh
   python -m pip install -r requirements.txt
   ```

3. Create the MySQL database. Open MySQL Workbench (or the `mysql` client) from the project folder and run:

   ```sql
   CREATE DATABASE gamevault;
   USE gamevault;
   SOURCE sql/Group48_phase2.sql;
   SOURCE sql/seed.sql;
   ```

   In MySQL Workbench you can instead open the two files with *File > Open SQL Script* and run them in this order after `USE gamevault;`. Use a fresh local project database. Do not run the schema or SQL seeds twice.

4. Give the app your MySQL `root` password. It is read from the `MYSQL_PASSWORD` environment variable, so no password is written in the code.

   Windows (PowerShell):

   ```powershell
   $env:MYSQL_PASSWORD = "your_password"
   ```

   macOS (Terminal):

   ```sh
   export MYSQL_PASSWORD="your_password"
   ```

5. With both servers running, load the sample comments from the same terminal:

   ```sh
   python seed_comments.py
   ```

   The script inserts six documents into `gamevault.comments` for the first three available posts. Running it again preserves existing documents and edits. If `Posts` is empty it creates three example posts for the seeded users, creating a community only if needed. Run the SQL seeds first.

6. Start the app in the same terminal and open <http://127.0.0.1:5000>:

   ```sh
   python app.py
   ```

### Individual contributions

| Member | Page | Database | Work |
| --- | --- | --- | --- |
| Alp Pişkin | Games | MySQL | Add, list, search and filter (name, publisher, status, price range), edit and delete games, with input checks and error messages. Also the common app setup (`app.py` connections, `base.html` menu and messages, `style.css` theme) and the sample data for Users, Publishers, Games and Purchases. |
| Mervan Temel | Communities | MySQL | Add, list, search (name or description) and filter (creator, discussed game, minimum members) communities, sort the list, edit a community and the games it discusses, and delete it after a confirmation page that shows the affected memberships, game links and posts. Input checks and error/success messages. Sample data for Communities, Joins, Discusses and Posts (posts 1, 2 and 3 are used by the comments). Integration tests and browser evidence. |
| Bedirhan Ceylan | Comments | MongoDB + MySQL post lookup | Comment CRUD, search and filtering, validation, deletion confirmation, seed script, integration tests and browser evidence. |

### Communities verification

Open [Communities](http://127.0.0.1:5000/communities). The list shows each community with its creator, member count (`Joins`), post count (`Posts`) and discussed games (`Discusses`). Search matches part of the name or description regardless of case. The creator, game and minimum-members filters narrow the results, and Clear resets them. Delete opens a confirmation page. To check the records, run `SELECT * FROM Communities;` in MySQL Workbench.

[See six test cases, screenshots and MySQL results](docs/communities.md).
### Games verification

Open [Games](http://127.0.0.1:5000/games). Add a game with the form at the top, search and filter with the form in the middle, and use the Edit and Delete buttons in the list. To check the underlying records, run `SELECT * FROM Games;` on the `gamevault` database in MySQL Workbench.

[See six test cases, screenshots and MySQL results](docs/games.md).

### Comments verification

Open [Comments](http://127.0.0.1:5000/comments). Use the post dropdown to choose an existing MySQL post. Search matches a literal substring of the author or comment regardless of case. The post filter narrows those matches. Reset clears both fields. To check the underlying records, refresh `gamevault.comments` in MongoDB Compass.

[See six test cases, screenshots and MongoDB results](docs/comments.md).

## Project files

| File | Purpose |
| --- | --- |
| [SQL schema](sql/Group48_phase2.sql) | The 26 `CREATE TABLE` statements from the report |
| [ER model](docs/er-model.pdf) | Final hand-drawn ER model |
| [Phase 2 report](docs/phase-2-report.pdf) | Project description, SQL, mapping and required appendix |
| [Editable report](docs/phase-2-report.docx) | Word source for the report |
| [Schema guide](docs/schema.md) | Entities, relationship tables and design rules |
| [Schema checks](sql/verify.sql) | Read-only checks for tables, keys and important mapping rules |

## Create the database

Use MySQL 8.0 or later and the `mysql` command-line client. Run these commands from the repository root with the server running and an account that can create databases and tables.

For connection settings, copy the example to a local file:

```sh
mkdir -p .local
cp config/mysql.example.cnf .local/mysql.cnf
mysql --defaults-extra-file=.local/mysql.cnf --password
```

Edit `.local/mysql.cnf` if your host, port or user differs. The local file is excluded from Git. Enter your password at the MySQL prompt.

Inside the MySQL client, create a new database and load the schema:

```sql
CREATE DATABASE gamevault_group48_phase2;
USE gamevault_group48_phase2;
SOURCE sql/Group48_phase2.sql;
SHOW TABLES;
```

Use a new, empty database. The schema script creates tables and does not reset an existing database.

## Verify the schema

From the repository root:

```sh
./scripts/verify-schema.sh \
  --defaults-extra-file=.local/mysql.cnf \
  --password \
  --database=gamevault_group48_phase2
```

The script reads MySQL's schema metadata and prints `PASS` or `FAIL` for each check. It exits with a nonzero status if a check fails or MySQL returns an error. It does not insert, update or delete records, so it can be run again after the database has been loaded.

The runner needs a POSIX shell, available on macOS and Linux. You can also run [verify.sql](sql/verify.sql) in MySQL Workbench after selecting the project database.

Checks cover the table set, key counts, candidate keys, weak entity keys, owner deletion rules, the publisher link and the four derived attributes. They check database structure. Business rules that need application logic are described in the schema guide.

If `mysql` is outside your `PATH`, set `MYSQL_BIN`:

```sh
MYSQL_BIN=/usr/local/mysql/bin/mysql ./scripts/verify-schema.sh \
  --defaults-extra-file=.local/mysql.cnf \
  --password \
  --database=gamevault_group48_phase2
```

## Design

- Each game has one publisher. A publisher can publish many games.
- A DLC is identified by `(GID, DLC_NO)`. An achievement is identified by `(GID, name)`.
- Many-to-many relationships use separate tables with composite primary keys.
- Average ratings and the three counts in the ER model are calculated from related records.

[Read the schema guide →](docs/schema.md)

<details>
<summary>View the ER drawing</summary>

![Final GameVault ER model](docs/er-model.png)

</details>

## Team

Bedirhan Ceylan · Alp Pişkin · Mervan Temel

Sabancı University, CS306 Database Systems, Group 48.
