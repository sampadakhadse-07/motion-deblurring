# Data sources

## Test images (`images/`)

`lena.png`, `boat.png`, `barbara.png`, `house.png`, `cameraman.png`, `peppers.png`: 256 × 256, 8-bit
grayscale. These standard test images are from the Set12 test set of the DnCNN repository
(https://github.com/cszn/DnCNN, folder `testsets/Set12`). They are used by Part A
(`part_a_blur_estimation/run_part_a.py`), Part B (`part_b_restoration/run_part_b.py`) and the tests.

## Tuning images (`tuning/`)

`kodim01.png`, `kodim05.png`, `kodim08.png`, `kodim13.png`, `kodim19.png`, `kodim23.png`: from the Kodak
PhotoCD PCD0992 set (Kodak Lossless True Color Image Suite), converted to grayscale and cropped to
512 × 512. They are used **only to tune parameters** (the guard thresholds of K(u,v) + guard and the
regularisation weight λ of the boundary-aware deconvolution, `part_c_video/tune_lambda.py`), **never for test
results**.

## Source video (`video/`)

`16951167_3840_2160_30fps.mp4`: “Urban Aerial View of Residential District” by Altaf Shah, Pexels
(https://www.pexels.com/video/urban-aerial-view-of-residential-district-39746015/), free to use under the
Pexels licence. In Part C every frame is converted to grayscale, downscaled to 960 × 540 and blurred
synthetically with a known PSF, so that the sharp frames and the true blur are known.

## Demo images of the web application (`../web_application/samples/`)

Barbara, Boat and Cameraman are the Set12 images above. Parrots, Buildings and River are from the same Kodak
PhotoCD PCD0992 set, converted to grayscale and cropped to 512 × 512. The blurred versions are made by
`web_application/scripts/make_samples.py`; they are demonstration inputs only.
