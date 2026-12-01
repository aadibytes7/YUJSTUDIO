#!/usr/bin/env bash
set -euo pipefail

BACKUP_DIR="${BACKUP_DIR:-./backups}"
TIMESTAMP="$(date -u +%Y%m%dT%H%M%SZ)"
OUT_FILE="${BACKUP_DIR}/yuj_studio_${TIMESTAMP}.dump"

mkdir -p "${BACKUP_DIR}"

if [[ -n "${DATABASE_MIGRATION_URL:-}" ]]; then
  TARGET_URL="${DATABASE_MIGRATION_URL}"
elif [[ -n "${DATABASE_URL:-}" ]]; then
  TARGET_URL="${DATABASE_URL/+psycopg/}"
else
  PGHOST="${PGHOST:-localhost}"
  PGPORT="${PGPORT:-5432}"
  PGUSER="${POSTGRES_USER:-yuj}"
  PGDATABASE="${POSTGRES_DB:-yuj_studio}"
  export PGPASSWORD="${POSTGRES_PASSWORD:-}"
  pg_dump -h "${PGHOST}" -p "${PGPORT}" -U "${PGUSER}" -d "${PGDATABASE}" \
    --format=custom --no-owner --no-privileges -f "${OUT_FILE}"
  sha256sum "${OUT_FILE}" > "${OUT_FILE}.sha256"
  echo "Backup created: ${OUT_FILE}"
  exit 0
fi

pg_dump "${TARGET_URL/+psycopg/}" --format=custom --no-owner --no-privileges -f "${OUT_FILE}"
sha256sum "${OUT_FILE}" > "${OUT_FILE}.sha256"
echo "Backup created: ${OUT_FILE}"
