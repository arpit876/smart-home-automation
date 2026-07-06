"""
app.py - Flask web dashboard for the Smart Home Automation System.

Run with:
    python app.py
Then open http://localhost:5000
"""
from flask import Flask, render_template, request, redirect, url_for, jsonify

import models
import mqtt_client
import scheduler

app = Flask(__name__)


@app.route("/")
def dashboard():
    devices = models.list_devices()
    schedules = models.list_schedules()
    activity = models.recent_activity(15)
    rooms = sorted({d["room"] for d in devices if d["room"]})
    return render_template(
        "index.html", devices=devices, schedules=schedules, activity=activity, rooms=rooms
    )


# ---------- Device management ----------

@app.route("/devices/add", methods=["POST"])
def add_device():
    models.add_device(
        name=request.form["name"],
        device_type=request.form["device_type"],
        mqtt_topic=request.form["mqtt_topic"],
        room=request.form.get("room", ""),
    )
    return redirect(url_for("dashboard"))


@app.route("/devices/<int:device_id>/delete", methods=["POST"])
def delete_device(device_id):
    models.delete_device(device_id)
    return redirect(url_for("dashboard"))


@app.route("/devices/<int:device_id>/toggle", methods=["POST"])
def toggle_device(device_id):
    device = models.get_device(device_id)
    if not device:
        return jsonify({"error": "not found"}), 404
    new_state = "off" if device["state"] == "on" else "on"
    mqtt_client.publish(device["mqtt_topic"], new_state)
    models.log_event(device_id, f"manually set -> {new_state}", source="manual")
    return jsonify({"id": device_id, "state": new_state})


# ---------- Schedules ----------

@app.route("/schedules/add", methods=["POST"])
def add_schedule():
    models.add_schedule(
        device_id=int(request.form["device_id"]),
        action=request.form["action"],
        cron_expr=request.form["cron_expr"],
    )
    scheduler.reload_jobs()
    return redirect(url_for("dashboard"))


@app.route("/schedules/<int:schedule_id>/toggle", methods=["POST"])
def toggle_schedule(schedule_id):
    schedules = {s["id"]: s for s in models.list_schedules()}
    schedule = schedules.get(schedule_id)
    if schedule:
        models.set_schedule_enabled(schedule_id, not schedule["enabled"])
        scheduler.reload_jobs()
    return redirect(url_for("dashboard"))


@app.route("/schedules/<int:schedule_id>/delete", methods=["POST"])
def delete_schedule(schedule_id):
    models.delete_schedule(schedule_id)
    scheduler.reload_jobs()
    return redirect(url_for("dashboard"))


# ---------- Polling endpoint for live dashboard updates ----------

@app.route("/api/state")
def api_state():
    return jsonify(devices=models.list_devices(), activity=models.recent_activity(10))


if __name__ == "__main__":
    models.init_db()
    mqtt_client.start()
    scheduler.start()
    app.run(host="0.0.0.0", port=5000, debug=True, use_reloader=False)
