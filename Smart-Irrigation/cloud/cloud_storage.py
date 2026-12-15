# ==========================================
# SMART IRRIGATION - CLOUD STORAGE
# ==========================================

import json
import sqlite3
from datetime import datetime

import paho.mqtt.client as mqtt


# MQTT broker configuration
BROKER = "localhost"
PORT = 1883

# SQLite database path
DATABASE = "data/smart_farm.db"


# ==========================================
# 1. DATABASE INITIALIZATION
# ==========================================

def initialize_database():

    # Open SQLite database (create it if it does not exist)
    connection = sqlite3.connect(DATABASE)

    # Create a cursor to execute SQL commands
    cursor = connection.cursor()

    # Create a table for sensor measurements
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS sensor_readings (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            zone TEXT NOT NULL,
            soil_moisture REAL,
            temperature REAL,
            air_humidity REAL,
            timestamp TEXT
        )
    """)

    # Create a table for irrigation pump states
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS pump_events (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            zone TEXT NOT NULL,
            pump_status TEXT NOT NULL,
            timestamp TEXT
        )
    """)

    # Create a table for Fog analysis reports
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS fog_reports (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            average_moisture REAL,
            dry_zones TEXT,
            active_pumps INTEGER,
            timestamp TEXT
        )
    """)

    # Save database changes
    connection.commit()

    # Close the database connection
    connection.close()

    print("Cloud database initialized successfully!")


# ==========================================
# 2. SAVE SENSOR DATA
# ==========================================

def save_sensor_data(data):

    # Open the database
    connection = sqlite3.connect(DATABASE)
    cursor = connection.cursor()

    # Insert sensor measurements into the database
    cursor.execute("""
        INSERT INTO sensor_readings
        (zone, soil_moisture, temperature, air_humidity, timestamp)
        VALUES (?, ?, ?, ?, ?)
    """, (
        data["zone"],
        data["soil_moisture"],
        data["temperature"],
        data["air_humidity"],
        data.get("timestamp", datetime.now().isoformat())
    ))

    # Save and close
    connection.commit()
    connection.close()

    print(f"[CLOUD] Sensor data saved: {data['zone']}")


# ==========================================
# 3. SAVE PUMP STATUS
# ==========================================

def save_pump_status(zone, status):

    # Open the database
    connection = sqlite3.connect(DATABASE)
    cursor = connection.cursor()

    # Record a pump state event
    cursor.execute("""
        INSERT INTO pump_events (zone, pump_status, timestamp)
        VALUES (?, ?, ?)
    """, (
        zone,
        status,
        datetime.now().isoformat()
    ))

    # Save and close
    connection.commit()
    connection.close()

    print(f"[CLOUD] Pump event saved: {zone} -> {status}")


# ==========================================
# 4. SAVE FOG REPORT
# ==========================================

def save_fog_report(report):

    # Open the database
    connection = sqlite3.connect(DATABASE)
    cursor = connection.cursor()

    # Insert the global Fog analysis
    cursor.execute("""
        INSERT INTO fog_reports
        (average_moisture, dry_zones, active_pumps, timestamp)
        VALUES (?, ?, ?, ?)
    """, (
        report["average_soil_moisture"],
        json.dumps(report["dry_zones"]),
        report["active_pumps"],
        datetime.now().isoformat()
    ))

    # Save and close
    connection.commit()
    connection.close()

    print("[CLOUD] Fog report saved successfully!")


# ==========================================
# 5. MQTT CALLBACKS
# ==========================================

def on_connect(client, userdata, flags, reason_code, properties):

    if reason_code == 0:

        print("Cloud connected to MQTT Broker!")

        # Subscribe to sensor measurements from all zones
        client.subscribe("farm/+/sensors")

        # Subscribe to pump status events
        client.subscribe("farm/+/pump/status")

        # Subscribe to global Fog reports
        client.subscribe("farm/fog/summary")

        print("Cloud is receiving farm data...")

    else:
        print(f"Cloud connection failed: {reason_code}")



def on_message(client, userdata, msg):

    try:

        # Decode the MQTT message
        payload = msg.payload.decode()

        # Split the topic into its components
        topic_parts = msg.topic.split("/")

        # Process Fog reports
        if msg.topic == "farm/fog/summary":

            report = json.loads(payload)
            save_fog_report(report)

        # Process sensor and pump messages
        elif len(topic_parts) == 4:

            zone = topic_parts[1]
            message_type = topic_parts[2]
            message_detail = topic_parts[3]

            # Save sensor measurements
            if message_type == "sensors" and message_detail == "":
                data = json.loads(payload)
                save_sensor_data(data)

            # Save pump status events
            elif message_type == "pump" and message_detail == "status":
                save_pump_status(zone, payload)

        # Display errors without stopping Cloud
    except (ValueError, KeyError, IndexError, sqlite3.Error) as error:
        print(f"[CLOUD] Error: {error}")


# ==========================================
# 6. START CLOUD SERVICE
# ==========================================

# Initialize database before receiving messages
initialize_database()

# Create a unique MQTT client for Cloud
client = mqtt.Client(
    callback_api_version=mqtt.CallbackAPIVersion.VERSION2,
    client_id="smart_farm_cloud"
)

# Register MQTT callbacks
client.on_connect = on_connect
client.on_message = on_message

print("Starting Cloud Storage...")

try:

    # Connect to the MQTT broker
    client.connect(BROKER, PORT, 60)

    # Keep Cloud active to receive messages
    client.loop_forever()

except KeyboardInterrupt:

    # Stop Cloud cleanly when Ctrl+C is pressed
    print("\nCloud Storage stopped.")
    client.disconnect()
