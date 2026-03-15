#include <Arduino.h>
#include <WiFi.h>            // For esp32 WiFi
#include <PubSubClient.h>

//avoid: 2?, 4, 5, 15?

//use 16, 17, 18, 19, 21, 22, 23, 25, 26, 27, 32, 33

// Pin definitions
#define LED_GREEN 4
#define LED_RED 16
#define LED_BLUE1 17
#define LED_BLUE2 18
#define LED_BLUE3 19
#define LED_BLUE4 21
#define LED_BLUE5 22
#define BUTTON1 26
#define BUTTON2 25
#define BUTTON3 27
#define BUTTON4 32
#define POT 33
#define BUZZER 23 //controller1: pin 13, controller2: pin 23

bool lockedin = false;

// Define the PWM properties
const int freq = 5000;
const int resolution = 8; // 0-255

// Assign each LED to a unique channel
const int channelBLUE1 = 0;
const int channelBLUE2 = 1;
const int channelBLUE3 = 2;
const int channelBLUE4 = 3;
const int channelBLUE5 = 4;
const int channelBUZZER = 5;

// Map found from https://forum.arduino.cc/t/brightness-luminance-map/144325
static byte lightPowerMap[256] = {
0,0,0,0,0,0,1,1,1,1,1,1,1,1,1,2,
2,2,2,2,2,2,2,2,3,3,3,3,3,3,3,3,
4,4,4,4,4,4,5,5,5,5,5,6,6,6,6,6,
7,7,7,7,8,8,8,8,9,9,9,10,10,10,10,11,
11,11,12,12,12,13,13,13,14,14,15,15,15,16,16,17,
17,17,18,18,19,19,20,20,21,21,22,22,23,23,24,24,
25,25,26,26,27,28,28,29,29,30,31,31,32,32,33,34,
34,35,36,37,37,38,39,39,40,41,42,43,43,44,45,46,
47,47,48,49,50,51,52,53,54,54,55,56,57,58,59,60,
61,62,63,64,65,66,67,68,70,71,72,73,74,75,76,77,
79,80,81,82,83,85,86,87,88,90,91,92,94,95,96,98,
99,100,102,103,105,106,108,109,110,112,113,115,116,118,120,121,
123,124,126,128,129,131,132,134,136,138,139,141,143,145,146,148,
150,152,154,155,157,159,161,163,165,167,169,171,173,175,177,179,
181,183,185,187,189,191,193,196,198,200,202,204,207,209,211,214,
216,218,220,223,225,228,230,232,235,237,240,242,245,247,250,252
};

int MAX_BRIGHT = 75;

void set_all_LED_BLUE_pwm(int brightness) {
    ledcWrite(channelBLUE1, brightness);  // Very dim
    ledcWrite(channelBLUE2, brightness);  
    ledcWrite(channelBLUE3, brightness); 
    ledcWrite(channelBLUE4, brightness); 
    ledcWrite(channelBLUE5, brightness); // Full brightness
}

// Turn off all blue LEDS
void set_all_LED_BLUE_low() {
    set_all_LED_BLUE_pwm(0);
}

void set_all_LED_RG_low() {
    digitalWrite(LED_GREEN, LOW);
    digitalWrite(LED_RED, LOW);
}

void set_all_LED_BLUE_high() {
    set_all_LED_BLUE_pwm(20);
}

void set_all_LED_RG_high() {
    digitalWrite(LED_GREEN, HIGH);
    digitalWrite(LED_RED, HIGH);
}

void sequential_flash(int speedMs) {
    int channels[] = {channelBLUE1, channelBLUE2, channelBLUE3, channelBLUE4, channelBLUE5};
    
    // 1. Sequentially turn them ON (Fade up)
    for (int i = 0; i < 5; i++) {
        ledcWrite(channels[i], lightPowerMap[MAX_BRIGHT]);
        delay(speedMs); // Control how fast the "chase" moves
    }

    delay(100); // Brief pause at full brightness
    // 2. Sequentially turn them OFF
    for (int i = 0; i < 5; i++) {
        ledcWrite(channels[i], 0);
        delay(speedMs);
    }
    set_all_LED_BLUE_pwm(lightPowerMap[map(50, 0, 100, 0, 255)]);
}

