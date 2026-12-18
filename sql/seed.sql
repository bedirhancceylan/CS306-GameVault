-- GameVault CS306 Part 1 - Group 48
-- Sample data. Run this file after Group48_phase2.sql (see README).
-- All names, e-mails and password hashes below are made up.


-- =====================================================
-- Users, Publishers, Games, Purchases (Games page - Alp Pişkin)
-- =====================================================

INSERT INTO Users (UID, nickname, email, name, password_hash, created_at, last_login, balance)
VALUES
  (1, 'shadowfox',  'ayse.k@example.com',   'Ayse Kaya',      'demo_hash_1', '2025-01-10 14:20:00', '2026-12-01 18:05:00', 120.50),
  (2, 'pixelmaster','mehmet.d@example.com', 'Mehmet Demir',   'demo_hash_2', '2025-02-03 09:15:00', '2026-11-28 21:40:00', 45.00),
  (3, 'nightowl',   'zeynep.a@example.com', 'Zeynep Arslan',  'demo_hash_3', '2025-03-22 22:05:00', '2026-12-05 23:10:00', 0.00),
  (4, 'redknight',  'can.y@example.com',    'Can Yildiz',     'demo_hash_4', '2025-05-14 11:30:00', NULL,                  15.75),
  (5, 'stargazer',  'elif.s@example.com',   'Elif Sahin',     'demo_hash_5', '2025-06-01 16:45:00', '2026-12-10 10:00:00', 230.00),
  (6, 'ironclad',   'burak.o@example.com',  'Burak Ozturk',   'demo_hash_6', '2025-08-19 13:00:00', '2026-10-15 19:25:00', 8.20),
  (7, 'luckycat',   'selin.c@example.com',  'Selin Celik',    'demo_hash_7', '2025-11-02 20:10:00', '2026-12-11 08:30:00', 60.00),
  (8, 'frostbyte',  'emre.k@example.com',   'Emre Kurt',      'demo_hash_8', '2026-01-25 08:55:00', NULL,                  NULL);

INSERT INTO Publishers (PID, name, founded_year, website, email, password_hash, created_at, description, balance, revenue)
VALUES
  (1, 'Northwind Interactive', 2008, 'https://northwind.example.com', 'contact@northwind.example.com', 'demo_hash_p1', '2024-09-01 10:00:00', 'Publisher of strategy and simulation games.', 15000.00, 98000.00),
  (2, 'Blue Comet Games',      2015, 'https://bluecomet.example.com', 'hello@bluecomet.example.com',   'demo_hash_p2', '2024-10-12 12:30:00', 'Small publisher focused on indie games.',     4200.00,  23500.00),
  (3, 'Redstone Studios',      2001, NULL,                            'info@redstone.example.com',     'demo_hash_p3', '2024-11-20 09:45:00', NULL,                                          30000.00, 250000.00),
  (4, 'Moonlight Publishing',  2019, 'https://moonlight.example.com', 'team@moonlight.example.com',    'demo_hash_p4', '2025-01-05 15:15:00', 'Publisher of story-driven adventure games.',  900.00,   6100.00),
  (5, 'Arcade Harbor',         2012, 'https://arcadeharbor.example.com', 'support@arcadeharbor.example.com', 'demo_hash_p5', '2025-03-18 17:00:00', 'Racing and arcade games.', 7600.00, 41000.00);

INSERT INTO Games (GID, PID, name, price, release_date, description, publish_status)
VALUES
  (1,  1, 'Starfall Tactics',   29.99, '2023-04-12', 'Turn-based strategy game set in space.',          'Released'),
  (2,  2, 'Pixel Farm Story',   14.99, '2022-09-30', 'Relaxing farming game with pixel art.',           'Released'),
  (3,  3, 'Shadow Harbor',      49.99, '2024-02-20', 'Open world action game in a port city.',          'Released'),
  (4,  5, 'Neon Drift',         19.99, '2023-11-05', 'Arcade racing game in a neon city.',              'Released'),
  (5,  3, 'Kingdom of Ash',     39.99, '2025-06-14', 'Medieval role-playing game.',                     'Early Access'),
  (6,  4, 'Ocean Depths',       24.99, '2024-08-01', 'Underwater exploration and survival.',            'Released'),
  (7,  2, 'Sky Couriers',        9.99, '2025-10-10', 'Deliver packages with your airship.',             'Early Access'),
  (8,  1, 'Iron Valley',        34.99, NULL,         'City-building game in an industrial valley.',     'Coming Soon'),
  (9,  4, 'Puzzle Lab',          0.00, '2022-03-15', 'Free puzzle game with 100 levels.',               'Released'),
  (10, 4, 'Last Signal',        19.99, NULL,         'Story-driven sci-fi adventure.',                  'Coming Soon'),
  (11, 5, 'Frost Peak Racing',  29.99, '2024-12-01', 'Winter racing on mountain roads.',                'Released'),
  (12, 2, 'Desert Runner',       4.99, '2023-07-21', NULL,                                              'Released');

