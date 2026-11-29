"""Database engine, session, and tenant-context configuration placeholders."""

from uuid import UUID

from sqlalchemy import Engine, create_engine, text
from sqlalchemy.orm import Session, sessionmaker

from wryaith.core.config import Settings

TENANT_GUC_NAME = "app.current_tenant"


def build_engine(settings: Settings) -> Engine | None:
    """Create a SQLAlchemy 2.x engine when DATABASE_URL is configured."""
    if not settings.database_url:
        return None
    return create_engine(
        settings.database_url,
        pool_size=settings.db_pool_size,
        max_overflow=settings.db_max_overflow,
        pool_pre_ping=True,
    )


def build_session_factory(engine: Engine) -> sessionmaker[Session]:
    """Create a SQLAlchemy session factory."""
    return sessionmaker(bind=engine, autoflush=False, autocommit=False, expire_on_commit=False)


def set_transaction_tenant(session: Session, tenant_id: UUID) -> None:
    """Bind transaction-local app.current_tenant for FORCE ROW LEVEL SECURITY."""
    session.execute(
        text("SELECT set_config(:guc_name, :tenant_id, true)"),
        {"guc_name": TENANT_GUC_NAME, "tenant_id": str(tenant_id)},
    )

