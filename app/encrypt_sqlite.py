from contextlib import closing
from getpass import getpass

import sqlcipher3

from app.db.db import db_path


def main():
    source = db_path
    target = source.with_suffix(".encrypted.db")

    if not source.is_file():
        raise SystemExit(f"Source database missing: {source}")
    if target.exists():
        raise SystemExit(f"Output file already exists: {target}")

    password = getpass("Password for the encrypted copy: ")
    if not password or password != getpass("Confirm password: "):
        raise SystemExit("Passwords must match and cannot be empty.")

    with closing(sqlcipher3.connect(str(source))) as connection:
        connection.execute(
            "ATTACH DATABASE ? AS encrypted KEY ?", (str(target), password)
        )
        connection.execute("SELECT sqlcipher_export('encrypted')").fetchone()
        connection.execute("DETACH DATABASE encrypted")

    with closing(sqlcipher3.connect(str(target))) as connection:
        connection.set_key(password)
        note_count = connection.execute("SELECT count(*) FROM notes").fetchone()[0]

    print(f"Reopened encrypted copy with {note_count} notes: {target}")


if __name__ == "__main__":
    main()