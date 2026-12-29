# BioMotion

ESP32 wearable exercise-feedback and sensor telemetry prototype.

BioMotion is an educational embedded-systems project. It combines a motion sensor, contact temperature probe and optical pulse sensor in modular Arduino C++ firmware. Readings and rule-based exercise feedback are displayed on an OLED and sent to a user-configured Blynk dashboard over Wi-Fi.

This is a work-in-progress portfolio snapshot, not a validated product or medical device. It contains the current firmware source, with local settings separated from the repository. The original academic report, older schematics and vendor PDFs are not included; the pin table below follows the current executable code rather than the earlier comments or diagrams.

## What the firmware does

- Reads the MPU6050 accelerometer and estimates an orientation-dependent arm angle from `abs(atan2(ay, az) × 180/π)`. A state machine begins tracking above 15°, ends below 10°, and counts a repetition as successful when its maximum reaches 75° or more; maxima strictly between 30° and 75° count as partial repetitions. Other excursions are not counted. These are heuristic thresholds for a particular motion and placement, not a general exercise classifier.
- Reads a DS18B20 over OneWire and reports the probe's temperature. The current code substitutes 0 °C if the library returns −127 °C (disconnected sensor); this value is not a reliable measurement.
- Uses the SparkFun MAX3010x library's IR reading and beat detection for an estimated pulse rate. The current code resets the estimate below 10,000 IR counts, accepts beat intervals strictly between 240 and 3,000 ms, and smooths subsequent estimates with 0.9/0.1 exponential weighting. The firmware does not calculate oxygen saturation.
- Updates the OLED through a separate I²C controller. Its main-loop refresh gate is 250 ms and the Blynk timer is configured for 1,000 ms. Blocking sensor conversions and connection delays can affect actual timing. Neither latency nor power consumption was benchmarked for this release.
- Resets exercise counters when the Blynk dashboard writes 1 to V5.

## Project structure

```
BioMotion/
  BioMotion.ino             Setup, main loop and Blynk callback
  DataBlynk.h               Connectivity and local configuration
  secrets.example.h         Placeholder values (safe to track)
  HareketSensoru.{h,cpp}     Motion angle and repetition state machine
  NabizSensoru.{h,cpp}       Optical pulse estimation
  SicaklikSensoru.{h,cpp}    OneWire temperature readout
  Ekran.{h,cpp}             OLED rendering
tools/check_release.py       Static configuration and package check
```

The Arduino sketch folder is named `BioMotion` to match `BioMotion.ino`. The original repository stored these files under `src/`; only the sketch layout, credential separation, documentation and release-check tooling have been changed. The eight sensor/display source files are preserved byte-for-byte.

## Hardware: firmware pin mapping

| Device/interface | Firmware GPIO / setting |
| :--- | :--- |
| MPU6050 and MAX3010x optical sensor, bus 0 | SDA 14, SCL 13 (`Wire.begin(14, 13)`) |
| DS18B20 | Data 15 |
| SSD1306 OLED, second I²C controller | SDA 5, SCL 4, reset 16; 128 × 64, address 0x3C |
| Serial Monitor | 115200 baud |

This table is derived from the current source, not a verified physical wiring diagram. A stale comment in the motion module mentions GPIO 12; the actual `Wire.begin(14, 13)` calls use GPIO 13. Confirm your ESP32 module, breakout pinout, supply/logic voltages and required pull-ups against the manufacturer's documentation before connecting anything. Do not connect 5 V signals directly to ESP32 GPIOs. Board-specific pin constraints, strapping pins and the presence of a second hardware I²C controller must be checked for your actual module.

## Dependencies and setup

1. Use Arduino IDE with an [ESP32 board package by Espressif](https://docs.espressif.com/projects/arduino-esp32/en/latest/installing.html). Select the board that matches your actual module. The exact original board-core and library versions were not recorded.
2. Install the following libraries using the Arduino Library Manager (including their prompted dependencies):
   - [Blynk](https://docs.blynk.io/en/getting-started/activating-devices/manual-device-activation)
   - [SparkFun MAX3010x Pulse and Proximity Sensor Library](https://github.com/sparkfun/SparkFun_MAX3010x_Sensor_Library), which supplies `MAX30105.h` and `heartRate.h` and supports MAX30102.
   - [Adafruit MPU6050](https://github.com/adafruit/Adafruit_MPU6050), Adafruit Unified Sensor and Adafruit BusIO.
   - [Adafruit SSD1306](https://github.com/adafruit/Adafruit_SSD1306), Adafruit GFX Library and Adafruit BusIO.
   - [OneWire](https://github.com/PaulStoffregen/OneWire) and [DallasTemperature](https://github.com/milesburton/Arduino-Temperature-Control-Library).
3. Copy `BioMotion/secrets.example.h` to `BioMotion/secrets.h`. Enter your own Blynk template ID, fresh device authentication token and Wi-Fi credentials **locally**. Keep the template name consistent with `DataBlynk.h`. `secrets.h` is intentionally not distributed or tracked. Never paste real credentials into Git, screenshots or bug reports.
4. In your own Blynk account, configure virtual datastreams:

   | Pin | Meaning | Suggested data type |
   | :--- | :--- | :--- |
   | V0 | Estimated pulse rate (BPM, only sent when estimate >10) | Double |
   | V1 | Probe temperature (°C) | Double |
   | V2 | Rule-based angle (degrees) | Double |
   | V3 | Successful repetition count | Integer |
   | V4 | Partial repetition count | Integer |
   | V5 | Reset counters command (1) | Integer |

5. Open `BioMotion/BioMotion.ino`. Use Verify first, then upload to the connected board only after the wiring is confirmed. Open Serial Monitor at 115200 baud.

The firmware uses the configured Blynk service and may send sensor data to that cloud account. Only test using an account, device and data you control. Do not collect or upload anyone else's biological data without their informed permission.

## Verification and limitations

Run `python3 tools/check_release.py` from a fresh, credential-free copy of this snapshot. It checks the sketch layout, presence of the local configuration boundary, template placeholders, ignore rules and absence of unexpected packaged files. Passing this check is not a firmware compile, physical-wiring test or security guarantee.

A real ESP32 toolchain build and hardware retest are required before claiming that this cleaned snapshot works on the intended board. There are no published accuracy, energy or latency benchmarks for the snapshot. The arm-angle rule can be affected by orientation and movement; contact probe temperature is not necessarily body core temperature; optical pulse readings are sensitive to placement, perfusion and movement. Connection startup can block, temperature reads can delay other work, and an old pulse value can remain on the dashboard when the firmware stops sending V0. The system must not be used for diagnosis, clinical monitoring, treatment decisions, emergencies or safety-critical exercise guidance.

## Manufacturer documentation

- [MAX30102](https://www.analog.com/en/products/max30102.html) and [DS18B20](https://www.analog.com/en/products/ds18b20.html), Analog Devices.
- [MPU-6000/MPU-6050 product specification](https://invensense.tdk.com/wp-www.invensense.com/wp-content/uploads/2015/02/MPU-6000-Datasheet1.pdf), TDK InvenSense.
- [SSD1306](https://www.solomon-systech.com/product/ssd1306), Solomon Systech.

Datasheets and external libraries are not redistributed in this release; their respective authors' terms apply. No new software license has been selected for this project snapshot.
