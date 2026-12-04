"""Database setup. Values are injected by Kubernetes environment variables."""
import os
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker, DeclarativeBase

def database_url():
    # Escape special characters in credentials in real deployments.
    user=os.getenv("MYSQL_USER", "bakery")
    password=os.getenv("MYSQL_PASSWORD", "bakery_dev_password")
    host=os.getenv("MYSQL_HOST", "mysql")
    port=os.getenv("MYSQL_PORT", "3306")
    name=os.getenv("MYSQL_DATABASE", "sweetcrust")
    return f"mysql+pymysql://{user}:{password}@{host}:{port}/{name}?charset=utf8mb4"

engine=create_engine(database_url(), pool_pre_ping=True, pool_recycle=3600)
SessionLocal=sessionmaker(bind=engine, autoflush=False, autocommit=False)
class Base(DeclarativeBase): pass

def get_db():
    db=SessionLocal()
    try: yield db
    finally: db.close()
