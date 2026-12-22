

# ESP32 Controller
### CSEN B403 – Introduction to Communication Networks
### Team 30

## 1. Project Overview

The ESP32 Controller is a small wireless control system built with an ESP32 microcontroller running MicroPython. The ESP32 creates its own Wi-Fi network and hosts a web dashboard. Phones and laptops connect to that network and use a browser to control the onboard LED, view the touch counter, and check connected devices. No university Wi-Fi or internet connection is needed.

The project demonstrates Wi-Fi access point configuration, DHCP, TCP sockets, HTTP requests and responses, JSON data exchange, and MAC-address-based access control.

## 2. System Design and Layer-by-Layer Decisions

### 2.1 Physical Layer

The ESP32 is the central device. The built-in LED is connected to GPIO 2, and the touch input uses GPIO 4 with MicroPython's `TouchPad` interface. A wire connected to the touch pin acts as the touch surface.

The touch sensor is checked by the program at regular intervals. When a new touch is detected, the counter is increased. The dashboard reads the counter from the ESP32.

### 2.2 Wi-Fi and Network Access

The ESP32 runs as a wireless access point with the SSID `CN-Team30` and WPA2 protection.

**Design decision:** We chose an ESP32-hosted access point instead of connecting through the university network or a home router. This makes the project self-contained: the TA's phone and laptop can connect directly to the board, and the demonstration does not depend on internet access or an external Wi-Fi network.

WPA2 was selected to require a password before a device can join the network. The access point is configured for up to 10 clients.

### 2.3 IP Addressing and DHCP

The access point uses `192.168.4.1` as the ESP32's address. DHCP is enabled so that phones and laptops receive their own IP addresses when they join the network.

**Design decision:** DHCP avoids having to enter an IP address manually on every client. The ESP32 keeps a known address, `192.168.4.1`, so users and test commands can reach the dashboard and API at the same address.

### 2.4 Transport Layer: TCP and the Server Loop

The server listens on TCP port 80. TCP was used because HTTP runs over TCP and needs an ordered, reliable byte stream between the client and the ESP32.

The server uses non-blocking sockets and a polling loop to check client connections and incoming data. It does not wait indefinitely for one client to finish before checking the others.

**Design decision:** A non-blocking server loop was chosen to keep the board responsive when several phones or laptops are connected. It also helps the server recover when a client disconnects or sends an incomplete request. The server applies request-size limits and client timeouts to avoid waiting forever for data.

### 2.5 Application Layer: HTTP, HTML, CSS, JavaScript, and JSON

The ESP32 serves the dashboard page directly to a phone or laptop browser. The client interface uses:

- **HTML** for the page structure, buttons, and displayed information.
- **CSS** for the layout and appearance on the screen.
- **JavaScript** for button actions, periodic updates, and HTTP requests to the ESP32.
- **HTTP** for communication between the browser and the server.
- **JSON** for data sent to and returned from the API.

**Design decision:** A browser-based page was chosen so that team members and the TA do not need to install a mobile application. JSON was chosen because it provides a simple structured format for values such as the LED state, touch count, and connected-device information.

The main API routes are:

| Method and route | Purpose |
|---|---|
| `GET /api/status` | Returns the current LED state and touch counter. |
| `POST /api/led` | Turns the LED on or off using a JSON request body. |
| `GET /api/clients` | Returns connected-device information and authorization status. |
| `POST /api/allowlist` | Allows the administrator interface to add an authorized device. |

## 3. Project Structure

| File | Purpose |
|---|---|
| `main.py` | Starts the access point and launches the controller server. |
| `network_security.py` | Configures Wi-Fi, lists connected stations, maps client IP addresses to MAC addresses, and checks authorization. |
| `controller_server.py` | Runs the HTTP server, dashboard, API routes, LED control, and touch monitoring. |
| `config.example.py` | Example configuration with placeholder values. |
| `config.py` | Private configuration containing actual credentials and authorized devices. Keep it out of public GitHub. |
| `.gitignore` | Excludes `config.py`, `__pycache__/`, and `*.pyc`. |
| `performance_test.py` | Laptop-side Python script for measuring HTTP response times. |
| `allowlist.json` | Stores devices added through the administrator interface. This file is created when needed and should not be published if it contains private device information. |

## 4. Hardware and Software Requirements

### Hardware

- ESP32 development board
- USB cable for programming and power
- Computer for development and performance testing
- Smartphone or laptop to connect to the ESP32 access point
- Jumper wire for the touch sensor input

### Software

- Thonny IDE
- MicroPython firmware version 1.29.0 or later
- Regular Python on the laptop for `performance_test.py`
- Web browser
- Git and GitHub

## 5. Installation and Setup

### Step 1: Install MicroPython

Flash the ESP32 with the appropriate MicroPython firmware. In Thonny, select the MicroPython interpreter and connect to the board through its USB serial port.

### Step 2: Create the private configuration

