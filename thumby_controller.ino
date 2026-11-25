#include <Arduino.h>

// Joystick pins
const int X_PIN = A2;
const int Y_PIN = A3;
const int SW_PIN = A4;
const int DEADZONE = 120;
const bool INVERT_X = false;
const bool INVERT_Y = false;
const unsigned long JOY_INTERVAL_MS = 20;

int centerX = 512;
int centerY = 512;
unsigned long lastJoy = 0;

// LDR wiring: 5V -> LDR -> A0 -> 10k resistor -> GND
const int LDR_PIN = A0;
const int LED_PIN = LED_BUILTIN;
const float COVER_RATIO = 0.60;
const float RELEASE_RATIO = 0.75;
const unsigned long COVER_HOLD_MS = 50;
const unsigned long RELEASE_HOLD_MS = 80;
const unsigned long SAMPLE_MS = 5;
const int N = 8;
const bool DEBUG_RAW = false;

int samples[N];
int sIdx = 0;
long sSum = 0;
float baseline = 0;
bool covered = false;
unsigned long changeSince = 0;
unsigned long lastSample = 0;

// Clap sensor wiring: 5V -> VCC, GND -> GND, D2 -> DO
const int CLAP_PIN = 2;
const unsigned long CLAP_DEBOUNCE_MS = 180;
int lastClapState = LOW;
unsigned long lastClapTime = 0;

int direction(int reading, int center, bool invert) {
    int delta = reading - center;
    int dir = 0;
    if (delta < -DEADZONE) dir = -1;
    else if (delta > DEADZONE) dir = 1;
    return invert ? -dir : dir;
}

void joystickSetup() {
    pinMode(SW_PIN, INPUT_PULLUP);
    long sumX = 0;
    long sumY = 0;
    for (int i = 0; i < 32; i++) {
        sumX += analogRead(X_PIN);
        sumY += analogRead(Y_PIN);
        delay(10);
    }
    centerX = sumX / 32;
    centerY = sumY / 32;
}

void joystickUpdate() {
    unsigned long now = millis();
    if (now - lastJoy < JOY_INTERVAL_MS) return;
    lastJoy = now;

    int dx = direction(analogRead(X_PIN), centerX, INVERT_X);
    int dy = direction(analogRead(Y_PIN), centerY, INVERT_Y);

    Serial.print("JOY:");
    Serial.print(dx);
    Serial.print(",");
    Serial.println(dy);
}

void ldrSetup() {
    // Keep the sensor uncovered during calibration.
    pinMode(LED_PIN, OUTPUT);
    digitalWrite(LED_PIN, HIGH);
    long total = 0;
    for (int i = 0; i < 200; i++) {
        total += analogRead(LDR_PIN);
        delay(10);
    }
    baseline = total / 200.0;
    for (int i = 0; i < N; i++) samples[i] = (int)baseline;
    sSum = (long)baseline * N;
    digitalWrite(LED_PIN, LOW);
    Serial.print("CAL,");
    Serial.println(baseline);
    Serial.println("LDR:0");
}

void ldrUpdate() {
    unsigned long now = millis();
    if (now - lastSample < SAMPLE_MS) return;
    lastSample = now;

    sSum -= samples[sIdx];
    samples[sIdx] = analogRead(LDR_PIN);
    sSum += samples[sIdx];
    sIdx = (sIdx + 1) % N;
    int v = sSum / N;

    bool wantsChange = covered
        ? (v > baseline * RELEASE_RATIO)
        : (v < baseline * COVER_RATIO);

    if (wantsChange) {
        if (changeSince == 0) changeSince = now;
        if (now - changeSince >= (covered ? RELEASE_HOLD_MS : COVER_HOLD_MS)) {
            covered = !covered;
            changeSince = 0;
            digitalWrite(LED_PIN, covered ? HIGH : LOW);
            Serial.println(covered ? "LDR:1" : "LDR:0");
        }
    } else {
        changeSince = 0;
        if (!covered && v > baseline * RELEASE_RATIO) {
            baseline = baseline * 0.9998 + v * 0.0002;
        }
    }

    if (DEBUG_RAW) {
        Serial.print("RAW,");
        Serial.print(v);
        Serial.print(",");
        Serial.println(baseline);
    }
}

void clapSetup() {
    pinMode(CLAP_PIN, INPUT);
    lastClapState = digitalRead(CLAP_PIN);
}

void clapUpdate() {
    int state = digitalRead(CLAP_PIN);
    unsigned long now = millis();

    if (state == HIGH && lastClapState == LOW) {
        if (now - lastClapTime >= CLAP_DEBOUNCE_MS) {
            lastClapTime = now;
            Serial.println("CLAP");
        }
    }
    lastClapState = state;
}

void setup() {
    Serial.begin(115200);
    joystickSetup();
    ldrSetup();
    clapSetup();
}

void loop() {
    ldrUpdate();
    joystickUpdate();
    clapUpdate();
}
