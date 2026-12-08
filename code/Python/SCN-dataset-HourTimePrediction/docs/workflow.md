# Hourly Time Prediction Workflow

1. Load the selected fluorescence variable (`Fb` or `dff`) and the MATLAB `label` table from the same MAT file.
2. Extract the `realtime` column from `label`.
3. Parse each timestamp and extract its clock-hour field (0–23).
4. Assign the same class to matching clock hours across recording dates.
5. Align the hourly labels with fluorescence frames.
6. Divide the recording into non-overlapping segments and retain only segments with a uniform hourly label.
7. Split the segments into stratified training and test sets.
8. Fit `StandardScaler` on training data and transform both subsets.
9. Train the 1D ResNet using Adam and cross-entropy loss.
10. Evaluate test accuracy and save the model, scaler, label mapping, and training history.
