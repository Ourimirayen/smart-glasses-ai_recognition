/*
 * Smart Glasses for Deaf and Non-Speaking People
 * Wokwi simulation - ESP32 prototype
 *
 * Simulated behavior (explicitly not real AI / real speech):
 *  - Sign classes BONJOUR, MERCI, AIDE, INCONNU are selected with NEXT.
 *  - OK processes the selected class: phrase shown on OLED,
 *    blue LED on, buzzer emits 3 indicative bips (no speech).
 *  - Mode AUDIO > TEXTE: NEXT cycles predefined phrases, OK displays
 *    the selected phrase and turns the green LED on.
 *  - SOS has priority over all modes: OLED message, red LED, 3 bips.
 *
 * Serial log uses millis()-relative timestamps.
 */

#include <Wire.h>
#include <Adafruit_GFX.h>
#include <Adafruit_SSD1306.h>

// ================= CONFIGURATION =================
#define SCREEN_WIDTH 128
#define SCREEN_HEIGHT 64
#define OLED_ADDRESS 0x3C

#define GPIO_MODE 18
#define GPIO_NEXT 19
#define GPIO_OK 23
#define GPIO_SOS 25
#define GPIO_BUZZER 26
#define GPIO_GREEN_LED 27
#define GPIO_BLUE_LED 32
#define GPIO_RED_LED 33

#define DEBOUNCE_MS 50
#define BUZZ_ON_MS 200
#define BUZZ_GAP_MS 250
#define BUZZ_COUNT 3

// ================= OLED =================
Adafruit_SSD1306 display(SCREEN_WIDTH, SCREEN_HEIGHT, &Wire, -1);

// ================= ENUMS =================
typedef enum { MODE_AUDIO, MODE_GESTE } OperatingMode;
typedef enum { SIGN_BONJOUR, SIGN_MERCI, SIGN_AIDE, SIGN_INCONNU, SIGN_COUNT } SignClass;

// ================= SIGN SIMULATOR (static classes) =================
struct SignEntry {
  const char* className;
  const char* phrase;
  bool recognized;
};

static const SignEntry signTable[SIGN_COUNT] = {
  {"BONJOUR", "Bonjour, comment allez-vous ?", true},
  {"MERCI", "Merci beaucoup.", true},
  {"AIDE", "J'ai besoin d'aide, s'il vous plaît.", true},
  {"INCONNU", "Signe non reconnu.", false}
};

// ================= AUDIO SIMULATOR (predefined phrases) =================
static const char* audioPhrases[] = {
  "Bonjour, comment allez-vous ?",
  "Merci beaucoup.",
  "J'ai besoin d'aide, s'il vous plaît.",
  "Le serveur fonctionne."
};
#define AUDIO_PHRASE_COUNT (sizeof(audioPhrases) / sizeof(audioPhrases[0]))

// ================= GLOBAL STATE =================
static OperatingMode currentMode = MODE_GESTE;
static SignClass currentSign = SIGN_BONJOUR;
static int signIndex = 0;
static int audioIdx = 0;
static bool sosActive = false;
static unsigned long modeStartTime = 0;
static String customPhrase; // set by "voice:..." command

static String serialBuffer;

// ================= BUTTON EDGE DETECTION =================
static bool buttonDown[4] = {false, false, false, false};
static unsigned long lastDebounce[4] = {0, 0, 0, 0};

// ================= BUZZER SCHEDULER =================
#define MAX_BUZZ_SLOTS 8
typedef struct { unsigned long start; unsigned long end; int freq; } BuzzSlot;
static BuzzSlot buzzSlots[MAX_BUZZ_SLOTS];
static int buzzCount = 0;

// ================= FUNCTION PROTOTYPES =================
void logEvent(const char* tag, const char* msg);
void displayUpdate();
void displayStartupScreen();
void displayAudioPhrase(const char* phrase);
void displaySignInfo(SignClass sign);
void displayInconnu();
void displaySos();
void handleModeButton();
void handleNextButton();
void handleOkButton();
void handleSosButton();
void buzzSeq(int freq, int count, int onMs, int gapMs);
void updateBuzzer();
void updateLEDsState();
void handleSerialCommand(const String& cmd);
void handleSerialInput();

