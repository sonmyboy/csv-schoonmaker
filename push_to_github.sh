#!/bin/bash
# push_to_github.sh — push the CSV Schoonmaker to GitHub
# Usage:
#   1) Log in to GitHub (one-time):  gh auth login
#   2) Run:                          bash push_to_github.sh
#
# This script:
#   - initializes a git repo in the current directory (csv_schoonmaker/)
#   - creates the remote 'origin' pointing to github.com/sonmyboy/csv-schoonmaker
#   - pushes to main
#
# If the repo doesn't exist yet, create it first on GitHub:
#   https://github.com/new  (name: csv-schoonmaker, public)
# or via:
#   gh repo create sonmyboy/csv-schoonmaker --public --source . --push

set -e

# Sanity check: is gh logged in?
if ! gh auth status >/dev/null 2>&1; then
    echo "FOUT: je bent niet ingelogd op GitHub."
    echo "Doe eerst:  gh auth login"
    echo "Daarna:     bash push_to_github.sh"
    exit 1
fi

# Git identity (only if not set)
git config user.name  >/dev/null 2>&1 || git config user.name  "sonmyboy"
git config user.email >/dev/null 2>&1 || git config user.email "sonmyboy@users.noreply.github.com"

# Init repo if needed
if [ ! -d .git ]; then
    git init -b main
fi

# Add all files
git add csv_cleaner.py README.md LICENSE .gitignore voorbeelden/

# Commit
git commit -m "CSV Schoonmaker: lokaal hulpmiddel voor Excel-vriendelijke CSV-bestanden"

# Set remote
git remote remove origin 2>/dev/null || true
git remote add origin https://github.com/sonmyboy/csv-schoonmaker.git

# Push
git push -u origin main

echo ""
echo "Klaar! Je repo staat nu op: https://github.com/sonmyboy/csv-schoonmaker"
