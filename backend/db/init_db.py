"""
CLI entry point to initialize/migrate the Neon PostgreSQL schema:
    python -m db.init_db
"""

import asyncio
from db.connection import init_db


def main() -> None:
    asyncio.run(init_db())
    print("Smart Seat Selector schema initialized successfully on Neon PostgreSQL.")


if __name__ == "__main__":
    main()
