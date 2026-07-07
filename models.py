from sqlalchemy import Column, Integer, String, Text, DateTime, create_engine, ForeignKey
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import sessionmaker
import datetime
import os

DATABASE_URL = os.getenv("DATABASE_URL", "sqlite:///./test.db")
engine = create_engine(DATABASE_URL, connect_args={"check_same_thread": False})
SessionLocal = sessionmaker(bind=engine)
Base = declarative_base()

class User(Base):
    __tablename__ = "users"
    id = Column(Integer, primary_key=True)
    telegram_id = Column(Integer, unique=True, index=True)
    allowed = Column(Integer, default=1)  # simple allowlist flag

class BrokerCredential(Base):
    __tablename__ = "broker_credentials"
    id = Column(Integer, primary_key=True)
    encrypted_token = Column(Text, nullable=False)

class Signal(Base):
    __tablename__ = "signals"
    id = Column(String, primary_key=True)
    symbol = Column(String)
    legs_json = Column(Text)
    size = Column(Integer)
    created_at = Column(DateTime, default=datetime.datetime.utcnow)

class Order(Base):
    __tablename__ = "orders"
    id = Column(Integer, primary_key=True)
    signal_id = Column(String)
    user_id = Column(Integer)
    status = Column(String)
    raw_response = Column(Text)
    created_at = Column(DateTime, default=datetime.datetime.utcnow)

def init_db():
    Base.metadata.create_all(bind=engine)
