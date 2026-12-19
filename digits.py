from pathlib import Path

import joblib
import numpy as np
from PIL import Image, ImageOps

ARABIC = '٠١٢٣٤٥٦٧٨٩'
MODELS = Path(__file__).parent / 'models'


def prepare(image):
    # Work with white ink on a black background, like the training CSV.
    gray = image.convert('L')
    gray.thumbnail((600, 600))
    pixels = np.array(gray, dtype=float)
    if np.median(pixels) > 127:
        pixels = 255 - pixels

    # Remove faint background noise, keeping even a small dot (Arabic zero).
    pixels -= np.median(pixels)
    if pixels.max() < 15:
        raise ValueError('Please use a clear image with a visible digit.')
    pixels = np.clip(pixels / pixels.max(), 0, 1)
    pixels[pixels < 0.25] = 0
    ink = Image.fromarray((pixels * 255).astype('uint8'))
    digit = ink.crop(ink.getbbox())

    # Fit the digit inside 22 x 22 without stretching it.
    digit = ImageOps.contain(digit, (22, 22))
    canvas = Image.new('L', (28, 28))
    canvas.paste(digit, ((28 - digit.width) // 2, (28 - digit.height) // 2))
    return np.array(canvas, dtype='float32').flatten() / 255


def load_model():
    name = (MODELS / 'selected.txt').read_text().strip()
    return joblib.load(MODELS / (name + '.joblib'))


def predict_digit(model, image):
    features = prepare(image)
    number = int(model.predict([features])[0])
    confidence = None
    if hasattr(model, 'predict_proba'):
        confidence = float(model.predict_proba([features]).max())
    return number, ARABIC[number], confidence
