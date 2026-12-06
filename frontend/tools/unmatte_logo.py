"""Convert the supplied RGB logo to RGBA without redrawing or resizing it."""
import json
import subprocess
from pathlib import Path

import numpy as np
from scipy.ndimage import binary_erosion, distance_transform_edt

brand = Path(__file__).resolve().parents[1] / 'public/brand'
original = brand / 'jamjar-logo.png'
output = brand / 'jamjar-logo-transparent.png'
probe = subprocess.check_output(['ffprobe', '-v', 'error', '-show_entries',
                                 'stream=width,height', '-of', 'json', str(original)])
dimensions = json.loads(probe)['streams'][0]
width, height = dimensions['width'], dimensions['height']
raw = subprocess.check_output(['ffmpeg', '-v', 'error', '-i', str(original),
                               '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-'])
rgb = np.frombuffer(raw, np.uint8).reshape(height, width, 3)
ink = np.ptp(rgb, axis=2) > 4
core = binary_erosion(ink, iterations=3)
nearest = distance_transform_edt(~core, return_distances=False, return_indices=True)
foreground = rgb[tuple(nearest)].astype(float)

# The matte is nearly neutral. Channel differences cancel its brightness,
# including the gray gradient at the bottom of the source image.
chroma = rgb.astype(float) - rgb.mean(axis=2, keepdims=True)
ink_chroma = foreground - foreground.mean(axis=2, keepdims=True)
alpha = np.sum(chroma * ink_chroma, axis=2) / np.maximum(np.sum(ink_chroma**2, axis=2), 1)
alpha = np.clip(alpha, 0, 1)
alpha[~ink] = 0
alpha[core] = 1
foreground[core] = rgb[core]
foreground[alpha<.5/255] = 0
rgba = np.dstack((foreground, np.rint(alpha*255))).astype(np.uint8)
subprocess.run(['ffmpeg', '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'rgba',
                '-s', f'{width}x{height}', '-i', '-', '-frames:v', '1', str(output)],
               input=rgba.tobytes(), check=True)
