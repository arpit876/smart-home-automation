function toggleDevice(id, btn) {
  fetch(`/devices/${id}/toggle`, { method: "POST" })
    .then(r => r.json())
    .then(data => {
      const card = document.querySelector(`.device-card[data-id="${id}"]`);
      if (!card) return;
      card.classList.toggle("is-on", data.state === "on");
      card.querySelector(".device-state").textContent = data.state;
      btn.textContent = data.state === "on" ? "Turn off" : "Turn on";
    });
}

function updateClock() {
  document.getElementById("clock").textContent = new Date().toLocaleString();
}
setInterval(updateClock, 1000);
updateClock();

// Poll for live state changes (e.g. sensor readings, MQTT updates from real devices)
setInterval(() => {
  fetch("/api/state").then(r => r.json()).then(data => {
    data.devices.forEach(d => {
      const card = document.querySelector(`.device-card[data-id="${d.id}"]`);
      if (!card) return;
      const dot = card.querySelector(".device-status-dot");
      dot.classList.toggle("online", !!d.is_online);
      dot.classList.toggle("offline", !d.is_online);
      card.querySelector(".device-state").textContent =
        d.state + (d.device_type === "sensor" ? "°C" : "");
    });
  });
}, 10000);
