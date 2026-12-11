# Assignment 2: GRABMyo EMG Gesture Recognition

This project builds a reproducible seven-class EMG gesture classifier and evaluates it on people and a session that are fully excluded from model development. The source notebook is `Assignment_2_EMG_Gesture_Recognition.ipynb`; `Assignment_2_EMG_Gesture_Recognition_Colab_Run.ipynb` preserves the uploaded executed run and outputs.

The companion [PDF methods report](output/pdf/Assignment_2_EMG_Gesture_Recognition_Report.pdf) explains each pipeline stage and includes labeled diagrams plus nine visualizations exported from the completed Colab run: training signals, RMS, PSD, filtered signals, feature distributions/correlations, confusion matrix, per-class F1, and participant accuracy. Regenerate it with `python build_report.py` after installing the requirements.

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

The uploaded Colab notebook has recorded successful outputs for all 31 code cells on Python 3.13.18. Its setup found all 6,321 selected headers and 3,724 train/test signal files; dataset completeness and split checks passed. Three model procedures completed using the five participant-grouped folds. The Random Forest search used `n_iter=1`, a single preset, so its result is a baseline rather than a tuned optimum. Raw recordings, generated CSV files, and trained model binaries are not stored in this GitHub copy; the values below are transcribed from the completed Colab outputs.

The selected model was chosen by training-only grouped-CV macro F1, before the independent test set was evaluated.

| Model | Grouped-CV macro F1 (mean ± SD) |
|---|---:|
| Logistic Regression (selected) | 0.8901 ± 0.0236 |
| SVM | 0.8726 ± 0.0200 |
| Random Forest (single preset in the run) | 0.8239 ± 0.0214 |

The downloaded Colab snapshot used shortened search grids for runtime: two C values for Logistic Regression, two C values for RBF-SVM, and `RandomizedSearchCV(n_iter=1)` for Random Forest. The Random Forest value is therefore a single-preset baseline, not a tuned optimum. The main project notebook retains the broader 16-iteration Random Forest search; that full search still needs a Colab rerun before treating the three-family comparison as complete.

| Independent test metric | Result |
|---|---:|
| Accuracy | 0.9265 (454 / 490) |
| Macro precision | 0.9271 |
| Macro recall | 0.9265 |
| Macro F1 | 0.9264 |
| Balanced accuracy | 0.9265 |

Each of the seven gestures contributed 70 test trials:

| Gesture | Precision | Recall | F1 |
|---|---:|---:|---:|
| Wrist Extension | 1.0000 | 0.9857 | 0.9928 |
| Wrist Flexion | 0.9054 | 0.9571 | 0.9306 |
| Forearm Supination | 0.9692 | 0.9000 | 0.9333 |
| Forearm Pronation | 0.8806 | 0.8429 | 0.8613 |
| Hand Open | 0.8592 | 0.8714 | 0.8652 |
| Hand Close | 0.9577 | 0.9714 | 0.9645 |
| Rest | 0.9178 | 0.9571 | 0.9371 |

Per-participant test accuracy (49 trials each), from participants 34–43: 0.8367, 1.0000, 1.0000, 0.7755, 1.0000, 0.9388, 0.9592, 0.9796, 0.8571, 0.9184. Participant 37 was lowest; participants 35, 36, and 38 were correct on all 49 trials.

The test set combines unseen participant identity with Session 3. It cannot isolate participant and day/electrode-placement effects, and its scores were not used to change preprocessing or select the model.

The assignment states that accuracy is not graded. Method validity, grouped cross-validation, no participant leakage, and interpretation of unseen-person/unseen-session results take priority. The final test set must not be used to adjust any model or preprocessing choice.

## Generated outputs

After a successful notebook run, the project contains:

- `models/logistic_regression.joblib`, `models/svm.joblib`, `models/random_forest.joblib`, and `models/best_model.joblib`.
- `results/feature_data/training_features.csv` and `results/feature_data/test_features.csv`.
- `results/model_comparison/grouped_cv_model_comparison.csv`.
- `results/metrics/final_test_metrics.csv`, `per_class_metrics.csv`, and `per_participant_accuracy.csv`.
- `results/figures/` contains nine exported run figures: `raw_signal_gestures.png`, `rms_by_gesture.png`, `welch_psd_by_gesture.png`, `raw_vs_filtered.png`, `training_feature_distributions.png`, `training_feature_correlations.png`, `confusion_matrix.png`, `per_class_f1.png`, and `per_participant_accuracy.png`.
- `config/preprocessing_config.json`.

The simultaneous holdout of participant identity and recording day means the test result combines inter-participant differences with session/electrode-placement shifts; this split cannot isolate those effects. Whole-trial handcrafted features also omit within-trial temporal evolution.

## References

- Pradhan, A., He, J. & Jiang, N. (2022). Multi-day dataset of forearm and wrist electromyogram for hand gesture recognition and biometrics. *Scientific Data*, 9, 733. [https://doi.org/10.1038/s41597-022-01836-y](https://doi.org/10.1038/s41597-022-01836-y).
- GRABMyo v1.1.0. [PhysioNet dataset page](https://physionet.org/content/grabmyo/1.1.0/).
