import datetime
from sqlalchemy import create_engine, Column, Integer, String, Text, DateTime
from sqlalchemy.orm import declarative_base, sessionmaker

DATABASE_URL = "sqlite:///./agent_app.db"

engine = create_engine(DATABASE_URL, connect_args={"check_same_thread": False})
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
Base = declarative_base()


class Device(Base):
    __tablename__ = "devices"
    id = Column(Integer, primary_key=True, index=True)
    hostname = Column(String, unique=True, index=True, nullable=False)
    ip_address = Column(String, nullable=False)
    status = Column(String, default="ONLINE")  # ONLINE, DEGRADED, OFFLINE
    cpu_load = Column(Integer, default=10)


class Ticket(Base):
    __tablename__ = "tickets"
    id = Column(Integer, primary_key=True, index=True)
    ticket_code = Column(String, unique=True, index=True)
    hostname = Column(String, nullable=False)
    issue = Column(String, nullable=False)
    status = Column(String, default="OPEN")
    created_at = Column(DateTime, default=lambda: datetime.datetime.now(datetime.timezone.utc))


class ChatMessage(Base):
    __tablename__ = "chat_messages"
    id = Column(Integer, primary_key=True, index=True)
    session_id = Column(String, index=True, nullable=False)
    role = Column(String, nullable=False)  # "user" or "model"
    content = Column(Text, nullable=False)
    timestamp = Column(DateTime, default=lambda: datetime.datetime.now(datetime.timezone.utc))


def init_db():
    Base.metadata.create_all(bind=engine)
    db = SessionLocal()
    # Seed initial devices if table is empty
    if db.query(Device).count() == 0:
        seed_devices = [
            Device(hostname="core-sw-01", ip_address="10.0.1.1", status="ONLINE", cpu_load=18),
            Device(hostname="edge-rtr-02", ip_address="10.0.1.2", status="DEGRADED", cpu_load=92),
            Device(hostname="db-prod-01", ip_address="10.0.2.10", status="OFFLINE", cpu_load=0),
        ]
        db.add_all(seed_devices)
        db.commit()
    db.close()