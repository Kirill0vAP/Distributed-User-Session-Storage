CREATE KEYSPACE IF NOT EXISTS notes_app
WITH replication = {
  'class': 'SimpleStrategy',
  'replication_factor': 1
};

USE notes_app;

CREATE TABLE IF NOT EXISTS users_by_email (
  email text PRIMARY KEY,
  user_id uuid,
  name text,
  password_hash text
);

CREATE TABLE IF NOT EXISTS note_by_id (
  user_id uuid,
  note_id uuid,
  title text,
  content text,
  category text,
  created_at timestamp,
  PRIMARY KEY ((user_id), note_id)
);

CREATE TABLE IF NOT EXISTS notes_by_user (
  user_id uuid,
  created_at timestamp,
  note_id uuid,
  title text,
  content text,
  category text,
  PRIMARY KEY ((user_id), created_at, note_id)
) WITH CLUSTERING ORDER BY (created_at DESC);

CREATE TABLE IF NOT EXISTS notes_by_category (
  user_id uuid,
  category text,
  created_at timestamp,
  note_id uuid,
  title text,
  content text,
  PRIMARY KEY ((user_id), category, created_at, note_id)
) WITH CLUSTERING ORDER BY (category ASC, created_at DESC);

CREATE TABLE IF NOT EXISTS notes_by_date (
  user_id uuid,
  created_at timestamp,
  note_id uuid,
  title text,
  content text,
  category text,
  PRIMARY KEY ((user_id), created_at, note_id)
) WITH CLUSTERING ORDER BY (created_at DESC);

CREATE TABLE IF NOT EXISTS comments_by_note (
  user_id uuid,
  note_id uuid,
  comment_id uuid,
  text text,
  created_at timestamp,
  PRIMARY KEY ((user_id, note_id), comment_id)
);
