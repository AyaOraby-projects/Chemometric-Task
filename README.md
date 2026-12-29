# NIR Calibration and Transfer Across Scanners

Estimating `TLC/SUM` and `Starch/SUM` from near-infrared (NIR) light, and checking whether a model built on some scanners can be trusted on another.

## Introduction

Laboratory chemical analysis takes time and uses up resources. NIR spectroscopy is fast: a scanner shines light on a sample and records how much is reflected. A calibration model then turns that spectrum into a concentration.

The difficulty is that no two scanners read exactly alike. A model that works well on one instrument may drift on another, and rebuilding it for every new device is expensive.

## Why this project is needed

It answers four practical questions:

1. Can NIR spectra predict these two values well enough to be useful?
2. Does the model still work on a scanner it was not trained on?
3. Can a few standard samples correct the difference between scanners?
4. How can we tell when a prediction should not be trusted?

## The task

Build a model that reads an NIR spectrum and estimates `TLC/SUM` and `Starch/SUM`, both expressed in percentage points. The work has five parts:

1. **Calibrate** on five source scanners (3, 4, 11, 22 and 52).
2. **Validate** the model on samples it has not seen.
3. **Transfer** it to scanner 41, using no more than six standard samples.
4. **Decide** whether the result is good enough, needs correction or needs more reference samples.
5. **Predict** the unlabelled (blind) samples, including on scanner 74, and flag doubtful results.

## Concepts explained

### The measurements

| Concept | Meaning |
|---|---|
| NIR spectroscopy | Measuring how a material reflects near-infrared light |
| Reflectance | The share of light sent back, compared with a reference surface, in percent |
| Wavenumber | The position in the light spectrum, in cm⁻¹ |
| Spectrum | The 257 reflectance values from one scan |
| Reference value | The known value of a sample, used to teach and test the model |
| Repeat | One of three scans of the same sample on the same scanner |
| Blind sample | A sample with no reference value |

### Building the model

| Concept | Meaning |
|---|---|
| Chemometrics | Using statistics to get chemical information from measurements |
| Calibration | A model that turns a spectrum into a concentration |
| PLS (Partial Least Squares) | A regression method that compresses many related channels into a few components |
| Component | One of those compressed patterns. Too few miss information, too many fit noise |
| SNV (Standard Normal Variate) | Centers and scales each spectrum to reduce differences in brightness |
| Baseline | A very simple model, here the training average, that a useful model must beat |

### Testing the model

| Concept | Meaning |
|---|---|
| Training and validation | Data used to build the model, and separate data used to test it |
| Cross-validation | Repeating that split so that every sample is tested once |
| Grouped split | Keeping all scans of one sample on the same side of the split |
| Data leakage | Information from the test data reaching training, which makes results look too good |
| RMSEP | Typical prediction error, giving more weight to large misses. Lower is better |
| MAE | Average size of the error. Lower is better |
| Signed error | Prediction minus reference, showing over- or under-estimation |
| Residual | The error of a single prediction |

### Moving to another scanner

| Concept | Meaning |
|---|---|
| Calibration transfer | Making a model work on a different instrument |
| Standard sample | A sample measured on both the old and new scanners to compare them |
| Kennard-Stone | A way of picking standards that differ as much as possible from each other |
| Bias correction | Subtracting the average shift between scanners from the predictions |

### Trusting the results

| Concept | Meaning |
|---|---|
| Bootstrap | Resampling the samples many times to see how much a result could vary |
| 95% confidence interval | A range showing the uncertainty. If it includes zero, an improvement is not established |
| PCA residual | The part of a spectrum unlike the patterns seen in training |
| Review flag | A warning that a measurement or prediction should be checked |

## Approach

- **Calibration** with Partial Least Squares (PLS), tested with and without SNV preprocessing.
- **Fair validation**, holding out one physical sample at a time so that copies of it never appear in training.
- **Calibration transfer**, using six standard samples to estimate and remove the offset of a new scanner.
- **Uncertainty**, using a bootstrap to test whether an improvement is real or just chance.
- **Safety checks** that flag unusual measurements for review.

## Key insights

**No single preprocessing wins.** SNV improved TLC/SUM (RMSEP 4.84 against 5.96 on the source scanners) but made Starch/SUM slightly worse (5.62 against 5.30).

**Data leakage can badly mislead.** Splitting scans at random gave a TLC/SUM error of 4.00. Keeping each sample together gave 8.12. The first number looks far better, but it is not real performance.

**The calibration transferred within the project limits.** On scanner 41, the error was:

| Target | Model | RMSEP | Limit |
|---|---|---|---|
| TLC/SUM | SNV + PLS | 4.88 | 7.74 |
| Starch/SUM | PLS | 6.08 | 6.35 |

Starch/SUM passes only narrowly. The limit is half the standard deviation of the reference values, a choice made for this project.

**Bias correction was not clearly helpful.** It lowered the error slightly, but the uncertainty intervals included zero, so the original calibration was kept.

**Large errors need investigating.** The worst case missed TLC/SUM by about 17 points on one scanner, while the other scanners did not show a similar error.

## Requirements

Python 3.12 and these packages:

```bash
pip install numpy pandas scipy scikit-learn openpyxl joblib matplotlib seaborn plotly jupyterlab
```

## Getting started

Open `NIR_Chemometrics_Complete_Analysis.ipynb` in Jupyter and run all cells in order. The notebook produces the predictions, a saved model and an interactive report.

## Limitations

- The study uses only 24 labelled samples, so the results are provisional.
- The reported errors may be slightly optimistic, because the same folds were used to choose the model.
- One scanner (74) has no independent accuracy test.
- Some predictions for unlabelled samples are negative and should not be used without follow-up.

## Next steps

- Collect more reference samples, especially for Starch/SUM.
- Test the calibration independently on further scanners.
- Replace the project limit with a tolerance agreed with the people who will use the results.
