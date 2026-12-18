# Communities verification

The screenshots show the Flask page in Chrome, driven by [capture_communities.py](../tests/capture_communities.py). Each JSON link holds a separate MySQL query on the `gamevault` database, run at the same step, together with the SQL text and its parameters. The run starts from a fresh database with the schema and `sql/seed.sql` loaded.

| Test | What to check | Evidence |
| --- | --- | --- |
| Create | Add community 7, *Puzzle Solvers*, created by `luckycat`, discussing *Puzzle Lab*. A success message appears and the new row is in the list. MySQL has the row in `Communities` and one row in `Discusses`. | [Page](communities/01-create.png) · [MySQL](communities/01-create.json) |
| Read | Open the page before adding anything. The six sample communities are listed with their creator, member count (from `Joins`), post count (from `Posts`) and discussed games (from `Discusses`). | [Page](communities/02-read.png) · [MySQL](communities/02-read.json) |
| Search and filter | Search for `PUZZLE` and choose the game *Puzzle Lab*. Two communities remain: *Cozy Farmers* (the word is in its description) and the new one. Case does not matter. | [Page](communities/03-filter.png) · [MySQL](communities/03-filter.json) |
| Update | Rename the new community to *Puzzle Lab Solvers*, change the description and also tick *Desert Runner*. The ID stays 7 and `Discusses` now has two games. | [Page](communities/04-update.png) · [MySQL](communities/04-update.json) |
| Delete | Open *Delete* on *Speed Demons*. The confirmation page lists 3 memberships, 2 game links and 2 posts ([screenshot](communities/05-delete-confirm.png)). Cancel keeps it. Then delete *Puzzle Lab Solvers* and confirm. Its rows are gone from `Communities` and `Discusses`, and *Speed Demons* is still there. | [Page](communities/05-delete.png) · [MySQL](communities/05-delete.json) |
| Invalid input | Add a community named `speed demons` (the name of community 3 in lower case). The server shows an error and keeps the typed values. No row is added. | [Page](communities/06-invalid.png) · [MySQL](communities/06-invalid.json) |

## Rules checked by the page

- The community ID must be a whole number from 1 to 2147483647 and must not be used already.
- The name is required, at most 200 characters, and must be different from the other community names (case is ignored).
- The creator must be an existing user. Games must be existing games. The description is optional (at most 2000 characters, saved as `NULL` when empty).
- Search matches part of the name or description. `%` and `_` are searched as normal characters.
- Invalid filter values (for example `min_members=-1`) show an error and are ignored.
- Deleting asks for confirmation on a separate page. In one transaction it removes the community's `Joins` and `Discusses` rows and sets `Posts.CID` to `NULL` for its posts (the schema allows posts without a community). The posts stay, so their MongoDB comments keep working.

## Reproduce the checks

Use a disposable local MySQL database. Load the schema and `sql/seed.sql`, then set `MYSQL_PASSWORD` as in the [setup instructions](../README.md). The Communities tests only need MySQL. They add and remove test rows with IDs from 900001.

```sh
export GAMEVAULT_TEST=1
python -m unittest tests.test_communities -v
```

To capture the screenshots again, reload the schema and `sql/seed.sql` first, because the run adds community 7:

```sh
python -m pip install playwright
python -m playwright install chromium
python -m tests.capture_communities
```

If Google Chrome is installed, `BROWSER_CHANNEL=chrome python -m tests.capture_communities` uses it instead of downloading Chromium. On PowerShell, use `$env:GAMEVAULT_TEST = "1"` instead of the export command.
