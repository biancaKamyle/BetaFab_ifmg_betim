/*
 * ESP32 WebSocket Sender
 * 
 * Dependencies:
 * - ArduinoWebsockets by Gil Maimon (install via Library Manager)
 * - ArduinoJson (optional, using String for simplicity here)
 * 
 * Configuration:
 * - Update SSID and PASSWORD
 * - Update WEBSOCKET_SERVER to your computer's IP address
 */

#include <WiFi.h>
#include <ArduinoWebsockets.h>
#include <time.h>

const char* ssid = "YOUR_WIFI_SSID";
const char* password = "YOUR_WIFI_PASSWORD";
const char* websockets_server = "ws://192.168.1.100:9000/ws/device"; // REPLACE WITH YOUR IP

using namespace websockets;

WebsocketsClient client;

// Pin Definitions
const int analogPin = 34; // Potentiometer
const int digitalPin = 0; // Boot button (FLASH)
const char* machine = "esp32_01"; // machine id sent as machine_id

// NTP config
const char* ntpServer = "pool.ntp.org";


void setup() {
    Serial.begin(115200);
    
    // Connect to WiFi
    WiFi.begin(ssid, password);
    while (WiFi.status() != WL_CONNECTED) {
        delay(500);
        Serial.print(".");
    }
    Serial.println("\nWiFi connected");

    // Initialize NTP
    configTime(0, 0, ntpServer);
    // wait for time to be set
    Serial.print("Waiting for time");
    time_t now = time(nullptr);
    int retry = 0;
    while (now < 8 * 3600 * 2 && retry < 10) {
        delay(500);
        Serial.print(".");
        now = time(nullptr);
        retry++;
    }
    Serial.println();

    // Connect to WebSocket
    bool connected = client.connect(websockets_server);
    if (connected) {
        Serial.println("WebSocket Connected!");
    } else {
        Serial.println("WebSocket Connection Failed!");
    }

    pinMode(digitalPin, INPUT_PULLUP);
}

void loop() {
    if (client.available()) {
        client.poll();
    } else {
        // Reconnect logic could go here
    }

    // Read Sensors
    int analogRaw = analogRead(analogPin);
    float voltage = analogRaw * (3.3 / 4095.0);
    int digitalState = digitalRead(digitalPin) == LOW ? 1 : 0; // Invert logic for builtin button

    // Create payload in requested format
    // Basic generated fields: planned, real, defective, ideal_ct, stop
    int planned = random(80, 121); // planned pieces
    int real = random(0, planned + 1);
    int defective = random(0, max(0, min(5, real)));
    float ideal_ct = max(0.1, voltage); // use measured voltage as proxy for cycle time
    int stop = digitalState ? 0 : random(0, 10);

    // Build timestamp in ISO-like format YYYY-MM-DDTHH:MM:SS
    time_t now_time = time(nullptr);
    struct tm timeinfo;
    localtime_r(&now_time, &timeinfo);
    char buf[32];
    strftime(buf, sizeof(buf), "%Y-%m-%dT%H:%M:%S", &timeinfo);

    // Random status
    const char* statuses[] = {"RUNNING", "STOPPED", "IDLE"};
    const char* status = statuses[random(0, 3)];

    String json = "{";
    json += "\"timestamp\": \"" + String(buf) + "\",";
    json += "\"machine_id\": \"" + String(machine) + "\",";
    json += "\"status\": \"" + String(status) + "\",";
    json += "\"planned_pieces\": " + String(planned) + ",";
    json += "\"real_pieces\": " + String(real) + ",";
    json += "\"defective_pieces\": " + String(defective) + ",";
    json += "\"ideal_cycle_time\": " + String(ideal_ct, 2) + ",";
    json += "\"stop_time\": " + String(stop);
    json += "}";

    // Send Data
    client.send(json);
    Serial.println(json);

    delay(100); // 10Hz sample rate
}
