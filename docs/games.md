# Games verification

Each test was done on the Games page (`/games`). After each step, a query was run in MySQL Workbench on the `gamevault` database to show that the change was really stored in MySQL. The same test game (ID 13) is followed from creation to deletion.

| Test | What to check | Evidence |
| --- | --- | --- |
| Create | Add game 13 "Test Quest" (Blue Comet Games, 12.50, Early Access). The green "was added" message appears and the game is in the list. `SELECT * FROM Games WHERE GID = 13;` returns the new row. | [Page](games/01-create.png) · [List](games/01-create-list.png) · [MySQL](games/01-create-mysql.png) |
| Read | Open the page. All games are listed with their publisher names (from the Publishers table). `SELECT * FROM Games;` returns the same games. | [Page](games/02-read.png) · [MySQL](games/02-read-mysql.png) |
| Search and filter | Choose status "Released" and min price 10. Only released games that cost 10 or more are listed. `SELECT * FROM Games WHERE publish_status = 'Released' AND price >= 10;` returns the same games. | [Page](games/03-filter.png) · [MySQL](games/03-filter-mysql.png) |
| Update | Edit game 13: change the name to "Test Quest 2", the price to 15 and the status to Released. The green "was updated" message appears. `SELECT * FROM Games WHERE GID = 13;` shows the new values. | [Edit form](games/04-update-form.png) · [Page](games/04-update.png) · [List](games/04-update-list.png) · [MySQL](games/04-update-mysql.png) |
| Delete | Click Delete for game 13. The browser asks for confirmation first. After confirming, the green "was deleted" message appears. `SELECT * FROM Games WHERE GID = 13;` returns no rows. | [Confirmation](games/05-delete-confirm.png) · [Page](games/05-delete.png) · [List](games/05-delete-list.png) · [MySQL](games/05-delete-mysql.png) |
| Invalid input | Try to add a new game with ID 1, which already exists. The red error message "A game with ID 1 already exists" appears and nothing is added. `SELECT * FROM Games WHERE GID = 1;` still shows only the original game. | [Form](games/06-invalid-form.png) · [Page](games/06-invalid.png) · [MySQL](games/06-invalid-mysql.png) |

Other error cases handled on this page: empty name, negative price, missing publisher or status, an invalid price in the filter, and deleting a game that has purchases (MySQL blocks it because of the foreign key in `Purchases`, and the page shows a red error message).
