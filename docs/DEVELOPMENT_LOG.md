# StyleSync development log

## 21 December 2026 · Day 1

### Previously reported by the developer

The developer reported setting up the repository, using GitHub Copilot in agent mode, creating a Python virtual environment, initializing the FastAPI backend and successfully testing its endpoints. The repository does not establish which edits Copilot made or how the original endpoint tests ran.

### Independently verified during Codex onboarding

- Git showed branch `main` aligned with the locally recorded `origin/main` at `923afd2` (Initial commit). Only `README.md` and `.gitignore` were tracked. Before onboarding, `.gitignore` was modified and `backend/`, `data/`, `docs/`, `frontend/` and `ml/` were untracked. No remote refresh was performed.
- The existing `.venv` identifies Python 3.12.10. FastAPI 0.168.3 and Uvicorn 0.58.0 imported successfully and matched both pins in `backend/requirements.txt`.
- `backend/app/main.py` defines StyleSync API 0.1.0. The backend tests, frontend, data and ML directories contain only placeholders. No SQLite integration or trained model was present.
- Reviewed `.gitignore`. It covers virtual environments, environment secrets, Node dependencies, common database files, designated upload and dataset directories, and common model weights. Files directly under `data/` are not universally ignored.

### Endpoint verification

Codex sent GET requests directly to the FastAPI application through its Python web interface (ASGI) and asserted each status and decoded JSON body. The sandbox stalled while Python created local sockets for its event loop. The checks passed outside the sandbox using the same virtual environment. This tested routing and response serialization without starting a live Uvicorn server.

| Request | Status | JSON response |
| --- | --- | --- |
| `GET /` | 200 | `{"message":"Welcome to StyleSync!"}` |
| `GET /health` | 200 | `{"status":"healthy"}` |

The health route returns a fixed value. It does not check a database or model.

### Documentation completed

Codex read the [original Word document](StyleSync_Product_Vision_v1.0.docx) using Python's ZIP and XML libraries and created [Product Vision v1.0](PRODUCT_VISION.md). All 72 nonempty paragraphs, including table cells, matched in order after removing Markdown formatting. The Word file's SHA-256 checksum was unchanged.

Added [development instructions](../AGENTS.md) and this log. No application code, dependencies or Git history changed.

### Open decisions

- Select a labeled dataset, check its usage terms and define feasible Indian and Western garment classes. Decide how to split evaluation data and what performance is acceptable.
- Define required profile fields, the minimum wardrobe for a recommendation and what to show when no combination fits.
- Decide how to store and delete personal photos and where to deploy the demo. Section 15 schedules deployment but section 17 does not specify a hosting target.
- Keep pre-purchase checks and feedback conditional on integration progress as stated in section 14. Sections 8 and 9 describe their behavior in greater detail.

## 21 December 2026 · Day 1 frontend and API integration

Codex inspected the frontend directory (only `.gitkeep`) and preserved it while setting up React 19.3.1 with JavaScript, Vite 8.4.5 and Tailwind CSS 4.3.5. Node.js was v24.20.0 and npm was 11.19.0. The Vite plugins handle JSX and Tailwind generation. The lockfile records the installed dependency versions.

### Changes

- Built an ivory and plum landing page with a local SVG illustration, responsive navigation, feature cards and a shared preview dialog. Wardrobe, recommendations and profile are marked under development.
- Added a connection indicator that checks on load and every 15 seconds with a five-second timeout. It requires a successful response containing `status: "healthy"` and retries automatically after failures.
- Vite forwards `/api/health` to FastAPI's `/health`. The browser uses one origin, so no backend or CORS change was needed. To use another local backend, set `API_BASE_URL` in `frontend/.env.local` using `.env.example` as a guide and restart Vite. A production host must provide equivalent routing for `/api/`.
- Verified Git ignores `frontend/node_modules/`, `frontend/dist/` and `frontend/.env.local`. Added an ignore rule for the workspace-local npm cache and browser test files under `.stylesync-local/`.

### Commands

Initial installation and verification from the repository root in PowerShell

```powershell
Set-Location frontend
$env:npm_config_cache = "$PWD\..\.stylesync-local\npm"
npm.cmd install react react-dom --no-audit --no-fund
npm.cmd install -D vite @vitejs/plugin-react tailwindcss@4 @tailwindcss/vite@4 --no-audit --no-fund
npm.cmd test
npm.cmd run build
```

Use `npm.cmd ci` instead of the two install commands for a fresh checkout with the lockfile.

Run FastAPI from the repository root in one PowerShell terminal

```powershell
.\.venv\Scripts\python.exe -B -m uvicorn backend.app.main:app --host 127.0.0.1 --port 8000
```

Run Vite from the repository root in a second terminal

```powershell
Set-Location frontend
$env:npm_config_cache = "$PWD\..\.stylesync-local\npm"
npm.cmd run dev
```

Open http://127.0.0.1:5173/ and use Ctrl+C in each terminal to stop.

### Verification and limitations

- Both Node tests passed, covering healthy, unhealthy, HTTP error, malformed JSON and network failure cases. The production build passed.
- Live HTTP requests returned 200 and the expected JSON for FastAPI `/`, FastAPI `/health` and Vite `/api/health`.
- A local headless Chrome check (`node .stylesync-local/check.mjs`, ignored test harness) displayed “Backend unavailable” before FastAPI started, then “Backend connected” without a page refresh. The initial proxy connection refusal was expected.
- The browser layout assertion stopped at desktop width because it compared the 1351 px document against the 1366 px window including the scrollbar. The corrected check compares against the usable width. The rerun was declined. Mobile widths, visual appearance, the final tablet card layout and dialog interactions remain unverified in a browser. Tests and build passed again after the layout adjustment.
- No database, uploads, ranking logic or ML work was performed. No commits or pushes.

