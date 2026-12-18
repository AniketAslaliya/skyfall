import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).parent.parent))
from jarvis.status import label, status
from jarvis.stt import BLOCK, noise_peak, threshold_for


def test_threshold_floor_and_scaling():
    assert threshold_for(0.0) == 0.01  # silent room: never below the floor
    assert threshold_for(0.02) == 0.05  # noisy room: 2.5x the noise
    assert threshold_for(0.0463) == 0.08  # noise spike while calibrating: capped


def test_noise_peak_ignores_one_click():
    audio = np.full(BLOCK * 20, 0.004, dtype="float32")
    audio[5] = 0.9  # a single click in one block
    assert noise_peak(audio) < 0.01


def test_status_label_and_noop_when_not_a_terminal():
    assert "Thinking..." in label("Thinking", "|", 0.2)
    assert "2.5s" in label("Thinking", "|", 2.5)
    with status("Thinking"):  # pytest captures stdout -> not a tty -> silent no-op
        pass
