# Comments verification

The screenshots show the Flask page in Chromium. Each JSON link opens an independent PyMongo read of the live `gamevault.comments` collection taken at the same step. MongoDB Extended JSON preserves ObjectIds and UTC dates. The same test record is tracked by its ID from creation through deletion.

| Test | What to check | Evidence |
| --- | --- | --- |
| Create | Submit a reply as `demo_cedar48`. A new row appears and MongoDB stores an integer post ID, author, message and creation date. | [Page](comments/01-create.png) · [MongoDB](comments/01-create.json) |
| Read | Open the page before adding the test reply. The six seeded documents appear newest first. Post titles come from MySQL. | [Page](comments/02-read.png) · [MongoDB](comments/02-read.json) |
| Search and filter | Search for `NEW MAP` and choose the first post. One matching reply remains, despite the different case. | [Page](comments/03-filter.png) · [MongoDB](comments/03-filter.json) |
| Update | Edit the reply to “Lobby opens at 20:00 UTC.” The ObjectId and creation date stay the same. The new text and edit date persist. | [Page](comments/04-update.png) · [MongoDB](comments/04-update.json) |
| Delete | Cancel once and verify the record remains. Then confirm deletion. The row disappears and querying the original ObjectId returns an empty array. | [Page](comments/05-delete.png) · [MongoDB](comments/05-delete.json) |
| Invalid input | Submit three spaces as a comment. The server displays a validation error. A search for `demo_cedar48` still finds no documents. | [Page](comments/06-invalid.png) · [MongoDB](comments/06-invalid.json) |

## Reproduce the checks

Use disposable local instances of MySQL and MongoDB. Load the schema and SQL sample data, then set `MYSQL_PASSWORD` as in the [setup instructions](../README.md). These tests insert and remove test records. The browser run replaces the evidence in this directory.

```sh
python -m pip install playwright
python -m playwright install chromium
export GAMEVAULT_TEST=1
python -m unittest discover -s tests -v
python -m tests.capture_comments
```

On PowerShell, use `$env:GAMEVAULT_TEST = "1"` instead of the export command. Playwright is only needed to capture screenshots.