Create `config.py` on the ESP32 using the project's configuration structure. For example:

```python
SSID = "CN-Team30"
PASSWORD = "YOUR_WIFI_PASSWORD"

AUTHORIZED_DEVICES = {
    "aa:bb:cc:dd:ee:ff": "Phone 1",
    "11:22:33:44:55:66": "Phone 2",
    "12:34:56:78:9a:bc": "Laptop"
}

MAX_CLIENTS = 10
ADMIN_KEY = "YOUR_ADMIN_PASSWORD"
```

Replace the example MAC addresses and passwords with the values for the demonstration. Keep the real `config.py` private. Do not commit it to the public repository.

### Step 3: Upload the project files

Use Thonny to upload the required Python files to the ESP32. Make sure `main.py` and all modules it imports are present on the board.

### Step 4: Start the system

Run `main.py` in Thonny. The ESP32 starts the `CN-Team30` access point and then starts the HTTP server.

### Step 5: Connect client devices

Connect the phone or laptop to `CN-Team30`. Open a browser and visit:

`http://192.168.4.1/`

The device must be authorized before it can use the dashboard and protected API routes.

### Step 6: Run the laptop performance test

Connect the laptop to the ESP32 access point and run `performance_test.py` using regular desktop Python, not MicroPython. The script tests `http://192.168.4.1/api/status` and writes successful measurements to `esp32_response_times.csv`.

## 6. Dashboard Functionality

### LED Control

The dashboard provides controls to turn the onboard LED on and off. The ESP32 holds the LED state, so clients read the same current state from the server.

### Touch Counter

At startup, the program reads the touch pin to establish a baseline while the wire is not being touched. It then reads GPIO 4 at the configured polling interval and compares each reading with the threshold. When a new touch is detected, the counter increases once for that touch event.

The dashboard requests the current status from the ESP32 and displays the touch count.

### Connected Devices

The dashboard displays information about devices connected to the access point, including their MAC addresses, IP addresses, names where available, and authorization status.

### Device Authorization

The administrator interface allows an administrator to add a device by entering its MAC address and a device name. The administrator key is required. The allow-list is saved in `allowlist.json` so that added devices remain listed after a restart.

## 7. HTTP API and Status Codes

The ESP32 provides these routes:

### `GET /api/status`

Returns the current LED state and touch counter. Example:

```json
{
    "led": "off",
    "touches": 0
}
```

### `POST /api/led`

Controls the LED. Example request body:

```json
{
    "state": "on"
}
```

To turn the LED off, send `"state": "off"`.

### `GET /api/clients`

Returns the devices currently connected to the access point and their authorization information.

### `POST /api/allowlist`

Used by the administrator interface to authorize a device. The request requires administrator authentication.

The server uses the following HTTP status codes:

| Status code | Meaning |
|---|---|
| `200 OK` | The request completed successfully. |
| `400 Bad Request` | The request data is invalid, such as malformed JSON or an unsupported LED state. |
| `403 Forbidden` | The client is not authorized. |
| `404 Not Found` | The requested route does not exist. |
| `500 Internal Server Error` | A server-side operation failed, such as saving the allow-list. |
| `503 Service Unavailable` | A required server setting, such as the administrator key, is unavailable. |

## 8. MAC-Based Access Control

The project uses a MAC-address allow-list to decide which connected devices may use the dashboard and API.

When a client makes a request, the server obtains the client's IP address from the TCP connection and checks the access point's station list to find the corresponding MAC address. The MAC address is compared with the entries in `AUTHORIZED_DEVICES` and the saved allow-list. If it is present, the request can continue. If the MAC address is missing or not listed, the server denies access with HTTP `403 Forbidden`.

The administrator can add a device through the dashboard after providing the administrator key. The new entry is saved in `allowlist.json`.

### Limitations of MAC-Based Access Control

1. **MAC spoofing:** A device can change or imitate a MAC address. An attacker who knows an authorized MAC address may try to copy it.
2. **It does not identify a person:** A MAC address identifies a network interface, not the person using the device. It is not a replacement for user accounts or stronger identity checks.
3. **It does not encrypt traffic:** MAC filtering does not protect the contents of HTTP requests. The project uses HTTP, not HTTPS/TLS.
4. **The administrator key can be shared or exposed:** Anyone who obtains the key may be able to add devices through the administrator interface.
5. **The Wi-Fi password still matters:** Someone who obtains the WPA2 password can join the access point and attempt to communicate with the server, even if the allow-list later blocks them.

For these reasons, the allow-list is an additional access-control measure for this project, not a complete security solution.

## 9. Testing and Verification

The following tests were carried out during development:

