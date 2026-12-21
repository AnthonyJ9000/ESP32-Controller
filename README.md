

# ESP32 Controller
### CSEN B403 – Introduction to Communication Networks

## 1. Project Overview

The ESP32 Controller is a Wi-Fi-based control system developed using an ESP32 microcontroller running MicroPython 1.29.0 or later.

The ESP32 operates as a wireless access point, allowing multiple devices, including smartphones and laptops, to connect to it. Users can access a web dashboard to control an onboard LED, monitor touch sensor activity, and view connected devices.

The project demonstrates practical networking concepts, including:

- Wireless access point configuration
- DHCP-based client connectivity
- TCP socket communication
- HTTP request and response handling
- JSON-based APIs
- MAC-address-based access control
- Multi-client communication

## 2. System Architecture

The project can be understood in layers.

### 2.1 Physical Layer

The ESP32 provides the physical hardware interface.

Components:

- ESP32 development board
- Built-in LED connected to GPIO 2
- Capacitive touch input connected to GPIO 4

The touch input detects changes in capacitance when a user touches the connected pad.

### 2.2 Network Access Layer

The ESP32 creates a wireless access point using MicroPython's `network` module.

Configuration:

- SSID: `CN-Team30`
- Security: WPA2
- Default access point IP: `192.168.4.1`
- DHCP: Enabled
- Maximum configured clients: 10

Connected devices obtain IP addresses through DHCP and communicate with the ESP32 over Wi-Fi.

### 2.3 Transport Layer

The system uses TCP for communication between clients and the ESP32.

The server listens on port 80 and accepts HTTP connections. A non-blocking socket and polling mechanism are used to handle multiple clients without waiting indefinitely for one client to finish.

This improves responsiveness and helps prevent the server from becoming stuck when a client disconnects unexpectedly.

### 2.4 Application Layer

The application layer uses HTTP and JSON.

The ESP32 provides a dashboard and API endpoints that allow clients to:

- Read the current LED state
- Read the touch counter
- Control the LED
- View connected devices
- Manage device authorization through the administrator interface

## 3. Project Structure

| File | Purpose |
|---|---|
| `main.py` | Main entry point that initializes the system. |
| `network_security.py` | Handles access point setup, connected devices, and MAC-address authorization checks. |
| `controller_server.py` | Implements the HTTP server, dashboard, APIs, LED control, and touch monitoring. |
| `config.example.py` | Example configuration containing the required settings. |
| `config.py` | Private configuration containing actual credentials and authorized devices. |
| `.gitignore` | Prevents private configuration and unnecessary files from being committed. |
| `performance_test.py` | Computer-side script for measuring HTTP response times. |

The administrator interface may create `allowlist.json` to store authorized devices.

**Security note:** `config.py` must not be uploaded to the public GitHub repository because it contains private credentials and device information.

## 4. Hardware and Software Requirements

### Hardware

- ESP32 development board
- USB cable for programming and power
- Computer for development
- Smartphone or laptop for connecting to the access point
- Jumper wire for the touch sensor input

### Software

- Thonny IDE
- MicroPython firmware version 1.29.0 or later
- Python on a computer for the performance testing script
- Web browser for accessing the dashboard
- Git and GitHub for version control

## 5. Installation and Setup

### Step 1: Install MicroPython

Flash the ESP32 with the appropriate MicroPython firmware image.

Select the MicroPython interpreter in Thonny and connect to the ESP32 through its USB serial port.

### Step 2: Configure the project

Create `config.py` on the ESP32 using the project's configuration structure.

Example configuration:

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

Replace the example MAC addresses and passwords with the actual values.

Keep this file private.

### Step 3: Upload the project files

Upload the required Python files to the ESP32 using Thonny.

Ensure that the main entry point and its imported modules are present on the board.

### Step 4: Start the system

Run `main.py`.

The ESP32 initializes the wireless access point and starts the HTTP server.

### Step 5: Connect client devices

Connect a smartphone or laptop to the `CN-Team30` wireless network.

Open a browser and navigate to:

`http://192.168.4.1/`

The dashboard should appear if the connecting device is authorized.

## 6. Dashboard Functionality

The dashboard provides a shared interface for connected users.

