// MQ-6 (AO + DO) + LED alarm on D12

#include "driver/gpio.h"

#define GAS_AO_PIN 34   // D34 - AO
#define GAS_DO_PIN 35   // D35 - DO
#define LED_PIN    12   // D12

int gasThreshold = 100;   // AO er ei value er beshi hole LED jolbe

void setup() {
  Serial.begin(115200);
  delay(1000);

  pinMode(GAS_DO_PIN, INPUT);
  pinMode(LED_PIN, OUTPUT);
  gpio_set_drive_capability((gpio_num_t)LED_PIN, GPIO_DRIVE_CAP_0);
  digitalWrite(LED_PIN, LOW);

  Serial.println("MQ-6 test started");
}

void loop() {
  int gasValue = analogRead(GAS_AO_PIN);
  bool doDetected = (digitalRead(GAS_DO_PIN) == LOW);   // LOW = gas

  Serial.print("Gas: ");
  Serial.print(gasValue);
  Serial.print("  DO: ");
  Serial.print(doDetected ? "GAS" : "clean");
  Serial.print("  ");

  int bars = gasValue / 100;
  for (int i = 0; i < bars; i++) Serial.print("#");
  Serial.println();

  if (gasValue > gasThreshold || doDetected) {
    Serial.println("!! GAS DETECTED - LED ON 5 sec !!");
    digitalWrite(LED_PIN, HIGH);
    delay(5000);
    digitalWrite(LED_PIN, LOW);
  }

  delay(500);
}
