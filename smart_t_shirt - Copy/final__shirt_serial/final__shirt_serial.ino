#include "DHT.h"
#include <Wire.h>
#include <MPU6050.h>
#include <math.h>

// ------------------ ECG ------------------
const int ECG_PIN = 34; // ADC pin for ECG

// ------------------ DHT11 ------------------
#define DHTPIN 4
#define DHTTYPE DHT11
DHT dht(DHTPIN, DHTTYPE);

// ------------------ MPU6050 ------------------
MPU6050 mpu;

// ------------------ Pulse Sensor ------------------
const int PULSE_PIN = 35;  // ADC pin for Pulse Sensor
int pulseThreshold = 520;
unsigned long lastBeat = 0;
int BPM = 0;
bool beatDetected = false;

// ------------------ Timing ------------------
unsigned long startTime;
const unsigned long duration = 600000; // 10 minutes
const unsigned long INTERVAL = 10000;  // every 10s
unsigned long lastUpdate = 0;

void setup() {
  Serial.begin(115200);
  delay(2000);

  Serial.println("\n==============================");
  Serial.println("👕 Smart T-shirt - Multi Sensor Monitoring");
  Serial.println("==============================");

  // Init DHT11
  dht.begin();
  Serial.println("✅ DHT11 Initialized");

  // Init MPU6050
  Wire.begin(21, 22);
  mpu.initialize();
  if (mpu.testConnection()) {
    Serial.println("✅ MPU6050 connected");
    // Ensure correct scale
    mpu.setFullScaleAccelRange(MPU6050_ACCEL_FS_2);
    mpu.setFullScaleGyroRange(MPU6050_GYRO_FS_250);
  } else {
    Serial.println("⚠️ MPU6050 connection failed!");
    while (1);
  }

  Serial.println("✅ System Ready\n");
  startTime = millis();
}

void loop() {
  unsigned long ts = millis();
  int ecg_raw = analogRead(ECG_PIN);

  // Pulse Sensor BPM
  int pulseValue = analogRead(PULSE_PIN);
  if (pulseValue > pulseThreshold && !beatDetected) {
    beatDetected = true;
    unsigned long now = millis();
    unsigned long delta = now - lastBeat;
    lastBeat = now;
    if (delta > 300 && delta < 2000) {
      BPM = 60000 / delta;
    }
  }
  if (pulseValue < pulseThreshold) {
    beatDetected = false;
  }

  // Periodic Logging
  if (ts - lastUpdate >= INTERVAL && ts - startTime < duration) {
    lastUpdate = ts;

    float temperature = dht.readTemperature();
    float humidity = dht.readHumidity();

    // Anxiety check
    String anxiety = "Normal";
    if (BPM > 100 && temperature > 37.5) anxiety = "High Anxiety";

    // MPU6050
    int16_t ax, ay, az, gx, gy, gz;
    mpu.getMotion6(&ax, &ay, &az, &gx, &gy, &gz);

    float AccX = ax / 16384.0;
    float AccY = ay / 16384.0;
    float AccZ = az / 16384.0;

    float pitch = atan2(AccY, sqrt(AccX * AccX + AccZ * AccZ)) * 180 / PI;
    float roll  = atan2(-AccX, AccZ) * 180 / PI;

    float accTotal = sqrt(AccX * AccX + AccY * AccY + AccZ * AccZ);

    String posture = "Unknown";
    if (abs(pitch) < 15 && abs(roll) < 15) posture = "Standing";
    else if (pitch > 30 && abs(roll) < 20) posture = "Sitting";
    else if (pitch > 20 && abs(roll) < 20) posture = "Leaning Forward";
    else if (pitch < -20 && abs(roll) < 20) posture = "Leaning Backward";
    else if (roll > 20) posture = "Leaning Right";
    else if (roll < -20) posture = "Leaning Left";
    if (accTotal > 2.5) posture = "FALL DETECTED!";

    // Human-readable output only
    Serial.print("⏱️ Time: "); Serial.print((ts - startTime) / 1000); Serial.print(" s");
    Serial.print(" | ❤️ ECG: "); Serial.print(ecg_raw);
    Serial.print(" | 💓 Pulse BPM: "); if (BPM > 0) Serial.print(BPM); else Serial.print("...");
    if (!isnan(temperature) && !isnan(humidity)) {
      Serial.print(" | 🌡️ Temp: "); Serial.print(temperature);
      Serial.print(" °C | 💧 Humidity: "); Serial.print(humidity); Serial.print(" %");
    } else {
      Serial.print(" | ⚠️ DHT11 read error");
    }
    Serial.print(" | 📐 Pitch: "); Serial.print(pitch, 1);
    Serial.print("° | Posture: "); Serial.print(posture);
    Serial.print(" | 🧠 Anxiety: "); Serial.print(anxiety);
    Serial.println();
  }

  if (ts - startTime >= duration) {
    Serial.println("✅ Measurement finished (10 minutes).");
    while (1);
  }
}
