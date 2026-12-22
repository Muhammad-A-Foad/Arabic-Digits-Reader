from pathlib import Path

import joblib
import numpy as np
from PIL import Image, ImageFilter, ImageOps
from scipy import ndimage

ARABIC = '٠١٢٣٤٥٦٧٨٩'
MODELS = Path(__file__).parent / 'models'


def _small(image):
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


def prepare(image, cutoff=75):
    # Photos are 28x28 only after this step, so small inputs come from the dataset.
    if image.size == (28, 28):
        return _small(image)

    photo = image.convert('RGB')
    photo.thumbnail((600, 600))
    pixels = np.array(photo, dtype=float)
    red, green, blue = pixels[:, :, 0], pixels[:, :, 1], pixels[:, :, 2]

    # Coloured pen: keep the blue ink and drop the grey paper and ruled lines.
    ink = np.clip(blue - (red + green) / 2, 0, None)
    if ink.max() < 20:
        # Black pen: compare every pixel with a blurred copy of the paper.
        gray = photo.convert('L')
        flat = np.array(gray, dtype=float)
        background = np.array(gray.filter(ImageFilter.GaussianBlur(25)), dtype=float)
        ink = np.clip(background - flat, 0, None)
        if ink.max() < 5:
            ink = np.clip(flat - background, 0, None)
    if ink.max() < 5:
        raise ValueError('Please use a clear image with a visible digit.')

    ink = ink / ink.max()
    mask = ink > np.percentile(ink, cutoff)
    labels, count = ndimage.label(mask)
    if count == 0:
        raise ValueError('Please use a clear image with a visible digit.')

    # Keep the largest blob: that is the digit.
    sizes = np.bincount(labels.ravel())
    sizes[0] = 0
    mask = labels == int(sizes.argmax())
    rows, columns = np.where(mask)
    digit = Image.fromarray((mask[rows.min():rows.max() + 1, columns.min():columns.max() + 1] * 255).astype('uint8'))

    # Fit the digit inside 22 x 22 without stretching it.
    digit = ImageOps.contain(digit, (22, 22))
    canvas = Image.new('L', (28, 28))
    canvas.paste(digit, ((28 - digit.width) // 2, (28 - digit.height) // 2))
    return np.array(canvas, dtype='float32').flatten() / 255


MODEL_NAMES = {'svm': 'SVM (RBF)', 'ann': 'Neural network (ANN)', 'logistic': 'Logistic regression'}
DEFAULT_MODEL = (MODELS / 'selected.txt').read_text().strip()


def load_model(name=DEFAULT_MODEL):
    if name not in MODEL_NAMES:
        raise ValueError('Unknown classifier.')
    return joblib.load(MODELS / (name + '.joblib'))


def predict_digit(model, image):
    return predict_features(model, prepare(image))


def predict_features(model, features):
    number = int(model.predict([features])[0])
    confidence = None
    if hasattr(model, 'predict_proba'):
        confidence = float(model.predict_proba([features]).max())
    return number, ARABIC[number], confidence
