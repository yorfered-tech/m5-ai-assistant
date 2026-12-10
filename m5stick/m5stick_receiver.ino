/*
  M5StickC PLUS2 — приём учебного объяснения с локального сервера.
  Установи библиотеки M5Unified и ArduinoJson через Library Manager.
  Заполни Wi-Fi, адрес компьютера и DEVICE_TOKEN.
  Сервер должен быть запущен на компьютере в той же Wi-Fi сети.
*/
#include <M5Unified.h>
#include <WiFi.h>
#include <HTTPClient.h>
#include <ArduinoJson.h>

const char* WIFI_NAME = "YOUR_WIFI_NAME";
const char* WIFI_PASSWORD = "YOUR_WIFI_PASSWORD";
const char* SERVER = "http://192.168.1.100:5000/device/next";
const char* DEVICE_TOKEN = "change-this-token";

String answerText = "Подключаюсь...";
int scrollOffset = 0;
unsigned long lastFetch = 0;

void fetchAnswer() {
  if (WiFi.status() != WL_CONNECTED) return;
  HTTPClient http;
  http.begin(SERVER);
  http.addHeader("X-Device-Token", DEVICE_TOKEN);
  int code = http.GET();
  if (code == 200) {
    DynamicJsonDocument doc(16000);
    DeserializationError err = deserializeJson(doc, http.getString());
    if (!err) {
      String nextText = doc["text"] | "";
      if (nextText.length() && nextText != answerText) {
        answerText = nextText;
        scrollOffset = 0;
      }
    }
  }
  http.end();
}

void drawScreen() {
  M5.Display.fillScreen(BLACK);
  M5.Display.setTextColor(WHITE, BLACK);
  M5.Display.setTextSize(1);
  M5.Display.setCursor(4, 4);
  M5.Display.println("M5 AI STUDY");
  M5.Display.drawFastHLine(4, 17, 127, DARKGREY);
  M5.Display.setCursor(4, 23);
  // Простая построчная прокрутка. Кириллица зависит от шрифта дисплея.
  M5.Display.println(answerText.substring(scrollOffset, min((int)answerText.length(), scrollOffset + 150)));
  M5.Display.setCursor(4, 215);
  M5.Display.setTextColor(YELLOW, BLACK);
  M5.Display.println("A: вверх  B: вниз");
}

void setup() {
  auto cfg = M5.config();
  M5.begin(cfg);
  M5.Display.setRotation(1);
  WiFi.begin(WIFI_NAME, WIFI_PASSWORD);
  M5.Display.fillScreen(BLACK);
  M5.Display.setCursor(4, 4);
  M5.Display.println("Connecting Wi-Fi...");
  while (WiFi.status() != WL_CONNECTED) delay(300);
  answerText = "Wi-Fi connected. Waiting for website...";
  fetchAnswer();
  drawScreen();
}

void loop() {
  M5.update();
  if (M5.BtnA.wasPressed()) scrollOffset = max(0, scrollOffset - 40);
  if (M5.BtnB.wasPressed()) scrollOffset = min(max(0, (int)answerText.length() - 150), scrollOffset + 40);
  if (millis() - lastFetch > 3000) {
    lastFetch = millis();
    fetchAnswer();
  }
  drawScreen();
  delay(120);
}
