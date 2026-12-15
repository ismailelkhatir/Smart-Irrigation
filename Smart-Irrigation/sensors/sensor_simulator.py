
import json
import time
import random
from datetime import datetime

import paho.mqtt.client as mqtt

# MQTT configuration
BROKER = "localhost"
PORT = 1883

ZONES = ["zone1", "zone2", "zone3"]

client = mqtt.Client(
    callback_api_version=mqtt.CallbackAPIVersion.VERSION2,
    client_id="smart_farm_sensors"
)

print("Connecting to MQTT Broker...")

client.connect(BROKER, PORT, 60)
client.loop_start()

print("Smart Irrigation Sensor Simulator started!")

# Initial sensor values
sensor_data = {
    "zone1": {"moisture": 25.0, "temperature": 28.0, "humidity": 55.0},
    "zone2": {"moisture": 60.0, "temperature": 24.0, "humidity": 65.0},
    "zone3": {"moisture": 35.0, "temperature": 30.0, "humidity": 45.0}
}

try:
    while True:

        for zone in ZONES:

            data = sensor_data[zone]

            # Simulate changing environmental conditions
            data["moisture"] += random.uniform(-0.5, 0.5)
            data["temperature"] += random.uniform(-0.5, 0.5)
            data["humidity"] += random.uniform(-1, 1)

            # Keep values within realistic simulation ranges
            data["moisture"] = max(0, min(100, data["moisture"]))
            data["temperature"] = max(10, min(45, data["temperature"]))
            data["humidity"] = max(10, min(100, data["humidity"]))

            payload = {
                "zone": zone,
                "soil_moisture": round(data["moisture"], 2),
                "temperature": round(data["temperature"], 2),
                "air_humidity": round(data["humidity"], 2),
                "timestamp": datetime.now().isoformat()
            }

            topic = f"farm/{zone}/sensors"

            client.publish(topic, json.dumps(payload))

            print(f"[{zone}] {payload}")

        print("-" * 60)

        time.sleep(3)

except KeyboardInterrupt:
    print("\nSensor simulation stopped.")

finally:
    client.loop_stop()
    client.disconnect()