-- Games 1, 2, 3, 4, 6 and 9 have purchases, so they cannot be deleted
-- (the foreign keys in Purchases refer to them).
INSERT INTO Purchases (UID, GID, purchase_at, price_paid, total_playtime)
VALUES
  (1, 1, '2025-02-01 19:00:00', 29.99, 54.50),
  (1, 3, '2025-03-10 20:15:00', 44.99, 12.00),
  (2, 2, '2025-02-14 18:30:00', 14.99, 120.25),
  (2, 9, '2025-02-15 10:00:00',  0.00,  6.75),
  (3, 3, '2025-04-02 23:45:00', 49.99, 33.00),
  (3, 6, '2025-09-12 21:00:00', 24.99,  8.50),
  (4, 4, '2025-06-20 15:10:00', 19.99,  2.25),
  (5, 1, '2025-07-01 12:00:00', 25.49, 80.00),
  (5, 2, '2025-07-01 12:05:00', 14.99, 15.00),
  (7, 9, '2026-01-03 09:20:00',  0.00,  1.50);


-- =====================================================
-- Communities, Joins, Posts (Communities page - Mervan Temel)
-- =====================================================

-- Community 6 has no members, posts or games, so it can be deleted
-- without changing other records.
INSERT INTO Communities (CID, creator_UID, name, description)
VALUES
  (1, 1, 'Starfall Strategists',    'Fleet builds, map control and turn-order tricks for Starfall Tactics.'),
  (2, 2, 'Cozy Farmers',            'Crop calendars, farm layouts and relaxing puzzle breaks.'),
  (3, 4, 'Speed Demons',            'Racing setups, track times and weekly time-trial challenges.'),
  (4, 3, 'Shadow Harbor Explorers', 'Maps, side quests and boss tips for Shadow Harbor.'),
  (5, 5, 'Indie Corner',            'Short indie games worth playing on a weekend.'),
  (6, 6, 'Iron Valley Planners',    NULL);

-- Members of each community. The creator joins as Owner.
INSERT INTO Joins (UID, CID, role, join_date)
VALUES
  (1, 1, 'Owner',     '2025-02-02 10:00:00'),
  (5, 1, 'Moderator', '2025-07-02 18:30:00'),
  (3, 1, 'Member',    '2025-05-11 21:15:00'),
  (2, 2, 'Owner',     '2025-02-16 09:00:00'),
  (5, 2, 'Member',    '2025-07-03 13:45:00'),
  (7, 2, 'Member',    '2026-01-04 11:20:00'),
  (4, 3, 'Owner',     '2025-06-21 16:00:00'),
  (2, 3, 'Member',    '2025-08-09 20:10:00'),
  (6, 3, 'Member',    '2025-09-01 19:40:00'),
  (3, 4, 'Owner',     '2025-04-03 22:30:00'),
  (1, 4, 'Member',    '2025-03-12 17:05:00'),
  (5, 5, 'Owner',     '2025-07-05 12:00:00'),
  (7, 5, 'Member',    '2026-01-05 08:50:00');

-- Games talked about in each community
INSERT INTO Discusses (CID, GID)
VALUES
  (1, 1), (1, 8),
  (2, 2), (2, 9),
  (3, 4), (3, 11),
  (4, 3),
  (5, 7), (5, 9), (5, 12);

-- Posts 1, 2 and 3 are the posts that the MongoDB comments refer to
-- (see seed_comments.py). Each author is a member of the community.
INSERT INTO Posts (postID, author_UID, CID, title, content, created_at, edited_at)
VALUES
  (1, 1, 1, 'First impressions', 'Just finished the first campaign of Starfall Tactics. What stood out to you?', '2026-11-30 12:00:00', NULL),
  (2, 2, 3, 'Co-op weekend',     'Who wants to race together this weekend? Saturday evening works for me.',     '2026-11-30 12:30:00', NULL),
  (3, 3, 4, 'New player tips',   'Share your favourite tip for players starting Shadow Harbor.',                 '2026-11-30 13:00:00', '2026-11-30 13:20:00'),
  (4, 2, 2, 'Best autumn crops', 'Pumpkins or corn? Post your autumn farm layout.',                              '2026-12-02 09:10:00', NULL),
  (5, 4, 3, 'Track times thread','Post your best lap on Frost Peak. Current record: 1:42.3.',                    '2026-12-03 20:45:00', NULL);
