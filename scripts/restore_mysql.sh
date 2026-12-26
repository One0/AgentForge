#!/usr/bin/env bash
set -Eeuo pipefail
umask 077

BACKUP_FILE=""
IDENTITY_FILE=""
ENV_FILE="deploy/vps/.env.prod"
COMPOSE_FILE="compose.prod.yaml"
VERIFY_ONLY="false"
CONFIRM_OVERWRITE="false"

usage() {
  cat <<'USAGE'
Usage: restore_mysql.sh --file PATH --identity PATH [options]

Verifies and optionally restores an age-encrypted MySQL 8.4 backup archive.

Options:
  --file PATH           Path to agentforge-mysql-*.sql.gz.age archive (required)
  --identity PATH       Path to offline age private key identity file (required)
  --env-file PATH       Path to production env file (default: deploy/vps/.env.prod)
  --compose-file PATH   Path to Compose file (default: compose.prod.yaml)
  --verify-only         Decrypt, verify SHA-256 (if present), and test gzip integrity without DB writes
  --confirm-overwrite   Explicit acknowledgement required before overwriting MySQL data
  -h, --help            Show this help message
USAGE
}

die() {
  printf 'ERROR: %s\n' "$1" >&2
  exit 1
}

verify_sha256_file() {
  local dir="$1"
  local checksum_name="$2"
  if command -v sha256sum >/dev/null 2>&1; then
    (cd "$dir" && sha256sum -c "$checksum_name")
  elif command -v shasum >/dev/null 2>&1; then
    (cd "$dir" && shasum -a 256 -c "$checksum_name")
  else
    die "Neither sha256sum nor shasum is installed."
  fi
}

while [[ $# -gt 0 ]]; do
  case "$1" in
    --file)
      [[ $# -ge 2 ]] || die "--file requires a path"
      BACKUP_FILE="$2"
      shift 2
      ;;
    --identity)
      [[ $# -ge 2 ]] || die "--identity requires a path"
      IDENTITY_FILE="$2"
      shift 2
      ;;
    --env-file)
      [[ $# -ge 2 ]] || die "--env-file requires a path"
      ENV_FILE="$2"
      shift 2
      ;;
    --compose-file)
      [[ $# -ge 2 ]] || die "--compose-file requires a path"
      COMPOSE_FILE="$2"
      shift 2
      ;;
    --verify-only)
      VERIFY_ONLY="true"
      shift
      ;;
    --confirm-overwrite)
      CONFIRM_OVERWRITE="true"
      shift
      ;;
    -h|--help)
      usage
      exit 0
      ;;
    *)
      die "Unknown option: $1"
      ;;
  esac
done

[[ -n "$BACKUP_FILE" ]] || die "--file is required."
[[ -n "$IDENTITY_FILE" ]] || die "--identity is required."
[[ -f "$BACKUP_FILE" ]] || die "Backup file not found: $BACKUP_FILE"
[[ -f "$IDENTITY_FILE" ]] || die "Identity key file not found: $IDENTITY_FILE"

command -v age >/dev/null 2>&1 || die "age is required for backup decryption."
command -v gzip >/dev/null 2>&1 || die "gzip is required."

if stat -f '%Lp' "$IDENTITY_FILE" >/dev/null 2>&1; then
  key_mode="$(stat -f '%Lp' "$IDENTITY_FILE")"
else
  key_mode="$(stat -c '%a' "$IDENTITY_FILE")"
fi
if [[ "$key_mode" != "600" && "$key_mode" != "400" ]]; then
  printf 'WARNING: Identity file %s permissions are %s (recommend chmod 600).\n' "$IDENTITY_FILE" "$key_mode" >&2
fi

CHECKSUM_FILE="${BACKUP_FILE}.sha256"
if [[ -f "$CHECKSUM_FILE" ]]; then
  verify_sha256_file "$(dirname "$CHECKSUM_FILE")" "$(basename "$CHECKSUM_FILE")"
else
  printf 'WARNING: Checksum sidecar %s not found; skipping SHA-256 verification.\n' "$CHECKSUM_FILE" >&2
fi

if [[ "$VERIFY_ONLY" == "true" ]]; then
  age -d -i "$IDENTITY_FILE" "$BACKUP_FILE" | gzip -t
  printf 'PASS: backup decrypted and gzip integrity verified (%s)\n' "$BACKUP_FILE"
  exit 0
fi

[[ "$CONFIRM_OVERWRITE" == "true" ]] || die "Refusing to overwrite database without --confirm-overwrite."
[[ -f "$ENV_FILE" ]] || die "Env file not found: $ENV_FILE"
[[ -f "$COMPOSE_FILE" ]] || die "Compose file not found: $COMPOSE_FILE"
command -v docker >/dev/null 2>&1 || die "docker is required for live restore."

age -d -i "$IDENTITY_FILE" "$BACKUP_FILE" \
  | gzip -dc \
  | docker compose --env-file "$ENV_FILE" -f "$COMPOSE_FILE" exec -T mysql \
      sh -c 'MYSQL_PWD="$MYSQL_ROOT_PASSWORD" exec mysql -u root "$MYSQL_DATABASE"'

printf 'PASS: backup restored into MySQL from %s\n' "$BACKUP_FILE"
