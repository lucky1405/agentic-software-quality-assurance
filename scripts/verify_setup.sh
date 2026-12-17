#!/usr/bin/env bash
set -euo pipefail

echo "[1/3] Running backend tests..."
.venv/bin/pytest -v

echo "[2/3] Running frontend tests & build..."
cd frontend
npm test
npm run build
cd ..

echo "[3/3] Verification complete."
