# Smart Glasses for Deaf and Non-Speaking People
## Wokwi ESP32 Simulation Prototype

### Overview
This project simulates a smart glasses prototype that recognizes hand signs 
and translates them into readable text. The simulation runs on Wokwi with 
an ESP32 DevKitC V4 and explicitly does not execute real AI models or real 
speech synthesis.

### Wokwi Project Files
- **sketch.ino** — Arduino sketch (main firmware)
- **diagram.json** — Wokwi circuit diagram
- **libraries.txt** — Required libraries

### Hardware Specification
The simulated hardware uses the following GPIO assignments (from the technical
documentation):

| Component | GPIO | Function |
|-----------|:---:|----------|
| **OLED SDA** | 21 | I²C data line |
| **OLED SCL** | 22 | I²C clock line |
| **Button MODE** | 18 | Change operating mode |
| **Button NEXT** | 19 | Select next scenario / sign |
| **Button OK** | 23 | Confirm selection / process |
| **Button SOS** | 25 | Emergency alert |
| **Buzzer** | 26 | Inductive sound output |
| **Green LED** | 27 | Text output indicator |
| **Blue LED** | 32 | Simulated speech output indicator |
| **Red LED** | 33 | SOS emergency alert |

All buttons use `INPUT_PULLUP` and are connected to GND.
All LEDs have a 220Ω series resistor.

### Operating Modes
The system has two primary modes:

1. **AUDIO > TEXTE** (secondary demonstration):
   - Press `NEXT` to cycle through predefined phrases
   - Press `OK` to display the selected phrase on the OLED
   - The green LED indicates text output is active
   - Serial Monitor: `mode audio` or `voice:<your phrase>`

2. **GESTE > VOIX** (central function):
   - Press `NEXT` to cycle through simulated sign classes: BONJOUR, MERCI, AIDE, INCONNU
   - Press `OK` to process the selected sign:
     - **BONJOUR**: Displays "Bonjour, comment allez-vous ?", 3 indicative bips (blue LED)
     - **MERCI**: Displays "Merci beaucoup.", 3 indicative bips
     - **AIDE**: Displays "J'ai besoin d'aide, s'il vous plaît.", 3 indicative bips
     - **INCONNU**: Displays "Signe non reconnu. Pouvez-vous repeter ?" (case for unknown)
   - Blue LED indicates simulated speech output

**SOS Emergency Alert** (priority over all modes):
- Press `SOS` at any time
- OLED displays: "!! ALERTE SOS !! / J'ai besoin d'aide !"
- Red LED turns ON continuously
- Buzzer emits 3 urgent bips
- Mode does not affect SOS behavior

### Simulation Limitations (as documented)
- No real camera / ESP32-CAM image capture
- No AI / YOLO hand sign recognition model executed
- No real text-to-speech synthesis
- Sign classes are selected via the NEXT button from a static table
- The buzzer produces only indicative bips (3 tones), not intelligible speech
- The INCONNU case simulates "unrecognized sign" behavior

### Test Plan
The project validates the following tests (execute in Wokwi and record results):

| ID | Action | Expected |
|---|---|---|
| **T01** | Start simulation | OLED displays "SMART GLASSES DEMO", mode initial GESTE > VOICE |
| **T02** | Switch to AUDIO > TEXTE, then OK | Phrase displayed and logged |
| **T03** | Send `voice:Bonjour` via Serial Monitor | Custom phrase displayed |
| **T04** | Switch to GESTE mode, select MERCI with NEXT, then OK | Phrase displayed, 3 bips, journal entry |
| **T05** | Select INCONNU then OK | "Signe non reconnu" displayed |
| **T06** | Press SOS | Red LED ON, 3 bips, OLED emergency message |
| **T07** | SOS works independently of current mode | SOS triggers regardless of AUDIO or GESTE mode |

### How to Run in Wokwi
1. Open [wokwi.com](https://wokwi.com) and create a new ESP32 project
2. Import or recreate the circuit diagram:
   - Use the `diagram.json` contents above
   - Or manually add the components from the pinout table
3. Copy the `sketch.ino` content into the Arduino IDE panel
4. Add the libraries listed in `libraries.txt` via Wokwi's Library Manager:
   - `Adafruit GFX Library`
   - `Adafruit SSD1306`
5. Upload the code and press the **Play** button to start the simulation
6. Use the virtual buttons to test:
   - `MODE`: switch between modes
   - `NEXT`: select next sign/phrase
   - `OK`: process selection
   - `SOS`: emergency alert
7. Open the **Serial Monitor** at 115200 baud to see relative timestamps
8. Use Serial commands: `mode audio`, `mode geste`, `voice:<phrase>`, `next`, `ok`, `sos`

### Project Architecture
The firmware implements:
- **Finite State Machine** with two operating modes
- **Non-blocking debouncing** for all buttons (50ms threshold)
- **Priority SOS** that interrupts normal operation
- **Modular functions**: display, input, output, translation
- **Serial event logging** with `millis()`-relative timestamps
- **Static sign simulator** (BONJOUR, MERCI, AIDE, INCONNU) replacing real YOLO output
- **Predefined phrase** cycling for the AUDIO > TEXTE mode

### Future Hardware Integration Steps
1. Replace static sign table with ESP32-CAM image capture
2. Integrate YOLO or equivalent AI model for hand sign classification
3. Add INMP441 microphone + MAX98357A amplifier for real audio input
4. Connect mini speaker for text-to-speech output
5. Add vibration motor for SOS alternative to red LED
6. Characterize battery life and power consumption
7. Integrate optional 2.45 GHz textile antenna (separate subsystem)

### Reference Documents
- `rapport(3).pdf` — Full project report (v1.0, 19 october 2026)
- `Proposer capteurs actionneurs lunettes intelligentes.pdf` — Component recommendations
- `Rapport_seance5_lunettes_intelligentes_Wokwi-2.pdf` — Session 5 technical report (Wokwi simulation)