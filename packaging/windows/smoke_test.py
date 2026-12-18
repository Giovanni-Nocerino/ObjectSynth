"""Checks a camera kit without a camera or a person: run it with the kit's
Python on a COPY of the kit's CV folder (it writes captures, masks and
waveforms there).

    <kit>/python/python.exe smoke_test.py <copy of kit/CV>

Every step the FROM CAMERA button runs after the photo is exercised: the SAM
model loads from CV/models (no download), segments a synthetic photo from one
click, and the mask becomes wavetable features, a .wav and an .ospreset.
"""

import sys
import tempfile
from pathlib import Path

cv_directory = Path(sys.argv[1]).resolve()
sys.path.insert(0, str(cv_directory))

import cv2  # noqa: E402
import numpy as np  # noqa: E402
import torch  # noqa: E402

import recognition  # noqa: E402
from make_presets import make_preset  # noqa: E402
from to_wav import export_wavetable  # noqa: E402
from waveforom_extraction import extract_wavetable_features  # noqa: E402

print(f"Python {sys.version.split()[0]}, torch {torch.__version__}, OpenCV {cv2.__version__}")

assert recognition.MODEL_PATH.is_file(), f"SAM model missing: {recognition.MODEL_PATH}"

# A yellow ellipse on a dark background, clicked in its centre.
image = np.full((480, 640, 3), 45, np.uint8)
cv2.ellipse(image, (320, 240), (170, 95), 20, 0, 360, (40, 200, 230), -1)

captures = cv_directory / "captures"
captures.mkdir(parents=True, exist_ok=True)
image_path = captures / "capture_smoke_test.jpg"
assert cv2.imwrite(str(image_path), image)

model = recognition.load_model()
mask = recognition.segment(model, image, [[320, 240]], [1])
assert mask is not None, "SAM returned no mask"
coverage = float((mask > 0).mean())
print(f"Mask covers {coverage:.1%} of the photo")
assert 0.05 < coverage < 0.5, "the mask does not look like the ellipse"

masks = cv_directory / "masks"
masks.mkdir(parents=True, exist_ok=True)
mask_path = masks / "capture_smoke_test_mask.png"
assert cv2.imwrite(str(mask_path), mask)

features_path = extract_wavetable_features(image_path, mask_path)
export_wavetable(features_path)

output = Path(tempfile.mkdtemp())
preset_path, values, _ = make_preset(image_path, mask_path, output)
preset_path = Path(preset_path)
assert preset_path.is_file() and preset_path.stat().st_size > 1000, "no preset written"
print(f"Preset {preset_path.name}: {preset_path.stat().st_size} bytes, macros {values}")
print("SMOKE TEST PASSED")