### Day 1 follow-up · Approved browser verification

After approval, Codex ran the reviewed `node .stylesync-local/check.mjs` twice without changing the script. Both runs exited successfully. These results resolve the earlier pending browser checks.

- Chrome showed “Backend unavailable” while FastAPI was intentionally stopped and “Backend connected” after startup without a reload. The initial connection refusal was expected. Both FastAPI endpoints and the proxied health route returned HTTP 200 and the expected JSON.
- Document width matched usable width at 1366, 768, 390 and 320 px (1351, 753, 375 and 305 px respectively). All three navigation buttons opened dialogs with matching headings at 320 px.
- Reviewed all four screenshots from each run. The first set showed an isolated arrow on the desktop recommendations card and a lone navigation item at 390 px. Adjusted card typography, kept arrows with their labels and arranged narrow navigation into two balanced rows. The second set confirmed both fixes.
- Reran `npm.cmd test` (2 passed) and `npm.cmd run build` (passed). Confirmed generated files and local configuration remain ignored.
- Screenshots in `.stylesync-local/` cover the first 920 px of each desktop Chrome viewport. They do not show the whole page or open dialogs. Physical touch devices, other browsers and assistive technologies were not tested.

### Day 1 checkpoint · Developer review

The developer reported manually reviewing the landing page and confirming the backend connection indicator. This was a separate check from the automated Chrome runs above.

Codex added Windows setup and verification instructions to the README and expanded Git exclusions for local caches, credentials, private image folders and datasets. Only the directory placeholder under `data/` is intended for Git.

### Day 2 · 22 December 2026 · Myntra manifest

Codex added `ml/build_manifest.py` and ran `.\.venv\Scripts\python.exe ml/build_manifest.py` from the project root. The existing environment had Pillow 13.0.0. Its `load()` method decodes the pixels so a readable header alone cannot qualify an image. The script preserves the catalogue labels and gender, uses project-relative paths and leaves the originals unchanged.

- Of 15,062 matching Apparel products, 15,058 decoded, 4 were missing (39403, 39410, 39401, 39425) and 0 were unreadable.
- Counts by label were Tshirts 6,431, Shirts 3,136, Kurtas 1,839, Tops 1,533, Jeans 564, Shorts 456, Dresses 390, Sarees 427 and Sweatshirts 282. Catalogue gender totals were Men 9,104, Women 5,877 and Unisex 77.
- `.\.venv\Scripts\python.exe -m unittest ml.test_build_manifest` passed one test covering filters, output, missing files, invalid headers and truncated pixels. A separate CSV check matched every output ID, path, label and gender against the catalogue and confirmed the four omitted files were absent.
- `git check-ignore -v` confirmed the CSV and a dataset JPEG match `/data/*`. Git reported the whole Myntra directory ignored and only `data/.gitkeep` tracked under data.
- The classes are unevenly represented. Decoding does not verify label accuracy or distinguish standalone and model-worn images. No training or model evaluation was performed.

### Day 2 · Reproducible train, validation and test splits

Codex ran `.\.venv\Scripts\python.exe ml/split_manifest.py` from the project root with Python 3.12.10. The standard-library script groups files by SHA-256 across all labels, shuffles with seed 42 and assigns larger groups first. Each label reserves about 10% each for validation and testing. The remaining rows go to training.

- All 15,058 product IDs were unique. Train had 12,046 rows, validation 1,506 and test 1,506. Each split had all nine labels. The script prints the full breakdown by label and catalogue gender. Only labels were stratified, so rare gender combinations can be absent.
- There were 320 duplicate groups with 322 extra copies. A separate byte comparison found 14,736 distinct files and no identical files across splits. Visually similar files with different bytes may still cross splits.
- A second run produced byte-identical output. The original manifest checksum stayed unchanged and every original row matched in order after excluding the new split column. Git ignored `data/myntra/manifest_with_splits.csv` via `/data/*`.
- `.\.venv\Scripts\python.exe -m unittest ml.test_split_manifest` passed both tests, including duplicate ID rejection, identical files across labels, split proportions, missing assignments and missing label coverage.

### Day 2 · CUDA classifier smoke test

Codex added `ml/train_classifier.py` and ran `.\.venv\Scripts\python.exe ml/train_classifier.py --smoke-test` from the project root. PyTorch 2.11.0+cu128 and torchvision 0.26.0+cu128 were already installed. The sandbox initially denied creation of the Torch user cache (WinError 5). The approved retry downloaded and hash-checked the official MobileNetV3 Small weights.

- Converted images to RGB and used the default pretrained weight transforms. Fixed IDs 0–8 follow the label order in `ml/build_manifest.py`. Only the new nine-output linear layer trains. Frozen batch normalization stays in evaluation mode.
- NVIDIA GeForce RTX 5060 Laptop GPU, seed 42, batch size 8, zero loader workers. Both batches had shape (8, 3, 224, 224) and logits (8, 9). Training cross-entropy was 2.449378. Backpropagation and one Adam step at 0.001 produced a verified change in classifier weights. Evaluation with gradients disabled gave validation loss 2.221799.
- All five tests passed with `.\.venv\Scripts\python.exe -m unittest ml.test_train_classifier ml.test_build_manifest ml.test_split_manifest`. Git ignores the optional head checkpoint. Full training via `--epochs` and saving were not run. No test images were loaded. These single batches do not measure model quality.

### Day 3 · Full MobileNetV3 Small training, 23 December 2026

