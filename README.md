

### 11.1 HTTP Response-Time Test

The performance test measures the time taken for a client to send an HTTP GET request to:

`http://192.168.4.1/api/status`

The test was performed using a Python script running on a laptop with the standard Python environment.

The script uses the following libraries:

- `urllib.request` to send HTTP requests to the ESP32.
- `time` and `time.perf_counter()` to measure response times.
- `statistics` to calculate the average response time.
- `csv` to export the measurements into a CSV file.

The script first checks whether the ESP32 is reachable. It then performs 10 HTTP GET requests, with a 0.5-second interval between requests. Each request has a timeout of 5 seconds.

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

The Python script also saves the successful measurements in `esp32_response_times.csv` for further analysis.

These results demonstrate that the system can respond to HTTP requests at both tested locations, although wireless conditions can affect response time.

