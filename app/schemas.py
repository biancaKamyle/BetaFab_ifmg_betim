from pydantic import BaseModel
from datetime import datetime
from typing import Optional


class SensorDataCreate(BaseModel):
    timestamp: datetime
    machine_id: str
    status: str  # RUNNING|STOPPED|IDLE
    planned_pieces: int
    real_pieces: int
    defective_pieces: int
    ideal_cycle_time: float  # seconds
    stop_time: int  # seconds


class SensorDataResponse(SensorDataCreate):
    id: int
    availability: float
    performance: float
    quality: float
    oee: float

    class Config:
        from_attributes = True


class UserCreate(BaseModel):
    username: str
    password: str


class Token(BaseModel):
    access_token: str
    token_type: str