Codex started from clean c84ccfc. The original `--help` offered a smoke test or full epochs with a final head save. PyTorch 2.11.0+cu128 ran a CUDA tensor operation on the NVIDIA GeForce RTX 5060 Laptop GPU. Manifest checks confirmed 15,058 unique IDs and paths, nine classes per split, and all train and validation files present. Only manifest metadata was checked for the 1,506 test rows. No test photos were opened or duplicate hashes recomputed.

Codex added validation metrics and selection by highest macro F1 so each class counts equally. From the project root, run `.\.venv\Scripts\python.exe -u ml/train_classifier.py --epochs 10` with the Day 2 data and cached pretrained weights. Each pass uses all 12,046 training and 1,506 validation examples. RGB images use the default pretrained resize, 224px center crop and normalization. With no random augmentation, frozen features can be computed once in batches of 64 and reused in RAM. Dropout remains active for training. Only the nine-output linear layer learns (seed 42, batch 8, cross-entropy, Adam at 0.001).

On Day 4, Codex transcribed the two loss columns from the original Day 3 console output. Training accuracy was never recorded.

| Epoch | Validation accuracy | Macro F1 | Training loss | Validation loss |
|---|---:|---:|---:|---:|
| 1 | 0.875166 | 0.848054 | 0.441992 | 0.358179 |
| 2 | 0.887782 | 0.846529 | 0.312220 | 0.321509 |
| 3 | 0.896414 | 0.862369 | 0.279042 | 0.295469 |
| 4 | 0.887118 | 0.833685 | 0.271039 | 0.310527 |
| 5 | 0.905710 | 0.873377 | 0.257180 | 0.283500 |
| 6 | 0.900398 | 0.865555 | 0.245845 | 0.292300 |
| 7 | 0.888446 | 0.847122 | 0.242808 | 0.318159 |
| **8** | **0.907039** | **0.879562** | **0.235206** | **0.280247** |
| 9 | 0.900398 | 0.868832 | 0.236190 | 0.286808 |
| 10 | 0.905710 | 0.855734 | 0.235973 | 0.285443 |

Epoch 8 got 1,366 right. Rows show true labels and columns 0–8 show predictions in the same order.

| ID | Category | Recall | 0 | 1 | 2 | 3 | 4 | 5 | 6 | 7 | 8 |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 0 | Tshirts | 93.16% |599|1|1|37|0|2|1|0|2|
| 1 | Shirts | 94.90% |4|298|2|7|0|1|1|0|1|
| 2 | Kurtas | 89.13% |2|4|164|6|0|0|8|0|0|
| 3 | Tops | 73.86% |24|3|9|113|0|0|3|0|1|
| 4 | Jeans | 98.21% |0|0|0|0|55|1|0|0|0|
| 5 | Shorts | 100% |0|0|0|0|0|46|0|0|0|
| 6 | Dresses | 64.10% |0|0|8|5|0|0|25|1|0|
| 7 | Sarees | 100% |0|0|0|0|0|0|0|43|0|
| 8 | Sweatshirts | 82.14% |3|1|0|1|0|0|0|0|23|

Codex reloaded the ignored local `ml/models/classifier_head.pt` into the matching pretrained model and independently counted predictions from the original validation images. The matrix and macro F1 matched. All seven tests passed with `.\.venv\Scripts\python.exe -m unittest ml.test_train_classifier ml.test_build_manifest ml.test_split_manifest`, including cached feature equivalence and zero recall. Dresses were often called kurtas or tops, and tops confused with T-shirts. Small classes have uncertain estimates. Validation guided selection. Held-out testing, separate standalone and model-worn scores, and screenshot performance remain unmeasured.

### Day 4 · Evaluation pipeline and validation verification

Codex added `ml/evaluate_classifier.py` and six synthetic tests in `ml/test_evaluate_classifier.py`. Run `.\.venv\Scripts\python.exe -m unittest discover -s ml -v` from the project root. All 13 ML tests passed. The new tests cover known scores with an uneven final batch, inference mode, invalid inputs, checkpoint mismatches and split safeguards using temporary data.

Run `.\.venv\Scripts\python.exe ml/evaluate_classifier.py` for validation (also available as `--split val`). The evaluator checks epoch 8, class IDs, pretrained weight version and the cached weight file's hash prefix. It reuses the training script's validation loader and runs the complete model with dropout disabled and gradients off. Held-out evaluation requires both explicit test selection and separate confirmation. The training loader still rejects test data.

- CUDA, batch size 64, 1,506 validation examples. Top-1 accuracy 90.70% (1,366 correct), top-3 accuracy 98.87% (1,489 correct), cross-entropy 0.280247, macro F1 87.96%, weighted F1 90.82%.
- Accuracy, macro F1 and all 81 confusion matrix counts matched the Day 3 checkpoint. Loss matched the Day 3 console output to six decimals. Dresses and tops had the lowest F1 at 64.94% and 70.19%.
- Git ignores the aggregate report `ml/results/val_metrics.json` under the new `/ml/results/` rule. SHA-256 checks before and after matched for the checkpoint, cached weights and split manifest. No dependencies added or model training performed.
- Only validation was run on real images. The checkpoint was selected using this split, so these results verify reproducibility. Formal held-out evaluation awaits approval. CPU fallback was exercised only with synthetic inputs.

### Day 4 · Final held-out benchmark for the epoch 8 model

After explicit approval and validation verification, Codex ran `.\.venv\Scripts\python.exe ml/evaluate_classifier.py --split test --confirm-test` once from the project root. The unchanged epoch 8 classifier used cached ImageNet weights, the validation RGB transforms, evaluation mode and CUDA inference in batches of 64. All 1,506 held-out examples were scored. This is the final benchmark for this model. No test results were used for training, tuning or checkpoint selection.

