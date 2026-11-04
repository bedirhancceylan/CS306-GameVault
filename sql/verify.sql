-- Run against the Phase 2 database. All statements are read-only.
WITH expected_tables AS (
    SELECT 'Users' AS name
    UNION ALL SELECT 'Developers'
    UNION ALL SELECT 'Publishers'
    UNION ALL SELECT 'Games'
    UNION ALL SELECT 'Genres'
    UNION ALL SELECT 'Communities'
    UNION ALL SELECT 'DLCs'
    UNION ALL SELECT 'Achievement'
    UNION ALL SELECT 'payment'
    UNION ALL SELECT 'Messages'
    UNION ALL SELECT 'Posts'
    UNION ALL SELECT 'Tickets'
    UNION ALL SELECT 'Gifts'
    UNION ALL SELECT 'Develops'
    UNION ALL SELECT 'BelongsTo'
    UNION ALL SELECT 'Purchases'
    UNION ALL SELECT 'Reviews'
    UNION ALL SELECT 'AddsToWishlist'
    UNION ALL SELECT 'Unlocks'
    UNION ALL SELECT 'PurchasesDLC'
    UNION ALL SELECT 'Joins'
    UNION ALL SELECT 'Discusses'
    UNION ALL SELECT 'Likes'
    UNION ALL SELECT 'FriendsWith'
    UNION ALL SELECT 'FollowsDevelopers'
    UNION ALL SELECT 'FollowsPublishers'
), checks AS (
    SELECT 1 AS check_order, 'Database selected' AS check_name,
           '1' AS expected,
           CAST((SELECT DATABASE() IS NOT NULL) AS CHAR) AS actual
    UNION ALL
    SELECT 2 AS check_order, 'Expected tables present' AS check_name,
           '26' AS expected,
           CAST((SELECT COUNT(*) FROM information_schema.TABLES t JOIN expected_tables e ON e.name = t.TABLE_NAME WHERE t.TABLE_SCHEMA = DATABASE() AND t.TABLE_TYPE = 'BASE TABLE') AS CHAR) AS actual
    UNION ALL
    SELECT 3 AS check_order, 'Unexpected tables' AS check_name,
           '0' AS expected,
           CAST((SELECT COUNT(*) FROM information_schema.TABLES t WHERE t.TABLE_SCHEMA = DATABASE() AND t.TABLE_TYPE = 'BASE TABLE' AND NOT EXISTS (SELECT 1 FROM expected_tables e WHERE e.name = t.TABLE_NAME)) AS CHAR) AS actual
    UNION ALL
    SELECT 4 AS check_order, 'InnoDB tables' AS check_name,
           '26' AS expected,
           CAST((SELECT COUNT(*) FROM information_schema.TABLES WHERE TABLE_SCHEMA = DATABASE() AND ENGINE = 'InnoDB') AS CHAR) AS actual
    UNION ALL
    SELECT 5 AS check_order, 'Primary keys' AS check_name,
           '26' AS expected,
           CAST((SELECT COUNT(*) FROM information_schema.TABLE_CONSTRAINTS WHERE CONSTRAINT_SCHEMA = DATABASE() AND CONSTRAINT_TYPE = 'PRIMARY KEY') AS CHAR) AS actual
    UNION ALL
    SELECT 6 AS check_order, 'Foreign keys' AS check_name,
           '40' AS expected,
           CAST((SELECT COUNT(*) FROM information_schema.TABLE_CONSTRAINTS WHERE CONSTRAINT_SCHEMA = DATABASE() AND CONSTRAINT_TYPE = 'FOREIGN KEY') AS CHAR) AS actual
    UNION ALL
    SELECT 7 AS check_order, 'Other unique keys' AS check_name,
           '4' AS expected,
           CAST((SELECT COUNT(*) FROM information_schema.TABLE_CONSTRAINTS WHERE CONSTRAINT_SCHEMA = DATABASE() AND CONSTRAINT_TYPE = 'UNIQUE') AS CHAR) AS actual
    UNION ALL
    SELECT 8 AS check_order, 'NOT NULL columns' AS check_name,
           '90' AS expected,
           CAST((SELECT COUNT(*) FROM information_schema.COLUMNS WHERE TABLE_SCHEMA = DATABASE() AND IS_NULLABLE = 'NO') AS CHAR) AS actual
    UNION ALL
    SELECT 9 AS check_order, 'Candidate keys' AS check_name,
           '4' AS expected,
           CAST((SELECT COUNT(*) FROM (SELECT tc.TABLE_NAME, GROUP_CONCAT(k.COLUMN_NAME ORDER BY k.ORDINAL_POSITION) AS columns_used FROM information_schema.TABLE_CONSTRAINTS tc JOIN information_schema.KEY_COLUMN_USAGE k ON k.CONSTRAINT_SCHEMA = tc.CONSTRAINT_SCHEMA AND k.TABLE_NAME = tc.TABLE_NAME AND k.CONSTRAINT_NAME = tc.CONSTRAINT_NAME WHERE tc.CONSTRAINT_SCHEMA = DATABASE() AND tc.CONSTRAINT_TYPE = 'UNIQUE' GROUP BY tc.TABLE_NAME, tc.CONSTRAINT_NAME) AS keys_found WHERE (TABLE_NAME = 'Users' AND columns_used = 'nickname') OR (TABLE_NAME IN ('Developers', 'Publishers') AND columns_used = 'email') OR (TABLE_NAME = 'Genres' AND columns_used = 'name')) AS CHAR) AS actual
    UNION ALL
    SELECT 10 AS check_order, 'DLCs primary key' AS check_name,
           'GID,DLC_NO' AS expected,
           CAST((SELECT GROUP_CONCAT(COLUMN_NAME ORDER BY ORDINAL_POSITION) FROM information_schema.KEY_COLUMN_USAGE WHERE TABLE_SCHEMA = DATABASE() AND TABLE_NAME = 'DLCs' AND CONSTRAINT_NAME = 'PRIMARY') AS CHAR) AS actual
    UNION ALL
    SELECT 11 AS check_order, 'Achievement primary key' AS check_name,
           'GID,name' AS expected,
           CAST((SELECT GROUP_CONCAT(COLUMN_NAME ORDER BY ORDINAL_POSITION) FROM information_schema.KEY_COLUMN_USAGE WHERE TABLE_SCHEMA = DATABASE() AND TABLE_NAME = 'Achievement' AND CONSTRAINT_NAME = 'PRIMARY') AS CHAR) AS actual
    UNION ALL
    SELECT 12 AS check_order, 'Unlocks primary key' AS check_name,
           'UID,GID,name' AS expected,
           CAST((SELECT GROUP_CONCAT(COLUMN_NAME ORDER BY ORDINAL_POSITION) FROM information_schema.KEY_COLUMN_USAGE WHERE TABLE_SCHEMA = DATABASE() AND TABLE_NAME = 'Unlocks' AND CONSTRAINT_NAME = 'PRIMARY') AS CHAR) AS actual
    UNION ALL
    SELECT 13 AS check_order, 'PurchasesDLC primary key' AS check_name,
           'UID,GID,DLC_NO' AS expected,
           CAST((SELECT GROUP_CONCAT(COLUMN_NAME ORDER BY ORDINAL_POSITION) FROM information_schema.KEY_COLUMN_USAGE WHERE TABLE_SCHEMA = DATABASE() AND TABLE_NAME = 'PurchasesDLC' AND CONSTRAINT_NAME = 'PRIMARY') AS CHAR) AS actual
    UNION ALL
    SELECT 14 AS check_order, 'Reviews primary key' AS check_name,
           'UID,GID' AS expected,
           CAST((SELECT GROUP_CONCAT(COLUMN_NAME ORDER BY ORDINAL_POSITION) FROM information_schema.KEY_COLUMN_USAGE WHERE TABLE_SCHEMA = DATABASE() AND TABLE_NAME = 'Reviews' AND CONSTRAINT_NAME = 'PRIMARY') AS CHAR) AS actual
    UNION ALL
    SELECT 15 AS check_order, 'FriendsWith primary key' AS check_name,
           'UID1,UID2' AS expected,
           CAST((SELECT GROUP_CONCAT(COLUMN_NAME ORDER BY ORDINAL_POSITION) FROM information_schema.KEY_COLUMN_USAGE WHERE TABLE_SCHEMA = DATABASE() AND TABLE_NAME = 'FriendsWith' AND CONSTRAINT_NAME = 'PRIMARY') AS CHAR) AS actual
    UNION ALL
    SELECT 16 AS check_order, 'Likes primary key' AS check_name,
           'UID,postID' AS expected,
           CAST((SELECT GROUP_CONCAT(COLUMN_NAME ORDER BY ORDINAL_POSITION) FROM information_schema.KEY_COLUMN_USAGE WHERE TABLE_SCHEMA = DATABASE() AND TABLE_NAME = 'Likes' AND CONSTRAINT_NAME = 'PRIMARY') AS CHAR) AS actual
    UNION ALL
    SELECT 17 AS check_order, 'All cascade foreign keys' AS check_name,
           '2' AS expected,
           CAST((SELECT COUNT(*) FROM information_schema.REFERENTIAL_CONSTRAINTS WHERE CONSTRAINT_SCHEMA = DATABASE() AND DELETE_RULE = 'CASCADE') AS CHAR) AS actual
    UNION ALL
    SELECT 18 AS check_order, 'DLCs owner deletion' AS check_name,
           'CASCADE' AS expected,
           CAST((SELECT DELETE_RULE FROM information_schema.REFERENTIAL_CONSTRAINTS WHERE CONSTRAINT_SCHEMA = DATABASE() AND TABLE_NAME = 'DLCs' AND REFERENCED_TABLE_NAME = 'Games') AS CHAR) AS actual
    UNION ALL
    SELECT 19 AS check_order, 'Achievement owner deletion' AS check_name,
           'CASCADE' AS expected,
           CAST((SELECT DELETE_RULE FROM information_schema.REFERENTIAL_CONSTRAINTS WHERE CONSTRAINT_SCHEMA = DATABASE() AND TABLE_NAME = 'Achievement' AND REFERENCED_TABLE_NAME = 'Games') AS CHAR) AS actual
    UNION ALL
    SELECT 20 AS check_order, 'Unlocks weak entity reference' AS check_name,
           'Achievement(GID,name)' AS expected,
           CAST((SELECT CONCAT(REFERENCED_TABLE_NAME, '(', GROUP_CONCAT(REFERENCED_COLUMN_NAME ORDER BY ORDINAL_POSITION), ')') FROM information_schema.KEY_COLUMN_USAGE WHERE TABLE_SCHEMA = DATABASE() AND TABLE_NAME = 'Unlocks' AND REFERENCED_TABLE_NAME = 'Achievement' GROUP BY REFERENCED_TABLE_NAME) AS CHAR) AS actual
    UNION ALL
    SELECT 21 AS check_order, 'PurchasesDLC weak entity reference' AS check_name,
           'DLCs(GID,DLC_NO)' AS expected,
           CAST((SELECT CONCAT(REFERENCED_TABLE_NAME, '(', GROUP_CONCAT(REFERENCED_COLUMN_NAME ORDER BY ORDINAL_POSITION), ')') FROM information_schema.KEY_COLUMN_USAGE WHERE TABLE_SCHEMA = DATABASE() AND TABLE_NAME = 'PurchasesDLC' AND REFERENCED_TABLE_NAME = 'DLCs' GROUP BY REFERENCED_TABLE_NAME) AS CHAR) AS actual
    UNION ALL
    SELECT 22 AS check_order, 'Publisher link required' AS check_name,
           'NO' AS expected,
           CAST((SELECT IS_NULLABLE FROM information_schema.COLUMNS WHERE TABLE_SCHEMA = DATABASE() AND TABLE_NAME = 'Games' AND COLUMN_NAME = 'PID') AS CHAR) AS actual
    UNION ALL
    SELECT 23 AS check_order, 'Publisher link target' AS check_name,
           'Publishers(PID)' AS expected,
           CAST((SELECT CONCAT(REFERENCED_TABLE_NAME, '(', REFERENCED_COLUMN_NAME, ')') FROM information_schema.KEY_COLUMN_USAGE WHERE TABLE_SCHEMA = DATABASE() AND TABLE_NAME = 'Games' AND COLUMN_NAME = 'PID' AND REFERENCED_TABLE_NAME IS NOT NULL) AS CHAR) AS actual
    UNION ALL
    SELECT 24 AS check_order, 'Publisher column not unique' AS check_name,
           '0' AS expected,
           CAST((SELECT COUNT(*) FROM information_schema.STATISTICS WHERE TABLE_SCHEMA = DATABASE() AND TABLE_NAME = 'Games' AND COLUMN_NAME = 'PID' AND NON_UNIQUE = 0) AS CHAR) AS actual
    UNION ALL
    SELECT 25 AS check_order, 'Optional links nullable' AS check_name,
           '3' AS expected,
           CAST((SELECT COUNT(*) FROM information_schema.COLUMNS WHERE TABLE_SCHEMA = DATABASE() AND IS_NULLABLE = 'YES' AND ((TABLE_NAME = 'Posts' AND COLUMN_NAME IN ('author_UID', 'CID')) OR (TABLE_NAME = 'Gifts' AND COLUMN_NAME = 'PMID'))) AS CHAR) AS actual
    UNION ALL
    SELECT 26 AS check_order, 'Derived columns stored' AS check_name,
           '0' AS expected,
           CAST((SELECT COUNT(*) FROM information_schema.COLUMNS WHERE TABLE_SCHEMA = DATABASE() AND ((TABLE_NAME = 'Games' AND COLUMN_NAME = 'average_rating') OR (TABLE_NAME = 'Genres' AND COLUMN_NAME = 'game_count') OR (TABLE_NAME = 'Communities' AND COLUMN_NAME = 'total_membership') OR (TABLE_NAME = 'Posts' AND COLUMN_NAME = 'likes_count'))) AS CHAR) AS actual
)
SELECT check_name, expected, actual,
       IF(actual = expected, 'PASS', 'FAIL') AS result
FROM checks
ORDER BY check_order;
