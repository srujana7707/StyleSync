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

| Epoch | Validation accuracy | Macro F1 |
|---|---:|---:|
| 1 | 0.875166 | 0.848054 |
| 2 | 0.887782 | 0.846529 |
| 3 | 0.896414 | 0.862369 |
| 4 | 0.887118 | 0.833685 |
| 5 | 0.905710 | 0.873377 |
| 6 | 0.900398 | 0.865555 |
| 7 | 0.888446 | 0.847122 |
| **8** | **0.907039** | **0.879562** |
| 9 | 0.900398 | 0.868832 |
| 10 | 0.905710 | 0.855734 |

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
