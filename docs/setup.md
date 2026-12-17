# Setup & Execution Guide

## Prerequisites

- Python 3.11+ (verified on Python 3.13.3)
- Node.js 20+ and npm 10+ (verified on Node v23.11.0)
- Git

## 1. Clone and Configure Environment

```bash
git clone https://github.com/lucky1405/agentic-software-quality-assurance.git
cd agentic-software-quality-assurance
cp .env.example .env
```

## 2. Backend Setup

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

Run backend tests:

```bash
pytest -v
```

Start the FastAPI backend:

```bash
uvicorn backend.main:app --host 0.0.0.0 --port 8000 --reload
```

API documentation is served at `http://localhost:8000/docs`.

## 3. Frontend Setup

```bash
cd frontend
npm install
npm test
npm run dev
```

Open `http://localhost:5173` in your browser.

## 4. Executing Benchmark & Ablation Experiments

From the repository root (with `.venv` activated):

```bash
python scripts/run_experiments.py
```

Outputs are saved to `experiments/results/baseline_comparison.json`, `experiments/results/ablation_study.json`, and `experiments/results/summary.md`.

## 5. Docker Execution

```bash
docker compose up --build
```
