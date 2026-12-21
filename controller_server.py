
"""HTTP dashboard, JSON API, touch counter and non-blocking TCP server."""

import socket
import select
import ujson
import time
from machine import Pin, TouchPad

from network_security import connected_devices, mac_for_ip, is_allowed

try:
    from config import ADMIN_KEY
except ImportError:
    ADMIN_KEY = ""

ALLOWLIST_FILE = "allowlist.json"


HTML = """<!DOCTYPE html>
<html>
<head>
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>ESP32 Controller</title>
<style>
body { font-family: Arial; text-align: center; background: #eeeeee; padding: 20px; }
.card { background: white; padding: 20px; margin: 15px auto; border-radius: 12px; max-width: 500px; }
button { padding: 15px 25px; margin: 8px; font-size: 18px; }
input { padding: 12px; margin: 6px; width: 85%; max-width: 360px; }
.note { color: #555; font-size: 14px; }
#allowResult { font-weight: bold; }
</style>
</head>
<body>
<h2>ESP32 Controller</h2>
<div class="card">
  <h3>LED Control</h3>
  <p>LED state: <b id="led">...</b></p>
  <button onclick="setLED('on')">Turn ON</button>
  <button onclick="setLED('off')">Turn OFF</button>
</div>
<div class="card">
  <h3>Touch Sensor</h3>
  <p>Touches: <b id="touches">0</b></p>
</div>
<div class="card">
  <h3>Connected Devices</h3>
  <ul id="devices">Loading...</ul>
</div>
<div class="card">
  <h3>Authorize a New Device</h3>
  <p class="note">Enter its Wi-Fi MAC address, a display name, and the administrator password.</p>
  <input id="newMac" placeholder="AA:BB:CC:DD:EE:FF" maxlength="17">
  <input id="newName" placeholder="Device name" maxlength="32">
  <input id="adminKey" type="password" placeholder="Administrator password">
  <br><button onclick="authorizeDevice()">Authorize Device</button>
  <p id="allowResult"></p>
</div>
<script>
async function updateStatus() {
  try {
    const response = await fetch('/api/status');
    const data = await response.json();
    document.getElementById('led').textContent = data.led;
    document.getElementById('touches').textContent = data.touches;
  } catch (error) {}
}
async function setLED(state) {
  try {
    await fetch('/api/led', {
      method: 'POST',
      headers: {'Content-Type': 'application/json'},
      body: JSON.stringify({state: state})
    });
    updateStatus();
  } catch (error) {}
}
async function authorizeDevice() {
  const result = document.getElementById('allowResult');
  result.textContent = 'Submitting...';
  try {
    const response = await fetch('/api/allowlist', {
      method: 'POST',
      headers: {'Content-Type': 'application/json'},
      body: JSON.stringify({
        mac: document.getElementById('newMac').value,
        name: document.getElementById('newName').value,
        admin_key: document.getElementById('adminKey').value
      })
    });
    const data = await response.json();
    result.textContent = data.message || data.error || 'Request failed';
    if (response.ok) {
      document.getElementById('newMac').value = '';
      document.getElementById('newName').value = '';
      updateDevices();
    }
  } catch (error) {
    result.textContent = 'Could not contact ESP32';
  }
}
async function updateDevices() {
  try {
    const response = await fetch('/api/clients');
    const devices = await response.json();
    const list = document.getElementById('devices');
    list.innerHTML = '';
    devices.forEach(function(device) {
      const item = document.createElement('li');
      item.textContent = device.name + ' | ' + device.mac + ' | ' +
        (device.ip || 'No IP') + ' | ' +
        (device.allowed ? 'Authorized' : 'Unauthorized');
      list.appendChild(item);
    });
  } catch (error) {}
}
setInterval(updateStatus, 500);
setInterval(updateDevices, 2000);
updateStatus();
updateDevices();
</script>
</body>
</html>
"""


