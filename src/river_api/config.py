"""Налаштування підключення до бази даних."""

import os

# Драйвер pg8000 (чистий Python) замість psycopg: Smart App Control у Windows
# блокує бінарну бібліотеку libpq, яку використовує psycopg.
DATABASE_URL = os.getenv(
    "DATABASE_URL",
    "postgresql+pg8000://postgres:postgres@localhost:5432/rivers",
)

DB_HOST = os.getenv("DB_HOST", "localhost")
DB_PORT = int(os.getenv("DB_PORT", "5432"))
DB_NAME = os.getenv("DB_NAME", "rivers")
DB_USER = os.getenv("DB_USER", "postgres")
DB_PASSWORD = os.getenv("DB_PASSWORD", "postgres")