// ================= LOGGING =================
void logEvent(const char* tag, const char* msg) {
  unsigned long now = millis();
  Serial.print('[');
  Serial.print(now - modeStartTime);
  Serial.print(" ms] [");
  Serial.print(tag);
  Serial.print("] ");
  Serial.println(msg);
}

// ================= BUTTON HANDLERS =================
void handleModeButton() {
  currentMode = (currentMode == MODE_AUDIO) ? MODE_GESTE : MODE_AUDIO;
  modeStartTime = millis();
  logEvent("MODE", currentMode == MODE_AUDIO ? "MODE: AUDIO > TEXTE" : "MODE: GESTE > VOIX");
  displayUpdate();
}

void handleNextButton() {
  if (currentMode == MODE_AUDIO) {
    audioIdx = (audioIdx + 1) % AUDIO_PHRASE_COUNT;
    logEvent("SCENARIO", "AUDIO > TEXTE");
  } else {
    signIndex = (signIndex + 1) % SIGN_COUNT;
    currentSign = (SignClass)signIndex;
    logEvent("SCENARIO", signTable[currentSign].className);
  }
  displayUpdate();
}

void handleOkButton() {
  if (currentMode == MODE_AUDIO) {
    const char* phrase = customPhrase.length() > 0 ? customPhrase.c_str() : audioPhrases[audioIdx];
    logEvent("AUDIO", phrase);
    displayAudioPhrase(phrase);
  } else {
    if (currentSign == SIGN_INCONNU) {
      logEvent("INCONNU", "Geste non reconnu. Pouvez-vous repeter?");
      displayInconnu();
    } else {
      logEvent("CLASS", signTable[currentSign].className);
      logEvent("TTS SIMULE", signTable[currentSign].className);
      displaySignInfo(currentSign);
      // Simulated speech output: blue LED + 3 indicative bips
      digitalWrite(GPIO_BLUE_LED, HIGH);
      buzzSeq(800, BUZZ_COUNT, BUZZ_ON_MS, BUZZ_GAP_MS);
    }
  }
}

void handleSosButton() {
  if (sosActive) return;
  sosActive = true;
  logEvent("SOS", "ALERTE - J'ai besoin d'aide!");
  displaySos();
  digitalWrite(GPIO_RED_LED, HIGH);
  buzzSeq(800, BUZZ_COUNT, BUZZ_ON_MS, BUZZ_GAP_MS);
}

// ================= BUZZER SCHEDULER (non-blocking) =================
void buzzSeq(int freq, int count, int onMs, int gapMs) {
  unsigned long start = millis();
  for (int i = 0; i < count && buzzCount < MAX_BUZZ_SLOTS; i++) {
    buzzSlots[buzzCount].start = start + i * (onMs + gapMs);
    buzzSlots[buzzCount].end = start + i * (onMs + gapMs) + onMs;
    buzzSlots[buzzCount].freq = freq;
    buzzCount++;
  }
}

void updateBuzzer() {
  unsigned long now = millis();
  for (int i = 0; i < buzzCount; i++) {
    if (now < buzzSlots[i].start) continue;
    if (now >= buzzSlots[i].end) continue;
    tone(GPIO_BUZZER, buzzSlots[i].freq);
  }
}

// ================= LED STATE =================
void updateLEDsState() {
  if (sosActive) {
    digitalWrite(GPIO_RED_LED, HIGH);
    digitalWrite(GPIO_GREEN_LED, LOW);
    digitalWrite(GPIO_BLUE_LED, LOW);
  } else if (currentMode == MODE_GESTE) {
    digitalWrite(GPIO_BLUE_LED, HIGH);
    digitalWrite(GPIO_GREEN_LED, LOW);
    digitalWrite(GPIO_RED_LED, LOW);
  } else {
    digitalWrite(GPIO_GREEN_LED, HIGH);
    digitalWrite(GPIO_BLUE_LED, LOW);
    digitalWrite(GPIO_RED_LED, LOW);
  }
}

