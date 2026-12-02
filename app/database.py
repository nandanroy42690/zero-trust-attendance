
from sqlalchemy import create_engine, URL
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import QueuePool
from sqlalchemy import text

_engine = None
_SessionLocal = None


def init_database(app):
    """Initialize the PostgreSQL connection pool."""
    global _engine, _SessionLocal

    config = app.config

    database_url = config.get("DATABASE_URL")
    if database_url:
        # Neon commonly supplies postgres://; SQLAlchemy's psycopg 3 driver
        # uses the postgresql+psycopg URL scheme.
        if database_url.startswith("postgres://"):
            database_url = "postgresql+psycopg://" + database_url[len("postgres://"):]
        elif database_url.startswith("postgresql://"):
            database_url = "postgresql+psycopg://" + database_url[len("postgresql://"):]
        engine_url = database_url
    else:
        engine_url = None

    username = config.get("DB_USER")
    password = config.get("DB_PASSWORD")
    host = config.get("DB_HOST", "localhost")
    port = int(config.get("DB_PORT", 5432))
    database = config.get("DB_NAME", "zero_trust_attendance_dev")

    if engine_url is None:
        if not username or not password:
            raise RuntimeError(
                "Configure DATABASE_URL or both DB_USER and DB_PASSWORD."
            )
        engine_url = URL.create(
            drivername="postgresql+psycopg",
            username=username,
            password=password,
            host=host,
            port=port,
            database=database,
        )

    _engine = create_engine(
        engine_url,
        poolclass=QueuePool,
        pool_pre_ping=True,
        pool_size=5,
        max_overflow=5,
        pool_recycle=1800,
    )

    _SessionLocal = sessionmaker(
        bind=_engine,
        autoflush=False,
        expire_on_commit=False,
    )


def get_engine():
    if _engine is None:
        raise RuntimeError("Database has not been initialized.")
    return _engine


def get_db_session():
    if _SessionLocal is None:
        raise RuntimeError("Database has not been initialized.")
    return _SessionLocal()


def close_db_session(session):
    if session is not None:
        session.close()


def get_tenant_session(institution_id):
    """
    Create a transaction with trusted, transaction-local
    institution context for PostgreSQL RLS.
    """
    session = get_db_session()

    try:
        session.begin()

        session.execute(
            text("""
                SELECT set_config(
                    'app.current_institution_id',
                    :institution_id,
                    true
                )
            """),
            {"institution_id": str(institution_id)}
        )

        return session

    except Exception:
        session.rollback()
        session.close()
        raise
