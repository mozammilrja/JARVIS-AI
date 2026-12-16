"""Frozen entry point. Import the optional speech stack only during package validation."""

import multiprocessing
import os
import sys
from pathlib import Path

if __name__ == "__main__":
    multiprocessing.freeze_support()

    from jarvis.main import main

    if sys.argv[1:] == ["--check"] and os.geteuid() != 0:
        from faster_whisper import WhisperModel
        from jarvis.voice.models import FRAME, Detector, VoiceConfig
        from piper_tts import PiperVoice
        from piper_tts.espeakbridge import initialize

        if not all((WhisperModel, PiperVoice, initialize)):
            raise SystemExit("missing speech runtime")
        detector = Detector(Path.cwd(), VoiceConfig(), continuous=True)
        for _ in range(3):
            detector.process(bytes(FRAME), armed=True)
        detector.process(bytes(FRAME), armed=False)
    main()
