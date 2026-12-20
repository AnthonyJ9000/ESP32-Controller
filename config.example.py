# Copy this file to config.py on your computer and ESP32.
# Do not upload config.py to GitHub: it contains private settings.

SSID = "CN-Team01"
PASSWORD = "REPLACE_WITH_YOUR_WIFI_PASSWORD"

AUTHORIZED_DEVICES = {
    "aa:bb:cc:dd:ee:ff": "Phone 1",
    "11:22:33:44:55:66": "Phone 2",
    "12:34:56:78:9a:bc": "Laptop",
}

# Choose a unique administrator password (not the Wi-Fi password).
# It is required to add MAC addresses from the dashboard.
ADMIN_KEY = "CHANGE_THIS_TO_A_LONG_RANDOM_PASSWORD"

MAX_CLIENTS = 10
