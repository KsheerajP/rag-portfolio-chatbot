---
project_name: V2V-Communication
description: 'Vehicle-to-Vehicle Communication using IoT'
language: C++
last_updated: 2026-05-23T02:16:28Z
repo_url: https://github.com/KsheerajP/V2V-Communication
---

# Vehicle-to-Vehicle Communication Using IoT

A Vehicle-to-Vehicle (V2V) communication system built on Arduino, combining Bluetooth-based remote control, ultrasonic obstacle avoidance and GPS location tracking as a working hardware prototype toward intelligent transportation.


## Table of Contents

- [The V2V Concept](#the-v2v-concept)
- [What Was Actually Built](#what-was-actually-built)
- [System Architecture](#system-architecture)
- [Hardware Components](#hardware-components)
- [Pin Configuration](#pin-configuration)
- [How the Code Works](#how-the-code-works)
- [Communication Protocol](#communication-protocol)
- [Project Structure](#project-structure)
- [Setup & Flashing](#setup--flashing)
- [Results](#results)
- [Taking It to the Next Level](#taking-it-to-the-next-level)
- [Known Limitations](#known-limitations)


## The Vehicle-to-Vehicle Concept

Vehicle-to-Vehicle (V2V) communication is a technology where moving vehicles continuously broadcast and receive data, mainly speed, location, heading and hazard alerts to and from nearby vehicles in real time. The goal is to give drivers (and autonomous systems) awareness beyond what sensors and cameras can see: around corners, through blind spots or ahead of the vehicle in front.

```
  +--------------------------+                   +--------------------------+
  |       VEHICLE  A         |                   |       VEHICLE  B         |
  |                          |                   |                          |
  |  [GPS]  lat, lng         |                   |  [GPS]  lat, lng         |
  |         speed (km/h)     |                   |         speed (km/h)     |
  |         heading (deg)    |                   |         heading (deg)    |
  |                          |  -- broadcast --> |                          |
  |  Packet every 500ms:     |  <-- broadcast -- |  Packet every 500ms:     |
  |  { id, lat, lng,         |                   |  { id, lat, lng,         |
  |    speed, heading, ts }  |                   |    speed, heading, ts }  |
  +------------+-------------+                   +-------------+------------+
               |                                               |
               |   own data                     received data  |
               +---------------------------+-------------------+
                                           |
                                           v
                           +----------------------------------+
                           |       SHARED COMPUTATION         |
                           |                                  |
                           |  Haversine Distance              |
                           |  --------------------------------|
                           |  d = 2R x arcsin( sqrt(          |
                           |       sin2(dLat/2)               |
                           |     + cos(lat_A) x cos(lat_B)    |
                           |     x sin2(dLon/2) ))            |
                           |                                  |
                           |  Closing Speed                   |
                           |  --------------------------------|
                           |  v_close = speed_A + speed_B     |
                           |           (when approaching)     |
                           +----------------+-----------------+
                                            |
                                            v
                           +----------------------------------+
                           |        THREAT EVALUATION         |
                           |                                  |
                           |  d > 100m   -->  SAFE            |
                           |  d 50-100m  -->  CAUTION         |
                           |  d 20-50m   -->  WARNING         |
                           |  d < 20m    -->  CRITICAL        |
                           +----------------+-----------------+
                                            |
                              +-------------+-------------+
                              |                           |
                              v                           v
                  +-----------+----------+   +-----------+----------+
                  |   ALERT  VEHICLE A   |   |   ALERT  VEHICLE B   |
                  |                      |   |                      |
                  |  LCD warning text    |   |  LCD warning text    |
                  |  Buzzer / LED        |   |  Buzzer / LED        |
                  |  Auto-brake signal   |   |  Auto-brake signal   |
                  +----------------------+   +----------------------+
```

Real-world V2V systems (like DSRC — Dedicated Short-Range Communication, and C-V2X — Cellular V2X) broadcast 10 messages per second at up to 300m range. This project explores the core building blocks of that concept using accessible IoT hardware.

## What Was Actually Built

The hardware prototype implements the **sensing, navigation, and location tracking** layers of a V2V node, the foundation that a full V2V system sits on top of.

**What the prototype does:**
- A two-wheeled Arduino robot car controlled wirelessly via Bluetooth
- Receives directional commands (`F` / `B` / `L` / `R` / `S`) from a smartphone app
- **Automatically stops** when the ultrasonic sensor detects an obstacle within 18 cm, simulating collision avoidance
- Reads GPS coordinates and displays live location on a 16×2 LCD
- Shows real-time ultrasonic distance on the LCD alongside coordinates

**What this demonstrates:**
- A mobile IoT node with GPS awareness (essential for V2V)
- Proximity-based autonomous response (the core of collision avoidance)
- Wireless communication between a controller and vehicle node (the communication layer)

**What is not yet implemented** (see [the Next Level!!!](#taking-it-to-the-next-level)):
- Inter-vehicle communication (two nodes talking to each other)
- GSM / LoRa broadcast of GPS + speed data
- Haversine-based distance computation between two moving vehicles
- Speed calculation from GPS
- Multi-vehicle alert coordination

---

## System Architecture

```
  +-----------------------+       +--------------------+       +-------------------+
  |      SMARTPHONE       |       |    HC-05 MODULE    |       |   NEO-6M GPS      |
  |                       |       |                    |       |                   |
  |  Bluetooth Controller |       |  RX  -->  pin 2    |       |  TX  -->  pin 5   |
  |  App (Android / iOS)  | ----> |  TX  <--  pin 3    |       |  RX  <--  pin 6   |
  |                       |       |  baud: 9600        |       |  baud: 9600       |
  |  Sends: F B L R S     |       |  SoftwareSerial    |       |  SoftwareSerial   |
  +-----------------------+       +---------+----------+       +--------+----------+
                                            |                           |
                                            | char command              | NMEA sentences
                                            v                           v
  +-----------------------------------------------------------------------------------------------------+
  |                                      ARDUINO UNO                                                   |
  |                                                                                                     |
  |   CONTROL FLOW (runs every loop)                    LOCATION FLOW (runs every loop)                |
  |   ----------------------------------                -----------------------------------             |
  |                                                                                                     |
  |   1. bluetoothserial.listen()                       5. gpsSerial.listen()                          |
  |      cmd = bluetoothserial.read()                      TinyGPS++.encode(gpsSerial.read())          |
  |                                                        lat = gps.location.lat()                    |
  |   2. switch(cmd)                                       lng = gps.location.lng()                    |
  |      F --> navigate_forward()                          cached in previouslat, previouslng           |
  |      B --> navigate_backward()                                                                      |
  |      L --> navigate_left()                                                                          |
  |      R --> navigate_right()                                                                         |
  |      S --> stop_navigation()                                                                        |
  |                                                                                                     |
  |   3. if cmd == F:                                                                                   |
  |         check ultrasonic distance first                                                             |
  |         dist < 18cm  -->  block forward, call stop                                                  |
  |         dist >= 18cm -->  allow forward                                                             |
  |                                                                                                     |
  |   4. after any move:                                                                                |
  |         re-check distance                                                                           |
  |         if dist < 18cm while moving -->  auto stop                                                  |
  |                                                                                                     |
  +---+--------+--------+--------+--------+--------+---------------------+---------------------------+-+
      |        |        |        |        |        |                     |                           |
      v        v        v        v        v        v                     v                           v
  +---+--+ +---+--+ +---+--+ +---+--+ +---+--+ +--+-------------+  +---+-------------------+  +---+--+
  |  Fwd | |  Bck | |  Lft | |  Rgt | | Stop | | HC-SR04        |  | Motor 1  (A0+, A1-)   |  | LCD  |
  +------+ +------+ +------+ +------+ +------+ |                |  | Left wheel            |  | I2C  |
                                               | TRIG  pin 9    |  +-----------------------+  | 0x27 |
                                               | ECHO  pin 10   |                             |      |
                                               |                |  +-----------------------+  | R0:  |
                                               | pulse 10us     |  | Motor 2  (A3+, A2-)   |  | LOC  |
                                               | dist=dur*0.034 |  | Right wheel           |  |      |
                                               |      / 2       |  +-----------------------+  | R1:  |
                                               +----------------+                             | DIST |
                                                                                              +------+
```


## Hardware Components

| Component | Model | Purpose |
|-----------|-------|---------|
| Microcontroller | Arduino Uno | Main processing unit |
| Bluetooth Module | HC-05 / HC-06 | Wireless command reception from smartphone |
| GPS Module | NEO-6M | Real-time latitude/longitude tracking |
| Ultrasonic Sensor | HC-SR04 | Obstacle distance measurement |
| Motor Driver | L293D (implied) | Controls two DC motors for movement |
| DC Motors | x2 | Left and right wheel drive |
| LCD Display | 16×2 I2C (0x27) | Live display of GPS location and distance |
| Power Supply | Battery pack | Portable power for all components |
| Chassis | 2-wheel robot car | Physical vehicle body |


## Pin Configuration

| Pin | Component | Direction | Purpose |
|-----|-----------|-----------|---------|
| A0 | Motor 1 (+) | OUTPUT | Left wheel forward |
| A1 | Motor 1 (−) | OUTPUT | Left wheel backward |
| A2 | Motor 2 (−) | OUTPUT | Right wheel backward |
| A3 | Motor 2 (+) | OUTPUT | Right wheel forward |
| 2 | Bluetooth RX | INPUT | Receive commands from HC-05 |
| 3 | Bluetooth TX | OUTPUT | Send data to HC-05 |
| 5 | GPS TX | INPUT | Receive NMEA sentences from GPS |
| 6 | GPS RX | OUTPUT | GPS serial |
| 9 | Ultrasonic TRIG | OUTPUT | Trigger ultrasonic pulse |
| 10 | Ultrasonic ECHO | INPUT | Receive echo pulse |
| SDA/SCL | LCD I2C | I2C | Display data |

**Note:** Arduino Uno has only one hardware UART (pins 0/1). Both Bluetooth and GPS use `SoftwareSerial` on digital pins. Only one `SoftwareSerial` instance can actively listen at a time, the code switches between them using `.listen()`.


## How the Code Works

### Main Loop

Every iteration of `loop()`:

1. **Read ultrasonic distance** — triggers a 10µs pulse, measures echo duration, converts to cm:
   ```cpp
   int distance = duration * 0.034 / 2;  // speed of sound / 2 (round trip)
   ```

2. **Switch to Bluetooth, read command** — calls `bluetoothserial.listen()` then reads one character if available

3. **Execute command** — switch statement maps characters to motor functions:
   ```
   'F' → navigate_forward()   (only if distance > 18cm)
   'B' → navigate_backward()
   'L' → navigate_left()
   'R' → navigate_right()
   'S' → stop_navigation()
   ```

4. **Obstacle guard** — after executing forward, re-checks distance. If now < 18cm, auto-stops:
   ```cpp
   if ((sonardistance < 18) && (stop_moving_forward)) {
       stop_navigation();
   }
   ```

5. **Update LCD** — clears display, prints GPS coordinates on row 0 and sonar distance on row 1

### Motor Control

Each motor has two pins (positive/negative). Direction is set by which pin goes HIGH:

```
Forward:   motor1n=HIGH, motor2n=HIGH  (both wheels forward)
Backward:  motor1p=HIGH, motor2p=HIGH  (both wheels backward)
Left:      motor1n=HIGH, motor2p=HIGH  (wheels spin opposite)
Right:     motor1p=HIGH, motor2n=HIGH  (wheels spin opposite)
Stop:      all pins LOW
```

### GPS Parsing

Uses `TinyGPS++` library. The GPS serial is only listened to when explicitly called via `get_location()`:
```cpp
gpsSerial.listen();
while (gpsSerial.available() > 0) {
    if (gps.encode(gpsSerial.read())) {
        if (gps.location.isValid()) {
            previouslat = String(gps.location.lat(), 5);
            previouslng = String(gps.location.lng(), 5);
        }
    }
}
```
The last valid coordinates are cached in `previouslat` / `previouslng` and displayed even when GPS temporarily loses fix.

### Ultrasonic Distance

Standard HC-SR04 sequence:
```
1. Pull TRIG LOW for 2µs   (clean start)
2. Pull TRIG HIGH for 10µs (send 8 ultrasonic bursts at 40kHz)
3. Pull TRIG LOW
4. Measure ECHO pulse width (pulseIn)
5. distance (cm) = duration × 0.034 / 2
```


## Communication Protocol

The Bluetooth command set is single-character, designed for standard Arduino Bluetooth controller apps:

| Command | Action | Obstacle Check |
|---------|--------|---------------|
| `F` | Move forward | Yes — blocked if distance < 18cm |
| `B` | Move backward | No |
| `L` | Turn left | No |
| `R` | Turn right | No |
| `S` | Stop all motors | No |

Any standard Bluetooth serial app (e.g. "Arduino Bluetooth Controller" on Android) sending these characters will control the vehicle.


## Project Structure

```
V2V-Communication/
│
├── V2V Comm Code.ino               Main Arduino sketch
│                                   · Bluetooth command receiver
│                                   · Motor control (4 directions + stop)
│                                   · Ultrasonic obstacle avoidance
│                                   · GPS location reader (TinyGPS++)
│                                   · I2C LCD display
│
├── V2V Communication Using IoT.pdf Full project report — V2V concept,
│                                   system design, and methodology
│
├── FINAL MINI PROJECT PPT.pptx     Project presentation slides
│
├── 09079940_220422_135116.pdf      Supporting documentation / submission
│
└── README.md                      
```

## Setup & Flashing

### Prerequisites
- Arduino IDE (1.8.x or 2.x)
- Install libraries via Arduino Library Manager:
  - `TinyGPS++` by Mikal Hart
  - `LiquidCrystal_I2C` by Frank de Brabander
  - `SoftwareSerial` (built-in)

### Wiring
Connect components according to the [Pin Configuration](#pin-configuration) table above.

> **Important:** Disconnect the Bluetooth module's RX/TX pins before flashing. `SoftwareSerial` conflicts with the USB programmer on the same pins, the upload will fail if the BT module is connected.

### Flash
1. Open `V2V Comm Code.ino` in Arduino IDE
2. Select **Board:** Arduino Uno
3. Select the correct **COM port**
4. Click **Upload**
5. Open Serial Monitor at 9600 baud to verify output
6. Pair your phone to the HC-05 module (default PIN: `1234` or `0000`)
7. Open a Bluetooth controller app and send `F`, `B`, `L`, `R`, `S`


## Results

- Reliable Bluetooth command reception and motor response at close range (up to ~10m line-of-sight)
- Obstacle auto-stop triggered consistently at 18cm threshold
- GPS coordinates displayed on LCD within ~30 seconds of outdoor cold start
- Live sonar distance updated every 100ms on the LCD
- Prototype demonstrated successful navigation with collision avoidance on a flat surface


## Taking It to the Next Level

The current prototype establishes the sensing and navigation foundation. Here is a clear upgrade path to a full V2V communication system:


### Level 1 — Add Real Inter-Vehicle Communication

**Replace Bluetooth with LoRa (Long Range Radio)**

Bluetooth has a ~10m range. LoRa (SX1278 module) gives 1–5km range at low power, far more realistic for V2V.

```
Each vehicle node broadcasts every 500ms:
  { vehicle_id, latitude, longitude, speed, heading, timestamp }

Other nodes receive this and compute:
  distance     = Haversine(myLat, myLng, theirLat, theirLng)
  closing_speed = mySpeed + theirSpeed  (if approaching)
```

**Haversine formula** (to add to the sketch):
```cpp
double haversine(double lat1, double lon1, double lat2, double lon2) {
    double R = 6371000; // Earth radius in meters
    double dLat = radians(lat2 - lat1);
    double dLon = radians(lon2 - lon1);
    double a = sin(dLat/2)*sin(dLat/2) +
               cos(radians(lat1))*cos(radians(lat2))*
               sin(dLon/2)*sin(dLon/2);
    return R * 2 * atan2(sqrt(a), sqrt(1-a));
}
```


### Level 2 — Add Speed from GPS

GPS modules output speed natively via NMEA. With `TinyGPS++`:
```cpp
double speed_kmh = gps.speed.kmph();
```
Use speed to classify threat level:
- Distance < 50m + closing speed > 30 km/h → **CRITICAL WARNING**
- Distance < 100m + closing speed > 60 km/h → **CAUTION**


### Level 3 — Upgrade the Alert System

Replace simple LCD text with graduated alerts:

| Threat Level | Distance | Action |
|-------------|----------|--------|
| Safe | > 100m | Green LED — no alert |
| Caution | 50–100m | Yellow LED + slow buzzer |
| Warning | 20–50m | Red LED + fast buzzer |
| Critical | < 20m | All alerts + auto-brake signal |


### Level 4 — Add GSM for Cloud Relay

Add a SIM800L GSM module to relay vehicle positions to a central server via HTTP:
```
Vehicle → GSM → 4G network → Cloud server → Dashboard map
```
This enables fleet tracking, accident reporting, and intersection management from a web interface.


### Level 5 — Migrate to ESP32

Replace Arduino Uno with an **ESP32** (~$4):
- Built-in WiFi + Bluetooth (no extra modules)
- Faster processor (240MHz vs 16MHz)
- More memory (520KB RAM vs 2KB)
- Hardware UART × 3 — no more `SoftwareSerial` conflicts between GPS and Bluetooth
- Can run FreeRTOS tasks — read GPS, broadcast LoRa, and handle Bluetooth simultaneously


### Full V2V Target Architecture

```
        Vehicle A  (ESP32 + LoRa + GPS)
   +--------------------------------------------+
   |  GPS  -->  lat, lng, speed, heading         |
   |  LoRa TX  -->  broadcast packet (500ms)     |
   |  LoRa RX  -->  receive nearby vehicles      |
   |  Haversine  -->  compute distance           |
   |  Threat logic  -->  alert level             |
   |  GSM  -->  relay to cloud dashboard         |
   +--------------------------------------------+
                     |  LoRa  |
                     v        v
        Vehicle B  (same stack)
   +--------------------------------------------+
   |  Receives A's packet                        |
   |  Computes distance to A                     |
   |  If closing fast  -->  collision warning     |
   +--------------------------------------------+
```


## Known Limitations

1. **`SoftwareSerial` conflict** — only one instance can listen at a time. GPS and Bluetooth cannot run simultaneously. Switching between them with `.listen()` means GPS may miss updates while Bluetooth is active and vice versa.
2. **No actual V2V in the code** — the current sketch is a single-vehicle prototype. True inter-vehicle communication (two Arduinos talking to each other) is not yet implemented.
3. **GPS indoor performance** — NEO-6M requires clear sky view for a fix. Indoor or urban canyon environments will show no valid coordinates.
4. **No speed calculation** — the GPS library supports speed but it is not read or used in the current sketch.
5. **18cm obstacle threshold is hardcoded** — should be configurable based on vehicle speed.
6. **LCD flicker** — `lcd.clear()` is called every 100ms in the loop causing visible flicker. Should use cursor repositioning instead.
7. **Bluetooth range** — HC-05 is limited to ~10m. Not suitable for real road scenarios.


### This Project is an Academic Project completed during my Undergraduate Degree.
