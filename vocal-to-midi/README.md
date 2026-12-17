# Vocal to MIDI

Local web app that turns monophonic vocal recordings into editable MIDI notes.

## What it does

- Import one audio file or a whole folder (`wav`, `mp3`, `flac`, `aiff`, `ogg`, `m4a` where supported).
- Each imported file opens as its own tab.
- Shows the audio waveform and the detected MIDI notes on a piano roll.
- Notes are editable:
  - drag note body to move (time/pitch)
  - drag left/right edge to resize
  - drag up/down to change pitch
  - double-click empty space to add a note
  - Delete/Backspace to remove selected note
  - edit start/end/pitch in the side panel
- Export the current file as `.mid`, or export all files as a ZIP of MIDI files.

## Run

```bat
run_server.bat
```

Then open `http://127.0.0.1:8011`.

`run_server.bat` prefers `.venv\Scripts\python.exe`, then `..\gamma\.venv\Scripts\python.exe`, then `python`.

## Manual run

```bash
python -m uvicorn app.server:app --host 127.0.0.1 --port 8011
```

## Notes

- Transcription uses `librosa.pyin` (monophonic pitch tracking) and simple note segmentation. It works best on a single dry vocal.
- Projects are stored under `projects/<id>/` (original audio + state).
- This is an editing/transcription tool, not a polyphonic source separator.
