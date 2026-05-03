#!/bin/bash
set -e

echo "=== Building frontend ==="
cd "$(dirname "$0")/frontend"
npm run build

echo ""
echo "=== Build complete ==="
echo "Frontend dist: $(pwd)/dist"
echo ""
echo "To run the server:"
echo "  cd backend && source venv/bin/activate && uvicorn app.main:app --host 0.0.0.0 --port 8000"
