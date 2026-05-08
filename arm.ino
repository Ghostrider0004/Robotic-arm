/*
  5-DOF Robotic Arm Controller
  ESP32 + PCA9685 + Serial JSON Protocol

  Serial Protocol (USB CDC @ 115200 baud):
    Python sends:  {"joint": <channel>, "angle": <degrees>}
    ESP32 replies: {"ok": true,  "joint": <channel>, "angle": <degrees>}
                   {"ok": false, "error": "<reason>"}

    Python sends:  {"home": true}
    ESP32 replies: {"ok": true, "home": true}
*/

#include <Wire.h>
#include <Adafruit_PWMServoDriver.h>
#include <ArduinoJson.h>

// ─── PCA9685 Setup ───────────────────────────────────────────────────────────
Adafruit_PWMServoDriver pwm = Adafruit_PWMServoDriver(0x40); // default I2C addr

// Servo pulse range (adjust for your specific servos)
#define SERVO_FREQ     50     // 50Hz for standard servos
#define SERVO_MIN      150    // ~0 degrees
#define SERVO_MAX      600    // ~180 degrees

// Servo channel assignments on PCA9685
#define SERVO_BASE     0
#define SERVO_SHOULDER 1
#define SERVO_ELBOW    2
#define SERVO_WRIST    3
#define SERVO_GRIPPER  4     // ← NEW: gripper on channel 4

// Gripper angle limits — tune these to match your gripper geometry
// 0° = fully open, 90° = fully closed (adjust as needed)
#define GRIPPER_OPEN   0
#define GRIPPER_CLOSED 90

// Number of servo channels in use
#define NUM_SERVOS     5

// ─── State ───────────────────────────────────────────────────────────────────
int currentAngles[NUM_SERVOS] = {90, 90, 90, 90, GRIPPER_OPEN};  // current angles

// JSON document for serial communication
StaticJsonDocument<256> jsonDoc;

// ─── Helper: angle to PWM pulse ──────────────────────────────────────────────
uint16_t angleToPulse(int angle) {
  return map(angle, 0, 180, SERVO_MIN, SERVO_MAX);
}

// ─── Move a single servo ─────────────────────────────────────────────────────
void moveServo(uint8_t channel, int targetAngle) {
  targetAngle = constrain(targetAngle, 0, 180);
  uint16_t pulse = angleToPulse(targetAngle);
  
  Serial.print("[DEBUG moveServo] ch=");
  Serial.print(channel);
  Serial.print(" angle=");
  Serial.print(targetAngle);
  Serial.print(" pulse=");
  Serial.println(pulse);
  
  pwm.setPWM(channel, 0, pulse);
  currentAngles[channel] = targetAngle;
}

// ─── Serial JSON Command Handler ────────────────────────────────────────────

void handleSerialCommand() {
  if (!Serial.available()) return;

  String input = Serial.readStringUntil('\n');
  input.trim();

  if (input.length() == 0) return;

  Serial.print("[DEBUG] Received: ");
  Serial.println(input);

  DeserializationError error = deserializeJson(jsonDoc, input);
  
  if (error) {
    Serial.print("{\"ok\":false,\"error\":\"JSON parse error: ");
    Serial.print(error.c_str());
    Serial.println("\"}");
    return;
  }
  
  Serial.println("[DEBUG] JSON parsed OK");

  // Handle home command
  if (jsonDoc.containsKey("home") && jsonDoc["home"] == true) {
    for (int ch = 0; ch < NUM_SERVOS; ch++) {
      int homeAngle = (ch == SERVO_GRIPPER) ? GRIPPER_OPEN : 90;
      moveServo(ch, homeAngle);
      delay(100);
    }
    Serial.println("{\"ok\":true,\"home\":true}");
    return;
  }

  // Handle joint/angle command
  if (jsonDoc.containsKey("joint") && jsonDoc.containsKey("angle")) {
    int channel = jsonDoc["joint"];
    int angle   = jsonDoc["angle"];

    Serial.print("[DEBUG] Moving channel ");
    Serial.print(channel);
    Serial.print(" to ");
    Serial.print(angle);
    Serial.println("°");

    if (channel < 0 || channel >= NUM_SERVOS) {
      Serial.print("{\"ok\":false,\"error\":\"invalid channel ");
      Serial.print(channel);
      Serial.println("\"}");
      return;
    }

    if (angle < 0 || angle > 180) {
      Serial.print("{\"ok\":false,\"error\":\"angle out of range: ");
      Serial.print(angle);
      Serial.println("\"}");
      return;
    }

    moveServo(channel, angle);
    Serial.print("[DEBUG] Moved to ");
    Serial.println(currentAngles[channel]);
    
    // Echo back confirmation
    Serial.print("{\"ok\":true,\"joint\":");
    Serial.print(channel);
    Serial.print(",\"angle\":");
    Serial.print(currentAngles[channel]);
    Serial.println("}");
    return;
  }

  Serial.println("{\"ok\":false,\"error\":\"unknown command\"}");
}

// ─── Setup ───────────────────────────────────────────────────────────────────
void setup() {
  Serial.begin(115200);
  delay(500);  // Wait for serial to stabilize

  // Init PCA9685
  Wire.begin(21, 22);   // SDA=21, SCL=22 for ESP32
  Serial.println("[DEBUG] Wire initialized");
  
  if (!pwm.begin()) {
    Serial.println("[ERROR] PCA9685 not found at 0x40! Check I2C connections.");
  } else {
    Serial.println("[DEBUG] PCA9685 initialized");
  }
  
  pwm.setOscillatorFrequency(27000000);
  pwm.setPWMFreq(SERVO_FREQ);
  Serial.println("[DEBUG] PWM frequency set");
  delay(10);

  // Move all servos to home position
  Serial.println("Moving to home position...");
  for (int ch = 0; ch < NUM_SERVOS; ch++) {
    int homeAngle = (ch == SERVO_GRIPPER) ? GRIPPER_OPEN : 90;
    Serial.print("[DEBUG setup] Moving ch ");
    Serial.print(ch);
    Serial.print(" to ");
    Serial.println(homeAngle);
    moveServo(ch, homeAngle);
    delay(300);
  }

  // Signal ready to Python controller
  Serial.println("{\"ready\":true}");
  Serial.println("5-DOF Arm ready! Waiting for serial commands...");
}

// ─── Loop ────────────────────────────────────────────────────────────────────
void loop() {
  handleSerialCommand();
  delay(10);  // Small delay to prevent CPU saturation
}