### LED Control

Users can turn the onboard LED ON or OFF through the dashboard.

The LED state is maintained by the ESP32, meaning that changes made by one authorized client are reflected on other clients.

### Touch Counter

The ESP32 monitors the touch input connected to GPIO 4.

The system:

1. Reads an initial baseline value.
2. Periodically measures the touch input.
3. Compares the reading against a threshold.
4. Detects a new touch when the input crosses the threshold.
5. Increments the touch counter once for each detected touch event.

The dashboard periodically refreshes the displayed touch count.

### Connected Devices

The dashboard displays information about connected devices, including their MAC addresses, IP addresses, and authorization status.

### Device Authorization

The administrator interface allows an administrator to authorize a device by entering its MAC address and device name.

The administrator must provide the configured administrator key.

The authorization information is saved in `allowlist.json` so that authorized devices can remain authorized after a restart.

## 7. HTTP API Documentation

The ESP32 provides the following endpoints.

### 7.1 GET `/api/status`

Returns the current LED state and touch counter.

Example response:

```json
{
    "led": "off",
    "touches": 0
}
```

### 7.2 POST `/api/led`

Controls the onboard LED.

Example request:

```json
{
    "state": "on"
}
```

To turn the LED off:

```json
{
    "state": "off"
}
```

Example response:

```json
{
    "led": "on"
}
```

### 7.3 GET `/api/clients`

Returns the connected devices and their authorization information.

Example response structure:

```json
[
    {
        "mac": "aa:bb:cc:dd:ee:ff",
        "ip": "192.168.4.2",
        "allowed": true
    }
]
```

The actual response contains the devices currently connected to the access point.

### 7.4 POST `/api/allowlist`

Used by the administrator interface to authorize a device.

The request is protected by administrator authentication.

## 8. HTTP Status Codes

The server uses HTTP status codes to indicate the result of requests.

| Status code | Meaning | Example |
|---|---|---|
| 200 OK | Request completed successfully. | Reading status or controlling the LED. |
| 400 Bad Request | Invalid request data. | Malformed JSON or an unsupported LED state. |
| 403 Forbidden | Device is not authorized. | An unknown MAC address attempts to access the dashboard or API. |
| 404 Not Found | Requested route is unavailable. | Requesting an unknown endpoint. |
| 500 Internal Server Error | Server-side operation failed. | Allow-list saving fails. |
| 503 Service Unavailable | Required server configuration is unavailable. | Administrator key is not configured. |

## 9. Security Implementation

The project implements multiple security measures.

### WPA2 Wi-Fi Protection

The wireless access point uses WPA2 authentication to prevent unrestricted access to the network.

### MAC Address Allow-list

The system checks the MAC address of connecting devices against the authorized-device list.

Unknown devices are denied access and receive an HTTP 403 response.

### Administrator Authentication

Adding devices through the dashboard requires the administrator key.

### Private Configuration

Actual Wi-Fi credentials, administrator credentials, and private configuration values are excluded from the public GitHub repository.

### Security Limitations

MAC-based authorization provides an additional access-control layer, but it is not complete security.

1. **MAC spoofing:** A technically capable attacker may imitate the MAC address of an authorized device.
2. **No HTTPS encryption:** HTTP traffic is not encrypted using TLS, so information exchanged over the network may be exposed to someone with suitable network access.
3. **Shared administrator key:** If the administrator key is disclosed, another person may be able to use administrator functions.
4. **Limited authentication:** MAC filtering does not provide the same identity verification as certificate-based or account-based authentication.
5. **Wi-Fi password exposure:** Anyone who obtains the wireless password may attempt to connect to the access point.

These limitations should be considered when using the project outside a controlled demonstration environment.

## 10. Testing and Verification

The following tests were performed on the ESP32 system.

| Test | Expected result | Result |
|---|---|---|
| ESP32 access point startup | Access point starts successfully. | Passed |
| Dashboard access | Authorized device opens dashboard. | Passed |
| Multiple devices | Two phones and one laptop connect simultaneously. | Passed |
| Shared LED control | LED state is synchronized across clients. | Passed |
| Touch counter | Touch activity updates the counter. | Passed |
| Invalid JSON | Server returns HTTP 400. | Passed |
| Unknown endpoint | Server returns HTTP 404. | Passed |
| Unauthorized device | Server returns HTTP 403. | Passed |
| Administrator authorization | Administrator can authorize a device. | Passed |
| Client disconnection | Server remains operational when a client disconnects during a request. | Passed |

