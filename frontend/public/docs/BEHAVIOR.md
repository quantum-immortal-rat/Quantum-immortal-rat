# Behavioral learning and evaluation

The temporal model is a CPU-capable PyTorch GRU with 48 hidden units. Input history
contains body velocity, heading sine/cosine, speed, body-validity mask and each
landmark's body-relative 2D coordinates and confidence. Missing landmarks are masked.
The heads predict activity class, next 2D displacement and log remaining annotated
activity duration. Training uses reviewed intervals; unreviewed intervals are ignored.

The fixed label vocabulary includes walking, running, turning, grooming, sleeping,
eating, exploring and resting. Runtime masks classes that lack usable observed
training clips. It does not synthesize unsupported behaviors from a generic rig.

## Splits

With at least three input videos, the last video is test, penultimate is validation,
and the others train. Otherwise each source is split chronologically 70/15/15 with
a full context-window purge between partitions. Input scaling fits only training
windows. Validation cross-entropy selects the checkpoint; test metrics are evaluated
once after selection. Pose smoothing is performed offline before splits; the purge
is longer than the default seven-frame smoothing support.

This prevents adjacent overlapping context windows from being casually shuffled
between training and test. It does not eliminate all domain dependence. Prefer
whole-session, whole-animal and independent-camera holdouts for stronger validation.

## Actual outputs

- Held-out accuracy and macro F1 over represented target classes.
- Confusion matrix with explicit class order and test sample count.
- Next-displacement RMSE in **normalized 2D image units**, not millimeters or 3D.
- Remaining-duration MAE in seconds against reviewed interval endings.
- Epoch losses, partitions, split method, seed, source pose hashes and model hash.

These metrics remain absent until training completes. They are not a whole-animal
"behavioral similarity percentage" and do not prove biological equivalence. An
apparently high score on a single-class dataset is not evidence of generalization.

## Independent generation

Immortal Mode uses the model's conditional class probabilities, sampled by physical
hardware-derived bits. Another hardware draw selects one of that class's observed
training-partition segments. The segment's duration and temporal features update the
agent history and next decision time; placement in the virtual arena is generated.
Observed segment durations constitute an empirical, potentially censored duration
distribution. The duration head also predicts remaining annotated state duration.
This release does not claim a full generative musculoskeletal dynamics model.

The source video/start, sampled state, model hash, probability vector, context hash,
all consumed bit IDs, generated placement and new state are recorded per decision.
No independently sampled action starts if the hardware buffer is exhausted. Existing
motion can finish, then the rat freezes and the pause reason is displayed.

## Persistence and safe artifacts

Checkpoints contain tensors and simple data structures. Loading uses
`torch.load(..., weights_only=True)` after matching the expected file SHA-256.
Do not replace checkpoint files with untrusted artifacts. Operator authentication
is required for training and model attachment; no arbitrary pickle upload endpoint
is provided. Training runs in the separate worker, not the HTTP request handler.
