#!/usr/bin/env bash
set -euo pipefail

cd "$(dirname "$0")"

if [[ ! -d "node_modules" ]]; then
  echo "Dependencies not installed. Run: npm install"
  exit 1
fi

echo "Starting frontend at http://localhost:5173"
exec npm run dev
