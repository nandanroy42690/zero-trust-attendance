"""WSGI entry point for Render and other production servers."""

from app import create_app

app = create_app()
