#include <Arduino.h>

void setup() {
  Serial.begin(115200);
}

void loop() {
  int val = analogRead(34); // Use GPIO 34
  Serial.println(val);      // Should be 0 when open, ~4095 when pressed
  Serial.println("\n");
  delay(100);
}