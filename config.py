# Local development configuration
MQTT_BROKER = "127.0.0.1"
MQTT_PORT = 1883
MQTT_KEEPALIVE = 60

DEVICE_ID = "device-01"
TELEMETRY_TOPIC = f"iot/{DEVICE_ID}/telemetry"
COMMAND_TOPIC = f"iot/{DEVICE_ID}/commands"

SENSOR_INTERVAL_SECONDS = 2
MAX_HISTORY_POINTS = 60

# Demonstration thresholds; adjust these in the dashboard/API.
TEMPERATURE_ALERT_C = 32.0
HUMIDITY_ALERT_PERCENT = 75.0
