# Arabic Digit Reader

Upload one handwritten Eastern Arabic digit (٠ ١ ٢ ٣ ٤ ٥ ٦ ٧ ٨ ٩) as a PNG or JPEG. The page shows your image, the predicted digit and its numeric class. For models with probabilities it also shows confidence. The saved model runs on CPU. No API key, database or training at startup.

## Try it locally

From the repository root with Python 3.13:

```powershell
python -m venv .venv
.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
python app.py
```

On Linux activate with `source .venv/bin/activate`. Open http://localhost:3501. Ordinary phone photos work, on plain or ruled paper: the preparation removes the paper and the ruled lines and crops to the digit itself, so one large digit in the centre of the frame gives the best result. The classifier always chooses a class for visible ink, even if the image is not a digit.

Or run the container:

```sh
docker build -t arabic-digits .
docker run --rm -p 127.0.0.1:3501:8000 arabic-digits
```

## Deploy on Dokploy

1. Create an Application and select `Muhammad-A-Foad/Arabic-Digits-Reader`, branch `feat/digit-reader`.
2. Select **Dockerfile**, path `Dockerfile`, build context `.` (repository root). Deploy.
3. Point the domain's DNS at the VPS. In Domains, route `/` to container port **8000** over HTTP. Enable HTTPS at Dokploy. Check `/health` returns `ok` and upload a photo.

For live camera access, open the HTTPS domain on your phone (localhost also works on the same computer). Allow camera access, frame just one digit inside the square and tap Capture. Only the framed square is submitted. If live access is unavailable, use the phone photo picker or upload a tightly framed picture. The model reads one digit per image, not entire sheets.

The container uses Gunicorn and the checked-in `models/` files. No persistent volume is required. After retraining, publish the new model files together with `selected.txt` and redeploy.

## Follow the machine learning steps

1. Install `python -m pip install -r requirements-training.txt` in the same environment. Open [project.ipynb](project.ipynb) in VS Code with the Jupyter extension and select that environment.
2. Download [Arabic Handwritten Digits Dataset, mloey1 (Kaggle)](https://www.kaggle.com/datasets/mloey1/ahdd1) as `data.zip` beside the notebook. Leave it zipped. Run cells in order. The last cell also works by itself with the supplied models: call `show_digit('photo.jpg')`.
3. Inspect the sample grid and class counts. [digits.py](digits.py) contains the same pixel preparation used by training and [app.py](app.py). Only the Kaggle CSV needs transposing. The model sees 784 normalized pixel values. Photos go through the same function: the ink is separated from the paper by colour (or, for black ink, by the difference against a blurred copy of the paper) and the crop is taken around the largest connected blob. 28x28 dataset rows skip that step and use the original preparation, so the training and test numbers are unchanged.
4. Compare logistic regression, linear/RBF SVM and a fully connected neural network (`MLPClassifier`). Remove duplicate training rows and exact matches with test images, then reserve 15% for validation. To keep the lab short, each model uses the same stratified 12,000 remaining examples. Highest validation accuracy selects each family's settings and the live model. All three are tested on the same official 10,000 images. See `results/` for timings, macro metrics and plots.
5. To load one classifier directly use `joblib.load('models/ann.joblib')` after importing `joblib`. Other names: `logistic`, `svm`. `digits.load_model()` reads the selected name. No fitted preprocessing objects are needed.

## External evaluation and submission

Have at least five people each write all ten digits. Save one per file in `external_test/images/`. Copy `external_test/labels.example.csv` to `external_test/labels.csv` and replace the example rows with all filenames and labels. Do not use these photos for tuning. Run the external section with the frozen models. Compare `results/external_comparison.csv` with `results/test_comparison.csv` and discuss the actual mistakes.

Keep the photos, labels and external plots in the private course submission, along with the report and slides. Clear notebook outputs containing personal photos before publishing changes.

References: [scikit-learn classifiers](https://scikit-learn.org/stable/supervised_learning.html), [Pillow](https://pillow.readthedocs.io/), [Flask](https://flask.palletsprojects.com/). AI assistance was used to draft the implementation and documentation.