void sequential_flash_game_over(int speedMs) {
    int channels[] = {channelBLUE1, channelBLUE2, channelBLUE3, channelBLUE4, channelBLUE5};
    // Discordant, falling frequencies for a "Game Over" feel
    int notes[] = {1000, 750, 600, 300, 262}; // E5, C5, A4, F4, C4

    for (int j = 0; j < 3; j++) { // Fewer bounces, but higher impact
        for (int i = 0; i < 5; i++) {
            ledcWrite(channels[i], lightPowerMap[MAX_BRIGHT]);
            
            // Chirp effect: start at note, quickly drop 20Hz
            ledcWriteTone(channelBUZZER, notes[i]);
            digitalWrite(LED_GREEN, (i % 2 == 0) ? HIGH : LOW);
            digitalWrite(LED_RED,   (i % 2 == 0) ? LOW  : HIGH);
            
            delay(speedMs);
            ledcWriteTone(channelBUZZER, notes[i] - 20); // Slight "sour" bend
            ledcWrite(channels[i], 0);
        }

        for (int i = 3; i > 0; i--) {
            ledcWrite(channels[i], lightPowerMap[MAX_BRIGHT]);
            ledcWriteTone(channelBUZZER, notes[i]);
            
            digitalWrite(LED_GREEN, (i % 2 == 0) ? HIGH : LOW);
            digitalWrite(LED_RED,   (i % 2 == 0) ? LOW  : HIGH);
            
            delay(speedMs);
            ledcWrite(channels[i], 0);
        } 
    }
    ledcWriteTone(channelBUZZER, 0);
    set_all_LED_RG_low();
}

void playHappySound() {
  // A light, high-pitched "chirp-chirp"
  ledcWriteTone(channelBUZZER, 1500); // High pitch (F#6)
  digitalWrite(LED_GREEN, HIGH);
  delay(60);                          // Very short
  ledcWriteTone(channelBUZZER, 0);    
  digitalWrite(LED_GREEN, LOW);
  delay(30);                          
  ledcWriteTone(channelBUZZER, 2000); // Even higher (B6)
  digitalWrite(LED_GREEN, HIGH);
  delay(100);                         
  ledcWriteTone(channelBUZZER, 0);
  digitalWrite(LED_GREEN, LOW);    
}

void playSadSound() {
  for(int i = 0; i < 3; i++) {
    ledcWriteTone(channelBUZZER, 300); // Low drone
    digitalWrite(LED_RED, HIGH);
    delay(200);
    ledcWriteTone(channelBUZZER, 0);
    digitalWrite(LED_RED, LOW);
    delay(100);
  }
}

void playLockInSound() {
    ledcWriteTone(channelBUZZER, 880); 
    delay(100);
    ledcWriteTone(channelBUZZER, 1320); 
    delay(200);
    ledcWriteTone(channelBUZZER, 0); 
}

void playUSBInsertSound() {
    // --- "Dun dun" ---
    ledcWriteTone(channelBUZZER, 880);  // Note 1
    delay(100);                         // Increased from 50
    ledcWriteTone(channelBUZZER, 0);    // Silence
    delay(40);                          // Distinct gap
    
    ledcWriteTone(channelBUZZER, 880);  // Note 2
    delay(100);
    ledcWriteTone(channelBUZZER, 0);    
    delay(60);                          // Longer gap before the jump

    // --- "du du" ---
    ledcWriteTone(channelBUZZER, 1175); // Higher Note 3
    delay(100);
    ledcWriteTone(channelBUZZER, 0);
    delay(40);

    ledcWriteTone(channelBUZZER, 1175); // Higher Note 4
    delay(100);
    ledcWriteTone(channelBUZZER, 0);
    delay(60);

    // --- "Duh" ---
    ledcWriteTone(channelBUZZER, 1047); // Final Note 5
    delay(180);                         // Hold the final note longer
    
    ledcWriteTone(channelBUZZER, 0); 
}

volatile bool button1Pressed = false; // 'volatile' is a must for variables used in ISRs
volatile bool button2Pressed = false; // 'volatile' is a must for variables used in ISRs
volatile bool button3Pressed = false; // 'volatile' is a must for variables used in ISRs
volatile bool button4Pressed = false; // 'volatile' is a must for variables used in ISRs

