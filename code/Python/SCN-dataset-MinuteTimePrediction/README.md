# SCN Minute/Time Prediction from Calcium Imaging

## 1. Overview

This repository provides a deep-learning pipeline for decoding time-related information from suprachiasmatic nucleus (SCN) neuronal calcium-imaging recordings.

The pipeline uses neuronal fluorescence signals and synchronized timestamps to classify temporal categories. It supports two fluorescence input types: baseline fluorescence (`Fb`) and normalized fluorescence change (`dff`, ΔF/F). Timestamp information is read directly from the `realtime` column of the MATLAB `label` table in the same data file as the fluorescence matrix.

The number of input neurons can be configured. The pipeline constructs time labels from the recorded clock time, extracts fixed-length neuronal activity segments, standardizes the input data, and trains a one-dimensional residual convolutional neural network (1D ResNet).

## 2. Repository Structure

```text
MinuteTimePrediction/
├── README.md
├── requirements.txt
├── src/
│   └── minute_time_prediction.py
└── docs/
    └── workflow.md
```

## 3. Input Data

The pipeline reads one mouse-level MATLAB `.mat` file containing the selected fluorescence matrix and a `label` table.

### 3.1 Fluorescence signal

Two input variables are supported:

| Variable | Description |
|---|---|
| `Fb` | Baseline fluorescence signal |
| `dff` | Normalized calcium fluorescence signal (ΔF/F) |

The fluorescence matrix is transposed during loading and represented as **Frames × Neurons**. The selected number of neurons is taken from the first columns of this matrix. The number of available neurons may differ between animals.

### 3.2 Timestamp information

The `label` table must contain a `realtime` column with one timestamp for each imaging frame.

The expected timestamp format is:

```text
yyyy-MM-dd HH-mm-ss.SSS
```

Example:

```text
2024-06-03 13-43-45.847
```

The date is used when parsing the timestamp. The time-label encoding uses the clock-hour and clock-minute fields.

The fluorescence frame count and timestamp count must match.

## 4. Time-Label Processing

The timestamp associated with each imaging frame is parsed to obtain its hour and minute.

The time-label construction proceeds as follows:

1. Extract the `(hour, minute)` pair from each timestamp.
2. Assign an integer ID to each unique pair in order of first appearance in the recording.
3. Convert the pair IDs into classification labels by integer division by the configured group size.

The default group size is 30:

```python
class_label = pair_id // 30
```

Thus, each class contains 30 consecutive unique `(hour, minute)` pairs in order of first appearance. When the recording contains one unique pair per clock minute in chronological order, this corresponds to nominal 30-minute categories.

This encoding is based on the order of unique clock-time pairs, rather than directly calculating elapsed time from the start of the recording. Recordings that cross midnight, contain missing minutes, or contain non-chronological timestamps should therefore be checked before interpreting the class labels.

## 5. Temporal Segmentation

The fluorescence recording is divided into non-overlapping segments of a fixed number of frames.

The default segment length is 20 frames. A segment is retained only when all frames within that segment share the same time-class label. Segments that cross a class boundary are excluded.

At a sampling frequency of 2.22 Hz, a 20-frame segment spans approximately 9.01 seconds.

The resulting data have the following dimensions:

- Fluorescence matrix: **Frames × Neurons**
- Segmented data: **Samples × Segment frames × Neurons**
- Model input: **Samples × Neurons × Segment frames**
- Segment labels: one class label per sample

## 6. Model Architecture

The classifier is a one-dimensional residual convolutional neural network.

| Component | Configuration |
|---|---|
| Input | Configurable number of neurons × segment length |
| Initial convolution | `N` input channels to 32 channels |
| Residual block 1 | 32 to 64 channels |
| Residual block 2 | 64 to 128 channels |
| Temporal pooling | Three max-pooling operations |
| Fully connected layer | 256 units |
| Dropout | 0.5 |
| Output layer | One logit per time class |

Here, `N` is the number of selected neurons. It is determined from the selected fluorescence matrix and the neuron-selection setting.

## 7. Training Configuration

The default training configuration is:

| Parameter | Default value |
|---|---:|
| Training set | 80% |
| Test set | 20% |
| Data splitting | Stratified random segment-level split |
| Random seed | 42 |
| Batch size | 32 |
| Optimizer | Adam |
| Learning rate | 0.001 |
| Loss function | Cross-entropy |
| Training epochs | 20 |
| Segment length | 20 frames |
| Time-label group size | 30 unique time pairs |
| Sampling frequency | 2.22 Hz |
| Fluorescence input | `dff` |
| Number of neurons | First 50 neurons |

