from sqlalchemy import Column, Integer, String, Float, DateTime
from sqlalchemy.sql import func
from .database import Base


class User(Base):
    __tablename__ = "users"

    id = Column(Integer, primary_key=True, index=True)
    username = Column(String, unique=True, index=True)
    hashed_password = Column(String)


class SensorData(Base):
    __tablename__ = "sensor_data"

    id = Column(Integer, primary_key=True, index=True)
    timestamp = Column(DateTime(timezone=True), server_default=func.now())
    machine_id = Column(String, index=True)
    status = Column(String)
    planned_pieces = Column(Integer)
    real_pieces = Column(Integer)
    defective_pieces = Column(Integer)
    ideal_cycle_time = Column(Float)
    stop_time = Column(Integer)

    # Computed metrics (0..1)
    availability = Column(Float, default=0.0)
    performance = Column(Float, default=0.0)
    quality = Column(Float, default=0.0)
    oee = Column(Float, default=0.0)
