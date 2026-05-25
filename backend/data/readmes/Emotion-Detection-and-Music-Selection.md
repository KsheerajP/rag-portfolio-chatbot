---
project_name: Emotion-Detection-and-Music-Selection
description: 'AI based Emotion Detection and Music Selection'
language: Python
last_updated: 2026-05-23T17:10:16Z
repo_url: https://github.com/KsheerajP/Emotion-Detection-and-Music-Selection
---

# AI-Based Emotion Detection and Music Selection System

A desktop application that detects your current emotional state through one of three input modes, mainly facial expression, spoken voice or typed text and recommends music matched to that emotion via Spotify or a local offline library.

The app presents a Tkinter GUI where you choose your detection mode. For voice and text, it asks four emotional health questions and averages the VADER sentiment scores to produce a final emotion. For face, it reads a single webcam frame and runs DeepFace's emotion classifier. The detected emotion then opens a curated Spotify playlist, searches for a matching track or plays a random song from a local folder.

**Important:** The three modes are independent input paths, not simultaneous multi-modal fusion. You pick one mode per session.


## Table of Contents

1. [Pipeline](#pipeline)
2. [Detection Modes](#detection-modes)
   - [Face Mode](#face-mode)
   - [Voice Mode](#voice-mode)
   - [Text Mode](#text-mode)
3. [Emotion Threshold Map](#emotion-threshold-map)
4. [Emotion → Music Mapping](#emotion--music-mapping)
   - [Spotify Playlists](#spotify-playlists)
   - [Spotify Track Search](#spotify-track-search)
   - [Offline Songs](#offline-songs)
5. [Spotify Setup](#spotify-setup)
6. [Project Structure](#project-structure)
7. [Installation](#installation)
8. [Usage](#usage)
9. [Honest Notes](#honest-notes)


## Pipeline

```
                    +-----------------------------+
                    |         Tkinter GUI         |
                    |      opening_page()         |
                    |   "How to detect mood?"     |
                    +-----------------------------+
                                  |
              +-------------------+-------------------+
              |                   |                   |
              v                   v                   v

  +-----------------+   +-----------------+   +-----------------+
  |   FACE MODE     |   |   VOICE MODE    |   |   TEXT MODE     |
  |                 |   |                 |   |                 |
  |  webcam opens   |   |  4 questions    |   |  4 questions    |
  |  1 frame after  |   |  displayed on   |   |  displayed on   |
  |  5s sleep       |   |  screen         |   |  screen         |
  +-----------------+   +-----------------+   +-----------------+
              |                   |                   |
              v                   v                   v

  +-----------------+   +-----------------+   +-----------------+
  |  OpenCV         |   |  Microphone     |   |  Text Entry     |
  |  Haar Cascade   |   |  SpeechRecog    |   |  Boxes          |
  |  face detect    |   |  .listen()      |   |  typed by user  |
  |                 |   |  ambient noise  |   |                 |
  |  DeepFace       |   |  adjustment     |   |  VADER          |
  |  .analyze()     |   |                 |   |  Sentiment      |
  |  actions=       |   |  Google STT     |   |  Analyzer       |
  |  ['emotion']    |   |  -> transcript  |   |                 |
  |                 |   |                 |   |                 |
  |                 |   |  VADER          |   |                 |
  |                 |   |  Sentiment      |   |                 |
  |                 |   |  Analyzer       |   |                 |
  +-----------------+   +-----------------+   +-----------------+
              |                   |                   |
              v                   v                   v

  +-----------------+   +-----------------+   +-----------------+
  |  dominant_      |   |  compound score |   |  compound score |
  |  emotion        |   |  per answer x4  |   |  per answer x4  |
  |  (string)       |   |  averaged       |   |  averaged       |
  |                 |   |  -> float       |   |  -> float       |
  +-----------------+   +-----------------+   +-----------------+
              |                   |                   |
              |                   +-------------------+
              |                             |
              |                             v
              |              +-----------------------------+
              |              |    Emotion Threshold Map    |
              |              |                             |
              |              |  score >= 0.50  ->  happy   |
              |              |  score >= 0.05  ->  surprise|
              |              |  score >= -0.05 ->  neutral |
              |              |  score >= -0.50 ->  sad     |
              |              |  score >= -0.75 ->  disgust |
              |              |  score <  -0.75 ->  angry   |
              |              +-----------------------------+
              |                             |
              +-----------------------------+
                                  |
                                  v
                    +-----------------------------+
                    |       spotify_page()        |
                    |                             |
                    |  "detected emotion: happy"  |
                    |  shown on screen            |
                    +-----------------------------+
                                  |
              +-------------------+-------------------+
              |                   |                   |
              v                   v                   v

  +-----------------+   +-----------------+   +-----------------+
  |  Open Playlist  |   |   Open Song     |   |  Play Offline   |
  |                 |   |                 |   |                 |
  |  hardcoded      |   |  Spotify API    |   |  os.listdir()   |
  |  Spotify URLs   |   |  search(        |   |  random.choice()|
  |  per emotion    |   |    q=emotion,   |   |  os.startfile() |
  |  random.choice()|   |    limit=5,     |   |                 |
  |  webbrowser     |   |    type=track)  |   |  offline_songs/ |
  |  .open(url)     |   |  random pick    |   |    happy/       |
  |                 |   |  webbrowser     |   |    sad/         |
  |                 |   |  .open(url)     |   |    angry/       |
  |                 |   |                 |   |    surprise/    |
  |                 |   |                 |   |    disgust/     |
  |                 |   |                 |   |    neutral/     |
  +-----------------+   +-----------------+   +-----------------+
```


## Detection Modes

### Face Mode

When Face Mode is selected, the app opens the webcam at 700×720 resolution via OpenCV. The Haar cascade classifier (`haarcascade_frontalface_default.xml`) detects faces in each frame and draws a blue bounding box around them. DeepFace's pre-trained CNN runs on the full frame with `enforce_detection=False`, meaning it still returns a result even if no face is clearly detected. The detected emotion label is overlaid directly on the frame using `cv2.putText`.

After a 5-second sleep (giving the user time to settle), the loop captures one frame and breaks. The `dominant_emotion` string from DeepFace is returned and passed to the music selection page.

**Note:** `cv2.imshow()` is commented out in the code — the live webcam feed is processed but not displayed to the user. Only the final detected emotion appears on the next screen.

DeepFace can return one of: `happy`, `sad`, `angry`, `fear`, `surprise`, `disgust`, `neutral`


### Voice Mode

Voice mode opens a new page with four emotional health questions. Each question is managed by its own `Questions` object which holds its own `VoiceTextRecognition` instance and a dedicated text display box.

When the user clicks "record voice" for a question, the microphone performs a 1-second ambient noise adjustment before listening. The audio is sent to **Google Speech Recognition** (`recognize_google`) which transcribes it to text. The transcript is displayed live in the textbox so the user can see what was captured.

Once all four answers are recorded, clicking "Analyse" runs VADER's `SentimentIntensityAnalyzer` on each transcript and extracts the `compound` score (a float from −1.0 to +1.0). The four compound scores are averaged and passed through the emotion threshold map.

**Important:** Voice emotion is determined by **what you say**, not how you say it. There is no audio feature extraction (no MFCC, no pitch or energy analysis). The voice is transcribed to text first, then VADER runs on the text.

**The 4 questions asked:**
1. How are you feeling today?
2. What's been on your mind lately? How does it make you feel?
3. Can you describe a recent situation that made you feel happy/sad/angry/anxious?
4. How do you cope with difficult emotions when you experience them?


### Text Mode

Text mode is identical to Voice mode in structure, the same four questions, the same `Questions` class, the same VADER scoring, and the same threshold map. The only difference is the input method: instead of a "record voice" button, users type directly into the text boxes. When "Analyse" is clicked, VADER reads the full text from each box using `textbox.get('1.0', END)` and returns the compound score.


## Emotion Threshold Map

Both Voice and Text modes produce a single averaged VADER compound score which is mapped to an emotion label using fixed thresholds defined in `gui.py`:

| Compound Score Range | Emotion |
|---|---|
| score ≥ 0.50 | happy |
| 0.05 ≤ score < 0.50 | surprise |
| −0.05 ≤ score < 0.05 | neutral |
| −0.50 < score < −0.05 | sad |
| −0.75 ≤ score ≤ −0.50 | disgust |
| score < −0.75 | angry |

Face mode bypasses this map entirely, DeepFace directly returns the emotion string.


## Emotion → Music Mapping

After emotion is detected, a new "Navigate to Spotify" page appears showing the detected emotion. Three music options are offered:

### Spotify Playlists

Hardcoded Spotify playlist URLs per emotion. One URL is picked randomly via `random.choice()` and opened in the browser using `webbrowser.open()`.

| Emotion | Number of Playlists |
|---|---|
| happy | 6 curated playlist URLs |
| sad | 2 curated playlist URLs |
| angry | 3 curated playlist URLs |
| surprise | 3 curated playlist URLs |
| disgust | 2 curated playlist URLs |
| fear | 3 curated playlist URLs |
| neutral | 1 curated playlist URL |

### Spotify Track Search

Calls `spotify.search(q=emotion, limit=5, type="track")`, which searches Spotify using the emotion keyword as a query, retrieves 5 tracks, picks one at random and opens it in the browser.

### Offline Songs

`os.listdir()` reads the folder matching the detected emotion, `random.choice()` picks a file and `os.startfile()` opens it in the system's default media player.

The following songs are bundled in the repo:

| Emotion | Songs |
|---|---|
| happy | bam_bam.mp3, i_am_good.mp3, thedrum.mp3 |
| sad | another_love.mp3, lovely.mp3 |
| angry | baarish.mp3, jee_karda.mp3, ladke.mp3 |
| surprise | fly_me_to_moon.mp3, girl_in_red.mp3, let_her_go.mp3 |
| disgust | dilbar.mp3, galigali.mp3 |
| neutral | besharam.mp3, nayo_lagda.mp3 |

**Note:** There is no `offline_songs/fear/` folder. If face mode detects `fear`, the offline playback falls through to the `neutral` folder.


## Spotify Setup

The app uses Spotipy with Client Credentials flow. You need a Spotify Developer account:

1. Create an app at [developer.spotify.com](https://developer.spotify.com/dashboard)
2. Copy your `Client ID` and `Client Secret`
3. Create a `.env` file in the project root:

```
CLIENT_ID=your_client_id_here
CLIENT_SECRET=your_client_secret_here
```

`.env` is listed in `.gitignore` — never commit your credentials.

---

## Project Structure

```
Emotion-Detection-and-Music-Selection/
    |
    +-- main.py                              entry point — creates Gui() and calls opening_page()
    |
    +-- gui.py                               all UI and application logic
    |                                          - Gui class: opening_page(), face/voice/text routing,
    |                                            spotify_page(), open_playlist/song/offline_song()
    |                                          - Questions class: voice_question_block(),
    |                                            text_question_block(), VADER scoring per answer
    |                                          - get_emotion(): compound score -> emotion label
    |
    +-- face_recognition.py                  Face class
    |                                          - opens webcam at 700x720
    |                                          - Haar cascade bounding box overlay
    |                                          - DeepFace.analyze() -> dominant_emotion
    |                                          - 5s sleep, captures one frame, releases cam
    |
    +-- voice_text_recognition.py            VoiceTextRecognition class
    |                                          - recognise_voice(): ambient noise adjust + Google STT
    |                                          - analyse_emotion(): VADER compound on voice transcript
    |                                          - analyse_text_emotion(): VADER compound on typed text
    |
    +-- spotify.py                           MySpotify class
    |                                          - loads CLIENT_ID / CLIENT_SECRET from .env
    |                                          - open_spotify_playlist(): hardcoded URLs per emotion
    |                                          - open_spotify_songs(): live Spotify search by emotion
    |
    +-- haarcascade_frontalface_default.xml  pre-trained OpenCV face detector
    |
    +-- offline_songs/
    |       +-- happy/       bam_bam.mp3, i_am_good.mp3, thedrum.mp3
    |       +-- sad/         another_love.mp3, lovely.mp3
    |       +-- angry/       baarish.mp3, jee_karda.mp3, ladke.mp3
    |       +-- surprise/    fly_me_to_moon.mp3, girl_in_red.mp3, let_her_go.mp3
    |       +-- disgust/     dilbar.mp3, galigali.mp3
    |       +-- neutral/     besharam.mp3, nayo_lagda.mp3
    |
    +-- .gitignore                           excludes __pycache__/, *.pyc, .env
    +-- .env                                 (not committed) CLIENT_ID, CLIENT_SECRET
```


## Installation

```bash
git clone https://github.com/KsheerajP/Emotion-Detection-and-Music-Selection.git
cd Emotion-Detection-and-Music-Selection
pip install opencv-python deepface vaderSentiment SpeechRecognition spotipy python-dotenv
```

For microphone support on Linux:
```bash
sudo apt-get install portaudio19-dev python3-pyaudio
pip install pyaudio
```


## Usage

```bash
python main.py
```

The GUI opens and asks how you want your mood detected. Select one mode, answer the questions or hold still for the camera, then choose to open a Spotify playlist, search a Spotify track or play an offline song.


## Honest Notes

- **No multi-modal fusion** — the three modes are completely separate input paths. You pick one per session; there is no simultaneous combination of face + voice + text.
- **Voice emotion is text-based** — voice is transcribed to text via Google STT, then VADER runs on the transcript. There is no audio feature extraction (no MFCC, pitch, or energy analysis). The detected "voice emotion" reflects the sentiment of what you said, not how you said it.
- **Webcam feed is not shown** — `cv2.imshow()` is commented out in `face_recognition.py`. The camera captures a frame and processes it internally, but no live preview is displayed to the user.
- **Offline playback is Windows-only** — `os.startfile()` only works on Windows. On macOS use `open`, on Linux use `xdg-open`.
- **No `fear` offline folder** — DeepFace can return `fear` as a dominant emotion, but `offline_songs/fear/` does not exist. Offline playback for a `fear` result falls through to `neutral`.
- **Internet required for voice mode** — Google Speech Recognition requires an active internet connection.

### This Project is an Academic Project completed during my Undergraduate Degree.
