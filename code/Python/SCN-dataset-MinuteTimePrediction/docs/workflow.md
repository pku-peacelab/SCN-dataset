# Workflow

## Input

A single mouse-level MATLAB MAT file provides:
- `Fb` or `dff`: fluorescence matrix;
- `label.realtime`: timestamp for each imaging frame.

The fluorescence matrix is transposed to Frames × Neurons. The selected number of neurons is configurable.

## Time-label construction

1. Parse each `label.realtime` timestamp using `%Y-%m-%d %H-%M-%S.%f`.
2. Extract hour and minute.
3. Assign first-appearance integer IDs to unique `(hour, minute)` pairs.
4. Group IDs using integer division by 30.

## Segmentation and model input

1. Divide the fluorescence trace into non-overlapping 20-frame segments.
2. Retain segments whose frames all have the same time class.
3. Convert segment arrays from Samples × Frames × Neurons to Samples × Neurons × Frames for the 1D CNN.

## Training

1. Perform an 80/20 stratified random split at segment level.
2. Fit `StandardScaler` on training samples only.
3. Train the residual 1D CNN using Adam and cross-entropy loss.
4. Evaluate classification accuracy on the held-out test segments.
5. Save model weights, scaler parameters, training history, and time-label mapping.
