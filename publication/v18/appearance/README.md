# Standalone exploratory appearance analysis

Use Python 3.12. The inputs and source identities are listed in sources.txt. The archived source code has an MIT license. Identical code blobs can occur in different snapshots. targets.py verifies the Stage 3 v001 metadata hashes. The p3 script documents the old analysis and is not invoked. No source photograph, Zenodo image or pickle cache is distributed.

## Recompute predictions using supplied training-fold targets

Run from the extracted folder. Install the packages in requirements.txt. Run python compare.py followed by python verify.py. These steps do not need images. summary.csv reports pooled ratios, counts improved, omit-one-fold ranges and all six ratios. A denotes background mean, contrast and Laplacian variance. AS adds two strip indicators. AS_linear and AS_spline vs AS are the planned primary comparisons. AS_linear vs linear is the reverse comparison. A_linear and A_spline vs A are exploratory. Scores are specific to each fold. Do not fit across folds. Width was standardized on training components. Negative and positive shape scores refer to fold-specific projections.

## Rebuild from the original photograph

Use a fresh copy. Run in Bash with the following commands. Verify the source checksum in extract.py. Only load a local cache produced by your own run.

```sh
set -e
source env.sh
curl -fsSL https://upload.wikimedia.org/wikipedia/commons/3/31/Great_Isaiah_Scroll.jpg -o source.jpg
python extract.py source.jpg
python validate.py source.jpg
python targets.py
python compare.py
python verify.py
```

The initial extraction here used NumPy 2.3.5, pandas 2.2.3 and SciPy 1.17.0. Subsequent analysis used the archived versions in requirements.txt. Floating point and clustering differences can occur across platforms. Inspect results/stage3_checks.csv before interpreting outputs. source.jpg is credited to Ardon Bar Hama via Wikimedia Commons. results/pixel_checks.csv uses zero-based, half-open crop coordinates. The validation tests fixed predictor measurements and crop origins. It cannot establish the acquisition history of the images.

Column regression uses component weights, intercept and unweighted training-column standardization of appearance predictors. The spline has four basis columns including intercept and interior knots at training-column terciles. The six test sets cover all 52 eligible columns once, with adjacent physical columns buffered out of training. Pooled error ratios divide the sum of weighted squared errors by the corresponding baseline sum. See plan.md for the original pre-existing analysis proposal. This is exploratory work. The code for this follow-up and its interpretation were developed using OpenAI tools as disclosed in Methods.

Before running the image analysis, compare the downloaded JPEG with the SHA-256 recorded in extract.py. The source URL and citation are listed in the parent README. plan.md preserves the earlier proposal verbatim, including its original audit language and file paths. It describes the state before the follow-up.
