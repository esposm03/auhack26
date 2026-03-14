#include <Arduino.h>
#include <WiFi.h>            // For Uno R4 WiFi, nej lol
#include <PubSubClient.h>

// LEDS
const int LED1_PIN = 5;

void set_all_LED_low() {
    digitalWrite(LED1_PIN, LOW);
}

// BUTTONS
const int BUTTON_PIN = 4;
volatile bool buttonPressed = false; // 'volatile' is a must for variables used in ISRs

// The Interrupt Service Routine (ISR)
void IRAM_ATTR handleButtonPress() {
  buttonPressed = true; 
}

// WiFi credentials
const char* SSID = "nodeRED_net";
const char* PASSWORD = "admin123";

// MQTT Broker
const char* MQTT_BROKER = "192.168.0.101";
const uint16_t MQTT_PORT = 1883;

// MQTT topic
const char* TOPIC_SEND = "controller1";
const char* TOPIC_RECIEVE = "pc1";

// WiFi and MQTT clients
WiFiClient espClient;
PubSubClient client(espClient);

String lastCommand = "";

// Callback function for MQTT messages
void callback(char* topic, byte* payload, unsigned int length) {
  // Convert payload to string
  char message[length + 1];
  for (unsigned int i = 0; i < length; i++) {
    message[i] = (char)payload[i];
  }
  message[length] = '\0';

  lastCommand = String(message);  // Store globally
  Serial.print("Received command: ");
  Serial.println(lastCommand);
}

// Connect to WiFi
void connectWiFi() {
  Serial.print("Connecting to WiFi: ");
  Serial.println(SSID);

  WiFi.begin(SSID, PASSWORD);

  while (WiFi.status() != WL_CONNECTED) {
    delay(500);
    Serial.print(".");
  }

  Serial.println("\nWiFi connected!");
  Serial.print("IP address: ");
  Serial.println(WiFi.localIP());
}

// Connect/reconnect to MQTT broker
void connectMQTT() {
  while (!client.connected()) {
    Serial.print("Connecting to MQTT broker...");

    // Attempt to connect
    if (client.connect("UnoR4Client")) {
      Serial.println("connected");

      // Subscribe to topic
      client.subscribe(TOPIC_RECIEVE);
      Serial.print("Subscribed to topic: ");
      Serial.println(TOPIC_RECIEVE);

    } else {
      Serial.print("failed, rc=");
      Serial.print(client.state());
      Serial.println(", retrying in 2s");
      delay(2000);
    }
  }
}

void setup() {
  Serial.begin(115200);
  Serial1.begin(115200);
  client.setServer(MQTT_BROKER, MQTT_PORT);
  client.setCallback(callback);
  connectWiFi();
  if (!client.connected()) connectMQTT();

  // Initialize the pin with the internal pull-up resistor enabled
  pinMode(BUTTON_PIN, INPUT_PULLUP);
  pinMode(LED1_PIN, OUTPUT);

  // Attach the interrupt to the pin
  // digitalPinToInterrupt converts the GPIO number to the internal interrupt ID
  attachInterrupt(digitalPinToInterrupt(BUTTON_PIN), handleButtonPress, FALLING);
  }

void loop() {

  // Read the state: HIGH = Not pressed, LOW = Pressed
  int buttonState = digitalRead(BUTTON_PIN);

  delay(50); // Small delay to help with 'bouncing'
  
  client.loop();  // Will trigger 'callback()' if a message arrives
    if (buttonPressed) {
    client.publish(TOPIC_SEND, "Button pressed!", false);
    buttonPressed = false;
  }
  


  // Serial.print("Received message: ");
  // Serial.println(lastCommand);

    // Process command
    if (lastCommand != "") {
        if (lastCommand == "led1_HIGH") {
            set_all_LED_low();
            digitalWrite(LED1_PIN, HIGH);
            Serial.write("LED1 is HIGH!\n");
        } else if (lastCommand == "led_LOW") {
            set_all_LED_low();
            Serial.write("All LEDs set to LOW!\n");
        }
    }
lastCommand = "";
}