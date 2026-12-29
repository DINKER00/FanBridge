/* FanBridge XIAO RP2350 firmware v0.1.0
 * Arduino core: Earle Philhower Raspberry Pi Pico/RP2040/RP2350 core.
 * Library: Adafruit NeoPixel (for the onboard WS2812 RGB LED).
 * PWM output D0/GPIO26; tach input D1/GPIO27.
 * The tach signal is assumed to provide 2 pulses/revolution.
 */
#include <Arduino.h>
#include <Adafruit_NeoPixel.h>

static const uint8_t PWM_PIN = D0;
static const uint8_t TACH_PIN = D1;
static const uint8_t RGB_DATA_PIN = 22;
static const uint8_t RGB_POWER_PIN = 23;
static const uint32_t PWM_FREQ = 25000;
static const uint32_t SERIAL_BAUD = 115200;
static const uint32_t WATCHDOG_MS = 2500;
static const uint32_t RPM_REPORT_MS = 1000;
static const uint8_t PULSES_PER_REV = 2;

Adafruit_NeoPixel pixel(1, RGB_DATA_PIN, NEO_GRB + NEO_KHZ800);
volatile uint32_t tachPulses = 0;
uint32_t lastHeartbeat = 0, lastRpmReport = 0, lastBlink = 0;
uint8_t pwmPercent = 100;
bool installed = false, active = false, blinkOn = false;
String inputLine;

void tachISR() { tachPulses++; }
void setLed(uint8_t r, uint8_t g, uint8_t b) {
  pixel.setPixelColor(0, pixel.Color(r,g,b)); pixel.show();
}
void updateLed() {
  if (active) setLed(0,40,0);
  else if (installed) setLed(40,0,0);
  else if (millis()-lastBlink >= 500) {
    lastBlink=millis(); blinkOn=!blinkOn;
    if (blinkOn) setLed(40,0,0); else setLed(0,0,0);
  }
}
void applyPwm(uint8_t pct) {
  pwmPercent = constrain(pct,0,100);
  analogWrite(PWM_PIN, map(pwmPercent,0,100,0,255));
}
void reportDevice() {
  Serial.println("FANBRIDGE_DEVICE MODEL=XIAO_RP2350 PROTOCOL=1 FW=0.1.0");
}
void processLine(String s) {
  s.trim(); if (!s.length()) return;
  if (s == "FANBRIDGE? 1") { reportDevice(); return; }
  if (s == "INSTALLED") { installed=true; active=false; Serial.println("INSTALLED"); return; }
  if (s == "ACTIVE") { installed=true; active=true; lastHeartbeat=millis(); Serial.println("ACTIVE"); return; }
  if (s == "PING") { lastHeartbeat=millis(); Serial.println("PONG"); return; }
  if (s == "STOP") { active=false; applyPwm(100); Serial.println("STOPPED"); return; }
  if (s.startsWith("SET_PWM ")) {
    int v=s.substring(8).toInt();
    if (v<0 || v>100) { Serial.println("ERR PWM_RANGE"); return; }
    applyPwm((uint8_t)v); lastHeartbeat=millis(); Serial.println("OK"); return;
  }
  Serial.println("ERR UNKNOWN_COMMAND");
}
void setup() {
  pinMode(RGB_POWER_PIN,OUTPUT); digitalWrite(RGB_POWER_PIN,HIGH);
  pixel.begin(); setLed(0,0,0);
  pinMode(PWM_PIN,OUTPUT); analogWriteRange(255); analogWriteFreq(PWM_FREQ); applyPwm(100);
  pinMode(TACH_PIN,INPUT_PULLUP); attachInterrupt(digitalPinToInterrupt(TACH_PIN),tachISR,FALLING);
  Serial.begin(SERIAL_BAUD); inputLine.reserve(96); lastHeartbeat=millis();
}
void loop() {
  while (Serial.available()) {
    char c=(char)Serial.read();
    if (c=='\n') { processLine(inputLine); inputLine=""; }
    else if (c!='\r' && inputLine.length()<120) inputLine+=c;
    else if (inputLine.length()>=120) inputLine="";
  }
  if (active && millis()-lastHeartbeat>WATCHDOG_MS) { active=false; applyPwm(100); }
  if (millis()-lastRpmReport>=RPM_REPORT_MS) {
    lastRpmReport=millis(); noInterrupts(); uint32_t n=tachPulses; tachPulses=0; interrupts();
    uint32_t rpm=(n*60000UL)/(PULSES_PER_REV*RPM_REPORT_MS);
    Serial.print("RPM "); Serial.println(rpm);
  }
  updateLed();
}
