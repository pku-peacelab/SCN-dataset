# SCN Sleep/Wake Prediction from Calcium Imaging

## 1. Overview

This repository provides a convolutional neural network (CNN) pipeline for predicting sleep and wake states from suprachiasmatic nucleus (SCN) neuronal calcium-imaging recordings.

The pipeline supports baseline fluorescence (`Fb`) and normalized calcium fluorescence change (`dff`, ΔF/F) as model inputs. Behavioral labels are extracted directly from the `sleeping` column of the MATLAB `label` table in the same `.mat` file. No separate CSV label file is required.

The number of input neurons is configurable. The pipeline segments continuous fluorescence recordings into fixed-length windows, retains windows with consistent behavioral labels, standardizes the input data, and trains a one-dimensional CNN classifier.

Label encoding:

- `0`: Wake
- `1`: Sleep

In addition to overall test-set performance, prediction performance is evaluated across consecutive recording-time bins.

## 2. Repository Structure

```text
SleepWakePrediction/
├── README.md
├── requirements.txt
├── src/
│   └── sleep_wake_prediction.py
└── docs/
    └── workflow.md
```

## 3. Input Data

The pipeline reads a single mouse-level MATLAB `.mat` file containing the selected fluorescence signal and a `label` table.

### 3.1 Fluorescence signals

| Variable | Description |
|---|---|
| `Fb` | Baseline fluorescence signal |
| `dff` | Normalized calcium fluorescence signal (ΔF/F) |

The fluorescence matrix must be two-dimensional. The script identifies the frame dimension by matching it to the number of behavioral labels and internally represents the data as **Frames × Neurons**.

The first specified number of neurons can be selected, or all available neurons can be used.

### 3.2 Behavioral labels

Behavioral labels are extracted from `label.sleeping` in the same MAT file.

| Label | Behavioral state |
|---|---|
| `0` | Wake |
| `1` | Sleep |

Each imaging frame must have one corresponding label. The label count must match the fluorescence frame count. Missing, non-numeric, or non-binary labels are rejected.

## 4. Temporal Segmentation

The recording is divided into non-overlapping segments of configurable length. The default segment length is 20 frames.

A segment is retained only if all frames within it have the same behavioral label. If a segment contains both wake and sleep labels, the starting position advances by one frame and the segment is checked again. After retaining a valid segment, the next search begins after that segment, preventing overlap between retained segments.

At a sampling frequency of 2.22 Hz, 20 frames span approximately 9.01 seconds.

Data dimensions:

- Fluorescence matrix: **Frames × Neurons**
- Segmented data: **Samples × Segment frames × Neurons**
- CNN input: **Samples × Neurons × Segment frames**
- Target: one binary sleep/wake label per segment

## 5. Model Architecture

The classifier is a two-layer one-dimensional convolutional neural network (1D CNN).

| Component | Configuration |
|---|---|
| Input | Configurable number of neurons × segment length |
| Convolution 1 | `N` input channels, 128 output channels, kernel size 3 |
| Batch normalization 1 | 128 channels |
| Activation 1 | ReLU |
| Convolution 2 | 128 input channels, 64 output channels, kernel size 3 |
| Batch normalization 2 | 64 channels |
| Activation 2 | ReLU |
| Temporal pooling | Adaptive average pooling to length 1 |
| Output layer | One logit for binary classification |

The input channel count `N` is determined by the selected number of neurons. The model is trained using `BCEWithLogitsLoss`. The positive-class weight is calculated from the wake/sleep composition of the training set.

## 6. Training Configuration

| Parameter | Default value |
|---|---:|
| Training set | 80% |
| Test set | 20% |
| Data splitting | Stratified random segment-level split |
| Random seed | 42 |
| Batch size | 256 |
| Optimizer | Adam |
| Learning rate | 0.001 |
| Loss function | Weighted binary cross-entropy with logits |
| Training epochs | 20 |
| Segment length | 20 frames |
| Sampling frequency | 2.22 Hz |
| Fluorescence input | `dff` |
| Number of neurons | All available neurons |
| Classification threshold | 0.5 |
| Performance time bin | 6 hours |

For each neuron, the mean and standard deviation are estimated using the training set only and then applied to both training and test data.

## 7. Installation

Install the required packages:

```bash
pip install -r requirements.txt
```

The pipeline uses NumPy, SciPy, pandas, scikit-learn, Matplotlib, and PyTorch. CUDA is used automatically when a compatible GPU is available; otherwise, computation runs on the CPU.

## 8. Usage

Run commands from the repository root directory.

### Use dF/F and all available neurons

```bash
python src/sleep_wake_prediction.py \
    --mat-file "data/Control_VgatCre/Control_Mouse01.mat" \
    --signal dff \
    --n-neurons all \
    --output results/sleep_wake_dff_all
```