| Metric | Validation | Held-out test |
|---|---:|---:|
| Accuracy | 90.70% | 89.04% |
| Top-3 accuracy | 98.87% | 99.20% |
| Mean cross-entropy loss | 0.280247 | 0.323496 |
| Macro F1 | 87.96% | 84.37% |
| Weighted F1 | 90.82% | 89.30% |

The first guess was correct on 1,341 images. The correct label ranked second or third on 153 and outside the top three on 12. Rows below are actual categories and columns 0–8 count predicted labels in ID order. P means precision and R means recall.

| ID | Category | Count | P | R | F1 | 0 | 1 | 2 | 3 | 4 | 5 | 6 | 7 | 8 |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 0 | Tshirts | 643 | 95.21% | 92.69% | 93.93% |596|4|2|36|0|0|1|0|4|
| 1 | Shirts | 314 | 95.05% | 91.72% | 93.35% |8|288|3|10|0|0|1|0|4|
| 2 | Kurtas | 184 | 86.02% | 86.96% | 86.49% |2|4|160|6|0|0|12|0|0|
| 3 | Tops | 153 | 65.50% | 73.20% | 69.14% |17|3|12|112|0|0|9|0|0|
| 4 | Jeans | 56 | 100% | 96.43% | 98.18% |0|0|0|0|54|1|1|0|0|
| 5 | Shorts | 46 | 93.88% | 100% | 96.84% |0|0|0|0|0|46|0|0|0|
| 6 | Dresses | 39 | 52.00% | 66.67% | 58.43% |0|0|8|3|0|2|26|0|0|
| 7 | Sarees | 43 | 100% | 97.67% | 98.82% |0|0|1|0|0|0|0|42|0|
| 8 | Sweatshirts | 28 | 68.00% | 60.71% | 64.15% |3|4|0|4|0|0|0|0|17|

Sarees and jeans had the highest F1. Dresses and sweatshirts had the lowest. Confusion between T-shirts and tops accounted for 53 of 165 errors. Sweatshirt F1 fell from 83.64% to 64.15% with only 28 examples per split. Small groups make percentages sensitive to a few mistakes. These catalogue results do not establish performance on screenshots, personal photos or separate standalone and model-worn subsets.

Codex verified that the saved matrix row totals matched the split manifest and independently recalculated accuracy, per-class scores and both F1 averages from the matrix. Git ignores `ml/results/test_metrics.json` and the validation report. Before and after SHA-256 checks matched for the classifier head, pretrained weights and both CSV manifests. Checkpoint SHA-256 was `17e52a9cb2064daae12490ce3cfa44e82eb7203b7f8c041a4c8780aa298d81ac`.

### Day 4 · Model V1 charts and documentation

The developer designated the existing epoch 8 checkpoint as StyleSync Model V1. Codex added [the evaluation report](MODEL_EVALUATION.md) and `ml/visualize_evaluation.py`. Pillow was already installed. No new plotting dependencies were needed. Run `.\.venv\Scripts\python.exe ml/visualize_evaluation.py` to regenerate the six local charts from the Day 3 table, split manifest and existing JSON reports. The historical loss values came from the recorded console output. The script checks epoch 8 against the saved validation metrics and checks matrix row counts against the manifest.

Codex visually reviewed the charts, verified identical PNG hashes on a second render, and confirmed Git ignores all six PNGs and both JSON reports. All 13 existing tests passed with `.\.venv\Scripts\python.exe -m unittest discover -s ml -v`. No new training or test inference took place. Real-world evaluation still awaits approval.

### Day 4 · Local sample evaluation preparation

