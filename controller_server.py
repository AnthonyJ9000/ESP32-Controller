"""HTTP dashboard, JSON API, touch counter and non-blocking TCP server."""

import socket
import select
import ujson
import time
from machine import Pin, TouchPad

from network_security import connected_devices, mac_for_ip, is_allowed


HTML = """<!DOCTYPE html>
<html>
<head>
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>ESP32 Controller</title>
<style>
body { font-family: Arial; text-align: center; background: #eeeeee; padding: 20px; }
.card { background: white; padding: 20px; margin: 15px auto; border-radius: 12px; max-width: 500px; }
button { padding: 15px 25px; margin: 8px; font-size: 18px; }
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
        print("HTTP", client_data["ip"], client_data["mac"],
              method, path, status)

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
                    return self.json_response("200 OK", {"led": self.led_state})

                except Exception:
                    return self.json_response("400 Bad Request", {
                        "error": "Invalid JSON"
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
                            "400 Bad Request", "Request headers too large")
                        data["sent"] = 0
                        self.poller.modify(client, select.POLLOUT)
                    return

                if header_end > self.max_header_bytes:
                    data["output"] = self.response(
                        "400 Bad Request", "Request headers too large")
                    data["sent"] = 0
                    self.poller.modify(client, select.POLLOUT)
                    return

                header_lines = request[:header_end].decode().split("\r\n")
                content_length = 0

                for line in header_lines[1:]:
                    if line.lower().startswith("content-length:"):
                        content_length = int(line.split(":", 1)[1].strip())
                        break

                if content_length < 0 or content_length > self.max_body_bytes:
                    data["output"] = self.response(
                        "400 Bad Request", "Invalid or oversized request body")
                    data["sent"] = 0
                    self.poller.modify(client, select.POLLOUT)
                    return

                received_body = len(request) - header_end - 4

                if received_body >= content_length:
                    method, path = self.request_details(request)
                    data["output"] = self.process_request(request)
                    data["sent"] = 0
                    self.log_request(data, method, path, data["output"])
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
                if time.ticks_diff(now, self.clients[client]["last"]) > 10000:
                    self.close_client(client)
