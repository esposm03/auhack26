#include <WiFi.h>            // For Uno R4 WiFi
#include <PubSubClient.h>

// WiFi credentials
const char* SSID = "nodeRED_net";
const char* PASSWORD = "admin123";

// MQTT Broker
const char* MQTT_BROKER = "192.168.0.101";
const uint16_t MQTT_PORT = 1883;

// MQTT topic
const char* TOPIC_POT_STATE = "factory/robot/cmd";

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
      client.subscribe(TOPIC_POT_STATE);
      Serial.print("Subscribed to topic: ");
      Serial.println(TOPIC_POT_STATE);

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
  if (!client.connected()) connectMQTT();
  }

void loop() {
  
  client.loop();  // Will trigger 'callback()' if a message arrives
  client.publish(TOPIC_POT_STATE, "Testing!", false);


  // Serial.print("Received message: ");
  // Serial.println(lastCommand);

  // Process command
  if (lastCommand != "") {
    Serial.print("");
  }
}
