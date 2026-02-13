from fastapi import APIRouter, WebSocket, WebSocketDisconnect, Depends, HTTPException, status
from sqlalchemy.orm import Session
from .. import database, schemas, auth, websockets
from ..controllers import data_controller
import json
from jose import JWTError, jwt

router = APIRouter()

async def get_current_user_ws(token: str, db: Session):
    credentials_exception = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Could not validate credentials",
    )
    try:
        payload = jwt.decode(token, auth.SECRET_KEY, algorithms=[auth.ALGORITHM])
        username: str = payload.get("sub")
        if username is None:
            raise credentials_exception
    except JWTError:
        raise credentials_exception
    user = db.query(auth.models.User).filter(auth.models.User.username == username).first()
    if user is None:
        raise credentials_exception
    return user

import asyncio


@router.websocket("/ws/monitor")
async def websocket_monitor_endpoint(websocket: WebSocket, token: str, db: Session = Depends(database.get_db)):
    try:
        await get_current_user_ws(token, db)
    except HTTPException:
        await websocket.close(code=status.WS_1008_POLICY_VIOLATION)
        return

    await websockets.manager.connect(websocket)
    try:
        while True:
            try:
                # Wait for a new broadcast for up to 500ms
                await asyncio.wait_for(websockets.manager.new_message_event.wait(), timeout=3)
                # event set -> send the last broadcast message (ensures monitor receives it)
                msg = websockets.manager.last_message
                if msg:
                    try:
                        await websocket.send_text(msg)
                    except Exception:
                        pass
                # clear the event for the next wait
                try:
                    websockets.manager.new_message_event.clear()
                except Exception:
                    pass
            except asyncio.TimeoutError:
                # No new message in 500ms -> send last DB record per machine and mark sensors offline
                try:
                    machines_data = data_controller.get_latest_per_machine(db)
                    if machines_data:
                        # Build payload array with all available machines
                        payloads = []
                        for machine_id, db_item in machines_data.items():
                            payload = {
                                "id": db_item.id,
                                "timestamp": db_item.timestamp.isoformat(),
                                "machine_id": db_item.machine_id,
                                "status": db_item.status,
                                "planned_pieces": db_item.planned_pieces,
                                "real_pieces": db_item.real_pieces,
                                "defective_pieces": db_item.defective_pieces,
                                "ideal_cycle_time": db_item.ideal_cycle_time,
                                "stop_time": db_item.stop_time,
                                "availability": db_item.availability,
                                "performance": db_item.performance,
                                "quality": db_item.quality,
                                "oee": db_item.oee,
                                "sensors_offline": True
                            }
                            payloads.append(payload)
                        
                        # Send array of machine records
                        await websocket.send_text(json.dumps(payloads))
                    else:
                        await websocket.send_text(json.dumps({"sensors_offline": True, "message": "no data"}))
                except Exception:
                    # tolerate DB or send errors and continue loop
                    pass
    except WebSocketDisconnect:
        websockets.manager.disconnect(websocket)

@router.websocket("/ws/device")
async def websocket_device_endpoint(websocket: WebSocket, db: Session = Depends(database.get_db)):
    # Minimal security for demo: valid connection means allowed. 
    # In production, check a device token here.
    await websocket.accept()
    try:
        while True:
            data = await websocket.receive_text()
            try:
                json_data = json.loads(data)
                # Parse and validate using Pydantic (expects the new machine payload)
                sensor_data = schemas.SensorDataCreate(**json_data)

                # Save to DB and compute metrics
                db_item = data_controller.create_sensor_data(db, sensor_data)

                # Prepare broadcast payload including computed metrics
                payload = {
                    "id": db_item.id,
                    "timestamp": db_item.timestamp.isoformat(),
                    "machine_id": db_item.machine_id,
                    "status": db_item.status,
                    "planned_pieces": db_item.planned_pieces,
                    "real_pieces": db_item.real_pieces,
                    "defective_pieces": db_item.defective_pieces,
                    "ideal_cycle_time": db_item.ideal_cycle_time,
                    "stop_time": db_item.stop_time,
                    "availability": db_item.availability,
                    "performance": db_item.performance,
                    "quality": db_item.quality,
                    "oee": db_item.oee
                }

                await websockets.manager.broadcast(json.dumps(payload))
                
            except Exception as e:
                print(f"Error processing device data: {e}")
                
    except WebSocketDisconnect:
        print("Device disconnected")
