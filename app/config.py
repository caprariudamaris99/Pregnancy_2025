import os

LANGUAGES = ["ro", "en"]

class Config:
    SECRET_KEY = os.environ.get("SECRET_KEY", "dev_key_123")
    SQLALCHEMY_DATABASE_URI = "postgresql://postgres:sqlscoala@localhost:5432/gravide_db"

    SQLALCHEMY_TRACK_MODIFICATIONS = False
