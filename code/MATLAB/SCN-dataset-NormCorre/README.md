# SCN NoRMCorre Motion-Correction Pipeline

## Overview

This folder contains the MATLAB workflow supplied for motion correction of calcium-imaging TIFF data, together with the included NoRMCorre implementation.

The custom workflow provides four processing modes:

- `nointerp_singlechannel`: single-channel processing.
- `nointerp_multichannels`: multi-channel processing.
- `nointerp_nonrigid`: non-rigid motion correction.
- `nointerp_betweentif`: processing across TIFF files.

The workflow uses the NoRMCorre MATLAB implementation in `NoRMCorre-master/`. Depending on the selected mode and configuration, the pipeline uses rigid or non-rigid motion correction.

## Folder contents

- `factory.m`: configuration-driven entry point.
- `main_NormCorre.m`: function entry point accepting input path, output path, and options.
- `video_alignment_nointerp_*.m`: processing implementations for the four modes listed above.
- `LoadData.m`, `LoadImgSeq.m`: TIFF/image-sequence loading helpers.
- `Sortnat_Name.m`, `sort_nat.m`: natural filename sorting helpers.
- `correlation_image.m`: correlation-image helper.
- `config*.json`: example configuration files. Machine-specific paths have been replaced with placeholders.
- `NoRMCorre-master/`: included upstream NoRMCorre MATLAB source and its license.

## Requirements

- MATLAB.
- Image Processing Toolbox functions used by the workflow, including `imread`, `imfinfo`, and TIFF-related functions.
- The included NoRMCorre dependencies.
- Sufficient RAM and disk space for the TIFF stacks and generated outputs.

The exact MATLAB release and toolbox versions used for the original analysis should be added here if available.

## Input data organization

The workflow expects TIFF files arranged in folders according to the selected configuration. The exact folder names are controlled by fields such as:

- `factory.datapath`
- `factory.taskpath`
- `CellVideoFolderName`
- `CellVideo_Template`
- `collation.cellvideo`
- `collation.processedvideo`
- `video.filetype`

Review the selected JSON configuration and adapt these values to your own directory structure before running the pipeline.

## Configuration

The JSON configuration files are examples derived from the supplied project configuration. Original machine-specific absolute paths have been removed and replaced with:

- `EDIT_THIS_INPUT_DATA_ROOT`
- `EDIT_THIS_OUTPUT_TASK_ROOT`

Replace both placeholders with valid paths on your computer.

Available example configurations:

| Configuration | Processing mode |
|---|---|
| `config_nointerp_singlechannel.json` | Single-channel |
| `config_nointerp_multichannels.json` | Multi-channel |
| `config_nointerp_nonrigid.json` | Non-rigid |
| `config_nointerp_betweentif.json` | Between-TIFF processing |
| `config.json` | Default example; configured for non-rigid processing |

Important: the configuration files preserve the parameters supplied in the uploaded project. They should be checked against the actual TIFF folder structure before use.

## Running the pipeline

1. Open MATLAB.
2. Set the MATLAB Current Folder to this directory.
3. Edit the selected JSON configuration file and replace the two path placeholders.
4. Check that the TIFF input folders and channel/template names match the configuration.
5. Run:

```matlab
factory
```

The `factory.m` script reads `config.json`. To use another configuration, either rename the selected configuration to `config.json` after backing up the original, or update the configuration filename in `factory.m`.

The alternative function entry point is:

```matlab
main_NormCorre(INPUTPATH, OUTPUTPATH, opt)
```

Here, `INPUTPATH`, `OUTPUTPATH`, and `opt` must follow the structure expected by `main_NormCorre.m` and the selected processing function.

## Output

The processing scripts construct output folders under the configured output root. Depending on the selected mode, the workflow may generate:

- motion-corrected TIFF files;
- average images (`AvgAll`);
- maximum-projection images (`MaxAll`);
- correlation images (`CorAll`);
- estimated motion shifts (`Shifts`);
- original average images (`OriginalAvg`).

The exact outputs depend on the selected mode and input organization.

## Important reproducibility notes

- This repository contains the code as supplied, with machine-specific paths removed from the example JSON files. The processing algorithms have not been independently benchmarked or revalidated as part of this packaging step.
- Before using the pipeline for a new dataset, test it on a small representative TIFF subset and verify image dimensions, channel ordering, output alignment, and boundary behavior.
- The uploaded source contains several mode-specific scripts and configuration conventions. Do not assume that every configuration is interchangeable across all modes.
- Record the MATLAB version, toolbox versions, selected configuration file, and parameter values used for each analysis.
- Do not overwrite raw TIFF data. Write corrected outputs to a separate output directory.

## Relationship to upstream NoRMCorre

This workflow includes the MATLAB NoRMCorre implementation in `NoRMCorre-master/`.

Please cite the original NoRMCorre paper when using the underlying algorithm:

Pnevmatikakis, E. A., & Giovannucci, A. (2017). NoRMCorre: An online algorithm for piecewise rigid motion correction of calcium imaging data. *Journal of Neuroscience Methods*, 291, 83–94. https://doi.org/10.1016/j.jneumeth.2017.07.031

The upstream source includes its own `README.md` and `license.txt`. Retain these files when redistributing the included upstream code and review the license terms in `NoRMCorre-master/license.txt`.

## Citation of this project

Please cite the associated SCN study and this repository when using the project-specific workflow. Add the final publication citation and repository DOI here when available.

## Contact

For questions about the project-specific workflow, contact the corresponding authors of the associated SCN study.
