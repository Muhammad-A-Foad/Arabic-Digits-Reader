from base64 import b64encode
from io import BytesIO

from flask import Flask, render_template, request
from PIL import Image, ImageOps

from digits import DEFAULT_MODEL, MODEL_NAMES, load_model, prepare, predict_features

app = Flask(__name__)
app.config['MAX_CONTENT_LENGTH'] = 8 * 1024 * 1024
models = {name: load_model(name) for name in MODEL_NAMES}


@app.context_processor
def selector():
    selected = request.args.get('model', DEFAULT_MODEL)
    return dict(choices=MODEL_NAMES, selected=selected if selected in models else DEFAULT_MODEL)


@app.get('/health')
def health():
    return 'ok'


@app.errorhandler(413)
def too_large(error):
    return render_template('index.html', error='Choose an image smaller than 8 MB.'), 413


@app.route('/', methods=['GET', 'POST'])
def home():
    if request.method == 'GET':
        return render_template('index.html')

    upload = request.files.get('image')
    if not upload:
        return render_template('index.html', error='Choose a PNG or JPG first.'), 400

    try:
        with Image.open(upload.stream, formats=['JPEG', 'PNG']) as source:
            if source.width * source.height > 16000000:
                return render_template('index.html', error='Use a photo under 16 megapixels.'), 400
            image = ImageOps.exif_transpose(source).convert('RGBA')
            # Treat transparent backgrounds like white paper.
            photo = Image.new('RGB', image.size, 'white')
            photo.paste(image, mask=image.getchannel('A'))
    except (OSError, ValueError, Image.DecompressionBombError):
        return render_template('index.html', error='Could not read this PNG or JPG.'), 400

    try:
        features = prepare(photo)
        predictions = {key: predict_features(model, features) for key, model in models.items()}
    except ValueError as error:
        return render_template('index.html', error=str(error)), 400

    # Return a small preview without saving uploaded files on the server.
    photo.thumbnail((450, 450))
    preview = BytesIO()
    photo.save(preview, format='PNG')
    return render_template('index.html', preview=b64encode(preview.getvalue()).decode(),
                           predictions=predictions, number=predictions[DEFAULT_MODEL][0],
                           arabic=predictions[DEFAULT_MODEL][1], confidence=predictions[DEFAULT_MODEL][2])


if __name__ == '__main__':
    app.run(port=3501)
