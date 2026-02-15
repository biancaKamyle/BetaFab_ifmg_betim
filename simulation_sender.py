import asyncio
import websockets
import json
import random
import time

SERVER_URL = "ws://127.0.0.1:9000/ws/device"

async def simulate_device():
    async with websockets.connect(SERVER_URL) as websocket:
        print(f"Connected to {SERVER_URL}")
        while True:
            # Simulate device payload following new OEE schema
            machine = random.choice(["M1", "M2", "M3"])
            planned = random.choice([180, 200, 220])
            ideal_ct = 30.0
            stop = random.randint(0, 600)
            real = max(0, planned - random.randint(0, planned))
            defective = random.randint(0, max(1, int(real*0.05)))

            data = {
                "timestamp": time.strftime('%Y-%m-%dT%H:%M:%S'),
                "machine_id": machine,
                "status": random.choice(["RUNNING", "STOPPED", "IDLE"]),
                "planned_pieces": planned,
                "real_pieces": real,
                "defective_pieces": defective,
                "ideal_cycle_time": ideal_ct,
                "stop_time": stop
            }

            await websocket.send(json.dumps(data))
            print(f"Sent: {data}")
            await asyncio.sleep(10)

if __name__ == "__main__":
    try:
        asyncio.run(simulate_device())
    except KeyboardInterrupt:
        print("Simulation stopped.")
    except Exception as e:
        print(f"Error: {e}")
        # If server is not running
        print("Make sure the backend is running: uvicorn app.main:app --reload")
