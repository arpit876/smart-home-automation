# Smart Home Automation System

A web dashboard to control IoT devices over MQTT and schedule automation
tasks, built for a Raspberry Pi but runnable on any machine.

## Features
- Add/remove smart devices (lights, switches, thermostats, sensors)
- Turn devices on/off from the dashboard, live status via MQTT
- Cron-based automations ("turn on porch light at 7pm every day")
- Activity log of every manual action, automation run, and device report
- **Simulation mode**: if no MQTT broker is found, the app simulates
  device responses so you can demo/develop without real hardware

## Tech stack
Python, Flask, paho-mqtt, APScheduler, SQLite

## Project structure
```
smart-home/
├── app.py            # Flask routes / web server
├── mqtt_client.py    # MQTT pub/sub + simulation fallback
├── scheduler.py       # Cron automation engine (APScheduler)
├── models.py          # SQLite schema + queries
├── templates/          # Jinja2 HTML
├── static/             # CSS + JS
└── requirements.txt
```

## Setup

```bash
python -m venv venv
source venv/bin/activate      # Windows: venv\Scripts\activate
pip install -r requirements.txt
python app.py
```

Open http://localhost:5000

## Running with a real MQTT broker (Raspberry Pi)

1. Install Mosquitto on the Pi: `sudo apt install mosquitto mosquitto-clients`
2. Start it: `sudo systemctl enable --now mosquitto`
3. Add a device in the dashboard with an MQTT topic, e.g. `home/living/lamp1`
4. Point your physical device/microcontroller (ESP8266/ESP32, Tasmota, Zigbee2MQTT
   bridge, etc.) to publish/subscribe on that same topic, pointing at the Pi's IP
5. The app auto-detects the broker on startup — no config change needed. If it
   can't reach a broker it falls back to simulation mode automatically.

## Deploying on the Pi as a service (optional)

Create `/etc/systemd/system/smart-home.service`:
```ini
[Unit]
Description=Smart Home Dashboard
After=network.target mosquitto.service

[Service]
WorkingDirectory=/home/pi/smart-home
ExecStart=/home/pi/smart-home/venv/bin/python app.py
Restart=always

[Install]
WantedBy=multi-user.target
```
Then: `sudo systemctl enable --now smart-home`

## Publishing this project to GitHub

```bash
cd smart-home
git init
echo "venv/
__pycache__/
*.db
*.pyc" > .gitignore
git add .
git commit -m "Initial commit: smart home automation dashboard"
git branch -M main
git remote add origin https://github.com/<your-username>/smart-home-automation.git
git push -u origin main
```

## Ideas for extending
- Add user auth so multiple family members can log in
- Voice control integration (e.g. via a webhook from Google Assistant/Alexa)
- Energy usage tracking per device
- Push notifications (e.g. via Pushbullet/Telegram bot) on schedule failures
