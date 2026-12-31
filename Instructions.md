# NIR Calibration and Transfer: instructions

## Install (Anaconda Prompt, inside this folder)
    conda create -n nir python=3.12 -y
    conda activate nir
    pip install -r requirements.txt

## Run
1. Copy the 7 scanner CSV files (names ending in the scanner number) and `Reference values.xlsx` into `data/raw/`.
2. `jupyter notebook NIR_Chemometrics_Complete_Analysis.ipynb`
3. Kernel -> Restart & Run All.

Or without the browser:

    jupyter nbconvert --to notebook --execute --inplace NIR_Chemometrics_Complete_Analysis.ipynb

Outputs: `outputs/` (CSV files, report.html), `models/model.joblib`, `inference.py`.

## Inference with the saved model
    python inference.py models/model.joblib data/raw/Scanner_41.csv 2

In Python:

    import joblib, inference
    bundle = joblib.load("models/model.joblib")
    scans = inference.load_scanner("data/raw/Scanner_41.csv").loc[[2]]
    print(inference.predict_one(bundle, 41, scans))

Spectra are linearly interpolated onto the training model's wavenumber grid. Only load model files you trust.

## Assumptions
- First CSV column is the reading ID; the other 257 headers are wavenumbers. An all-empty extra column is dropped.
- Scanner spectra are interpolated onto a shared 257-point grid within the wavenumber range covered by all scanners.
- Six scanner 74 standard spectra are used only if bias correction is selected (`USE_74_STANDARDS`).
- The deployment limit (half the reference SD) is our own proposal.

## AI use
Claude wrote the notebook; ChatGPT was used to explain the task.
How I checked one suggestion: (write your own check here, e.g. the shared IDs in the leakage table).
