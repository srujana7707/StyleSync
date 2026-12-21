# StyleSync

**Personal styling for everyone.** Wear what you have. Discover what works. Feel confident.

StyleSync is a seven-day college project for people who want to make more of the clothes they own. The goal is to suggest and explain Indian, Western and fusion outfits that fit a person's occasion, comfort, preferences and budget.

## Day 1 status

The responsive landing page checks a running FastAPI server and shows its connection status. My Wardrobe, Outfit Recommendations and Style Profile open previews marked **Under development**. Clothing uploads, persistent storage, model training and outfit ranking are still planned.

| Layer | Technology | Status |
| --- | --- | --- |
| Frontend | JavaScript, React 19, Vite 8, Tailwind CSS 4 | Landing page and health check |
| Backend | Python, FastAPI, Uvicorn | Welcome and health endpoints |
| Storage | SQLite | Planned |
| Clothing classification | PyTorch, MobileNetV3 | Planned |

## Run locally on Windows

Start in the repository root in PowerShell. The development environment used Python 3.12.10, Node.js 24.20.0 and npm 11.19.0. The commands assume the Windows Python launcher (`py`) and npm are on your PATH.

### Install dependencies once on a fresh checkout

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r backend\requirements.txt
Push-Location frontend
npm.cmd ci
Pop-Location
```

### Start the backend in terminal 1

```powershell
.\.venv\Scripts\python.exe -m uvicorn backend.app.main:app --host 127.0.0.1 --port 8000 --reload
```

Visit [the welcome endpoint](http://127.0.0.1:8000/) or [the health endpoint](http://127.0.0.1:8000/health). The latter should return `{"status":"healthy"}`.

### Start the frontend in terminal 2

Open a new PowerShell terminal at the repository root.

```powershell
Set-Location frontend
npm.cmd run dev
```

Open [StyleSync](http://127.0.0.1:5173/). Look for **Backend connected**. Stop either server with Ctrl+C in its terminal. If the backend stops, the page shows **Backend unavailable** after a failed check and retries every 15 seconds.

Vite forwards `/api/health` to `http://127.0.0.1:8000/health`. To use a different backend, copy `frontend/.env.example` to `frontend/.env.local`, edit `API_BASE_URL` and restart Vite. A deployed frontend will need equivalent routing for `/api/`.

### Check the installation

With both servers running, use a third terminal from the repository root.

```powershell
Invoke-RestMethod http://127.0.0.1:8000/
Invoke-RestMethod http://127.0.0.1:8000/health
Invoke-RestMethod http://127.0.0.1:5173/api/health
Set-Location frontend
npm.cmd test
npm.cmd run build
```

Both health requests should return `healthy`. The Node tests use simulated responses and can run offline. The production build writes to `frontend/dist/`.

## Repository guide

| Path | Contents |
| --- | --- |
| `frontend/src/`, `frontend/test/` | React components, styles, illustration, API helper and tests |
| `backend/app/`, `backend/tests/` | FastAPI app and a placeholder for backend tests |
| `data/` | Local datasets, ignored except for the directory placeholder |
| `ml/` | Placeholders for notebooks, training scripts and models |
| `docs/` | [Product vision](docs/PRODUCT_VISION.md), original Word document and [development log](docs/DEVELOPMENT_LOG.md) |
| [AGENTS.md](AGENTS.md) | Development and verification guidelines |

Keep private garment images in ignored upload folders, datasets in `data/` and credentials out of source files. Review staged files before sharing.
