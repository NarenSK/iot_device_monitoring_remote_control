"""
Software-only IoT device simulator.

Publishes simulated sensor telemetry over MQTT and listens for remote
actuator commands. No GPIO, Raspberry Pi, ESP32, or physical sensors used.
"""
import json
import random
import signal
import time
from datetime import datetime, timezone

import paho.mqtt.client as mqtt

from config import (
    MQTT_BROKER, MQTT_PORT, MQTT_KEEPALIVE, DEVICE_ID,
    TELEMETRY_TOPIC, COMMAND_TOPIC, SENSOR_INTERVAL_SECONDS
)

running = True
actuator_on = False
temperature = 27.0
humidity = 58.0
light_level = 450


def on_connect(client, userdata, flags, reason_code, properties):
    if reason_code == 0:
        print(f"[DEVICE] Connected to MQTT broker at {MQTT_BROKER}:{MQTT_PORT}")
        client.subscribe(COMMAND_TOPIC, qos=1)
        print(f"[DEVICE] Listening for commands: {COMMAND_TOPIC}")
    else:
        print(f"[DEVICE] MQTT connection failed: {reason_code}")


def on_message(client, userdata, message):
    global actuator_on
    try:
        command = json.loads(message.payload.decode("utf-8"))
        action = command.get("action", "").upper()

        if action == "LED_ON":
            actuator_on = True
        elif action == "LED_OFF":
            actuator_on = False
        else:
            print(f"[DEVICE] Ignored unknown command: {command}")
            return

        print(f"[DEVICE] Actuator state changed: {'ON' if actuator_on else 'OFF'}")
    except (json.JSONDecodeError, UnicodeDecodeError) as exc:
        print(f"[DEVICE] Invalid command payload: {exc}")


def stop(_signum, _frame):
    global running
    running = False


def generate_sensor_readings():
    """Generate plausible changing values using a bounded random walk."""
    global temperature, humidity, light_level

    temperature = min(38.0, max(20.0, temperature + random.uniform(-0.45, 0.45)))
    humidity = min(85.0, max(35.0, humidity + random.uniform(-1.8, 1.8)))
    light_level = min(1000, max(0, light_level + random.randint(-55, 55)))

    return {
        "device_id": DEVICE_ID,
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "temperature_c": round(temperature, 2),
        "humidity_percent": round(humidity, 2),
        "light_level": light_level,
        "actuator_on": actuator_on,
        "source": "simulated"
    }


def main():
    signal.signal(signal.SIGINT, stop)
    signal.signal(signal.SIGTERM, stop)

    client = mqtt.Client(
        mqtt.CallbackAPIVersion.VERSION2,
        client_id=f"{DEVICE_ID}-simulator"
    )
    client.on_connect = on_connect
    client.on_message = on_message

    print("[DEVICE] Starting simulated device...")
    client.connect(MQTT_BROKER, MQTT_PORT, MQTT_KEEPALIVE)
    client.loop_start()

    try:
        while running:
            payload = generate_sensor_readings()
            result = client.publish(
                TELEMETRY_TOPIC,
                json.dumps(payload),
                qos=1
            )
            result.wait_for_publish()
            print(
                f"[DEVICE] Published T={payload['temperature_c']}°C, "
                f"H={payload['humidity_percent']}%, "
                f"Light={payload['light_level']}, "
                f"Actuator={'ON' if actuator_on else 'OFF'}"
            )
            time.sleep(SENSOR_INTERVAL_SECONDS)
    except KeyboardInterrupt:
        pass
    finally:
        print("\n[DEVICE] Stopping simulator...")
        client.loop_stop()
        client.disconnect()


if __name__ == "__main__":
    main()
