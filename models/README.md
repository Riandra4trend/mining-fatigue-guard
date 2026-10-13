# Models

Model files are downloaded here and never committed (`.gitignore` keeps only this file).

| File | Source | Licence | Used by |
| --- | --- | --- | --- |
| `face_landmarker.task` | MediaPipe Face Landmarker, float16 bundle from `storage.googleapis.com/mediapipe-models` | Apache License 2.0 (Face Mesh V2 model card) | `edge/edge_agent/landmarks/mediapipe_provider.py` |

Download it with `npm run models` (or `uv run python scripts/download_models.py`). About 3.6 MB.

The Face Mesh V2 model card lists "human life-critical decisions" as out of scope and describes the model as optimised
for smartphone selfie video. This prototype therefore treats it as a replaceable component behind the
`LandmarkProvider` interface: a production cab system needs a landmark model validated on in-cab, near-infrared
footage of operators, and a safety assessment of the whole alarm chain.

The tests and the demo do not need the file. The synthetic landmark stream drives the whole pipeline, and the one
MediaPipe integration test is skipped when the file is missing.
