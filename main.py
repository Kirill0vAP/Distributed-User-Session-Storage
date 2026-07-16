from fastapi import FastAPI
from fastapi.responses import FileResponse
from cassandra.cluster import Cluster
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
import uuid
from datetime import datetime

app = FastAPI(
    title="Distributed User Session Storage",
    description="FastAPI service for personal notes, comments, and query-oriented storage in Apache Cassandra.",
    version="1.0.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

cluster = Cluster(["127.0.0.1"])
session = cluster.connect("notes_app")


class RegisterModel(BaseModel):
    email: str
    name: str
    password: str


class LoginModel(BaseModel):
    email: str
    password: str


class NoteModel(BaseModel):
    user_id: str
    title: str
    content: str
    category: str


class UpdateNoteModel(BaseModel):
    title: str
    content: str
    category: str


@app.get("/")
def root():
    return FileResponse("index.html")


@app.post("/register")
def register(data: RegisterModel):
    user_id = uuid.uuid4()

    session.execute(
        """
        INSERT INTO users_by_email (
            email, user_id, name, password_hash
        ) VALUES (%s, %s, %s, %s)
        """,
        (data.email, user_id, data.name, data.password)
    )

    return {"user_id": str(user_id)}


@app.post("/login")
def login(data: LoginModel):
    row = session.execute(
        "SELECT email, user_id, password_hash FROM users_by_email WHERE email=%s",
        (data.email,)
    ).one()

    if not row or row.password_hash != data.password:
        return {"error": "invalid credentials"}

    return {"user_id": str(row.user_id)}


@app.post("/notes")
def create_note(data: NoteModel):
    note_id = uuid.uuid4()
    created_at = datetime.utcnow()
    uid = uuid.UUID(data.user_id)

    session.execute(
        """
        INSERT INTO note_by_id (
            user_id, note_id, title, content, category, created_at
        ) VALUES (%s, %s, %s, %s, %s, %s)
        """,
        (uid, note_id, data.title, data.content, data.category, created_at)
    )

    session.execute(
        """
        INSERT INTO notes_by_user (
            user_id, created_at, note_id, title, content, category
        ) VALUES (%s, %s, %s, %s, %s, %s)
        """,
        (uid, created_at, note_id, data.title, data.content, data.category)
    )

    session.execute(
        """
        INSERT INTO notes_by_category (
            user_id, category, created_at, note_id, title, content
        ) VALUES (%s, %s, %s, %s, %s, %s)
        """,
        (uid, data.category, created_at, note_id, data.title, data.content)
    )

    session.execute(
        """
        INSERT INTO notes_by_date (
            user_id, created_at, note_id, title, content, category
        ) VALUES (%s, %s, %s, %s, %s, %s)
        """,
        (uid, created_at, note_id, data.title, data.content, data.category)
    )

    return {"note_id": str(note_id)}


@app.get("/notes/{user_id}")
def get_notes(user_id: str):
    rows = session.execute(
        "SELECT * FROM notes_by_user WHERE user_id=%s",
        (uuid.UUID(user_id),)
    )
    return list(rows)


@app.get("/notes/category/{user_id}/{category}")
def get_by_category(user_id: str, category: str):
    rows = session.execute(
        "SELECT * FROM notes_by_category WHERE user_id=%s AND category=%s",
        (uuid.UUID(user_id), category)
    )
    return list(rows)


@app.get("/notes/date/{user_id}")
def get_by_date(user_id: str):
    rows = session.execute(
        "SELECT * FROM notes_by_date WHERE user_id=%s",
        (uuid.UUID(user_id),)
    )
    return list(rows)


@app.get("/notes/{user_id}/{note_id}")
def get_note(user_id: str, note_id: str):
    row = session.execute(
        "SELECT * FROM note_by_id WHERE user_id=%s AND note_id=%s",
        (uuid.UUID(user_id), uuid.UUID(note_id))
    ).one()

    return row


@app.put("/notes/{user_id}/{note_id}")
def update_note(user_id: str, note_id: str, data: UpdateNoteModel):

    old = session.execute(
        "SELECT * FROM note_by_id WHERE user_id=%s AND note_id=%s",
        (uuid.UUID(user_id), uuid.UUID(note_id))
    ).one()

    if not old:
        return {"error": "not found"}

    uid = uuid.UUID(user_id)
    nid = uuid.UUID(note_id)

    session.execute(
        "DELETE FROM note_by_id WHERE user_id=%s AND note_id=%s",
        (uid, nid)
    )

    session.execute(
        "DELETE FROM notes_by_user WHERE user_id=%s AND created_at=%s AND note_id=%s",
        (uid, old.created_at, nid)
    )

    session.execute(
        "DELETE FROM notes_by_category WHERE user_id=%s AND category=%s AND created_at=%s AND note_id=%s",
        (uid, old.category, old.created_at, nid)
    )

    session.execute(
        "DELETE FROM notes_by_date WHERE user_id=%s AND created_at=%s AND note_id=%s",
        (uid, old.created_at, nid)
    )

    return create_note(NoteModel(
        user_id=user_id,
        title=data.title,
        content=data.content,
        category=data.category
    ))


@app.delete("/notes/{user_id}/{note_id}")
def delete_note(user_id: str, note_id: str):

    old = session.execute(
        "SELECT * FROM note_by_id WHERE user_id=%s AND note_id=%s",
        (uuid.UUID(user_id), uuid.UUID(note_id))
    ).one()

    if not old:
        return {"error": "not found"}

    uid = uuid.UUID(user_id)
    nid = uuid.UUID(note_id)

    session.execute(
        "DELETE FROM note_by_id WHERE user_id=%s AND note_id=%s",
        (uid, nid)
    )

    session.execute(
        "DELETE FROM notes_by_user WHERE user_id=%s AND created_at=%s AND note_id=%s",
        (uid, old.created_at, nid)
    )

    session.execute(
        "DELETE FROM notes_by_category WHERE user_id=%s AND category=%s AND created_at=%s AND note_id=%s",
        (uid, old.category, old.created_at, nid)
    )

    session.execute(
        "DELETE FROM notes_by_date WHERE user_id=%s AND created_at=%s AND note_id=%s",
        (uid, old.created_at, nid)
    )

    return {"status": "deleted"}


@app.get("/notes/{user_id}/{note_id}/comments")
def get_comments(user_id: str, note_id: str):

    rows = session.execute(
        """
        SELECT * FROM comments_by_note
        WHERE user_id=%s AND note_id=%s
        """,
        (uuid.UUID(user_id), uuid.UUID(note_id))
    )

    return list(rows)


@app.post("/notes/{user_id}/{note_id}/comments")
def add_comment(user_id: str, note_id: str, text: str):

    comment_id = uuid.uuid4()
    created_at = datetime.utcnow()

    session.execute(
        """
        INSERT INTO comments_by_note (
            user_id, note_id, comment_id, text, created_at
        ) VALUES (%s, %s, %s, %s, %s)
        """,
        (
            uuid.UUID(user_id),
            uuid.UUID(note_id),
            comment_id,
            text,
            created_at
        )
    )

    return {"comment_id": str(comment_id)}


@app.put("/comments/{user_id}/{note_id}/{comment_id}")
def update_comment(user_id: str, note_id: str, comment_id: str, text: str):

    session.execute(
        """
        UPDATE comments_by_note
        SET text=%s
        WHERE user_id=%s AND note_id=%s AND comment_id=%s
        """,
        (
            text,
            uuid.UUID(user_id),
            uuid.UUID(note_id),
            uuid.UUID(comment_id)
        )
    )

    return {"status": "updated"}


@app.delete("/comments/{user_id}/{note_id}/{comment_id}")
def delete_comment(user_id: str, note_id: str, comment_id: str):

    session.execute(
        """
        DELETE FROM comments_by_note
        WHERE user_id=%s AND note_id=%s AND comment_id=%s
        """,
        (
            uuid.UUID(user_id),
            uuid.UUID(note_id),
            uuid.UUID(comment_id)
        )
    )

    return {"status": "deleted"}