class ESP32ControllerServer:
    def __init__(self, ap, allowlist):
        self.ap = ap
        self.allowlist = allowlist
        self.load_saved_allowlist()
        self.led = Pin(2, Pin.OUT)
        self.led_state = "off"
        self.touches = 0

        # GPIO 4 is the touch input specified by the project.
        self.touch = TouchPad(Pin(4))
        self.touch_baseline = self.touch.read()
        self.touch_threshold = int(self.touch_baseline * 0.70)
        self.touch_was_active = False
        self.last_touch_ms = time.ticks_ms()

        self.server = socket.socket()
        self.server.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        self.server.bind(("0.0.0.0", 80))
        self.server.listen(10)
        self.server.setblocking(False)

        self.poller = select.poll()
        self.poller.register(self.server, select.POLLIN)
        self.clients = {}

        # Keep request sizes bounded so an incomplete/malicious client cannot
        # consume all available ESP32 memory.
        self.max_header_bytes = 2048
        self.max_body_bytes = 1024

        print("Touch baseline:", self.touch_baseline)
        print("HTTP server ready")
        print("Open http://192.168.4.1/")

    def normalize_mac(self, value):
        """Validate and normalize a colon-separated Wi-Fi MAC address."""
        if not isinstance(value, str):
            return None

        parts = value.strip().lower().replace("-", ":").split(":")

        if len(parts) != 6:
            return None

        for part in parts:
            if len(part) != 2 or any(
                ch not in "0123456789abcdef" for ch in part
            ):
                return None

        return ":".join(parts)

    def load_saved_allowlist(self):
        """Merge devices saved from the dashboard with the configured allow-list."""
        try:
            with open(ALLOWLIST_FILE, "r") as file:
                saved = ujson.loads(file.read())

            if isinstance(saved, dict):
                for mac, name in saved.items():
                    normalized = self.normalize_mac(mac)
                    if normalized:
                        self.allowlist[normalized] = str(name)[:32]

            print("Loaded saved authorized devices:", len(saved))

        except OSError:
            print("No saved allow-list yet; using config.py devices")

        except Exception as error:
            print("Could not load saved allow-list:", error)

    def save_allowlist(self):
        """Persist the current allow-list in the ESP32 filesystem."""
        saved = {}

        for mac, name in self.allowlist.items():
            saved[mac] = name

        with open(ALLOWLIST_FILE, "w") as file:
            file.write(ujson.dumps(saved))

    def set_led(self, state):
        self.led_state = state
        self.led.value(1 if state == "on" else 0)

    def update_touch_sensor(self):
        """Poll at about 10 Hz; count one event per touch."""
        now = time.ticks_ms()

        if time.ticks_diff(now, self.last_touch_ms) < 100:
            return

        self.last_touch_ms = now
        reading = self.touch.read()

        # Touch normally lowers the reading; baseline is measured at startup.
        active = reading < self.touch_threshold

        if active and not self.touch_was_active:
            self.touches += 1
            print("Touch detected. Count:", self.touches)

        self.touch_was_active = active

    def response(self, status, body, content_type="text/html"):
        if isinstance(body, str):
            body = body.encode()

        headers = (
            "HTTP/1.1 " + status + "\r\n"
            "Content-Type: " + content_type + "\r\n"
            "Content-Length: " + str(len(body)) + "\r\n"
            "Connection: close\r\n"
            "Cache-Control: no-store\r\n"
            "\r\n"
        )

        return headers.encode() + body

    def json_response(self, status, data):
        return self.response(status, ujson.dumps(data), "application/json")

    def unauthorized_response(self, mac):
        shown_mac = mac if mac else "Unknown"

        body = (
            "<!doctype html><html><body>"
            "<h1>403 Forbidden</h1>"
            "<p>Your device is not authorized.</p>"
            "<p>Device MAC: " + shown_mac + "</p>"
            "</body></html>"
        )

        return self.response("403 Forbidden", body)

    def request_details(self, request):
        """Return a safe method/path pair for server logging."""
        try:
            line = request.split(b"\r\n", 1)[0].decode()
            parts = line.split()

            if len(parts) >= 2:
                return parts[0], parts[1].split("?", 1)[0]

        except Exception:
            pass

        return "UNKNOWN", "/"

    def log_request(self, client_data, method, path, response):
        """Print one concise access-log entry after creating a response."""
        try:
            first_line = response.split(b"\r\n", 1)[0].decode()
            status = first_line.split(" ", 1)[0]

        except Exception:
            status = "?"

        print(
            "HTTP",
            client_data["ip"],
            client_data["mac"],
            method,
            path,
            status
        )

    def process_request(self, request):
        """Build the HTTP response for one complete request."""
        try:
            header_end = request.find(b"\r\n\r\n")

            if header_end < 0:
                return self.response("400 Bad Request", "Bad request")

            header_text = request[:header_end].decode()
            body = request[header_end + 4:]
            lines = header_text.split("\r\n")
            request_line = lines[0].split()

            if len(request_line) < 2:
                return self.response("400 Bad Request", "Bad request")

            method = request_line[0]
            path = request_line[1].split("?", 1)[0]

            if method == "GET" and path == "/":
                return self.response("200 OK", HTML)

            if method == "GET" and path == "/api/status":
                return self.json_response("200 OK", {
                    "led": self.led_state,
                    "touches": self.touches
                })

            if method == "GET" and path == "/api/clients":
                return self.json_response(
                    "200 OK",
                    connected_devices(self.ap, self.allowlist)
                )

            if method == "POST" and path == "/api/led":
                try:
                    data = ujson.loads(body.decode())
                    state = data.get("state")

                    if state not in ("on", "off"):
                        return self.json_response("400 Bad Request", {
                            "error": "State must be on or off"
                        })

                    self.set_led(state)

                    return self.json_response(
                        "200 OK",
                        {"led": self.led_state}
                    )

                except Exception:
                    return self.json_response("400 Bad Request", {
                        "error": "Invalid JSON"
                    })

            if method == "POST" and path == "/api/allowlist":
                if not ADMIN_KEY:
                    return self.json_response("503 Service Unavailable", {
                        "error": "Device authorization is disabled: set ADMIN_KEY in config.py"
                    })

                try:
                    data = ujson.loads(body.decode())

                except Exception:
                    return self.json_response("400 Bad Request", {
                        "error": "Invalid JSON"
                    })

                supplied_key = data.get("admin_key", "")

                if not isinstance(supplied_key, str) or supplied_key != ADMIN_KEY:
                    return self.json_response("403 Forbidden", {
                        "error": "Incorrect administrator password"
                    })

                mac = self.normalize_mac(data.get("mac", ""))
                name = data.get("name", "")

                if not mac:
                    return self.json_response("400 Bad Request", {
                        "error": "Enter a valid MAC address, e.g. AA:BB:CC:DD:EE:FF"
                    })

                if not isinstance(name, str) or not name.strip():
                    return self.json_response("400 Bad Request", {
                        "error": "Enter a device name"
                    })

                # Save the previous state so it can be restored if saving fails.
                had_previous_name = mac in self.allowlist
                previous_name = self.allowlist.get(mac)

                self.allowlist[mac] = name.strip()[:32]

                try:
                    self.save_allowlist()

                except Exception as error:
                    # Roll back the in-memory change if it could not be saved.
                    if had_previous_name:
                        self.allowlist[mac] = previous_name
                    else:
                        self.allowlist.pop(mac, None)

                    print("Allow-list save error:", error)

                    return self.json_response("500 Internal Server Error", {
                        "error": "Could not save authorized devices"
                    })

                print("AUTHORIZED DEVICE ADDED", mac, self.allowlist[mac])

                return self.json_response("200 OK", {
                    "message": "Device authorized: " + mac,
                    "mac": mac,
                    "name": self.allowlist[mac]
                })

            return self.response("404 Not Found", "Not found")

        except Exception as error:
            print("Request processing error:", error)
            return self.response("400 Bad Request", "Bad request")

    def close_client(self, client):
        try:
            self.poller.unregister(client)
        except Exception:
            pass

        try:
            client.close()
        except Exception:
            pass

        self.clients.pop(client, None)

    def reject_client(self, conn, remote_ip, mac):
        response = self.unauthorized_response(mac)

        try:
            conn.setblocking(True)
            conn.sendall(response)
        except Exception:
            pass

        try:
            conn.close()
        except Exception:
            pass

        print("DENY", remote_ip, mac, "/", "403")

    def accept_client(self):
        try:
            conn, address = self.server.accept()
            conn.setblocking(False)

            remote_ip = address[0]
            mac = mac_for_ip(self.ap, self.allowlist, remote_ip)

            if not is_allowed(mac, self.allowlist):
                self.reject_client(conn, remote_ip, mac)
                return

            self.clients[conn] = {
                "ip": remote_ip,
                "mac": mac,
                "input": b"",
                "output": b"",
                "sent": 0,
                "last": time.ticks_ms(),
                "logged": False
            }

            self.poller.register(conn, select.POLLIN)

            print("ALLOW", remote_ip, mac, "/", "connected")

        except Exception as error:
            print("Accept error:", error)

    def handle_client_event(self, client, event):
        if client not in self.clients:
            return

        data = self.clients[client]

        if event & (select.POLLHUP | select.POLLERR):
            self.close_client(client)
            return

        if event & select.POLLIN:
            try:
                chunk = client.recv(1024)

                if not chunk:
                    self.close_client(client)
                    return

                data["input"] += chunk
                data["last"] = time.ticks_ms()

                request = data["input"]
                header_end = request.find(b"\r\n\r\n")

                if header_end < 0:
                    if len(request) > self.max_header_bytes:
                        data["output"] = self.response(
                            "400 Bad Request",
                            "Request headers too large"
                        )
                        data["sent"] = 0
                        self.poller.modify(client, select.POLLOUT)

                    return

                if header_end > self.max_header_bytes:
                    data["output"] = self.response(
                        "400 Bad Request",
                        "Request headers too large"
                    )
                    data["sent"] = 0
                    self.poller.modify(client, select.POLLOUT)
                    return

                header_lines = request[:header_end].decode().split("\r\n")
                content_length = 0

                for line in header_lines[1:]:
                    if line.lower().startswith("content-length:"):
                        content_length = int(
                            line.split(":", 1)[1].strip()
                        )
                        break

                if content_length < 0 or content_length > self.max_body_bytes:
                    data["output"] = self.response(
                        "400 Bad Request",
                        "Invalid or oversized request body"
                    )
                    data["sent"] = 0
                    self.poller.modify(client, select.POLLOUT)
                    return

                received_body = len(request) - header_end - 4

                if received_body >= content_length:
                    method, path = self.request_details(request)

                    data["output"] = self.process_request(request)
                    data["sent"] = 0

                    self.log_request(
                        data,
                        method,
                        path,
                        data["output"]
                    )

                    data["logged"] = True
                    self.poller.modify(client, select.POLLOUT)

            except Exception as error:
                print("Client receive error:", error)
                self.close_client(client)
                return

        if client in self.clients and event & select.POLLOUT:
            try:
                output = data["output"]
                sent = data["sent"]

                if sent < len(output):
                    count = client.send(output[sent:])

                    if count <= 0:
                        self.close_client(client)
                        return

                    data["sent"] += count

                if data["sent"] >= len(output):
                    self.close_client(client)

            except Exception:
                self.close_client(client)

    def run(self):
        """Run the server forever while polling touch input."""
        while True:
            self.update_touch_sensor()
            events = self.poller.poll(20)

            for sock, event in events:
                if sock is self.server:
                    self.accept_client()
                else:
                    self.handle_client_event(sock, event)

            now = time.ticks_ms()

            for client in list(self.clients):
                if time.ticks_diff(
                    now,
                    self.clients[client]["last"]
                ) > 10000:
                    self.close_client(client)
