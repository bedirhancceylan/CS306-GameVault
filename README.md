# CS306 — GameVault

**CS306 Database Systems · Group 48 · Fall 2026**

GameVault models an online game platform with game purchases, downloadable content, achievements and community features. The current work covers the **Phase 2 database design**: an ER model, its relational mapping and an executable MySQL schema.

The schema contains 26 tables. It was run on MySQL 9.7.1 and checked against the final ER drawing.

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