// ================= DISPLAY FUNCTIONS =================
void displayUpdate() {
  display.clearDisplay();
  display.setTextSize(1);
  display.setTextColor(WHITE);
  display.setCursor(0, 0);
  display.println("SMART GLASSES DEMO");
  display.println("------------------");
  display.print("Mode: ");
  if (currentMode == MODE_AUDIO) display.println("AUDIO > TEXTE");
  else display.println("GESTE > VOIX");
  display.print("Scenario: ");
  if (currentMode == MODE_AUDIO) {
    if (customPhrase.length() > 0) {
      display.print("voice: ");
      display.println(customPhrase.c_str());
    } else {
      display.print(audioPhrases[audioIdx]);
      display.println("");
    }
  } else {
    display.print(signTable[currentSign].className);
    display.print("  ->  ");
    display.println(signTable[currentSign].phrase);
  }
  display.display();
}

void displayStartupScreen() {
  display.clearDisplay();
  display.setTextSize(2);
  display.setTextColor(WHITE);
  display.setCursor(15, 15);
  display.println("SMART");
  display.setCursor(15, 40);
  display.println("GLASSES");
  display.display();
  delay(1500);

  display.clearDisplay();
  display.setTextSize(1);
  display.setTextColor(WHITE);
  display.setCursor(0, 0);
  display.println("Initialisation terminee");
  display.println("Mode actuel: GESTE > VOIX");
  display.display();
  delay(1000);
}

void displayAudioPhrase(const char* phrase) {
  display.clearDisplay();
  display.setTextSize(1);
  display.setTextColor(WHITE);
  display.setCursor(0, 0);
  display.println("SMART GLASSES DEMO");
  display.println("------------------");
  display.println("Mode: AUDIO > TEXTE");
  display.setCursor(0, 30);
  display.print("Phrase: ");
  display.println(phrase);
  display.println("Green LED: text output active");
  display.display();
  digitalWrite(GPIO_GREEN_LED, HIGH);
  delay(500);
  digitalWrite(GPIO_GREEN_LED, LOW);
}

void displaySignInfo(SignClass sign) {
  display.clearDisplay();
  display.setTextSize(1);
  display.setTextColor(WHITE);
  display.setCursor(0, 0);
  display.println("SMART GLASSES DEMO");
  display.println("------------------");
  display.print("Mode: GESTE > VOIX");
  display.setCursor(0, 25);
  display.print("Class: ");
  display.println(signTable[sign].className);
  display.setCursor(0, 32);
  display.print("Phrase: ");
  display.println(signTable[sign].phrase);
  display.setCursor(0, 45);
  display.println("TTS: bips indicatifs");
  display.display();
}

void displayInconnu() {
  display.clearDisplay();
  display.setTextSize(1);
  display.setTextColor(WHITE);
  display.setCursor(0, 0);
  display.println("SMART GLASSES DEMO");
  display.println("------------------");
  display.println("Mode: GESTE > VOIX");
  display.setCursor(0, 25);
  display.println("Class: INCONNU");
  display.setCursor(0, 32);
  display.println("Phrase: Signe non reconnu.");
  display.setCursor(0, 45);
  display.println("Repetez le signe");
  display.display();
}

void displaySos() {
  display.clearDisplay();
  display.setTextSize(1);
  display.setTextColor(WHITE);
  display.setCursor(0, 0);
  display.println("SMART GLASSES DEMO");
  display.println("------------------");
  display.setCursor(0, 20);
  display.println("!! ALERTE SOS !!");
  display.setCursor(0, 32);
  display.println("J'ai besoin d'aide !");
  display.setCursor(0, 45);
  display.println("SOS prioritaire");
  display.display();
}

// ================= SERIAL HANDLING =================
void handleSerialInput() {
  if (Serial.available()) {
    char c = Serial.read();
    serialBuffer += c;
    if (c == '\n' || c == '\r') {
      String cmd = serialBuffer;
      serialBuffer = "";
      handleSerialCommand(cmd);
    }
  }
}