// The Interrupt Service Routine (ISR)
void IRAM_ATTR handleButton1Press() {
  button1Pressed = true; 
}
void IRAM_ATTR handleButton2Press() {
  button2Pressed = true; 
}
void IRAM_ATTR handleButton3Press() {
  button3Pressed = true; 
}
void IRAM_ATTR handleButton4Press() {
  button4Pressed = true; 
}

int pot_value;

int read_pot() {
  int v = analogRead(POT);           // Read the raw value (0-4095)
  return map(v, 0, 4095, 0, 100);    // Map it to 0-100 and return it
}

void update_LEDS_slider(int percentage) {
    // LED 1 (0-20%)
    if (percentage >= 20) {
        ledcWrite(channelBLUE1, lightPowerMap[MAX_BRIGHT]);
    } else {
        int val = map(percentage, 0, 20, 0, MAX_BRIGHT);
        ledcWrite(channelBLUE1, lightPowerMap[constrain(val, 0, MAX_BRIGHT)]);
    }

    // LED 2 (20-40%)
    if (percentage >= 40) {
        ledcWrite(channelBLUE2, lightPowerMap[MAX_BRIGHT]);
    } else {
        int val = map(percentage, 20, 40, 0, MAX_BRIGHT);
        ledcWrite(channelBLUE2, lightPowerMap[constrain(val, 0, MAX_BRIGHT)]);
    }

    // LED 3 (40-60%)
    if (percentage >= 60) {
        ledcWrite(channelBLUE3, lightPowerMap[MAX_BRIGHT]);
    } else {
        int val = map(percentage, 40, 60, 0, MAX_BRIGHT);
        ledcWrite(channelBLUE3, lightPowerMap[constrain(val, 0, MAX_BRIGHT)]);
    }

    // LED 4 (60-80%)
    if (percentage >= 80) {
        ledcWrite(channelBLUE4, lightPowerMap[MAX_BRIGHT]);
    } else {
        int val = map(percentage, 60, 80, 0, MAX_BRIGHT);
        ledcWrite(channelBLUE4, lightPowerMap[constrain(val, 0, MAX_BRIGHT)]);
    }

    // LED 5 (80-100%)
    if (percentage >= 100) {
        ledcWrite(channelBLUE5, lightPowerMap[MAX_BRIGHT]);
    } else {
        int val = map(percentage, 80, 100, 0, MAX_BRIGHT);
        ledcWrite(channelBLUE5, lightPowerMap[constrain(val, 0, MAX_BRIGHT)]);
    }
}

// WiFi credentials
const char* SSID = "nodeRED_net";
const char* PASSWORD = "admin123";

// MQTT Broker
//const char* MQTT_BROKER = "192.168.0.101";
//const uint16_t MQTT_PORT = 1883;
const char* MQTT_BROKER = "192.168.0.105";
const uint16_t MQTT_PORT = 1883;

