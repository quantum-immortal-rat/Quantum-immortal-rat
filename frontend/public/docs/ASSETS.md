# Assets, permissions and scientific scope

## Included licensed assets

### Actual laboratory rat footage

- Martinez, Maria Cecilia; Zold, Camila Lidia; Coletti, Marcos Antonio; Murer, Mario
  Gustavo; Belluscio, Mariano Andrés. eLife article 74929, Video 1: **Behavior in a
  late training session of an adolescent rat**.
- Article: https://doi.org/10.7554/eLife.74929
- Original file: https://cdn.elifesciences.org/articles/74929/elife-74929-video1.mp4
- License: CC BY 4.0; see the article XML/license and
  `models/research-video-provenance.json`.
- Species/subject: adolescent Long-Evans laboratory rat, prerecorded research
  footage. 1280×720, 30 fps, 53 seconds.
- SHA-256: `487a1beead000d77ee83fc466afdb3ec583700e3dc2397c5cc2cd9d69b96f4af`.

The original MP4 is unchanged. `rat-poster.jpg` is a compressed still extracted
from its first frame. The rat is in an overhead/oblique operant chamber, and parts
are occluded by apparatus/headstage. Full paws/tail are not consistently visible.
**No pose labels or ground-truth 3D are supplied for this clip.** It is used as an
authentic recording reference, not as evidence of completed pose reconstruction.

### Observation playback

The displayed Rat7M source is documented below; the separate eLife clip remains
an archived licensed test/reference asset. Playback is prerecorded. A shared
observatory epoch anchors the elapsed session and video phase across refreshes.
The public dashboard has no unrelated quantum reference dataset. Only completed
IMMORTAL RAT telemetry can populate its quantum charts.

### Rat GLB

- **Brown Rat**, by **vinish.dev**, CC BY 4.0.
- https://vinish.dev/free-3d-models/rabbits-mice-and-squirrels#brown-rat
- https://vinish-models.pages.dev/rabbits-mice-and-squirrels/brown-rat.glb
- License: https://creativecommons.org/licenses/by/4.0/
- SHA-256: `4610b8b95cac4352337207f0de02afc850b76da73e512e8797fb431fe70ff6fd`.
- 32 bones, 1 skin; +Y up, +Z forward, meter units. Bone hierarchy/rest transforms
  and asset copyright are recorded in `models/rat-provenance.json`.

The binary is unchanged. Runtime material display and pose retargeting modify its
presentation. It is an artist-created model, not a scan or anatomical calibration
of the animal in the included footage. Its generic animation clips are **not played
as measured behavior**. The MIT code license does not replace the asset's CC BY
attribution requirements.

## Optional larger research dataset

Monsees et al., **Estimation of skeletal kinematics in freely moving rodents**,
Nature Methods (2022), DOI https://doi.org/10.1038/s41592-022-01634-9.
Associated Dryad data: https://doi.org/10.5061/dryad.g4f4qrfsw, CC0.
It includes multi-camera recordings and detections/estimated skeletal data, but
archives are multiple gigabytes and are not bundled here. Confirm subject,
calibration and corresponding clip before using any export as ground truth.

Rat7M redistribution is supported by versioned DataCite CC BY 4.0 metadata,
recorded in models/rat7m-video-provenance.json.

## Scientific boundaries

- Computational behavioral representation is the preserved object.
- No animal's consciousness is claimed to have transferred.
- No biological immortality or experimental validation of quantum immortality.
- No demonstrated quantum computational advantage.
- A prerecorded video is labeled prerecorded; no fake live laboratory feed.
- 2D measurements, interpolation, generated placement and estimated depth are
  distinguished. Green wireframes are not physical reconstruction evidence.
- Behavioral metrics are calculated only after real training/evaluation, with
  labels and partitions disclosed. Test-fixture metrics never appear as research.
- Raw quantum hashes establish record integrity, not standalone hardware origin.

## Current long observation: Rat7M

The displayed source is now Subject 4, Day 1, camera 6, from the versioned Rat7M
research dataset, DOI 10.6084/m9.figshare.13767502.v1. Versioned DataCite rights
metadata confirms CC BY 4.0. Attribution, source file URLs and MD5 checksums are
recorded in models/rat7m-video-provenance.json.

The 33 consecutive segments are joined in original frame-index order at their
native timing, then transcoded to 768x606 H.264 at 30 fps. Duration: 959.5 seconds
(15 minutes 59.5 seconds). No segment is repeated or slowed to extend duration.
There are no editorial caption overlays in inspected frames at 10, 300, 600, 750
and 900 seconds. The original experiment includes lighting changes; the final
portion is darker. The animal wears motion-capture markers. This footage is not
the original eLife specimen. Published head/spine markers drive the artist rig
within the label coverage described in VISION.md.

Reproduce with python scripts/reproduce_rat7m.py. The compressed recording lives
in ignored .data/ locally and as a public static media asset on Vercel.
No video upload option is presented to visitors.