void handleSerialCommand(const String& cmd) {
  cmd.trim();
  if (cmd == "mode audio") {
    currentMode = MODE_AUDIO;
    modeStartTime = millis();
    logEvent("MODE", "MODE: AUDIO > TEXTE");
    displayUpdate();
  } else if (cmd == "mode geste") {
    currentMode = MODE_GESTE;
    modeStartTime = millis();
    logEvent("MODE", "MODE: GESTE > VOIX");
    displayUpdate();
  } else if (cmd.startsWith("voice:")) {
    customPhrase = cmd.substring(6);
    logEvent("VOICE", customPhrase);
    displayUpdate();
  } else if (cmd == "next") {
    handleNextButton();
  } else if (cmd == "ok") {
    handleOkButton();
  } else if (cmd == "sos") {
    handleSosButton();
  } else if (cmd == "help") {
    Serial.println("Commands: mode audio, mode geste, voice:<phrase>, next, ok, sos");
  }
}

// ================= SETUP =================
void setup() {
  Serial.begin(115200);
  while (!Serial) { delay(10); }

  pinMode(GPIO_MODE, INPUT_PULLUP);
  pinMode(GPIO_NEXT, INPUT_PULLUP);
  pinMode(GPIO_OK, INPUT_PULLUP);
  pinMode(GPIO_SOS, INPUT_PULLUP);
  pinMode(GPIO_BUZZER, OUTPUT);
  pinMode(GPIO_GREEN_LED, OUTPUT);
  pinMode(GPIO_BLUE_LED, OUTPUT);
  pinMode(GPIO_RED_LED, OUTPUT);

  digitalWrite(GPIO_BUZZER, LOW);
  digitalWrite(GPIO_GREEN_LED, LOW);
  digitalWrite(GPIO_BLUE_LED, LOW);
  digitalWrite(GPIO_RED_LED, LOW);

  Wire.begin(21, 22); // SDA=21, SCL=22
  if (!display.begin(SSD1306_SWITCHCAPVCC, OLED_ADDRESS)) {
    Serial.println("[ERROR] SSD1306 init failed");
    for (;;) {}
  }

  logEvent("SYSTEM", "SMART GLASSES DEMO - Wokwi Simulation");
  displayStartupScreen();
  displayUpdate();
}

// ================= MAIN LOOP =================
void loop() {
  unsigned long now = millis();

  // ---- Button edge detection with debounce ----
  bool modePressed = false, nextPressed = false, okPressed = false, sosPressed = false;

  if (digitalRead(GPIO_MODE) == LOW && !buttonDown[0] && now - lastDebounce[0] > DEBOUNCE_MS) {
    buttonDown[0] = true;
    lastDebounce[0] = now;
    modePressed = true;
  }
  if (digitalRead(GPIO_MODE) != LOW) buttonDown[0] = false;

  if (digitalRead(GPIO_NEXT) == LOW && !buttonDown[1] && now - lastDebounce[1] > DEBOUNCE_MS) {
    buttonDown[1] = true;
    lastDebounce[1] = now;
    nextPressed = true;
  }
  if (digitalRead(GPIO_NEXT) != LOW) buttonDown[1] = false;

  if (digitalRead(GPIO_OK) == LOW && !buttonDown[2] && now - lastDebounce[2] > DEBOUNCE_MS) {
    buttonDown[2] = true;
    lastDebounce[2] = now;
    okPressed = true;
  }
  if (digitalRead(GPIO_OK) != LOW) buttonDown[2] = false;

  if (digitalRead(GPIO_SOS) == LOW && !buttonDown[3] && now - lastDebounce[3] > DEBOUNCE_MS) {
    buttonDown[3] = true;
    lastDebounce[3] = now;
    sosPressed = true;
  }
  if (digitalRead(GPIO_SOS) != LOW) buttonDown[3] = false;

  // SOS has priority: ignore all other inputs while active
  if (sosActive) {
    updateBuzzer();
    updateLEDsState();
    return;
  }

  if (modePressed) handleModeButton();
  if (nextPressed) handleNextButton();
  if (okPressed) handleOkButton();
  if (sosPressed) handleSosButton();

  // Serial input
  handleSerialInput();

  // Output updates
  updateBuzzer();
  updateLEDsState();

  // Periodic display refresh
  static unsigned long lastDisplayUpdate = 0;
  if (now - lastDisplayUpdate > 500) {
    lastDisplayUpdate = now;
    displayUpdate();
  }
}