#!/usr/bin/env bash
set -e
cd "$(dirname "$0")"

echo "Installing frontend dependencies..."
npm install

echo ""
echo "Starting dev server on http://localhost:5173"
echo ""
npm run dev
