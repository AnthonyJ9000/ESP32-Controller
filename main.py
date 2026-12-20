"""ESP32 Controller entry point."""

import config
from network_security import start_access_point
from controller_server import ESP32ControllerServer


def main():
    ap = start_access_point(
        config.SSID,
        config.PASSWORD,
        getattr(config, "MAX_CLIENTS", 10)
    )

    server = ESP32ControllerServer(
        ap,
        config.AUTHORIZED_DEVICES
    )
    server.run()


main()
