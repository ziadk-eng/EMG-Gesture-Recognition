# Assignment 2: GRABMyo EMG Gesture Recognition

This project builds a reproducible seven-class EMG gesture classifier and evaluates it on people and a session that are fully excluded from model development. The notebook is `Assignment_2_EMG_Gesture_Recognition.ipynb`.

The companion [PDF methods report](output/pdf/Assignment_2_EMG_Gesture_Recognition_Report.pdf) explains each pipeline stage and includes a labeled diagram for the dataset, exploration, preprocessing, features, split, grouped cross-validation, model tuning, and evaluation. Signal plots in the report are explicitly marked schematic where the data were not available. Regenerate it with `python build_report.py` after installing the requirements.

The official GRABMyo dataset is hosted by [PhysioNet, release 1.1.0](https://physionet.org/content/grabmyo/1.1.0/). The assignment cites Pradhan, He & Jiang, *Scientific Data* 9, 733 (2022), DOI [10.1038/s41597-022-01836-y](https://doi.org/10.1038/s41597-022-01836-y). The source release is 9.4 GB uncompressed.

## Dataset

GRABMyo contains 43 participants, three recording sessions on different days, 17 gesture IDs, seven trials per gesture/session, 5-second recordings at 2048 Hz, and 32 channels. The project selects gesture IDs 11–17 and the first 16 source columns only (F1–F16; Python indices 0–15). Every selected trial should have shape 10,240 × 16 after channel selection.

| ID | Gesture |
|---:|---|
| 11 | Wrist Extension |
| 12 | Wrist Flexion |
| 13 | Forearm Supination |
| 14 | Forearm Pronation |
| 15 | Hand Open |
| 16 | Hand Close |
| 17 | Rest |

The notebook reads `.hea` and `.dat` records with WFDB. Its expected folder layout is:

```text
data/grabmyo/1.1.0/
├── Session1/session1_participant1/...
├── Session2/session2_participant1/...
└── Session3/session3_participant1/...
```

## Download and installation

In Colab, open `Assignment_2_EMG_Gesture_Recognition.ipynb` and run the setup cell near the top. It installs WFDB plus the small download helpers, then fetches the assignment subset from the official [PhysioNet v1.1.0 release](https://physionet.org/content/grabmyo/1.1.0/): 6,321 selected `.hea` headers and 3,724 `.dat` training/test recordings. The setup caches files in `data/grabmyo/1.1.0`, reuses complete files on reruns, and skips unused signal files. The full release is 9.4 GB uncompressed; it is not downloaded.

For a local run, install all project dependencies, then either run the same setup cell (requires internet) or download/extract the full release so the three `Session` folders are inside `data/grabmyo/1.1.0`. PhysioNet also lists `physionet download grabmyo --version 1.1.0` and `wget -r -N -c -np https://physionet.org/files/grabmyo/1.1.0/` for the complete database.

Use Python 3.10 or newer, then run from this project directory:

```bash
python -m pip install -r requirements.txt
jupyter lab
```

Open `Assignment_2_EMG_Gesture_Recognition.ipynb` and run from top to bottom. The setup cell provisions the data subset before imports and checks; the later completeness cell verifies all 129 participant/session groups. If you stored a full release elsewhere, update `DATASET_ROOT` in Section 4.

## Pipeline stages

1. **Dataset and metadata:** scan the selected gesture headers, parse participant/session/gesture/trial metadata, and check all 129 participant/session groups for 49 selected records.
2. **Exploration:** plot raw training examples in time and frequency, plus representative trial amplitude summaries.
3. **Preprocessing:** apply a fixed fourth-order zero-phase 20–450 Hz Butterworth bandpass. A 50 Hz notch is disabled by default; raw traces are not normalized per recording. Feature scaling for Logistic Regression and SVM is learned inside each CV fold.
4. **Features:** create one vector per full trial with 28 features per channel: six time-domain, seven frequency-domain, and fifteen level-four `db4` wavelet energy features. Training-only feature distributions and selected-feature correlations are visualized.
5. **Fixed split and leakage controls:** train on participants 1–33, Sessions 1–2 (3,234 trials); test on participants 34–43, Session 3 (490 trials). Exclude participants 1–33/Session 3 and participants 34–43/Sessions 1–2 (2,597 selected records). Assertions verify these counts and that participant sets do not overlap.
6. **Model development:** compare Logistic Regression, SVM, and Random Forest. Use five-fold `StratifiedGroupKFold` with participant ID as the group. Every fold is checked for participant separation and the presence of all seven classes. Search selects by training-only macro F1 and reports fold variation.
7. **Final evaluation:** select the model using grouped-CV macro F1 before reading test signals. Evaluate the selected model once on the fixed test set. Report accuracy, macro precision/recall/F1, balanced accuracy, confusion matrix, per-class F1, and per-participant accuracy.

### Preprocessing and feature details

The fixed bandpass suppresses slow baseline/motion components below 20 Hz and high-frequency components above 450 Hz. Forward-backward filtering avoids phase delay. No test data are used to pick filter settings. The optional notch remains off because a line-frequency notch can also remove real signal content. `StandardScaler` is included in the Logistic Regression and SVM pipelines, so means and scales are fitted on each CV training fold; the final selected pipeline is refitted on all training data. Random Forest uses no feature scaling.

Time-domain features are MAV, RMS, waveform length, thresholded zero crossings, thresholded slope sign changes, and variance. Frequency-domain features are mean/median frequency, total power, and four fixed-band powers (20–60, 60–120, 120–250, 250–450 Hz). Time-frequency features are raw, relative, and log energies for the approximation and four detail coefficient groups of a level-four `db4` wavelet transform.

The classifiers are tuned with macro F1 as the primary selection metric. Logistic Regression varies `C`, solver, class weighting, and maximum iterations. SVM varies linear/RBF kernel, `C`, class weighting, and RBF `gamma`. Random Forest uses reproducible randomized search over estimator count, maximum depth, minimum split/leaf size, maximum features, and class weighting.

## Results

The repository does not include raw GRABMyo signals or trained outputs. Metrics below remain pending until a complete notebook run generates the CSV files under `results/`; no values are fabricated. After a successful run, transfer the values from `results/model_comparison/grouped_cv_model_comparison.csv` and `results/metrics/final_test_metrics.csv` into this table:

| Selected model | Best grouped-CV macro F1 (mean ± fold SD) | Test accuracy | Test macro precision | Test macro recall | Test macro F1 |
|---|---:|---:|---:|---:|---:|
| Pending dataset execution | Not computed | Not computed | Not computed | Not computed | Not computed |

The assignment states that accuracy is not graded. Method validity, grouped cross-validation, no participant leakage, and interpretation of unseen-person/unseen-session results take priority. The final test set must not be used to adjust any model or preprocessing choice.

## Generated outputs

After a successful notebook run, the project contains:

- `models/logistic_regression.joblib`, `models/svm.joblib`, `models/random_forest.joblib`, and `models/best_model.joblib`.
- `results/feature_data/training_features.csv` and `results/feature_data/test_features.csv`.
- `results/model_comparison/grouped_cv_model_comparison.csv`.
- `results/metrics/final_test_metrics.csv`, `per_class_metrics.csv`, and `per_participant_accuracy.csv`.
- `results/figures/confusion_matrix.png`, `per_class_f1.png`, and `per_participant_accuracy.png`.
- `config/preprocessing_config.json`.

The simultaneous holdout of participant identity and recording day means the test result combines inter-participant differences with session/electrode-placement shifts; this split cannot isolate those effects. Whole-trial handcrafted features also omit within-trial temporal evolution.

## References

- Pradhan, A., He, J. & Jiang, N. (2022). Multi-day dataset of forearm and wrist electromyogram for hand gesture recognition and biometrics. *Scientific Data*, 9, 733. [https://doi.org/10.1038/s41597-022-01836-y](https://doi.org/10.1038/s41597-022-01836-y).
- GRABMyo v1.1.0. [PhysioNet dataset page](https://physionet.org/content/grabmyo/1.1.0/).

