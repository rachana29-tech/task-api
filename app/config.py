"""App settings, read from environment variables (see .env.example)."""
import os

DATABASE_URL = os.getenv("DATABASE_URL", "sqlite:///./tasks.db")

# Secret used to sign JWTs. Always set a long random value outside local dev.
JWT_SECRET = os.getenv("JWT_SECRET", "dev-only-secret-change-me-in-production-0123456789")
JWT_ALGORITHM = "HS256"
ACCESS_TOKEN_MINUTES = int(os.getenv("ACCESS_TOKEN_MINUTES", "30"))

# Comma-separated emails that are made admins when they register.
# This is how the very first admin is created.
ADMIN_EMAILS = {e.strip().lower() for e in os.getenv("ADMIN_EMAILS", "").split(",") if e.strip()}
