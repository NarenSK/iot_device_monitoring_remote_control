# IoT Device Monitoring and Remote Control System

Python-based **software IoT simulation** using MQTT, Flask, a real-time dashboard, threshold-based alerts, simulated remote actuator commands, and SQLite telemetry/event logging.

> **Simulation disclaimer:** No physical sensors, microcontroller, or actuator are connected. Sensor values and actuator state are simulated in Python.

## Features
- Simulated temperature, humidity, and light-intensity telemetry
- MQTT publish/subscribe communication using Eclipse Mosquitto and Paho-MQTT
- Flask REST endpoints for status, history, health, event logs, and actuator commands
- Live dashboard updates using Flask-SocketIO
- Threshold alerts and remote ON/OFF commands for a simulated actuator
- SQLite persistence for telemetry and event logs

## Architecture
```
Python Device Simulator
   |-- publishes telemetry --> iot/device-01/telemetry
   |<-- listens to commands -- iot/device-01/commands
                 |
          Mosquitto Broker
                 |
          Flask MQTT Backend
           |             |
        REST API     Socket.IO
           |             |
           +-- Web Dashboard
                 |
               SQLite
```

## Technologies
Python, MQTT, Eclipse Mosquitto, Paho-MQTT, Flask, Flask-SocketIO, SQLite, HTML, CSS, JavaScript.

## Run locally (Windows / VS Code)
1. Install [Eclipse Mosquitto](https://mosquitto.org/download/).
2. Create and activate a virtual environment:
   ```powershell
   python -m venv venv
   venv\Scripts\activate
   ```
3. Install packages: `python -m pip install -r requirements.txt`
4. Start the broker (if not already running): `mosquitto -v`
5. In another terminal run: `python app.py`
6. In a third terminal run: `python device_simulator.py`
7. Open http://127.0.0.1:5000

## MQTT topics
| Topic | Direction | Purpose |
|---|---|---|
| `iot/device-01/telemetry` | Simulator → backend | Sensor readings and simulated actuator state |
| `iot/device-01/commands` | Backend → simulator | Remote ON/OFF commands |

## REST API
| Method | Endpoint | Purpose |
|---|---|---|
| GET | `/api/health` | Backend health status |
| GET | `/api/status` | MQTT connection and latest reading |
| GET | `/api/history` | Recent in-memory readings |
| GET | `/api/events` | SQLite event-log records |
| POST | `/api/command` | Publish simulated actuator command |

Command JSON: `{"action":"LED_ON"}`; supported actions are `LED_ON` and `LED_OFF`.

## Alert logic
- Light level ≤ 300: low-light recommendation (LIGHT ON)
- Light level > 300: sufficient-light recommendation (LIGHT OFF)
- Temperature ≥ 32 °C: high-temperature alert
- Humidity ≥ 75%: high-humidity alert

Alerts are evaluated independently.

## SQLite
The `iot_monitoring.db` database stores:
- `telemetry`: timestamped sensor readings and actuator state
- `event_logs`: event timestamp, type, severity, message, and details

Inspect the database using a SQLite viewer. DB files are excluded from version control.

## Limitations
- Software simulation only; no physical hardware is connected.
- Sensor values use a bounded random walk.
- Commands update a simulated actuator variable.
- The recent history chart uses backend memory and resets when the backend restarts.

## Resume description
**IoT Device Monitoring and Remote Control System** | Python, MQTT, Flask, REST API, Flask-SocketIO, SQLite
- Developed a software-based IoT simulation using MQTT publish/subscribe messaging to transmit simulated sensor telemetry and remote actuator commands.
- Implemented REST APIs and WebSocket-based dashboard updates for real-time monitoring of temperature, humidity, and light intensity.
- Added threshold-based alerts and SQLite storage for telemetry readings and event logs.

Present this as a **software-based simulation**.
