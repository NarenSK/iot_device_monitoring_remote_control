"""
Flask dashboard/API and MQTT telemetry/command gateway.
Run the MQTT broker before starting this application.
"""
import json
import threading
from collections import deque
from datetime import datetime, timezone

import paho.mqtt.client as mqtt
from flask import Flask, jsonify, render_template, request
from flask_socketio import SocketIO

from config import (
    MQTT_BROKER, MQTT_PORT, MQTT_KEEPALIVE, DEVICE_ID,
    TELEMETRY_TOPIC, COMMAND_TOPIC, MAX_HISTORY_POINTS,
    TEMPERATURE_ALERT_C, HUMIDITY_ALERT_PERCENT
)
from database import (
    initialize_database,
    save_telemetry,
    log_event,
    get_event_logs
)

app = Flask(__name__)
app.config["SECRET_KEY"] = "local-iot-demo-secret"
socketio = SocketIO(app, cors_allowed_origins="*", async_mode="threading")

state_lock = threading.Lock()
latest_reading = None
history = deque(maxlen=MAX_HISTORY_POINTS)
mqtt_connected = False

mqtt_client = mqtt.Client(
    mqtt.CallbackAPIVersion.VERSION2,
    client_id="iot-monitoring-backend"
)


def evaluate_alerts(reading):
    alerts = []
    temperature = reading["temperature_c"]
    humidity = reading["humidity_percent"]
    light = reading["light_level"]

    if light <= 300:
        alerts.append("LIGHT ON - Low light intensity detected.")
    else:
        alerts.append("LIGHT OFF - Sufficient light intensity detected.")

    if temperature >= TEMPERATURE_ALERT_C:
        alerts.append(f"HIGH TEMPERATURE - {temperature} °C")

    if humidity >= HUMIDITY_ALERT_PERCENT:
        alerts.append(f"HIGH HUMIDITY - {humidity} %")

    return alerts


def on_connect(client, userdata, flags, reason_code, properties):
    global mqtt_connected
    mqtt_connected = (reason_code == 0)
    if mqtt_connected:
        print(f"[BACKEND] Connected to MQTT broker {MQTT_BROKER}:{MQTT_PORT}")
        client.subscribe(TELEMETRY_TOPIC, qos=1)
        print(f"[BACKEND] Subscribed to {TELEMETRY_TOPIC}")
    else:
        print(f"[BACKEND] MQTT connection failed: {reason_code}")


def on_disconnect(client, userdata, disconnect_flags, reason_code, properties):
    global mqtt_connected
    mqtt_connected = False
    print(f"[BACKEND] MQTT disconnected: {reason_code}")


def on_message(client, userdata, message):
    global latest_reading
    try:
        reading = json.loads(message.payload.decode("utf-8"))
        required = ("temperature_c", "humidity_percent", "light_level", "actuator_on")
        if not all(key in reading for key in required):
            print("[BACKEND] Ignored incomplete telemetry payload")
            return

        reading["alerts"] = evaluate_alerts(reading)
        with state_lock:
            latest_reading = reading
            history.append(reading)

        socketio.emit("telemetry_update", reading)
        if reading["alerts"]:
            socketio.emit("alert_update", reading["alerts"])
        print(
            f"[BACKEND] Telemetry received: "
            f"T={reading['temperature_c']}°C, "
            f"H={reading['humidity_percent']}%"
        )
    except (json.JSONDecodeError, UnicodeDecodeError, TypeError, KeyError) as exc:
        print(f"[BACKEND] Invalid telemetry: {exc}")
        return

    save_telemetry(reading)
    log_event("LIGHT_STATUS", reading["alerts"][0],
              details={"light_level": reading["light_level"]})

    if reading["temperature_c"] >= TEMPERATURE_ALERT_C:
        log_event("HIGH_TEMPERATURE",
                  f"High temperature: {reading['temperature_c']} °C",
                  "WARNING")

    if reading["humidity_percent"] >= HUMIDITY_ALERT_PERCENT:
        log_event("HIGH_HUMIDITY",
                  f"High humidity: {reading['humidity_percent']}%",
                  "WARNING")


def start_mqtt():
    mqtt_client.on_connect = on_connect
    mqtt_client.on_disconnect = on_disconnect
    mqtt_client.on_message = on_message
    try:
        mqtt_client.connect(MQTT_BROKER, MQTT_PORT, MQTT_KEEPALIVE)
        mqtt_client.loop_start()
    except OSError as exc:
        print(f"[BACKEND] Could not connect to MQTT broker: {exc}")
        print("[BACKEND] Start Mosquitto, then restart app.py.")


@app.route("/")
def dashboard():
    return render_template("index.html")


@app.route("/api/events", methods=["GET"])
def api_events():
    return jsonify(get_event_logs())


@app.get("/api/status")
def api_status():
    with state_lock:
        reading = dict(latest_reading) if latest_reading else None
    return jsonify({
        "device_id": DEVICE_ID,
        "mqtt_connected": mqtt_connected,
        "device_seen": reading is not None,
        "latest": reading
    })


@app.get("/api/history")
def api_history():
    with state_lock:
        readings = list(history)
    return jsonify(readings)


@app.post("/api/command")
def api_command():
    body = request.get_json(silent=True) or {}
    action = str(body.get("action", "")).upper()

    if action not in ("LED_ON", "LED_OFF"):
        return jsonify({"error": "action must be LED_ON or LED_OFF"}), 400

    if not mqtt_connected:
        return jsonify({"error": "MQTT broker is not connected"}), 503

    payload = {
        "device_id": DEVICE_ID,
        "action": action,
        "issued_at": datetime.now(timezone.utc).isoformat()
    }
    result = mqtt_client.publish(COMMAND_TOPIC, json.dumps(payload), qos=1)
    if result.rc != mqtt.MQTT_ERR_SUCCESS:
        return jsonify({"error": "Could not publish command"}), 502

    socketio.emit("command_sent", payload)
    return jsonify({"message": "Command published", "command": payload}), 202


@app.get("/api/health")
def api_health():
    return jsonify({"status": "ok", "service": "iot-monitoring-backend"})


if __name__ == "__main__":
    initialize_database()
    log_event("BACKEND_STARTED", "IoT monitoring backend started.")
    start_mqtt()
    print("[BACKEND] Dashboard: http://127.0.0.1:5000")
    try:
        socketio.run(app, host="127.0.0.1", port=5000, debug=False)
    finally:
        mqtt_client.loop_stop()
        mqtt_client.disconnect()
