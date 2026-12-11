from alembic import context
from sqlalchemy import create_engine
from backend.settings import Settings
from backend.db import Base
from backend import models

target_metadata=Base.metadata
if context.is_offline_mode():
    context.configure(url=Settings().database_url,target_metadata=target_metadata,literal_binds=True,dialect_opts={'paramstyle':'named'})
    with context.begin_transaction():context.run_migrations()
else:
    engine=create_engine(Settings().database_url)
    with engine.connect() as connection:
        context.configure(connection=connection,target_metadata=target_metadata,compare_type=True)
        with context.begin_transaction():context.run_migrations()
