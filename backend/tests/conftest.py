import os

os.environ["DATABASE_URL"] = "sqlite+aiosqlite:///:memory:"
os.environ["APP_SECRET"] = "test-secret-that-is-at-least-32-bytes-long"
os.environ["AI_PROVIDER"] = "local"
