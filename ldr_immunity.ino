// IMMUNITY Wiring: 5V -> LDR -> A0 -> 10k -> GND
const int LDR_PIN = A0;
const int LED_PIN = LED_BUILTIN;          // Arduino LED lights up while covered for visual feedback
const float COVER_RATIO = 0.60;           // covered = below 60% of room light
const float RELEASE_RATIO = 0.75;         // uncovered = above 75%
const unsigned long COVER_HOLD_MS = 50;   // must stay dark this long to count
const unsigned long RELEASE_HOLD_MS = 80; // must stay light this long
const unsigned long SAMPLE_MS = 5;
const int N = 8;                          // moving-average window (~40 ms)
const bool DEBUG_RAW = false;             // true = print readings for calibration

int samples[N];
int sIdx = 0;
long sSum = 0;
float baseline = 0;
bool covered = false;
unsigned long changeSince = 0;
unsigned long lastSample = 0;

void ldrSetup() {                         // LED on = keep the sensor UNCOVERED (~2 s)
  pinMode(LED_PIN, OUTPUT);
  digitalWrite(LED_PIN, HIGH);
  long total = 0;
  for (int i = 0; i < 200; i++) { total += analogRead(LDR_PIN); delay(10); }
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

  bool wantsChange = covered ? (v > baseline * RELEASE_RATIO) : (v < baseline * COVER_RATIO);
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
    if (!covered && v > baseline * RELEASE_RATIO) baseline = baseline * 0.9998 + v * 0.0002;
  }

  if (DEBUG_RAW) {
    Serial.print("RAW,"); Serial.print(v); Serial.print(","); Serial.println(baseline);
  }
}

void setup() {
  Serial.begin(115200);
  ldrSetup();
}

void loop() {
  ldrUpdate();
}
