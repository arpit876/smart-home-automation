"""
mqtt_client.py - Handles MQTT communication with smart home devices.

Real devices publish/subscribe on topics like: home/<room>/<device>
If no MQTT broker is reachable (e.g. no Mosquitto running), this module
falls back to SIMULATION MODE so the dashboard still works end-to-end
during development / demoing without real hardware.
"""
import json
import threading
import time
import random

import models

try:
    import paho.mqtt.client as mqtt
    PAHO_AVAILABLE = True
except ImportError:
    PAHO_AVAILABLE = False

BROKER_HOST = "localhost"
BROKER_PORT = 1883
TOPIC_ROOT = "home/#"

_client = None
_simulation_thread = None
_connected = False


def _on_connect(client, userdata, flags, rc):
    global _connected
    _connected = rc == 0
    if _connected:
        client.subscribe(TOPIC_ROOT)
        print("[mqtt] connected to broker, subscribed to", TOPIC_ROOT)
    else:
        print("[mqtt] connection failed, rc =", rc)


def _on_message(client, userdata, msg):
    """Update device state whenever a device reports its status."""
    device = models.get_device_by_topic(msg.topic)
    if not device:
        return
    payload = msg.payload.decode(errors="ignore")
    models.update_device_state(device["id"], payload, online=True)
    models.log_event(device["id"], f"state -> {payload}", source="mqtt")


def start():
    """Try to connect to a real broker; otherwise start the simulator."""
    global _client, _simulation_thread

    if PAHO_AVAILABLE:
        try:
            _client = mqtt.Client()
            _client.on_connect = _on_connect
            _client.on_message = _on_message
            _client.connect(BROKER_HOST, BROKER_PORT, keepalive=30)
            _client.loop_start()
            time.sleep(1)  # give it a moment to connect
        except Exception as exc:
            print(f"[mqtt] could not reach broker ({exc}); using simulation mode")
            _client = None

    if _client is None or not _connected:
        _simulation_thread = threading.Thread(target=_simulate_devices, daemon=True)
        _simulation_thread.start()


def publish(topic, payload):
    """Send a command to a device (e.g. turn a light on)."""
    if _client is not None and _connected:
        _client.publish(topic, payload, qos=1, retain=True)
    else:
        # Simulation mode: pretend the device instantly acknowledges the command.
        device = models.get_device_by_topic(topic)
        if device:
            models.update_device_state(device["id"], payload, online=True)


def _simulate_devices():
    """Background loop that marks known devices online and jitters sensor values,
    standing in for real hardware when no MQTT broker is available."""
    print("[mqtt] running in SIMULATION MODE (no broker detected)")
    while True:
        for device in models.list_devices():
            if not device["is_online"]:
                models.update_device_state(device["id"], device["state"], online=True)
            if device["device_type"] == "sensor":
                fake_temp = round(random.uniform(18.0, 26.0), 1)
                models.update_device_state(device["id"], str(fake_temp), online=True)
        time.sleep(15)
