/*#include <Arduino.h>

// Based on your previous code
#define POT 33 

void setup() {
  // Initialize Serial communication at 115200 baud
  Serial.begin(115200);
  
  // Configure the potentiometer pin
  pinMode(POT, INPUT);
  
  Serial.println("Potentiometer Test Started");
  Serial.println("---------------------------");
}

void loop() {
  // 1. Read the raw ADC value
  // On ESP32, this is usually 0 to 4095
  int rawValue = analogRead(POT);
  
  // 2. Map the value to 0-100 (as per your original function)
  int mappedValue = map(rawValue, 0, 4095, 0, 100);
  
  // 3. Print the results to the Serial Monitor
  Serial.print("Raw Value: ");
  Serial.print(rawValue);
  Serial.print(" | Mapped (0-100): ");
  Serial.println(mappedValue);
  
  // Small delay so the Serial Monitor isn't a total blur
  delay(100);
}*/