Codex prepared `ml/evaluate_real_world.py`, six synthetic tests in `ml/test_evaluate_real_world.py` and [CSV instructions](MODEL_EVALUATION.md#separate-exploratory-sample). The script reuses the epoch 8 loader and RGB validation transforms. It separates manually identified fresh and seen groups and reports top-1 and top-3 mistakes by CSV row. The intended sample is exploratory and not statistically representative. Exact duplicates within the sample are rejected. Prior use across runs depends on the supplied labels.

Created the private photo folder and header-only CSV. Git ignore checks covered the CSV, a sample photo path and the separate real-world report. All 19 tests passed with `.\.venv\Scripts\python.exe -m unittest discover -s ml -v`. A mock model and generated images verified the report without real photos. No new model predictions on personal or Myntra images were made. Real-world scores await labelled input.

### Day 4 · First exploratory home sample

The owner supplied four fresh standalone photos taken in natural light and confirmed the categories. Codex matched the files visually, populated the private CSV with the T-shirt and two jeans, and ran the local evaluator on CUDA with the unchanged epoch 8 classifier. The separate joggers check applied the same RGB transforms, inference mode and softmax to the unsupported item without passing it to the accuracy calculation.

- Both top-1 and top-3 scored 1/3 (33.33%). Only the T-shirt was correct. The jeans were called shorts and a dress respectively. The unsupported joggers ranked dresses first. See [the home sample results](MODEL_EVALUATION.md#first-home-photo-results). The centre crop removed jean hems, a possible contributor. This small sample is exploratory. No official benchmark rerun took place.
- Git ignored all four photos, the private CSV and both reports under `ml/results/` (`real_world.json` and `real_world_unsupported.json`). None were tracked. The checkpoint SHA-256 matched before and after. All 19 tests passed with `.\.venv\Scripts\python.exe -m unittest discover -s ml -v`. Treat these images as seen if reused.

### Day 4 · Controlled preprocessing experiment on previously seen photos

Codex used the private local runner `ml/results/preprocessing/compare.py` with the same epoch 8 model and four previously seen home photos. The original crop reproduced all prior top-three labels and scores within 0.000001. The alternative retained the entire frame with mean-colour padding. Both used the original normalisation. The local preview `inputs.png` was reconstructed from the actual tensors by reversing normalisation for display. The private `comparison.json` records both rankings and scores, explicitly marking all examples seen. The original first-run CSV and reports remain historical records.

Only light blue jeans gained a top-three hit. Top-1 stayed at 1/3, top-3 moved from 1/3 to 2/3, and joggers were excluded. This exploratory comparison is not an independent benchmark. No production changes, training or official benchmark rerun. See [the evaluation report](MODEL_EVALUATION.md#exploratory-comparison-of-centre-cropping-and-padding).

### Day 4 · Final review and Day 5 handoff

Codex reviewed the saved metrics, evaluation code, chart generation, tests and documentation. Recalculation from both saved confusion matrices matched accuracy, class scores, macro F1 and weighted F1. Top-3 and loss come from the saved reports because top-1 confusion counts alone cannot reconstruct them. The comparison hit counts matched the stored rankings. No inference on personal or benchmark images was repeated.

The reusable [comparison script](../ml/compare_preprocessing.py) replaces hard-coded private filenames and image dimensions with a local CSV, general aspect-ratio padding and synthetic tests. An ignored comparison CSV marks all four rows seen and excludes the unsupported item from scoring. The original labels and historical outputs remain intact. The official evaluator now blocks replacement of the final test report, and the private sample CLI prints only aggregate results. The checkpoint, pretrained weights and both dataset manifest SHA-256 values matched the pre-benchmark records. Git ignore checks covered the private inputs, model and results.

All 22 tests passed with `.\.venv\Scripts\python.exe -B -m unittest discover -s ml -v`. New tests cover aspect ratios, normalisation, input restrictions, excluded rows, private previews and the existing benchmark report guard. The extracted comparison script was checked with synthetic data only. Exact reproduction still requires local assets and the original environment.

[Day 5 requirements](MODEL_EVALUATION.md#day-5-integration-requirements) retain the original epoch 8 preprocessing, require explicit user confirmation before saving and provide manual selection and an Other category for unsupported garments. Integration remains future work.

### Day 5 · 24 December 2026 · Milestone 5.1 · Model V1 inference service

Codex started from clean `432420b` and added [a local classifier](../backend/app/services/classifier.py) and [seven focused tests](../backend/tests/test_classifier.py). The first prediction loads the model under a lock. Later calls in the same process reuse it. The service checks SHA-256 for both local files before loading their verified bytes on CPU. It constructs MobileNetV3 Small with `weights=None` to prevent automatic downloads, loads the cached ImageNet-1K V1 backbone and restores the epoch 8 head after checking metadata. Missing or mismatched artifacts raise `ClassifierUnavailable`. A later call can retry after repair.

The service uses the training class IDs, RGB conversion and the same V1 torchvision transform, including the 256-pixel resize and 224-pixel centre crop. Evaluation mode disables dropout and inference mode disables gradient tracking. The top three softmax scores are suggestions for later user review.

All seven tests passed using the existing virtual environment. To repeat the tests and the in-memory smoke check from the project root in PowerShell, run

```powershell
.\.venv\Scripts\python.exe -B -m unittest -v backend.tests.test_classifier
.\.venv\Scripts\python.exe -B -c "from PIL import Image; from backend.app.services.classifier import predict; im=Image.linear_gradient('L').resize((320,480)); result=predict(im); print(result); assert len(result)==3 and predict(im)==result"
```

Codex ran the real model twice per process on the generated grayscale gradient, first with CUDA on the RTX 5060 Laptop GPU and separately with CUDA hidden using `CUDA_VISIBLE_DEVICES=-1` inside the second Python process. Both checks confirmed model identity on reuse, evaluation mode, frozen parameters and identical repeat scores within each process.

| Device | Tshirts (0) | Shorts (5) | Sweatshirts (8) |
|---|---:|---:|---:|
| CUDA | 0.329751 | 0.283047 | 0.151200 |
| CPU | 0.321492 | 0.289558 | 0.148799 |

Scores differed across devices. The gradient has no garment label and provides no evidence of classification accuracy. The sandboxed in-process HTTP check stalled and was stopped. The approved retry outside the sandbox verified HTTP 200 and the original JSON for both `GET /` and `GET /health`. The checkpoint SHA-256 before and after matched `17e52a9cb2064daae12490ce3cfa44e82eb7203b7f8c041a4c8780aa298d81ac`. No dataset or held-out split access, training, official evaluation, dependency changes or new HTTP endpoints. The service is callable from Python only at this milestone.

### Day 5 · Milestone 5.2 · Classification API

Codex added [three FastAPI routes](../backend/app/routes/classification.py), [image validation](../backend/app/services/images.py), passive model load status, API tests and [setup instructions](../README.md). After sandboxed PyPI access failed, the approved installation added python-multipart 0.0.37 and httpx 0.29.0 with httpcore 1.0.9 and certifi 2026.11.20. The existing ML packages stayed in place. Pip reported no broken requirements.

`POST /classify` accepts one multipart file. The 10 MiB file limit allows an additional 64 KiB for multipart framing at the request level. Pillow checks the actual still JPEG or PNG, dimensions and pixel decoding. Both source and expected resized images are capped at 25 million pixels. FastAPI runs decoding and prediction in a worker thread. Uploads are request-scoped and the application logs no image data. Model failures return a generic 503. `GET /model/status` reports the last load outcome and `GET /categories` separates Other from the nine labels. Neither loads weights.

Ran `.\.venv\Scripts\python.exe -B -m unittest discover -s backend/tests -v` twice outside the sandbox. All 14 tests passed both times, including HTTP 200 and original JSON for the welcome and health routes. The final run covered a missing last PNG byte. Asyncio reported slow test tasks while generating the two large pixel-limit fixtures. A separate assertion verified prediction ran off the event loop.

Two in-process HTTPX smoke runs each submitted the Milestone 5.1 gradient encoded as PNG through ASGI. Both returned HTTP 200 on CUDA with V1, confirmation required and the same scores as direct inference (Tshirts 0.329751, Shorts 0.283047, Sweatshirts 0.151200). Status changed from not_loaded to loaded. No live server, user images or accuracy measurements were involved. Before and after checkpoint SHA-256 matched `17e52a9cb2064daae12490ce3cfa44e82eb7203b7f8c041a4c8780aa298d81ac`. No dataset access, training, evaluation, storage or frontend changes.

### Day 5 · Milestone 5.3 · Local SQLite wardrobe

Codex added [SQLite initialization](../backend/app/database.py), [garment validation](../backend/app/schemas.py), [parameterized queries](../backend/app/repositories/garments.py), [local image storage](../backend/app/services/wardrobe.py), [six routes](../backend/app/routes/garments.py), [wardrobe tests](../backend/tests/test_garments.py) and [API instructions](../README.md#try-the-local-wardrobe-api). No new dependencies. The first wardrobe request initializes the table. Each operation closes its own connection. Writes use BEGIN IMMEDIATE so competing edits cannot read the same old state before updating.

Creation requires explicit confirmation, an owned or considering_purchase status and a category. Other requires a custom description. The service saves only supplied details, with a default manual entry method and prices stored as integer paise. Optional images pass the classification image validator. Only generated filenames go into SQLite. Partial JSON updates validate the merged record. File rollback actions stay active through SQLite commit. A process crash, power loss or second failure during rollback could still require manual repair because SQLite and the filesystem do not share one atomic transaction.

From the repository root, Codex ran `.\.venv\Scripts\python.exe -B -m unittest discover -s backend/tests -v` outside the sandbox. All 23 tests passed initially. After adding OpenAPI and file retry checks, all 25 passed in 3.582 seconds, including the 14 existing tests and original HTTP 200 responses for both welcome and health. Asyncio printed several slow test task diagnostics. The HTTPX tests used the in-process app, temporary databases and upload folders, generated images and controlled predictions. No live server or browser was tested.

- Reopening storage preserved manual details and returned identical screenshot bytes. Classification alone left storage empty. The saved correction was Jeans, outside the mocked shortlist. All nine categories and Other, invalid input, edits, SQL-like text, deletion and path tampering were checked.
- Simulated write failure allowed a successful retry. An insert failure removed the file. Failed unlink rolled back the row deletion. A real SQLite reader lock prevented commit and the deleted file was restored.
- Added the missing `*.db-journal` exclusion. Git ignore checks covered the DB, rollback journal, WAL, SHM, uploads and checkpoint. Git tracked no wardrobe data. Neither the default DB nor uploads directory existed after testing.
- Before and after checkpoint SHA-256 matched `17e52a9cb2064daae12490ce3cfa44e82eb7203b7f8c041a4c8780aa298d81ac`. No dataset access, retraining, model changes, official evaluation or frontend work.

### Day 5 · Milestone 5.4 · React image preview and AI suggestions

Codex connected the My Wardrobe card and navigation to [the wardrobe screen](../frontend/src/Wardrobe.jsx) using the URL hash. Photo and screenshot selection automatically sends the file to the local classifier after checking its MIME type and 10 MiB limit. FastAPI still validates the actual image. [The API helper](../frontend/src/classification.js) checks the three suggestions against the nine categories from the Vite proxy. Replacement and removal cancel pending requests, discard stale results and revoke object URLs. Manual entry is selectable with an explanation that the form is pending. No saving, confirmation form or saved wardrobe display was added.

From `frontend/`, `npm.cmd test` passed all eight tests (two health and six classification tests) and `npm.cmd run build` passed twice. The final Vite build transformed 21 modules in 177 ms. From the project root, `.\.venv\Scripts\python.exe -B -m unittest discover -s backend/tests -v` passed all 25 backend tests in 1.101 seconds. No dependencies changed.

The first local Chrome harness timed out waiting for FastAPI startup. After changing the harness startup order and timeout, two runs of `node .stylesync-local/wardrobe-check.mjs` passed with local Vite, Uvicorn and headless Chrome. A browser-generated 320 × 480 grayscale gradient PNG reached the actual Model V1 API. The harness compared the rendered labels and rounded scores with the HTTP 200 response. Shorts 29.62%, T-shirts 27.80% and Sweatshirts 11.53% matched. The image has no garment label and tests integration only.

Chrome verified the connection indicator, both navigation paths, screenshot guidance, image replacement and removal, URL cleanup, manual selection, cancellation and no garment API calls. The final run simulated HTTP 503, confirmed that the preview survived, then retried against the real classifier successfully. No horizontal overflow at 1366, 768, 390 or 320 px. Full-page screenshots are local under `.stylesync-local/wardrobe-{width}.png`. Git ignores this harness, its screenshots and the build. Physical devices, assistive technologies, other browsers and the native file picker were not tested. No private images, datasets or held-out examples were used. The checkpoint hash matched the recorded V1 value.

### Day 5 · Milestone 5.5 · Review, correction and confirmed creation

Codex updated [the wardrobe screen](../frontend/src/Wardrobe.jsx) and added [the review form](../frontend/src/GarmentForm.jsx), [request helper](../frontend/src/garments.js) and [six tests](../frontend/test/garments.test.js). Category and ownership start blank. AI buttons change the selected category only. The user can also choose all nine labels or Other with a custom name. Manual entry skips prediction and accepts an optional image. The category dropdown falls back to V1 labels if the category request fails.

Only Confirm and Save sends `POST /api/garments`. The helper sends JSON without an image or multipart fields with an image, skips blank optional values and preserves rupee amounts as decimal strings for backend validation. An immediate lock and disabled controls guard against overlapping submissions. Errors retain the draft. An interrupted response can leave the save outcome uncertain, so the client warns about duplicate retries and never retries automatically. Success returns to the wardrobe shell with a message. No saved list, editing, deletion or filters were added.

From `frontend/`, `npm.cmd test` passed all 14 tests and `npm.cmd run build` passed (23 modules, final build 217 ms). The existing 25 backend tests passed in 2.707 seconds with `.\.venv\Scripts\python.exe -B -m unittest discover -s backend/tests -v` from the project root. Asyncio emitted slow-task diagnostics during test fixtures. No dependencies changed.

The ignored local harness `node .stylesync-local/confirm-check.mjs` started loopback Vite and FastAPI, verified a temporary wardrobe override through the proxy, and used headless Chrome with generated PNGs. The harness read back the created records independently through the API.

| Scenario | Observed result |
|---|---|
| A · Accept suggestion | All three real suggestion buttons updated the dropdown. The selected Shorts category saved as owned. Classification alone left the database empty. |
| B · Correct missing category | The screenshot path returned Shorts, T-shirts and Dresses. The user selection Jeans persisted with considering_purchase and ₹1,250.50. An invalid three-decimal amount was blocked. |
| C · Other | A blank custom name blocked creation. Joggers saved under Other with an optional manual attachment. Image retrieval returned 200. |
| D · Manual | Kurtas saved as owned without a photo or classification request. |

Simulated HTTP 503 classification and 500 creation failures preserved the draft and preview. Two immediate clicks with a delayed real retry produced one additional Shirts record. Cancellation left the count at five. The harness removed temporary storage and stopped its servers. Local screenshots under `.stylesync-local/confirm-*.png` cover the suggestion, corrected, custom, manual and success states at widths from 320 to 1366 pixels. Generated illustrations check the workflow only. Physical devices, native file dialogs and assistive technology remain untested. No dataset or test split access, training or evaluation. Model V1 SHA-256 before and after matched `17e52a9cb2064daae12490ce3cfa44e82eb7203b7f8c041a4c8780aa298d81ac`.

### Day 5 · Milestone 5.6 · Persistent wardrobe display

Codex added [the responsive list](../frontend/src/WardrobeList.jsx), [retrieval and presentation helpers](../frontend/src/wardrobeData.js) and [seven tests](../frontend/test/wardrobeData.test.js). The wardrobe and manual form share the V1 labels. Opening My Wardrobe or returning from the entry form fetches an uncached `GET /api/garments`. Cleanup cancels the previous request and ignores late responses. The list validates records, sorts by descending SQLite ID and accepts only matching garment image paths through the Vite proxy. Cards display the confirmed label or custom name, ownership, any INR price and up to three supplied attributes. Missing and unavailable images have different placeholders. Loading, empty and retry states are separate.

From `frontend/`, `npm.cmd test` passed all 21 tests and `npm.cmd run build` passed in 217 ms with 25 modules. From the project root, `.\.venv\Scripts\python.exe -B -m unittest discover -s backend/tests -v` passed all 25 backend tests in 1.419 seconds. No dependencies or backend code changed.

The ignored local harness `.\.venv\Scripts\python.exe -B .stylesync-local/list-check.py` used generated images and checked the temporary database override through the loopback proxy before opening My Wardrobe. Headless Chrome displayed the empty state. Four confirmed saves through the UI appeared immediately, newest first. T-shirts had no image, Joggers preserved a custom name, Jeans showed Considering purchase and ₹1,250.50, and Shorts showed Owned and ₹799.00. Both photo and screenshot flows used Model V1. Manual entries covered both image options.

After a cache-bypassing browser reload and again after replacing FastAPI process 31860 with 22768 on the same temporary database and uploads, all four records matched, and Chrome decoded all three images. A simulated image error displayed Image unavailable. A simulated list HTTP 503 followed by Retry restored all four cards. The harness checked for horizontal overflow at 1366, 768, 390 and 320 pixels. Local screenshots are `.stylesync-local/list-empty.png` and `.stylesync-local/list-saved-{width}.png`. No physical device or screen reader testing. The temporary directory was removed and no listeners remained on ports 5173 or 8000. The real wardrobe and dataset were not used. V1 SHA-256 before and after matched `17e52a9cb2064daae12490ce3cfa44e82eb7203b7f8c041a4c8780aa298d81ac`.

### Day 5 · Milestone 5.7 · Garment details, editing, deletion and filters

Codex added [card dialogs](../frontend/src/GarmentDialog.jsx), reused [the garment form](../frontend/src/GarmentForm.jsx) and extended [wardrobe requests](../frontend/src/wardrobeData.js) and [the list](../frontend/src/WardrobeList.jsx). Each dialog fetches the current record. PATCH sends only changed details, with null for cleared optional values. The image and entry method stay unchanged. DELETE requires explicit confirmation. Pending controls are locked, and errors allow retry. Successful changes reload the list while keeping the active ownership filter. Browser reload starts with All.

From `frontend/`, `npm.cmd test` passed 29 tests including [eight new tests](../frontend/test/wardrobeActions.test.js). `npm.cmd run build` passed with 26 modules in 252 ms. From the project root, `.\.venv\Scripts\python.exe -B -m unittest discover -s backend/tests -v` passed all 25 tests in 1.232 seconds. No dependencies added.

The ignored local harness `.\.venv\Scripts\python.exe -B .stylesync-local/actions-check.py` ran headless Chrome against loopback Vite and FastAPI, checked the temporary storage override, and created four records with generated PNGs and manual entries. Real V1 classification remained operational. All showed four records, Owned three and Considering Purchase one. Chrome verified full details and prefilled values. Cancelling edits and deletion left storage unchanged.

The harness changed Jeans to Shorts, moved the item to Owned, changed colour and fabric, cleared size and price and checked identical image bytes. The active Considering Purchase filter showed zero. Joggers was renamed Track pants under Other. After confirmation, deletion removed the exact temporary image file and both garment and image endpoints returned 404. Owned stayed selected with three records. Browser reload preserved all remaining records. A separately removed record triggered the stale-card recovery flow. Simulated HTTP 500 responses verified retained edits and deletion retry. Delayed successful requests verified double-click prevention.

The temporary directory was removed. Screenshots are local under `.stylesync-local/actions-*.png` at widths from 320 to 1366 pixels. No physical device or assistive technology testing. No real wardrobe, dataset, held-out split, model or preprocessing changes. Checkpoint SHA-256 matched `17e52a9cb2064daae12490ce3cfa44e82eb7203b7f8c041a4c8780aa298d81ac`.

### Day 5 · Milestone 5.8 · Final integration and review

Codex reviewed the accumulated Day 5 changes on main at 432420b. The review covered the React screens, forms, request helpers, browser cleanup, FastAPI handlers, schemas, model service, upload validation, SQLite transactions, file rollback, tests, dependencies and ignore rules. No new product features or dependency changes. The [README](../README.md) now includes the two PowerShell startup commands, local photo walkthrough, all 11 API operations, final checks, limitations and handoff.

#### Findings and fixes

- A generated PNG with a damaged final checksum and a second end marker appended was incorrectly accepted. The shared image validator now checks the exact IEND chunk at the position reached by Pillow. The new API regression expects HTTP 400 without prediction.
- A simulated device RuntimeError escaped prediction in the first targeted test. Runtime errors during inference now use the existing ClassifierUnavailable path and sanitized HTTP 503. The regression checks a successful retry with the same loaded model. This changes error handling only. V1 weights, labels and transforms were preserved.
- The frontend shares form validation and uses request cancellation and object URL cleanup. The service retains separate HTTP handlers for upload errors in classification and creation. Both use the same decoder. No unrelated refactoring was performed.

#### Final observed checks

| Check | Result |
|---|---|
| `.\.venv\Scripts\python.exe -B -m unittest discover -s backend/tests -v` | 27 passed in 1.370 s, including both fixes. Asyncio printed slow-task diagnostics for large test images. |
| `npm.cmd test` from frontend | 29 passed in 278 ms |
| `python -B -m unittest discover -s ml -v` using the virtual environment | 22 passed in 0.878 s. Copied only ml/*.py to a temporary ml directory and ran discovery from its parent. No real manifests, photos, split or saved evaluation reports were needed. |
| `npm.cmd run build` from frontend | Passed in 256 ms, 26 modules. JS 252.39 kB, CSS 18.00 kB, HTML 0.42 kB. |
| `.\.venv\Scripts\python.exe -B -m pip check` | No broken requirements |

The final 78 automated tests passed. The separate ignored harness `.\.venv\Scripts\python.exe -B .stylesync-local/day5-check.py` launched headless Chrome, Vite and FastAPI on loopback. A test-only marker verified temporary storage through the proxy before any wardrobe access. The marker exists only in the local harness. The run exercised all 11 application endpoints. Navigation covered Home, Explore, both preview dialogs, the wardrobe navigation link and card. Layout checks covered 1366, 768, 390 and 320 px.

Chrome matched model scores on a generated shorts illustration (Shorts 99.99%, T-shirts 0.01%, Dresses 0.00% rounded). It accepted Shorts, selected Jeans outside the screenshot shortlist, saved Other as Joggers and added a manual T-shirt without a photo. It verified full details, updates, cleared values, a change from considering purchase to owned, the three ownership filters, a custom rename and cancellation. The edited image bytes matched. After a cache-bypassing reload and restart from process 28388 to 2964, records and image bytes still matched. Confirmed deletion removed the target file and record. Both endpoints then returned 404. A stale card recovered, and a manual Kurta save left V1 unloaded.

The browser harness simulated classification 503 and create, edit and delete 500 responses. Retried actions used the live API. Delayed requests verified double-click guards. The temporary directory was removed and no listeners remained on 5173 or 8000. Screenshots and scripts under `.stylesync-local/day5-*` remain local. This was a workflow check using generated images, with no model accuracy inference. Physical devices, assistive technologies, other browsers and a clean installation remain unverified.

Git ignore checks covered data, weights, results, SQLite files and journals, uploads, .venv, node_modules, frontend/dist, local environment settings, screenshots and verification scripts. Git reported no tracked ignored files. Only placeholders were tracked under data and ml/models. No personal wardrobe access, training or official evaluation. Checkpoint SHA-256 before and after matched `17e52a9cb2064daae12490ce3cfa44e82eb7203b7f8c041a4c8780aa298d81ac`.

#### Day 6 proposal

After review, define the style profile and preferences, implement owned-only compatible combinations and ranking separately from HTTP and database code, and explain suggestions using confirmed details. Include explicit handling of missing information and unsuitable wardrobes. Test the complete journey for all three entry methods. Style profiles and recommendations are still pending.
