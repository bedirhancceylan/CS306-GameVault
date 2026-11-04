# Schema guide

The [SQL schema](../sql/Group48_phase2.sql) maps 13 entity types and 27 relationships from the [final ER model](er-model.pdf) to 26 tables. Relationships on the many side of a 1:N link store a foreign key in the entity table. The 13 M:N relationships become separate tables.

## Entity tables

| Entity | Primary key | Other candidate key | Included ER relationships |
| --- | --- | --- | --- |
| Users | `UID` | `nickname` | — |
| Developers | `DID` | `email` | — |
| Publishers | `PID` | `email` | — |
| Games | `GID` | — | Publishes |
| Genres | `genID` | `name` | — |
| Communities | `CID` | — | Creates |
| DLCs | `GID, DLC_NO` | — | Has |
| Achievement | `GID, name` | — | Defines |
| payment | `PMID` | — | Registers |
| Messages | `MID` | — | Sends, Receives |
| Posts | `postID` | — | Writes, Contains |
| Tickets | `TID` | — | Opens |
| Gifts | `GiftID` | — | Sends, Receives, Contains, PaysFor |

Other candidate keys use `UNIQUE` together with `NOT NULL`. The schema does not make user email unique because the project notes do not require it.

## Relationship tables

| ER relationship | SQL table | Primary key |
| --- | --- | --- |
| Develops | `Develops` | `DID, GID` |
| BelongsTo | `BelongsTo` | `GID, genID` |
| Purchases | `Purchases` | `UID, GID` |
| Reviews | `Reviews` | `UID, GID` |
| AddsToWishlist | `AddsToWishlist` | `UID, GID` |
| Unlocks | `Unlocks` | `UID, GID, name` |
| PurchasesDLC | `PurchasesDLC` | `UID, GID, DLC_NO` |
| Joins | `Joins` | `UID, CID` |
| Discusses | `Discusses` | `CID, GID` |
| Likes | `Likes` | `UID, postID` |
| FriendsWith | `FriendsWith` | `UID1, UID2` |
| Follows between Users and Developers | `FollowsDevelopers` | `UID, DID` |
| Follows between Users and Publishers | `FollowsPublishers` | `UID, PID` |

The drawing uses the name Follows twice. The SQL tables have different names to keep the two relationships separate. In `FriendsWith`, both user IDs refer to `Users`.

## Key mapping rules

### Publishers and games

`Games.PID` is a `NOT NULL` foreign key to `Publishers.PID`. Each game therefore refers to one publisher. The column is not unique, so the same publisher can appear in several games.

### Weak entities

`DLC_NO` is unique within its game. Achievement `name` is also unique within its game. Their full primary keys include `GID`, and both owner foreign keys use `ON DELETE CASCADE`.

`PurchasesDLC` refers to the full `(GID, DLC_NO)` key. `Unlocks` refers to the full `(GID, name)` key. These relationship foreign keys keep MySQL's default deletion rule. Existing purchases or unlocks can therefore block deletion of the referenced weak entity and its owner.

### Required and optional links

Required links use `NOT NULL`. The drawing allows `Posts.author_UID`, `Posts.CID` and `Gifts.PMID` to be empty, so these foreign keys are nullable. Other 1:N links include the creator, owner, opener, sender and receiver roles shown in the model.

### Derived values

| ER attribute | Source |
| --- | --- |
| `Games.average_rating` | Reviews |
| `Genres.game_count` | BelongsTo |
| `Communities.total_membership` | Joins |
| `Posts.likes_count` | Likes |

These values are calculated when needed and are not stored as columns.

## Rules outside the table definitions

The ER model requires each game to have at least one developer. A foreign key cannot require every game to appear in `Develops`, so this rule needs an application check or another database mechanism in a later phase.

The composite keys allow one purchase, wishlist entry or review for each user and game pair. The current schema does not add an order or self-friendship rule to `FriendsWith`.

## SQL naming

Names follow the drawing. Spaces and hyphens in attribute labels use underscores in SQL. Role prefixes such as `sender_` and `receiver_` distinguish foreign keys to the same entity.

`Achievement` is singular and `payment` is lowercase, as in the drawing. Games uses `publish_status`, while DLCs uses `publishstatus`. These names are kept in the report and SQL.
