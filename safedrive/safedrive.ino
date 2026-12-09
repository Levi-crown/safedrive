// ===== SETUP: put your WiFi name/password and a free IP on your network below =====
// Board: NodeMCU 1.0 (ESP-12E). Library: "LiquidCrystal I2C" by Frank de Brabander.

#include <ESP8266WiFi.h>
#include <Wire.h>
#include <LiquidCrystal_I2C.h>

const char* ssid = "YOUR_WIFI_SSID";
const char* password = "YOUR_WIFI_PASSWORD";

// Example static IP: change to match your network
IPAddress local_IP(192, 168, 1, 100);
IPAddress gateway(192, 168, 1, 1);
IPAddress subnet(255, 255, 255, 0);

#define LED_PIN D3
#define BUZZER_PIN D4

LiquidCrystal_I2C lcd(0x27, 16, 2);
WiFiServer server(80);

bool alertActive = false;

void setup() {
  Serial.begin(9600);

  pinMode(LED_PIN, OUTPUT);
  pinMode(BUZZER_PIN, OUTPUT);
  digitalWrite(LED_PIN, LOW);
  digitalWrite(BUZZER_PIN, LOW);

  lcd.init();
  lcd.backlight();
  lcd.print("Connecting...");

  if (!WiFi.config(local_IP, gateway, subnet)) {
    Serial.println("IP Config failed");
  }

  WiFi.begin(ssid, password);
  Serial.print("Connecting");
  int tries = 0;
  while (WiFi.status() != WL_CONNECTED && tries < 20) {
    delay(1000);
    Serial.print(".");
    tries++;
  }

  if (WiFi.status() == WL_CONNECTED) {
    Serial.println("\nConnected: " + WiFi.localIP().toString());
    lcd.clear();
    lcd.print("IP:");
    lcd.setCursor(0, 1);
    lcd.print(WiFi.localIP().toString());
    delay(2000);
  }

  server.begin();
  lcd.clear();
  lcd.print("SafeDrive Ready");
  lcd.setCursor(0, 1);
  lcd.print("Status: Normal");
}

void activateAlert() {
  digitalWrite(LED_PIN, HIGH);
  digitalWrite(BUZZER_PIN, HIGH);
  alertActive = true;
  lcd.clear();
  lcd.print("ALERT! DROWSY!");
  lcd.setCursor(0, 1);
  lcd.print("WAKE UP!");
  Serial.println("⚠️ DROWSY ALERT ACTIVATED");
}

void deactivateAlert() {
  digitalWrite(LED_PIN, LOW);
  digitalWrite(BUZZER_PIN, LOW);
  alertActive = false;
  lcd.clear();
  lcd.print("Status: Normal");
  lcd.setCursor(0, 1);
  lcd.print("Drive Safe!");
  Serial.println("✅ ALERT CLEARED");
}

void handleRequest(String req) {
  req.trim();
  Serial.println("HTTP Request: " + req);

  if (req.indexOf("GET /api/alert?state=drowsy") != -1) {
    if (!alertActive) activateAlert();
  } 
  else if (req.indexOf("GET /api/alert?state=normal") != -1) {
    if (alertActive) deactivateAlert();
  }
}

void loop() {
  WiFiClient client = server.available();
  if (client) {
    client.setTimeout(100);
    String request = client.readStringUntil('\n');
    handleRequest(request);

    client.println("HTTP/1.1 200 OK");
    client.println("Content-Type: text/plain");
    client.println("Connection: close");
    client.println();
    client.println("OK");
    client.stop();
  }
}