### Use baseline fluorescence and the first 50 neurons

```bash
python src/sleep_wake_prediction.py \
    --mat-file "data/Control_VgatCre/Control_Mouse01.mat" \
    --signal Fb \
    --n-neurons 50 \
    --output results/sleep_wake_Fb_50
```

### Customize analysis parameters

```bash
python src/sleep_wake_prediction.py \
    --mat-file "data/Control_VgatCre/Control_Mouse01.mat" \
    --signal dff \
    --n-neurons 100 \
    --window 20 \
    --fs 2.22 \
    --bin-hours 6 \
    --batch-size 256 \
    --epochs 20 \
    --lr 0.001 \
    --test-size 0.2 \
    --seed 42 \
    --output results/sleep_wake_dff_100
```

Available arguments:

| Argument | Description |
|---|---|
| `--mat-file` | MATLAB file containing fluorescence data and `label.sleeping` |
| `--signal` | Fluorescence variable: `Fb` or `dff` |
| `--n-neurons` | Number of neurons to use, or `all` |
| `--window` | Number of frames per segment |
| `--fs` | Imaging sampling frequency in Hz |
| `--bin-hours` | Duration of recording-time bins |
| `--test-size` | Fraction of samples assigned to the test set |
| `--seed` | Random seed |
| `--batch-size` | Training batch size |
| `--epochs` | Number of training epochs |
| `--lr` | Learning rate |
| `--threshold` | Probability threshold for sleep classification |
| `--output` | Output directory |
| `--cpu` | Force CPU computation |

## 9. Evaluation

The model is evaluated on the held-out test set.

Overall evaluation includes:

- Classification accuracy;
- Area under the receiver operating characteristic curve (ROC AUC), when both classes are present;
- Confusion matrix.

Test predictions are also grouped into consecutive recording-time bins. The default bin duration is six hours.

For each time bin, the pipeline reports:

- Number of test samples;
- Overall accuracy;
- ROC AUC, when both classes are present;
- Wake accuracy (label 0);
- Sleep accuracy (label 1).

Recording time is calculated from the center frame of each segment:

\[
t_{\mathrm{elapsed}} = \frac{\mathrm{center\ frame}}{f_s \times 3600}
\]

where \(f_s\) is the imaging sampling frequency in Hz.

## 10. Output Files

Each run generates:

| File | Description |
|---|---|
| `sleep_wake_cnn.pt` | Trained CNN weights and model configuration |
| `standardization_parameters.npz` | Per-neuron mean and standard deviation fitted on the training set |
| `training_history.csv` | Epoch-wise training loss |
| `evaluation_metrics.json` | Overall accuracy, AUC, confusion matrix, and sample counts |
| `sleep_wake_accuracy_by_time_bin.csv` | Prediction performance in each recording-time bin |
| `sleep_wake_accuracy_by_time_bin.png` | Accuracy and class-specific accuracy across recording-time bins |
| `run_config.json` | Configuration used for the run |

Use a separate output directory for each combination of fluorescence signal, neuron count, and experimental settings to avoid overwriting previous results.

## 11. Methodological Considerations

### Label alignment

Sleep/wake labels are read directly from `label.sleeping` in the MATLAB file. One label is required for each imaging frame. The label count must match the fluorescence frame count. Labels are encoded as `0` (wake) and `1` (sleep).

### Segment selection

Only segments with a uniform sleep/wake label are retained. Segments containing a behavioral-state transition are excluded. The search advances by one frame after an invalid segment and by the full segment length after a valid segment.

### Class imbalance

The loss function uses a positive-class weight calculated from the number of wake and sleep samples in the training set. This adjusts the contribution of the sleep class according to the class composition of the training data.

### Train/test separation

The default implementation uses a stratified random split at the segment level. Since segments originate from the same continuous recording, temporally adjacent segments may be assigned to different subsets. This can introduce temporal dependence between training and test data and may overestimate generalization performance.

For evaluation of generalization to unseen time periods or animals, a chronological split or recording-/animal-level holdout is preferable.

### Interpretation of time-bin performance

The six-hour bins are based on elapsed recording time from the beginning of the recording, not clock time. Wake and sleep accuracy values represent class-specific accuracy within each bin.

## 12. Reproducibility

For reproducible analyses, retain the output files and report:

- Input MAT file and fluorescence variable (`Fb` or `dff`);
- Behavioral-label source (`label.sleeping`) and label encoding;
- Number of selected neurons;
- Segment length and sampling frequency;
- Train/test split and random seed;
- Batch size, optimizer, learning rate, and number of epochs;
- Classification threshold and performance-bin duration;
- Python and package versions.

The saved model checkpoint, standardization parameters, run configuration, and evaluation files document the model settings and results for each analysis.
