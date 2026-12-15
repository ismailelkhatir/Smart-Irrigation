# Import SQLite to read the database
import sqlite3

# Connect to the Cloud database
connection = sqlite3.connect("data/smart_farm.db")

# Create a cursor to execute SQL queries
cursor = connection.cursor()

# List the number of records in each table
tables = ["sensor_readings", "pump_events", "fog_reports"]

for table in tables:

    # Count the stored records
    cursor.execute(f"SELECT COUNT(*) FROM {table}")

    # Retrieve the result
    count = cursor.fetchone()[0]

    # Display the number of records
    print(f"{table}: {count} records")

# Display the latest sensor measurements
cursor.execute("""
    SELECT zone, soil_moisture, temperature, air_humidity
    FROM sensor_readings
    ORDER BY id DESC
    LIMIT 5
""")

print("\nLatest sensor readings:")

for row in cursor.fetchall():
    print(row)

# Close the database connection
connection.close()