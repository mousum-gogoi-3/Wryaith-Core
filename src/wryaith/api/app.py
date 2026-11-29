"""Minimal FastAPI application entry point for environment verification."""

from fastapi import FastAPI

from wryaith.core.config import get_settings


def create_app() -> FastAPI:
    """Create the minimal FastAPI app without requiring a live database."""
    settings = get_settings()
    app = FastAPI(title="Wryaith API", version="0.1.0")
    app.state.env = settings.env

    @app.get("/health")
    def health() -> dict[str, str]:
        return {"status": "ok", "service": "wryaith", "env": settings.env}

    return app


app = create_app()

