#!/bin/bash
# create_archive.sh - create project.tar.gz and project.zip of the repository files
set -e
OUT_TAR=project.tar.gz
OUT_ZIP=project.zip
FILES=(Dockerfile docker-compose.yml requirements.txt .env.example README.md telegram_bot.py webapp.py broker_adapter.py models.py crypto_utils.py)

echo "Creating $OUT_TAR and $OUT_ZIP containing: ${FILES[*]}"

tar -czf "$OUT_TAR" "${FILES[@]}"
zip -r "$OUT_ZIP" "${FILES[@]}"

echo "Created $OUT_TAR and $OUT_ZIP"
