Use Alembic for migrations.

Quick start:
1. alembic init migrations
2. configure sqlalchemy.url in alembic.ini
3. alembic revision --autogenerate -m "init"
4. alembic upgrade head
