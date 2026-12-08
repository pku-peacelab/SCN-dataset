# Sleep/Wake CNN Workflow

1. Load `Fb` or `dff` and the MATLAB `label` table from the same MAT file.
2. Extract `label.sleeping` and validate its binary encoding (0 = wake, 1 = sleep).
3. Match the fluorescence frame dimension to the label count.
4. Select the requested number of neurons.
5. Extract fixed-length segments with uniform sleep/wake labels.
6. Split segments into stratified training and test sets.
7. Standardize each neuronal channel using training-set statistics.
8. Train the two-layer 1D CNN using Adam and weighted binary cross-entropy.
9. Evaluate overall test performance and performance across elapsed-time bins.
10. Save the trained model, preprocessing parameters, configuration, and metrics.
