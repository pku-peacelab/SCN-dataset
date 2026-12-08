# SomaSeg: SCN Neuron Soma Segmentation

## 1. Overview

This folder contains the supplied SomaSeg workflow for identifying and segmenting neuronal somata in two-photon imaging data. The workflow combines image preprocessing, Mask R-CNN-based instance segmentation, post-processing, and ROI/mask output.

The supplied implementation includes MATLAB scripts and helper functions, a Python inference script, a pretrained Mask R-CNN weights file, and the `mrcnn` Python package source.

This README documents the contents and execution interfaces visible in the supplied source archive. It does not imply that the workflow has been independently tested or that all external dependencies are included.

## 2. Repository Contents

```text
SomaSeg/
├── main_SomaSeg.m
├── somaseg_MaskRCNN.m
├── generateMskSet_MaskRCNN.m
├── inference_2pDataBatch.py
├── mask_rcnn_balloon_0020.h5
├── somaseg_MaskRCNN_paras.mat
├── neuro.sh
├── functions/
│   ├── neuron_stackDetection.m
│   ├── ParameterRevision_forMskSet.m
│   ├── removeOverlaps_nonMaxSuppressionTMP.m
│   ├── superellipsefit.m
│   └── other image-processing helpers
└── mrcnn/
    ├── config.py
    ├── model.py
    ├── utils.py
    ├── visualize.py
    └── parallel_model.py
```

The `mrcnn/` directory contains the Mask R-CNN implementation included in the supplied archive. The `.h5` file is the supplied model weights file.

## 3. Processing Workflow

Based on the supplied MATLAB source, the processing workflow is:

1. `main_SomaSeg.m` identifies processed TIFF folders and calls `somaseg_MaskRCNN.m` for each input folder.
2. `somaseg_MaskRCNN.m` reads TIFF image sequences and constructs average-intensity and correlation-image stacks.
3. `generateMskSet_MaskRCNN.m` preprocesses the images, writes image files for Python inference, and invokes the Mask R-CNN inference script on Windows.
4. `inference_2pDataBatch.py` loads the pretrained weights and performs instance-segmentation inference, saving `MaskRCNN_result.mat`.
5. MATLAB post-processing combines detections from average and correlation images, removes overlapping masks, applies mask refinement, and saves/draws the resulting ROIs.

The exact behavior depends on the options structure (`opt`) supplied by the calling project.

## 4. Main Entry Points

### 4.1 MATLAB entry point

```matlab
main_SomaSeg(OUTPUTPATH, opt)
```

`OUTPUTPATH` is the project output root. `opt` is the options structure expected by the surrounding project. The supplied `main_SomaSeg.m` uses fields including:

- `opt.method_neuronidentification`
- `opt.method_motioncorrection`
- `opt.CellVideoFolderName`
- `opt.collection.processedvideo`
- `opt.collection.filetype`
- `opt.cellidentification`
- `opt.saveroi`

The full options structure is not defined within this SomaSeg archive; it is expected to be provided by the larger analysis project.

### 4.2 MATLAB segmentation function

```matlab
somaseg_MaskRCNN(inputpath, outputpath, opt)
```

This function reads TIFF files from `inputpath`, generates average and correlation image stacks, calls Mask R-CNN inference, post-processes the masks, and saves ROI results under `outputpath`.

### 4.3 Python inference script

```bash
python inference_2pDataBatch.py
```

The script reads paths from `somaseg_MaskRCNN_paras.mat`, loads `mask_rcnn_balloon_0020.h5`, performs Mask R-CNN inference on the generated JPG images, and writes `MaskRCNN_result.mat` to the configured result directory.

## 5. Input Data

The MATLAB workflow expects TIFF files in the processed-video folder selected by the parent project configuration.

The TIFF file extension and folder naming are controlled by fields in `opt`, including:

- `opt.collection.filetype`
- `opt.CellVideoFolderName`
- `opt.collection.processedvideo`

The source also uses average-intensity images and correlation images as two input representations for neuron detection.

## 6. Output Data

The supplied code indicates the following intermediate and final outputs:

- JPG images prepared for Mask R-CNN inference;
- `MaskRCNN_result.mat`, containing Python inference results;
- refined segmentation masks;
- saved ROI sets through `SaveRoiSet`;
- cell/ROI visualization outputs through `drawAllCells`.

The exact output directory structure is controlled by the calling project and its `opt` configuration.

## 7. Requirements and Dependencies

The supplied source indicates the use of:

### MATLAB

- MATLAB;
- Image Processing Toolbox functions, including image filtering, morphology, watershed, connected-component labeling, and image I/O;
- project-specific functions referenced by the MATLAB scripts, including `tifread`, `SaveRoiSet`, and `drawAllCells`;
- the complete options structure (`opt`) from the parent project.

### Python

The inference script imports:

- OpenCV (`cv2`);
- NumPy;
- SciPy;
- scikit-image;
- Matplotlib;
- TensorFlow/Keras-compatible components required by the included Mask R-CNN implementation.

The exact compatible Python, TensorFlow, Keras, CUDA, and cuDNN versions are not specified in the supplied archive. They must be recovered from the original working environment or established through compatibility testing before claiming reproducibility.

## 8. Configuration and Portability Notes

The supplied source contains machine-specific absolute paths, including paths under Windows directories. These paths must be adapted before running the workflow on another computer.

The MATLAB and Python components exchange paths through `somaseg_MaskRCNN_paras.mat`. The MATLAB code writes this file, and the Python script reads it to locate the image collection and result directories.

The supplied Windows branch in `generateMskSet_MaskRCNN.m` launches Python through a Conda environment named `maskrcnn`. The non-Windows branch is commented out in the supplied source. The included `neuro.sh` also contains machine-specific Conda, MATLAB Runtime, and CUDA paths.

Therefore, the supplied archive should be treated as a project-specific implementation rather than a plug-and-play, platform-independent package.

## 9. Known Issues to Resolve Before Execution

The following items were identified by static inspection of the supplied files and should be checked against the original working project:

1. `somaseg_MaskRCNN.m` contains the statement `...;image1` immediately after a `tifread` call. If `image1` is not a defined variable, this will cause a MATLAB error and should be checked.
2. `somaseg_MaskRCNN.m` and `generateMskSet_MaskRCNN.m` contain hard-coded absolute paths. These must be replaced with paths appropriate to the target machine.
3. `generateMskSet_MaskRCNN.m` invokes the Python inference script only in its Windows branch; the non-Windows invocation is commented out.
4. The MATLAB code calls project-specific functions such as `SaveRoiSet`, `tifread`, and `drawAllCells`. These dependencies are not all included in this archive.
5. The archive does not specify a complete tested software environment or dependency lock file.
6. The included Mask R-CNN source and pretrained weights should be checked for their original license, provenance, and redistribution permissions before making the repository public.

These observations are based on source inspection; the pipeline has not been executed as part of this packaging step.

## 10. Citation and Acknowledgements

When using this project-specific segmentation workflow, cite the associated SCN study and this repository. Add the final publication citation and repository DOI when available.

The included `mrcnn/` code identifies Matterport, Inc. and references the MIT License in its source headers. However, a complete upstream license file was not present in the supplied archive. Obtain and include the applicable license and attribution notices before redistribution.

## 11. Contact

For questions about the project-specific SomaSeg workflow, contact the corresponding authors of the associated SCN study.
