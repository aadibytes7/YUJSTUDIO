#!/usr/bin/env bash
set -euo pipefail

if [[ $# -lt 1 ]]; then
  echo "Usage: $0 <path-to-backup.dump>" >&2
  exit 2
fi

DUMP_FILE="$1"
if [[ ! -f "${DUMP_FILE}" ]]; then
  echo "Backup file not found: ${DUMP_FILE}" >&2
  exit 1
fi

if [[ -f "${DUMP_FILE}.sha256" ]]; then
  sha256sum -c "${DUMP_FILE}.sha256"
fi

if [[ -n "${DATABASE_MIGRATION_URL:-}" ]]; then
  TARGET_URL="${DATABASE_MIGRATION_URL/+psycopg/}"
  pg_restore --clean --if-exists --no-owner --no-privileges -d "${TARGET_URL}" "${DUMP_FILE}"
else
  PGHOST="${PGHOST:-localhost}"
  PGPORT="${PGPORT:-5432}"
  PGUSER="${POSTGRES_USER:-yuj}"
  PGDATABASE="${POSTGRES_DB:-yuj_studio}"
  export PGPASSWORD="${POSTGRES_PASSWORD:-}"
  pg_restore -h "${PGHOST}" -p "${PGPORT}" -U "${PGUSER}" -d "${PGDATABASE}" \
    --clean --if-exists --no-owner --no-privileges "${DUMP_FILE}"
fi

echo "Restore completed from ${DUMP_FILE}. Re-run scripts/migrate_and_grant.py to ensure app role permissions."
