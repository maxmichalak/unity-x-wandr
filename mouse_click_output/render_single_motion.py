import os

# --------------------------------------------------
# Force working FFmpeg from demo
# --------------------------------------------------

os.environ["IMAGEIO_FFMPEG_EXE"] = "/usr/bin/ffmpeg"


import numpy as np
import sys
import shutil

sys.path.append(
    os.path.abspath(
        os.path.join(
            os.path.dirname(__file__),
            ".."
        )
    )
)

from rendering_wandr.render_utils import render_motion
from aitviewer.headless import HeadlessRenderer
from aitviewer.configuration import CONFIG as C

import imageio_ffmpeg


# --------------------------------------------------
# Arguments
# --------------------------------------------------

if len(sys.argv) != 3:
    print(
        "Usage: python render_single_motion.py "
        "<input.npz> <output.mp4>"
    )
    sys.exit(1)

input_file = sys.argv[1]
output_file = sys.argv[2]


# --------------------------------------------------
# Environment Debug
# --------------------------------------------------

print("=== RENDER SCRIPT ENVIRONMENT ===")
print("Python:", sys.executable)
print("PATH ffmpeg:", shutil.which("ffmpeg"))
print("IMAGEIO ffmpeg:", imageio_ffmpeg.get_ffmpeg_exe())


# --------------------------------------------------
# Load motion
# --------------------------------------------------

print(f"Loading: {input_file}")

model = np.load(
    input_file,
    allow_pickle=True
)

print(f"Keys: {list(model.keys())}")


# --------------------------------------------------
# Output directory
# --------------------------------------------------

os.makedirs(
    os.path.dirname(output_file),
    exist_ok=True
)


# --------------------------------------------------
# AITViewer
# --------------------------------------------------

C.update_conf({
    "playback_fps": 30,
    "auto_set_floor": True,
    "z_up": True,
    "smplx_models": "Assets/data/body_models"
})

renderer = HeadlessRenderer()


# --------------------------------------------------
# Render
# --------------------------------------------------

render_motion(
    renderer=renderer,
    datum=model,
    filename=output_file,
    pose_repr="6d"
)

print(f"Finished: {output_file}")