Feature standardization is performed using `StandardScaler`. The scaler is fitted using the training data only and then applied to the test data.

## 8. Installation

Python 3 and the packages listed in `requirements.txt` are required.

Install the dependencies with:

```bash
pip install -r requirements.txt
```

The pipeline uses:

- NumPy
- SciPy
- scikit-learn
- PyTorch
- h5py

CUDA-enabled PyTorch is used automatically when a compatible GPU is available; otherwise, computation runs on the CPU.

## 9. Usage

Run the script from the repository root directory.

### 9.1 Select the fluorescence signal and neuron count

The input signal and number of neurons can be selected through command-line arguments.

Use `dff` and the first 50 neurons:

```bash
python src/minute_time_prediction.py \
    --mat-file "data/Control_VgatCre/Control_Mouse01.mat" \
    --signal dff \
    --n-neurons 50 \
    --output results/minute_time_prediction_dff_50 \
    --epochs 20
```

Use `Fb` and the first 100 neurons:

```bash
python src/minute_time_prediction.py \
    --mat-file "data/Control_VgatCre/Control_Mouse01.mat" \
    --signal Fb \
    --n-neurons 100 \
    --output results/minute_time_prediction_Fb_100 \
    --epochs 20
```

Use `dff` and all available neurons:

```bash
python src/minute_time_prediction.py \
    --mat-file "data/Control_VgatCre/Control_Mouse01.mat" \
    --signal dff \
    --n-neurons all \
    --output results/minute_time_prediction_dff_all \
    --epochs 20
```

### 9.2 Configure the default settings

The default settings can also be changed in the configuration section at the beginning of `src/minute_time_prediction.py`:

```python
FLUORESCENCE_MAT = Path("data/Control_VgatCre/Control_Mouse01.mat")
FLUORESCENCE_VARIABLE = "dff"
N_NEURONS = 50
```

Set `FLUORESCENCE_VARIABLE` to either `"Fb"` or `"dff"`.

Set `N_NEURONS` to a positive integer to use the first specified number of neurons, or set it to `None` to use all available neurons.

The command-line arguments `--mat-file`, `--signal`, `--n-neurons`, `--output`, and `--epochs` can be used to override the corresponding runtime settings.

## 10. Output Files

For each run, the output directory contains:

| File | Description |
|---|---|
| `minute_time_resnet.pt` | Trained model weights, model dimensions, label mapping, and run configuration |
| `standard_scaler.npz` | Mean, scale, and variance parameters fitted on the training data |
| `training_history.json` | Epoch-wise training loss, test accuracy, and run configuration |
| `time_label_mapping.json` | Mapping between clock-hour/minute pairs, integer pair IDs, and target classes |

Use a separate output directory for each combination of fluorescence signal, neuron count, and other experimental settings to avoid overwriting previous results.

## 11. Methodological Considerations

### 11.1 Interpretation of time classes

The default label group size is 30 unique `(hour, minute)` pairs. This represents nominal 30-minute categories only when the timestamp sequence contains one unique pair per minute in chronological order.

Because the class IDs are assigned in order of first appearance, missing minutes, repeated recording intervals, non-chronological timestamps, or recordings spanning a date transition may affect the interpretation of the resulting classes. The timestamp sequence and generated class mapping should be inspected for each recording.

### 11.2 Train/test separation

The default implementation uses a stratified random split at the segment level. Since segments originate from the same continuous recording, temporally adjacent segments may be assigned to different subsets. This can lead to temporal dependence between training and test data and may overestimate generalization performance.

For an evaluation of generalization to unseen time periods or animals, a chronological split or a recording-/animal-level holdout is preferable.

### 11.3 Model evaluation

The implementation reports classification accuracy on the held-out test segments. The training loss is recorded for each epoch. The current pipeline does not use a separate validation set, early stopping, or learning-rate scheduling.

## 12. Reproducibility

For reproducible analyses, retain the output files from each run and report the following settings:

- Input MAT file and fluorescence variable (`Fb` or `dff`);
- Number of selected neurons;
- Sampling frequency;
- Segment length;
- Time-label group size;
- Train/test split and random seed;
- Batch size, optimizer, learning rate, and number of epochs;
- Python and package versions.

The model checkpoint and saved scaler contain the information needed to identify the model configuration and reproduce the input standardization used during training.