| Test | Expected result | Recorded result |
|---|---|---|
| ESP32 access point startup | Access point starts successfully. | Passed |
| Dashboard access | An authorized device opens the dashboard. | Passed |
| Multiple devices | Two phones and one laptop connect. | Passed |
| Shared LED control | LED state changes and is reflected by clients. | Passed |
| Touch counter | Touch activity updates the counter. | Passed |
| Invalid JSON | Server returns HTTP `400`. | Passed |
| Unknown endpoint | Server returns HTTP `404`. | Passed |
| Unauthorized device | Server returns HTTP `403`. | Passed |
| Administrator authorization | Administrator can add a device. | Passed |
| Client disconnection | Server remains operational after a client disconnects during a request. | Passed |

The system was tested with three simultaneously connected client devices: two smartphones and one laptop.

## 10. Performance Evaluation

Two different aspects of performance were recorded: HTTP response time and the configured touch/dashboard update intervals. They describe different parts of the system and should not be treated as the same measurement.

### 10.1 HTTP Response Time

The laptop-side test script uses regular Python and the `urllib.request` library to send GET requests to:

`http://192.168.4.1/api/status`

It uses `time.perf_counter()` to measure the time from just before opening the request until the response body has been read. Ten requests were recorded at each test location. The script also saves successful results to `esp32_response_times.csv`.

**Close-distance results**

| Test | Response time |
|---|---:|
| 1 | 55.46 ms |
| 2 | 60.82 ms |
| 3 | 53.89 ms |
| 4 | 75.67 ms |
| 5 | 56.08 ms |
| 6 | 64.82 ms |
| 7 | 90.33 ms |
| 8 | 59.88 ms |
| 9 | 90.32 ms |
| 10 | 59.29 ms |

**Far-distance results**

| Test | Response time |
|---|---:|
| 1 | 98.42 ms |
| 2 | 69.42 ms |
| 3 | 61.83 ms |
| 4 | 62.78 ms |
| 5 | 104.43 ms |
| 6 | 504.86 ms |
| 7 | 339.73 ms |
| 8 | 2535.73 ms |
| 9 | 49.95 ms |
| 10 | 61.56 ms |

**Comparison**

| Metric | Close distance | Far distance |
|---|---:|---:|
| Requests completed | 10/10 | 10/10 |
| Average response time | 66.66 ms | 388.87 ms |
| Median response time | 60.35 ms | 83.92 ms |
| Minimum response time | 53.89 ms | 49.95 ms |
| Maximum response time | 90.33 ms | 2535.73 ms |

The far-distance average was higher than the close-distance average. The far-distance results included three long requests: 504.86 ms, 339.73 ms, and 2535.73 ms. The median was 83.92 ms at far distance and 60.35 ms at close distance. All 20 requests completed successfully.

The median comparison shows a smaller difference between the two locations than the averages do, because the average is affected more by the long far-distance requests. These results show that response time varied between the two test locations.

### 10.2 Touch and Dashboard Update Timing

The touch-monitoring code checks GPIO 4 every **100 ms**, which is **10 checks per second**. The dashboard refreshes its displayed status every **500 ms**, which is **2 refreshes per second**.

| Part of the system | Configured interval | Update rate |
|---|---:|---:|
| ESP32 touch input polling | 100 ms | 10 checks/second |
| Dashboard status refresh | 500 ms | 2 refreshes/second |

The touch input is checked five times as often as the dashboard refreshes. This lets the ESP32 check the sensor more frequently while keeping browser requests less frequent.

These figures are the configured software intervals, not a measured finger-to-screen response time. No reliable frame-by-frame touch latency measurement was recorded from the demonstration video, so this report does not present one as an experimental result.

## 11. GitHub and Repository Organization

The project repository is:

https://github.com/AnthonyJ9000/ESP32-Controller

The repository is used to store the source files, track changes, and share work between team members. The public repository should contain `config.example.py`, not the real `config.py` with working passwords and private device details. The `.gitignore` file excludes `config.py`, `__pycache__/`, and `*.pyc`.

## 12. Conclusion

The ESP32 Controller was built and tested as a wireless control system using an ESP32 and MicroPython. The board creates its own WPA2-protected Wi-Fi network, assigns client addresses through DHCP, and hosts a web dashboard that can be opened from a phone or laptop without installing an application.

The dashboard uses HTML, CSS, and JavaScript. It communicates with the ESP32 through HTTP requests and JSON data. On the server side, TCP sockets and a non-blocking polling loop are used to handle client requests. The project also includes a MAC-address allow-list and an administrator function for adding authorized devices.

During testing, two smartphones and one laptop connected to the access point. The LED control, touch counter, dashboard, authorization checks, error responses, and client-disconnection handling were tested. The HTTP response-time test completed all 20 requests. The close-distance average was 66.66 ms, while the far-distance average was 388.87 ms; the far-distance results contained several much longer requests. The touch input was configured to be checked every 100 ms, and the dashboard status was configured to refresh every 500 ms.

The project brought together the main networking topics covered in the course and put them into a working system. It also showed the importance of testing normal requests, invalid input, unauthorized clients, and more than one connected device.

