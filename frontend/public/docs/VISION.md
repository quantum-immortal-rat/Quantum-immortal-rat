# Video, pose and retargeting

## Automatic reference playback

`scripts/prepare_rat7m_pose.py` verifies the curated video SHA-256 and the
published `mocap-s5-d1.mat` and `mocap-s5-d2.mat` MD5 checksums, projects finite HeadF/SpineF/SpineM/SpineL
markers using Camera6 calibration and lens distortion, and normalizes against
the native 1328 × 1048 recording. Camera frame indices divided by the documented 30 Hz capture rate give the
corrected timestamps. The MP4 encoding metadata says 120 FPS; it is kept as a
separate provenance field and is not used as the measurement clock. Public pose
samples are retained at 10 Hz with interpolation across short measured intervals.
The static viewer loads this public pose automatically, verifies its video hash,
and samples at decoded video-frame timestamps. Authenticated imported pose takes
precedence when attached to the matching recording.

Each session's native label timestamps are offset by its start in the video
program. Missing markers and uncovered times display TRACKING GAP and retain the
last root transform. An empty boundary frame prevents cross-session interpolation.
Confidence 1 here means a finite published marker, not a
detector probability. HeadF is a head marker, not the nose. No paw or tail
positions are inferred from limb markers. This release uses projected 2D
head/spine positions to move an artist rig; it does not reproduce full 3D anatomy.
Source: https://figshare.com/articles/dataset/13739233/1 (CC BY 4.0).

## Inputs and permissions

Use authorized MP4 (H.264 recommended) or WebM. Uploads require an explicit rights
declaration and permission/license text. Remote imports are off by default; the
operator must allowlist a trusted HTTPS hostname. Private/reserved addresses,
non-443 ports and redirects are rejected. Apply network egress controls when
deploying an import service; do not allowlist untrusted domains.

Video processing runs offline. The web server does not run an untrained detector
or fabricate landmark positions to make an animation appear synchronized.

## DeepLabCut

Install and train DeepLabCut using its [official documentation](https://deeplabcut.github.io/DeepLabCut/).
Use a separate, compatible tracker environment; DLC/SLEAP GPU dependencies are
not forced into the production web image. Install this project's core package in
that environment if invoking its offline CLI.

Import an existing single-animal DLC CSV:

```sh
python -m vision.preprocess --video rat.mp4 --dlc-csv ratDLC.csv --mapping bodyparts.json --output rat.pose.json --model-artifact snapshot.pt
```

Or invoke installed, trained DLC inference:

```sh
python -m vision.preprocess --video rat.mp4 --dlc-config path/to/config.yaml --mapping bodyparts.json --output output/rat.pose.json --model-artifact path/to/snapshot.pt
```

The CSV parser accepts scorer/bodypart/coordinate headers and likelihoods.
Configuration and tracking-output hashes are distinct from weights hashes. If no
weights artifact is supplied, `model_sha256` remains null; configuration hashes
are never mislabeled model weights. The operator is responsible for supplying
the actual weights selected by the tracker configuration.

Example mapping (`bodyparts.json`; adapt to your trained labels):

```json
{"snout":"nose","left_ear":"ear_left","right_ear":"ear_right","mid_back":"spine_mid","tail_root":"tail_base","left_front":"front_left_paw","right_front":"front_right_paw","left_hind":"hind_left_paw","right_hind":"hind_right_paw"}
```

## SLEAP

Follow [SLEAP installation and training](https://sleap.ai/). Direct invocation
requires the `sleap-track` executable in that environment; `.slp` import requires
`sleap-io`.

```sh
python -m vision.preprocess --video rat.mp4 --sleap-predictions predictions.slp --mapping bodyparts.json --output rat.pose.json
python -m vision.preprocess --video rat.mp4 --sleap-model path/to/trained_model --mapping bodyparts.json --output rat.pose.json
```

Frames with multiple unidentified instances are excluded rather than choosing an
animal randomly. Prediction confidence must exist; no confidence score is invented
for outputs that do not contain it. Separate multi-animal identities upstream.

## Pose contract

```json
{"schema":"immortal.pose/v1","coordinate_system":"normalized_image","depth_source":"not-measured","provenance":{"method":"DeepLabCut output import","video_sha256":"...","model_sha256":null},"frames":[{"time":0,"landmarks":{"nose":{"x":0.5,"y":0.4,"confidence":0.93},"tail_base":null}},{"time":0.033333,"landmarks":{"nose":{"x":0.51,"y":0.4,"confidence":0.91},"tail_base":null}}]}
```

Landmarks: nose, ears, head, spine front/mid/rear, four paws, tail base, six tail
segments and body center. Missing landmarks are null. Body center may be explicitly
derived from observed spine positions. Strictly increasing timestamps are in
seconds; coordinates are normalized by actual video width/height.

Low confidence, non-finite and out-of-image detections are missing. Linear
interpolation is limited to 0.25 seconds by default and carries a reduced endpoint
confidence plus `interpolated=true`. Savitzky-Golay smoothing operates only within
contiguous observed/short-interpolated spans. Long gaps remain missing.

## 3D limitations

The included rig is an artist's rat, not this rat's measured anatomy. A single
camera measures two image-plane dimensions. The renderer assumes a 1.2-unit arena
plane, paws at estimated floor height and bone-length constraints. Root heading
comes from body-to-nose image direction; constrained inverse kinematics aims limbs
at visible paw targets, and measured tail directions rotate tail bones. Missing
joints are not called measured. The video and overlay share the same aspect ratio
and playback timestamp, including seeks.

This is **estimated skeletal lifting**, not exact 3D reconstruction. A calibrated
multi-camera reconstruction, independently validated anatomical parameters, and
appropriate ground truth are required for accurate physical 3D claims. None is
implied by the green wireframe.

Grooming, eating, turning, walking/running and tail movement can be represented
only to the extent the relevant landmarks and reviewed labels exist. A video-only
"sleeping" label is not a physiological sleep-stage measurement; prefer resting
unless additional validated measurements support that label.
