# StyleSync

**Personal styling for everyone.** Wear what you have. Discover what works. Feel confident.

StyleSync is a seven-day college project for people who want to make more of the clothes they own. The goal is to suggest and explain Indian, Western and fusion outfits that fit a person's occasion, comfort, preferences and budget.

## Day 5 status

The local digital wardrobe is complete. Style Profile and Outfit Recommendations still open previews. The full styling MVP remains in progress. See [Day 5 verification](#day-5-verification) and [the Day 6 handoff](#day-6-handoff).

Open **My Wardrobe → Add Garment** and choose a clothing photo, shopping screenshot or manual entry. Photo and screenshot uploads request three suggestions. Choose one or pick any category from the menu. Select **Other** to enter a custom name. Manual entry skips classification and accepts an optional image. Choose ownership, add any known details and select **Confirm and Save** to store the garment locally. Cancel discards the draft.

My Wardrobe reloads saved garments after each creation, newest first. Cards show ownership, the confirmed category, an image or placeholder, and any price plus up to three supplied details. Refresh the browser or restart FastAPI with the same database and uploads directory to verify persistence. Use **Retry** if loading fails. Outfit recommendations and style profiles are still pending.

Use **All**, **Owned** or **Considering Purchase** to see matching garments and counts. **View Details** opens the complete record. **Edit** starts with the saved values. Clear an optional field to remove its value and choose **Save Changes** to apply the edit. The original image stays attached. **Delete** opens a confirmation dialog. **Confirm Delete** permanently removes the record and any attached image. Cancelling either dialog leaves storage unchanged. After a successful edit or deletion, the current filter stays selected and counts refresh.

| Layer | Technology | Status |
| --- | --- | --- |
| Frontend | JavaScript, React 19, Vite 8, Tailwind CSS 4 | Landing page, health check, suggestions, manual entry, confirmed saves and wardrobe cards |
| Backend | Python, FastAPI, Uvicorn | Welcome, health, classification, model status, categories and wardrobe |
| Storage | SQLite | Single-user local wardrobe with optional local images |
| Clothing classification | PyTorch, MobileNetV3 Small | [Model V1 evaluation and limitations](docs/MODEL_EVALUATION.md) |

## Run locally on Windows

Start in the repository root in PowerShell. The development environment used Python 3.12.10, Node.js 24.20.0 and npm 11.19.0. The commands assume the Windows Python launcher (`py`) and npm are on your PATH.

### Install dependencies once on a fresh checkout

Skip installation if you are using the existing StyleSync virtual environment and installed frontend packages. Use the following commands from the root of a new checkout.

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r backend\requirements.txt
.\.venv\Scripts\python.exe -m pip install torch==2.11.0 torchvision==0.26.0 Pillow==13.0.0
Push-Location frontend
npm.cmd ci
Pop-Location
```

The fresh environment commands include the ML imports required at startup. Keep an existing compatible PyTorch installation. Development used CUDA 12.8 builds of torch and torchvision. Backend requirements include python-multipart for form uploads and HTTPX for in-process tests.

Real predictions require the original epoch 8 head at `ml/models/classifier_head.pt` and the verified `mobilenet_v3_small-047dcff4.pth` under the Torch hub cache's `checkpoints/` directory. These files are outside Git. The service never downloads weights. Backend tests use mocks and generated images and need no model files or dataset.

### Start the backend in terminal 1

For the original Windows checkout, use these two PowerShell terminals. Adjust the project path on another computer. Keep both terminals open while testing.

```powershell
Set-Location 'C:\Users\sruja\Projects\StyleSync'
.\.venv\Scripts\python.exe -B -m uvicorn backend.app.main:app --host 127.0.0.1 --port 8000
```

Visit [the welcome endpoint](http://127.0.0.1:8000/) or [the health endpoint](http://127.0.0.1:8000/health). The latter should return `{"status":"healthy"}`.

### Start the frontend in terminal 2

```powershell
Set-Location 'C:\Users\sruja\Projects\StyleSync\frontend'
$env:API_BASE_URL = 'http://127.0.0.1:8000'
npm.cmd run dev
```

Open [StyleSync](http://127.0.0.1:5173/) and look for **Backend connected**. Vite forwards browser requests under `/api/` to FastAPI, removing that prefix. Setting the loopback target explicitly keeps the photo workflow local even if an environment file specifies another backend. A deployed frontend would need equivalent routing. Stop both processes with Ctrl+C in their respective terminals when finished.

### Test with your own clothing photo

1. Open **My Wardrobe → Add Garment → Clothing photo → Choose image**. Select a JPEG or PNG showing one whole garment. For a shopping screenshot, crop away account details and unrelated products first.
2. Selecting an image sends it to the configured backend. Allow extra time for the first prediction as the model loads. Review the three suggestions and correct the category if needed. If the model is unavailable, choose a category yourself or use **Manual entry**.
3. Select ownership and enter any known details. Use **Cancel** to discard the draft or **Confirm and Save** to write to your real local wardrobe. The saved copy contains the original file, including any embedded metadata.
4. Refresh the page and check **View Details**. To verify restart persistence, stop the backend and start it again with the same command, then refresh. **Delete → Confirm Delete** permanently removes that entry and its saved copy. The source photo you selected remains on your device.

### HTTP API

Use [FastAPI's interactive documentation](http://127.0.0.1:8000/docs) while the backend is running. Paths below are relative to FastAPI.

| Method | Path | Success | Behaviour |
|---|---|---:|---|
| GET | `/` | 200 | Welcome message |
| GET | `/health` | 200 | Server liveness only |
| GET | `/model/status` | 200 | V1 load state without loading weights |
| GET | `/categories` | 200 | Nine model categories plus manual Other |
| POST | `/classify` | 200 | Multipart image to three suggestions, no wardrobe write |
| POST | `/garments` | 201 | Confirmed JSON or multipart creation |
| GET | `/garments` | 200 | Newest first, empty array when empty |
| GET | `/garments/{id}` | 200 | One saved record |
| PATCH | `/garments/{id}` | 200 | Partial JSON edit, null clears optional values |
| DELETE | `/garments/{id}` | 204 | Remove record and associated image |
| GET | `/garments/{id}/image` | 200 | Original JPEG or PNG |

Missing garments and missing images return 404. Validation errors return 422. A storage failure can return 500. If a save response is lost, refresh and check for the garment before retrying.

### Try Model V1 locally

Open http://127.0.0.1:8000/docs and use `POST /classify` with one multipart field named `file`. Choose a still JPEG or PNG up to 10 MiB (10,485,760 bytes) and 25,000,000 pixels. Extremely narrow images that would exceed the pixel limit during resizing are rejected. The server discards the upload after the request. Multipart parsing may use temporary files.

Success returns `model_version`, three ranked `predictions` with `class_id`, `label` and `score`, and `requires_confirmation: true`. Users may need to correct even the top three suggestions, particularly for screenshots. Errors include 400 for empty or damaged images, 413 for size limits, 415 for unsupported formats, 422 for a missing file and 503 for unavailable classification.

`GET /model/status` reports the process's load state (`not_loaded`, `loaded` or `unavailable` after a failed load). It does not inspect files or run inference. `GET /categories` lists the nine model IDs and labels with Other separate under `manual_categories`. Neither endpoint loads weights.

Run the backend tests from the repository root with `.\.venv\Scripts\python.exe -B -m unittest discover -s backend/tests -v`.

### Try the local wardrobe API

Keep this single-user server on loopback. There is no authentication. The first wardrobe request initializes `backend/stylesync.db`. Confirmed images are stored under `backend/uploads/`. Both locations are ignored by Git. The classifier never creates wardrobe records. Manual entry works even if model weights are absent.

In the API docs, use `POST /garments` with JSON for a manual entry. This example saves one garment.

```json
{
  "confirmed": true,
  "category": "Other",
  "custom_category": "Joggers",
  "ownership_status": "owned",
  "color": "Grey"
}
```

Use an exact label from `GET /categories` or select `Other` and supply a nonblank custom category. Ownership accepts `owned` or `considering_purchase`. Entry methods are `manual` (default), `photo` and `screenshot`. For an optional image, choose multipart form data with the same individual fields, literal `confirmed=true` and a `file` upload. The classification image limits apply. Optional prices are in rupees with up to two decimal places.

Use `GET /garments` for newest first or `GET /garments/{id}` for one record. The returned `image_url` is relative to FastAPI and is null without an image. Use `GET /garments/{id}/image` for the original file. Send a partial JSON object such as `{"color":"Blue","size":null}` to `PATCH /garments/{id}` to edit details or clear optional values. Image replacement is outside this endpoint. `DELETE /garments/{id}` removes the record and its associated file.

## Day 5 verification

With both servers running, use a third terminal from the repository root.

```powershell
Invoke-RestMethod http://127.0.0.1:8000/
Invoke-RestMethod http://127.0.0.1:8000/health
Invoke-RestMethod http://127.0.0.1:5173/api/health
.\.venv\Scripts\python.exe -B -m pip check
.\.venv\Scripts\python.exe -B -m unittest discover -s backend/tests -v
.\.venv\Scripts\python.exe -B -m unittest discover -s ml -v
Push-Location frontend
npm.cmd test
npm.cmd run build
Pop-Location
```

Both health requests should return `healthy`. The Node tests use simulated responses and can run offline. The production build writes to `frontend/dist/`. The Vite proxy forwards `/api/categories`, `/api/classify` and `/api/garments` to FastAPI. Only explicit confirmation sends a garment creation request.

| Final check, 24 December 2026 | Observed result |
|---|---|
| Backend | 27 passed, including temporary SQLite and image tests |
| Frontend | 29 passed |
| Synthetic ML | 22 passed using an isolated copy of the Python sources |
| Dependencies and build | Pip reported no broken requirements. Vite built 26 modules successfully. |
| Local browser | Headless Chrome exercised all 11 app endpoints with loopback servers, generated images and an isolated wardrobe. Edits survived a reload and backend restart. Deletion removed the corresponding image. |

The health checks need both servers. Unit tests and the build can run with the servers stopped. The ML unit tests use generated inputs, temporary manifests and mock models. Do not run the training or evaluation scripts for this check. The private browser harness and screenshots are ignored. See the [development log](docs/DEVELOPMENT_LOG.md) for the exact verification scope and local evidence.

## Known limitations

- Single-user local storage has no authentication. Keep the app on loopback. Git exclusions do not encrypt files. Protect the database and upload directory together.
- SQLite transactions and filesystem cleanup handle tested operation failures. An abrupt shutdown during a write or a second failure during rollback can still require manual repair.
- Model V1 suggests nine garment categories. The original centre crop can cut off useful details. Scores are uncalibrated and the catalogue benchmark does not measure performance on personal images or screenshots. Exact size, fabric and price must come from the user or visible product information. See [the evaluation report](docs/MODEL_EVALUATION.md).
- Editing keeps the saved image. A full reload resets the ownership filter. A lost creation response may require checking for duplicates before retrying.
- This verification used the existing Windows environment and desktop Chrome at simulated viewport widths. A clean installation, physical phones, screen readers, other browsers and production hosting were not verified.

## Day 6 handoff

The next proposed work is a small style profile and explained outfit suggestions from confirmed owned garments. Capture occasion, preferred style, comfort, fit, coverage, budget and desired impression. Define compatible garment roles, account for missing details and handle wardrobes with no suitable outfit. Explain each result using recorded attributes. Verify the full profile → entry → confirmation → recommendation flow for photos, screenshots and manual garments. These are pending tasks. See the [product vision](docs/PRODUCT_VISION.md).

## Repository guide

| Path | Contents |
| --- | --- |
| `frontend/src/`, `frontend/test/` | React components, styles, illustration, API helper and tests |
| `backend/app/`, `backend/tests/` | FastAPI routes, image validation, classifier service and tests |
| `data/` | Local datasets, ignored except for the directory placeholder |
| `ml/` | Dataset preparation, training, evaluation and tests |
| `docs/` | [Product vision](docs/PRODUCT_VISION.md), original Word document and [development log](docs/DEVELOPMENT_LOG.md) |
| [AGENTS.md](AGENTS.md) | Development and verification guidelines |

Keep private garment images in ignored upload folders, datasets in `data/` and credentials out of source files. Review staged files before sharing.