The system was tested with three simultaneously connected client devices: two smartphones and one laptop.

## 11. Performance Evaluation

### 11.1 HTTP Response-Time Test

The performance test measures the time taken for a client to send an HTTP GET request to:

`http://192.168.4.1/api/status`

The test was performed using Windows PowerShell and `Invoke-WebRequest`.

Ten requests were measured at each distance.

The measured time represents the client-side duration of the HTTP request and response, including network communication and server processing.

### Close-Distance Results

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

### Far-Distance Results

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

### Performance Summary

| Metric | Close | Far |
|---|---:|---:|
| Number of requests | 10 | 10 |
| Successful requests | 10 | 10 |
| Average response time | 66.66 ms | 388.87 ms |
| Minimum response time | 53.89 ms | 49.95 ms |
| Maximum response time | 90.33 ms | 2535.73 ms |
| Median response time | 60.35 ms | 83.92 ms |

### Performance Analysis

The close-distance test produced an average response time of 66.66 ms.

The far-distance test produced an average of 388.87 ms. This result was strongly affected by three unusually high measurements: 504.86 ms, 339.73 ms, and 2535.73 ms.

The median response time was 60.35 ms at close distance and 83.92 ms at far distance.

The median comparison suggests that the typical response time was higher in the far-distance test. However, the far-distance test also showed significantly greater variability.

All 20 requests completed successfully.

These results demonstrate that the system can respond to HTTP requests at both tested locations, although wireless conditions can affect response time.

### 11.2 Touch Response-Time Analysis

The touch sensor is monitored by polling GPIO 4 approximately every 100 ms. The dashboard refreshes its displayed status approximately every 500 ms.

Based on these configured polling intervals, the polling-related delay can be estimated as follows:

- Touch detection may wait up to approximately 100 ms for the next sensor poll.
- After the touch is detected, the dashboard may wait up to approximately 500 ms for its next refresh.
- Therefore, the combined polling-related delay is approximately 0–600 ms.
- Assuming the touch occurs at a uniformly random point within each polling cycle, the estimated average polling-related delay is approximately 300 ms.

| Parameter | Value | Basis |
|---|---:|---|
| Touch sensor polling interval | 100 ms | Configured software interval |
| Dashboard refresh interval | 500 ms | Configured dashboard interval |
| Estimated average polling-related delay | 300 ms | Calculated estimate |
| Approximate maximum polling-related delay | 600 ms | Sum of polling intervals |

**Important:** These are calculated estimates based on the software polling intervals, not experimentally measured end-to-end latency values. Actual delay can also include Wi-Fi communication, server processing, and browser rendering.

A demonstration video shows the physical touch interaction and the dashboard counter updating. However, the exact finger-contact frame and counter-update frame could not both be identified clearly enough to derive a reliable measured latency from the recording. The video is therefore used as functional evidence, not as a numerical latency measurement.

## 12. GitHub and Version Control

The project source code is maintained in a GitHub repository.

Repository:

https://github.com/AnthonyJ9000/ESP32-Controller

GitHub was used to:

- Store the project source code.
- Track changes made during development.
- Maintain separate contributions from team members.
- Share updates between team members.
- Keep private configuration files out of the public repository.

Each team member contributed meaningful commits using their own GitHub account.

## 13. Conclusion

The ESP32 Controller successfully demonstrates a practical wireless control system using an ESP32 microcontroller and MicroPython.

The project combines wireless networking, TCP communication, HTTP APIs, JSON data exchange, multi-client handling, and MAC-address-based authorization.

Testing confirmed that three client devices could connect simultaneously, control the shared LED, view touch-counter updates, and use the dashboard. The server also handled invalid requests, unauthorized devices, and client disconnections as expected.

The performance evaluation showed successful HTTP communication at both close and far distances, with response times varying under different wireless conditions.

Overall, the project demonstrates how networking concepts can be implemented in a working embedded system.

