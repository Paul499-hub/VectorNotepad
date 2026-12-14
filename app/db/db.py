from sqlalchemy.orm import declarative_base, sessionmaker
from sqlalchemy import create_engine, event, URL
from pathlib import Path
# Modules
from app.core.config import settings, APP_DIR

db_path = APP_DIR / settings.sqlite_db_path
db_path.parent.mkdir(parents=True, exist_ok=True)
engine = create_engine(f"sqlite:///{db_path}", connect_args={"check_same_thread": False})
def create_notes_fts():
    """Index `text` from existing sqlite `notes` table, uses id's from `notes.id`"""
    with engine.begin() as connection:

        insert_trigger_exists = connection.exec_driver_sql("""
            SELECT 1 FROM sqlite_master
            WHERE type = 'trigger' AND name = 'notes_fts_insert'
        """).scalar() is not None

        connection.exec_driver_sql("""
            CREATE VIRTUAL TABLE IF NOT EXISTS notes_fts
            USING fts5(text, content='notes', content_rowid='id')        
        """)
        # On sqlite `note`` create, `create notes_fts` row aswell
        connection.exec_driver_sql("""
            CREATE TRIGGER IF NOT EXISTS notes_fts_insert
            AFTER INSERT ON notes BEGIN
                INSERT INTO notes_fts(rowid, text) VALUES (new.id, new.text);
            END
        """)
        # On sqlite `note` delete, remove `notes_fts` row aswell
        connection.exec_driver_sql("""
            CREATE TRIGGER IF NOT EXISTS notes_fts_delete
            AFTER DELETE ON notes BEGIN
                INSERT INTO notes_fts(notes_fts, rowid, text)
                VALUES ('delete', old.id, old.text);
            END
        """)
        connection.exec_driver_sql("""
            CREATE TRIGGER IF NOT EXISTS notes_fts_update
            AFTER UPDATE OF text ON notes BEGIN
                INSERT INTO notes_fts(notes_fts, rowid, text)
                VALUES ('delete', old.id, old.text);
                INSERT INTO notes_fts(rowid, text) VALUES (new.id, new.text);
            END
        """)
        # Read every note already in notes and add its words to the search index
        if not insert_trigger_exists:
            connection.exec_driver_sql(
                "INSERT INTO notes_fts(notes_fts) VALUES ('rebuild')"
            )
        
      
@event.listens_for(engine, "connect")
def enable_foreign_keys(dbapi_connection, connection_record):
    cursor = dbapi_connection.cursor()
    cursor.execute("PRAGMA foreign_keys=ON")
    cursor.close()
SessionLocal = sessionmaker(bind=engine, autoflush=False, autocommit=False)


def unlock_database(path: Path, password: str) -> None:
    import sqlcipher3
    global engine 
    if not password:
        raise ValueError("The notebook password cannot be empty.")
    path.parent.mkdir(parents=True, exist_ok=True)
    # Connect using sqlcipher3 helper
    def connect():
        connection = sqlcipher3.connect(str(path), check_same_thread=False)
        try:
            connection.set_key(password)
            connection.execute("PRAGMA temp_store=MEMORY").close()
            connection.execute("PRAGMA foreign_keys=ON").close()
            return connection
        except Exception:
            connection.close()
            raise
    # Create encrypted engine
    encrypted_engine = create_engine(
        URL.create("sqlite", database=str(path)),
        module=sqlcipher3,
        creator=connect,
        hide_parameters=True,
    )
    try:
        with encrypted_engine.connect() as connection:
            connection.exec_driver_sql(
                "SELECT count(*) FROM sqlite_master"
            ).scalar_one()
    except Exception:
        encrypted_engine.dispose()
        raise
    engine.dispose()
    engine = encrypted_engine
    SessionLocal.configure(bind=engine)


def ensure_note_status_column() -> None:
    """One time use migration function for pending/ready note status column"""
    with engine.begin() as connection:
        columns = connection.exec_driver_sql(
            "PRAGMA table_info(notes)"
        ).mappings().all()

        if not any(column["name"] == "status" for column in columns):
            connection.exec_driver_sql(
                "ALTER TABLE notes "
                "ADD COLUMN status TEXT NOT NULL DEFAULT 'ready'"
            )

Base = declarative_base()
