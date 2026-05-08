import os
import queue
import threading
import time
import wave
from pathlib import Path

try:
    import numpy as np
    import sounddevice as sd
except ImportError:
    sd = None
    np = None


class AudioRecorder:
    def __init__(self, recordings_dir: str):
        self.recordings_dir = Path(recordings_dir)
        self.recordings_dir.mkdir(parents=True, exist_ok=True)
        self._stream = None
        self._queue = queue.Queue()
        self._recording_thread = None
        self._is_recording = False
        self._filename = None
        self._start_time = None

    def _audio_callback(self, indata, frames, time_info, status):
        if status:
            print(f"Recorder status: {status}")
        self._queue.put(indata.copy())

    def start_recording(self, title: str = "study_session"):
        if not sd or not np:
            raise RuntimeError("sounddevice and numpy are required for audio recording.")
        self._filename = self.recordings_dir / f"{self._sanitize_name(title)}_{int(time.time())}.wav"
        self._queue = queue.Queue()
        self._is_recording = True
        self._start_time = time.time()
        self._stream = sd.InputStream(callback=self._audio_callback, channels=1, samplerate=44100)
        self._stream.start()
        self._recording_thread = threading.Thread(target=self._write_wave_file, daemon=True)
        self._recording_thread.start()
        return str(self._filename)

    def _write_wave_file(self):
        if not self._filename:
            return
        with wave.open(str(self._filename), mode="wb") as wave_file:
            wave_file.setnchannels(1)
            wave_file.setsampwidth(2)
            wave_file.setframerate(44100)
            while self._is_recording or not self._queue.empty():
                try:
                    data = self._queue.get(timeout=0.5)
                except queue.Empty:
                    continue
                frames = (data * 32767).astype(np.int16)
                wave_file.writeframes(frames.tobytes())

    def stop_recording(self):
        if not self._is_recording:
            return None
        self._is_recording = False
        if self._stream:
            self._stream.stop()
            self._stream.close()
        if self._recording_thread:
            self._recording_thread.join(timeout=2)
        duration = time.time() - self._start_time if self._start_time else 0
        return str(self._filename), duration

    def is_recording(self) -> bool:
        return self._is_recording

    def _sanitize_name(self, value: str) -> str:
        return "".join(c for c in value if c.isalnum() or c in (" ", "-", "_")).strip().replace(" ", "_")
