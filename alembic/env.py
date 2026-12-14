from alembic import context
from sqlalchemy import create_engine

from app.core.database import DATABASE_URL
from app.models.chat import Base

config = context.config
database_url = config.attributes.get("database_url", DATABASE_URL)
sync_url = database_url.replace("sqlite+aiosqlite:", "sqlite:", 1)


def run_migrations() -> None:
    if context.is_offline_mode():
        context.configure(url=sync_url, target_metadata=Base.metadata, literal_binds=True)
        with context.begin_transaction():
            context.run_migrations()
        return

    engine = create_engine(sync_url)
    try:
        with engine.connect() as connection:
            context.configure(connection=connection, target_metadata=Base.metadata)
            with context.begin_transaction():
                context.run_migrations()
    finally:
        engine.dispose()


run_migrations()
