
# ALIEN RECORDER

A Windows HD screen recording application built with Python and FFmpeg.

## Features

- Full desktop recording
- Original, 1080p and 720p options
- 30 FPS and 60 FPS
- Microphone input
- System audio input (Stereo Mix or compatible device)
- Pause and Resume
- Recording timer
- MP4 export
- Dark user interface

## Requirements

- Windows 10 or later
- FFmpeg (included in the packaged Windows build)

## Run from source

```bash
python main.py
```

## Build

GitHub Actions automatically builds the Windows executable.

Go to Actions -> Build Windows EXE -> Artifacts.

## Audio

Use LIST AUDIO DEVICES to find your microphone or system audio device name.

System audio recording depends on an available loopback device, such as Stereo Mix.

## Project

ALIEN RECORDER
Version 1.0