// MQTT topic
const char* TOPIC_SEND_BUTTON = "controllers/controller2/button";
const char* TOPIC_SEND_POT = "controllers/controller2/slider";
const char* TOPIC_SEND_JOIN = "controllers/controller2/join";
const char* TOPIC_RECIEVE = "display/controller2";
const char* HOSTNAME = "Player 2";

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
    if (client.connect(HOSTNAME)) {
      Serial.println("connected");
      client.publish(TOPIC_SEND_JOIN, "", false);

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

unsigned long lastSendTime = 0; 
const unsigned long interval = 500; // 500ms
int potValue;

void setup() {
  Serial.begin(115200);
  Serial1.begin(115200);
  client.setServer(MQTT_BROKER, MQTT_PORT);
  client.setCallback(callback);
  connectWiFi();
  if (!client.connected()) connectMQTT();
  
  // Configure and attach LED 1
  ledcSetup(channelBLUE1, freq, resolution);
  ledcAttachPin(LED_BLUE1, channelBLUE1);

  // Configure and attach LED 2
  ledcSetup(channelBLUE2, freq, resolution);
  ledcAttachPin(LED_BLUE2, channelBLUE2);

  // Configure and attach LED 3
  ledcSetup(channelBLUE3, freq, resolution);
  ledcAttachPin(LED_BLUE3, channelBLUE3);

  // Configure and attach LED 4
  ledcSetup(channelBLUE4, freq, resolution);
  ledcAttachPin(LED_BLUE4, channelBLUE4);

  // Configure and attach LED 5
  ledcSetup(channelBLUE5, freq, resolution);
  ledcAttachPin(LED_BLUE5, channelBLUE5);

  // Configure and attach buzzer 
  ledcSetup(channelBUZZER, 2000, 8);
  ledcAttachPin(BUZZER, channelBUZZER);

  pinMode(LED_GREEN, OUTPUT);
  pinMode(LED_RED, OUTPUT);

  Serial.begin(115200);

  pinMode(BUTTON1, INPUT_PULLUP);
  pinMode(BUTTON2, INPUT_PULLUP);
  pinMode(BUTTON3, INPUT_PULLUP);
  pinMode(BUTTON4, INPUT_PULLUP);

  digitalWrite(BUZZER, LOW);
  potValue = read_pot();
}

void loop() {
  client.loop();

  // Attach the interrupt to the pin
  // digitalPinToInterrupt converts the GPIO number to the internal interrupt ID
  attachInterrupt(digitalPinToInterrupt(BUTTON1), handleButton1Press, RISING);
  attachInterrupt(digitalPinToInterrupt(BUTTON2), handleButton2Press, FALLING);
  attachInterrupt(digitalPinToInterrupt(BUTTON3), handleButton3Press, FALLING);
  attachInterrupt(digitalPinToInterrupt(BUTTON4), handleButton4Press, RISING);

    potValue = read_pot();
  if (millis() - lastSendTime >= interval) {
    lastSendTime = millis(); // Update the timestamp

    // Convert int to string for MQTT publishing
    String payload = String(potValue);
    
    // Publish to your topic
    client.publish(TOPIC_SEND_POT, payload.c_str());
    
    Serial.print("Sent Pot Value: ");
    Serial.println(payload);
  }

  if (button1Pressed) {
    client.publish(TOPIC_SEND_BUTTON, "button1", false);
    button1Pressed = false;
  }

  if (button2Pressed) {
    client.publish(TOPIC_SEND_BUTTON, "button2", false);
    button2Pressed = false;
  }

  if (button3Pressed) {
    client.publish(TOPIC_SEND_BUTTON, "button3", false);
    button3Pressed = false;
  }

  if (button4Pressed) {
    client.publish(TOPIC_SEND_BUTTON, "button4", false);
    button4Pressed = false;
  }
  if (lastCommand != "") {
    // Turn all LEDS off
    if (lastCommand == "all_low") {
        set_all_LED_BLUE_low();
        set_all_LED_RG_low();
    // Turn all LEDS on
    } else if (lastCommand == "all_high") {
        set_all_LED_BLUE_high();
        set_all_LED_RG_high();
    // Test the buzzer once
    } else if (lastCommand == "alarm") {
        digitalWrite(BUZZER, HIGH);
        delay(200);
        digitalWrite(BUZZER, LOW);
    // Turn green light on
    } else if (lastCommand == "green_high") {
        digitalWrite(LED_RED, LOW);
        digitalWrite(LED_GREEN, HIGH);
    // Turn red light on
    } else if (lastCommand == "red_high") {
        digitalWrite(LED_GREEN, LOW);
        digitalWrite(LED_RED, HIGH);
    // Play happy sound
    } else if (lastCommand == "happy") {
        playHappySound();
    // Play sad sound
    } else if (lastCommand == "sad") {
        playSadSound();
    // Lockin the answer
    } else if (lastCommand == "lockin") {
        lockedin = true;
        playLockInSound();
        set_all_LED_BLUE_low();
        set_all_LED_RG_low();
        sequential_flash(100);
    // Correct answer
    } else if (lastCommand == "correct") {
        set_all_LED_BLUE_low();
        set_all_LED_RG_low();
        playHappySound();
        digitalWrite(LED_GREEN, HIGH);
    // Wrong answer
    } else if (lastCommand == "wrong") {
        set_all_LED_BLUE_low();
        set_all_LED_RG_low();
        playSadSound();
        digitalWrite(LED_RED, HIGH);
    // Set a new round
    } else if (lastCommand == "new_round") {
        set_all_LED_BLUE_low();
        set_all_LED_RG_low();
        playUSBInsertSound();
        sequential_flash(100);
        lockedin = false;
    } else if (lastCommand == "game_over") {
        lockedin = true;
        set_all_LED_BLUE_low();
        set_all_LED_RG_low();
        sequential_flash_game_over(200);
    }
  }
  lastCommand = "";
  if (!lockedin) {
    update_LEDS_slider(potValue);
  }
}