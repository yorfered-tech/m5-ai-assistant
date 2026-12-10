/*
  M5 AI Study Assistant — M5StickC Plus2
  Libraries: M5Unified, ArduinoJson.
  Enter Wi-Fi and the private device token below before uploading.
*/
#include <M5Unified.h>
#include <WiFi.h>
#include <WiFiClientSecure.h>
#include <HTTPClient.h>
#include <ArduinoJson.h>

const char* WIFI_NAME = "YOUR_WIFI_NAME";
const char* WIFI_PASSWORD = "YOUR_WIFI_PASSWORD";
const char* SERVER_URL = "https://m5-ai-assistant.onrender.com/device/next";
const char* DEVICE_TOKEN = "PASTE_DEVICE_TOKEN_HERE";

WiFiClientSecure secureClient;
String answerText = "Connecting to Wi-Fi...";
String lastUpdated = "";
int page = 0;
unsigned long lastFetch = 0;
bool screenNeedsRedraw = true;

int utf8Offset(const String& value, int characterIndex) {
  int byteIndex = 0;
  int count = 0;
  while (byteIndex < value.length() && count < characterIndex) {
    uint8_t c = (uint8_t)value[byteIndex];
    if ((c & 0xC0) != 0x80) count++;
    byteIndex++;
  }
  return byteIndex;
}

String utf8Page(const String& value, int pageNumber, int charsPerPage) {
  int start = utf8Offset(value, pageNumber * charsPerPage);
  int end = utf8Offset(value, (pageNumber + 1) * charsPerPage);
  return value.substring(start, end);
}

int utf8Length(const String& value) {
  int count = 0;
  for (int i = 0; i < value.length(); i++) {
    if (((uint8_t)value[i] & 0xC0) != 0x80) count++;
  }
  return count;
}

void showMessage(const String& message) {
  answerText = message;
  page = 0;
  screenNeedsRedraw = true;
}

void fetchAnswer() {
  if (WiFi.status() != WL_CONNECTED) {
    WiFi.reconnect();
    return;
  }

  HTTPClient http;
  http.setTimeout(12000);
  if (!http.begin(secureClient, SERVER_URL)) {
    showMessage("Cannot open server connection.");
    return;
  }
  http.addHeader("X-Device-Token", DEVICE_TOKEN);
  int code = http.GET();

  if (code == HTTP_CODE_OK) {
    DynamicJsonDocument doc(16000);
    DeserializationError error = deserializeJson(doc, http.getString());
    if (!error) {
      String newText = doc["text"] | "Пока нет ответа.";
      String updated = doc["updated"].as<String>();
      if (updated != lastUpdated) {
        lastUpdated = updated;
        showMessage(newText);
      }
    } else {
      showMessage("Server response could not be read.");
    }
  } else if (code == 401) {
    showMessage("Device token is wrong. Check settings.");
  } else if (code > 0) {
    showMessage("Server error: " + String(code));
  } else {
    showMessage("No connection. Retrying...");
  }
  http.end();
}

void drawScreen() {
  M5.Display.fillScreen(TFT_BLACK);
  M5.Display.setTextColor(TFT_WHITE, TFT_BLACK);
  M5.Display.setTextSize(1);
  M5.Display.setCursor(5, 5);
  M5.Display.print("M5 AI  |  STUDY");
  M5.Display.drawFastHLine(5, 23, 230, TFT_DARKGREY);

  M5.Display.setCursor(5, 30);
  M5.Display.setTextWrap(true, true);
  M5.Display.print(utf8Page(answerText, page, 155));

  M5.Display.drawFastHLine(5, 116, 230, TFT_DARKGREY);
  M5.Display.setCursor(5, 121);
  M5.Display.setTextColor(TFT_YELLOW, TFT_BLACK);
  M5.Display.print("A: prev   B: next   ");
  M5.Display.print(String(page + 1));
  M5.Display.print("/");
  int pages = max(1, (utf8Length(answerText) + 154) / 155);
  M5.Display.print(String(pages));
  screenNeedsRedraw = false;
}

void setup() {
  auto config = M5.config();
  M5.begin(config);
  M5.Display.setRotation(1);
  M5.Display.setTextSize(1);
  M5.Display.fillScreen(TFT_BLACK);
  M5.Display.setCursor(5, 5);
  M5.Display.println("M5 AI Study Assistant");
  M5.Display.println("Connecting to Wi-Fi...");

  if (String(WIFI_NAME) == "YOUR_WIFI_NAME" ||
      String(DEVICE_TOKEN) == "PASTE_DEVICE_TOKEN_HERE") {
    showMessage("Set Wi-Fi name, Wi-Fi password and device token in the sketch, then upload again.");
    drawScreen();
    return;
  }

  WiFi.mode(WIFI_STA);
  WiFi.begin(WIFI_NAME, WIFI_PASSWORD);
  int attempts = 0;
  while (WiFi.status() != WL_CONNECTED && attempts < 50) {
    delay(300);
    attempts++;
  }

  if (WiFi.status() == WL_CONNECTED) {
    // HTTPS encryption is enabled. For a first setup this skips certificate
    // validation; use only your own trusted server and keep the device token private.
    secureClient.setInsecure();
    showMessage("Wi-Fi connected. Waiting for your question from the phone...");
    fetchAnswer();
  } else {
    showMessage("Wi-Fi connection failed. Check Wi-Fi settings.");
  }
  drawScreen();
}

void loop() {
  M5.update();

  if (M5.BtnA.wasPressed()) {
    if (page > 0) page--;
    screenNeedsRedraw = true;
  }
  if (M5.BtnB.wasPressed()) {
    int pages = max(1, (utf8Length(answerText) + 154) / 155);
    if (page < pages - 1) page++;
    screenNeedsRedraw = true;
  }

  if (millis() - lastFetch > 5000) {
    lastFetch = millis();
    fetchAnswer();
  }
  if (screenNeedsRedraw) drawScreen();
  delay(30);
}
