"""Run this on the laptop using regular Python, not ESP32 MicroPython."""

import urllib.request
import time
import statistics
import csv

URL = "http://192.168.4.1/api/status"
NUMBER_OF_TESTS = 10

opener = urllib.request.build_opener(
    urllib.request.ProxyHandler({})
)

print("ESP32 RESPONSE TIME TEST")
print("------------------------")

try:
    with opener.open(URL, timeout=5) as response:
        response.read()
        print("ESP32 connection successful!")
except Exception as error:
    print("Could not connect to ESP32:", error)
    raise SystemExit(1)

results = []

for index in range(NUMBER_OF_TESTS):
    start = time.perf_counter()
    try:
        with opener.open(URL, timeout=5) as response:
            response.read()
            status = response.status
        elapsed_ms = (time.perf_counter() - start) * 1000
        results.append(elapsed_ms)
        print("Test", index + 1, "| HTTP:", status,
              "| Response time:", round(elapsed_ms, 2), "ms")
    except Exception as error:
        print("Test", index + 1, "FAILED:", error)
    time.sleep(0.5)

if results:
    print("\nSuccessful tests:", len(results))
    print("Average:", round(statistics.mean(results), 2), "ms")
    print("Minimum:", round(min(results), 2), "ms")
    print("Maximum:", round(max(results), 2), "ms")

    with open("esp32_response_times.csv", "w", newline="") as output_file:
        writer = csv.writer(output_file)
        writer.writerow(["Test", "Response Time (ms)"])
        for index, value in enumerate(results, start=1):
            writer.writerow([index, round(value, 2)])
    print("Saved esp32_response_times.csv")
else:
    print("No successful measurements.")
