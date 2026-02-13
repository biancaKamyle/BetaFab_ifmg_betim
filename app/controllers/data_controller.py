from sqlalchemy.orm import Session
from .. import models, schemas

def create_sensor_data(db: Session, data: schemas.SensorDataCreate):
    # Compute OEE metrics based on incoming payload
    planned_time = data.planned_pieces * data.ideal_cycle_time  # seconds
    available_time = max(planned_time - data.stop_time, 0)

    availability = (available_time / planned_time) if planned_time > 0 else 0.0

    expected_pieces = (available_time / data.ideal_cycle_time) if data.ideal_cycle_time > 0 else 0.0
    performance = (data.real_pieces / expected_pieces) if expected_pieces > 0 else 0.0

    quality = ((data.real_pieces - data.defective_pieces) / data.real_pieces) if data.real_pieces > 0 else 0.0

    # Protect against negative or NaN values
    availability = max(0.0, min(1.0, availability))
    performance = max(0.0, performance)
    quality = max(0.0, min(1.0, quality))

    oee = availability * performance * quality

    db_item = models.SensorData(
        timestamp=data.timestamp,
        machine_id=data.machine_id,
        status=data.status,
        planned_pieces=data.planned_pieces,
        real_pieces=data.real_pieces,
        defective_pieces=data.defective_pieces,
        ideal_cycle_time=data.ideal_cycle_time,
        stop_time=data.stop_time,
        availability=availability,
        performance=performance,
        quality=quality,
        oee=oee,
    )
    db.add(db_item)
    db.commit()
    db.refresh(db_item)
    return db_item

def get_recent_data(db: Session, limit: int = 100):
    return db.query(models.SensorData).order_by(models.SensorData.timestamp.desc()).limit(limit).all()

def get_latest_per_machine(db: Session):
    """Get the latest record for each machine"""
    # Subquery to get max timestamp per machine
    subquery = db.query(
        models.SensorData.machine_id,
        models.SensorData.id
    ).distinct(
        models.SensorData.machine_id
    ).order_by(
        models.SensorData.machine_id,
        models.SensorData.timestamp.desc()
    ).subquery()
    
    # Get full records for those ids
    result = db.query(models.SensorData).filter(
        models.SensorData.id.in_(
            db.query(subquery.c.id).distinct()
        )
    ).all()
    
    # Group by machine_id for easy access
    by_machine = {}
    for record in result:
        by_machine[record.machine_id] = record
    
    return by_machine
