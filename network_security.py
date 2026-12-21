"""Wi-Fi access point and MAC allow-list helpers for the ESP32."""

import network


def format_mac(mac_bytes):
    """Convert six MAC bytes to lowercase colon-separated text."""
    return ":".join("%02x" % value for value in mac_bytes)


def start_access_point(ssid, password, max_clients=10):
    """Start the ESP32 WPA2 access point and return its WLAN interface."""
    ap = network.WLAN(network.WLAN.IF_AP)
    ap.active(False)
    ap.config(
        ssid=ssid,
        password=password,
        security=3,
        max_clients=max_clients
    )
    ap.active(True)

    # Wait briefly for the AP interface to become active.
    for _ in range(50):
        if ap.active():
            break

    print("Wi-Fi started")
    print("SSID:", ssid)
    print("IP:", ap.ifconfig()[0])
    return ap


def connected_devices(ap, allowlist):
    """Return station details, including whether each MAC is allowed."""
    devices = []

    try:
        stations = ap.status("stations")
    except Exception as error:
        print("Could not read station list:", error)
        return devices

    for station in stations:
        try:
            mac = format_mac(station[0])
            ip = station[1]
            devices.append({
                "mac": mac,
                "ip": ip,
                "name": allowlist.get(mac, "Unknown"),
                "allowed": mac in allowlist
            })
        except Exception as error:
            print("Skipping invalid station entry:", error)

    return devices


def mac_for_ip(ap, allowlist, client_ip):
    """Find the MAC address associated with a TCP client's IP address."""
    for attempt in range(5):
        for device in connected_devices(ap, allowlist):
            if device["ip"] == client_ip:
                return device["mac"]

        # Allow DHCP a short time to complete its IP assignment.
        if attempt < 4:
            import time
            time.sleep_ms(100)

    return None


def is_allowed(mac, allowlist):
    """Unknown or missing MAC addresses are always denied."""
    return mac is not None and mac in allowlist
