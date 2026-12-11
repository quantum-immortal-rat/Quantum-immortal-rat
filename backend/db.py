from contextlib import contextmanager
from pathlib import Path
from sqlalchemy import create_engine, event
from sqlalchemy.orm import DeclarativeBase, sessionmaker


class Base(DeclarativeBase):
    pass


class Database:
    def __init__(self, url):
        if url.startswith('sqlite:///') and ':memory:' not in url:
            Path(url.removeprefix('sqlite:///')).parent.mkdir(parents=True, exist_ok=True)
        kwargs = {'connect_args': {'check_same_thread': False}} if url.startswith('sqlite:') else {'pool_pre_ping': True}
        if url.endswith(':memory:'):
            from sqlalchemy.pool import StaticPool
            kwargs['poolclass'] = StaticPool
        self.engine = create_engine(url, **kwargs)
        if url.startswith('sqlite:'):
            @event.listens_for(self.engine, 'connect')
            def sqlite_setup(connection, _):
                connection.execute('PRAGMA foreign_keys=ON')
                connection.execute('PRAGMA busy_timeout=5000')
        self.Session = sessionmaker(self.engine, expire_on_commit=False)

    @contextmanager
    def session(self):
        with self.Session() as session:
            try:
                yield session
                session.commit()
            except Exception:
                session.rollback()
                raise

    def initialize(self):
        from backend import models  # noqa
        Base.metadata.create_all(self.engine)

    def check_schema(self):
        from alembic.migration import MigrationContext
        from alembic.script import ScriptDirectory
        expected=set(ScriptDirectory(str(Path(__file__).parent/'migrations')).get_heads())
        with self.engine.connect() as connection:
            actual=set(MigrationContext.configure(connection).get_current_heads())
        if actual!=expected:raise RuntimeError('Database schema is not current; run alembic upgrade head before production startup')
