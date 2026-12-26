#!/usr/bin/env bash
set -Eeuo pipefail
umask 077

ENV_FILE="deploy/vps/.env.prod"
COMPOSE_FILE="compose.prod.yaml"
BACKUP_DIR_OVERRIDE=""
RETENTION_OVERRIDE=""
DRY_RUN="false"

usage() {
  cat <<'USAGE'
Usage: backup_mysql.sh [options]

Creates a gzip-compressed, age-encrypted MySQL 8.4 logical backup from Docker Compose.
Only the public age recipient key (age1...) belongs on the VPS.

Options:
  --env-file PATH        Path to production env file (default: deploy/vps/.env.prod)
  --compose-file PATH    Path to Compose file (default: compose.prod.yaml)
  --backup-dir PATH      Override BACKUP_DIR from env file
  --retention-days DAYS  Override BACKUP_RETENTION_DAYS from env file (default: 14)
  --dry-run              Validate dependencies, config, and age recipient without dumping DB
  -h, --help             Show this help message
USAGE
}

die() {
  printf 'ERROR: %s\n' "$1" >&2
  exit 1
}

read_env_value() {
  local file="$1"
  local target_key="$2"
  local line key val first last
  while IFS= read -r line || [[ -n "$line" ]]; do
    line="${line%$'\r'}"
    case "$line" in
      ""|\#*) continue ;;
    esac
    if [[ "$line" != *=* ]]; then
      continue
    fi
    key="${line%%=*}"
    val="${line#*=}"
    key="${key#"${key%%[![:space:]]*}"}"
    key="${key%"${key##*[![:space:]]}"}"
    if [[ "$key" != "$target_key" ]]; then
      continue
    fi
    val="${val#"${val%%[![:space:]]*}"}"
    val="${val%"${val##*[![:space:]]}"}"
    if [[ "${#val}" -ge 2 ]]; then
      first="${val:0:1}"
      last="${val: -1}"
      if [[ ( "$first" == '"' && "$last" == '"' ) || ( "$first" == "'" && "$last" == "'" ) ]]; then
        val="${val:1:${#val}-2}"
      fi
    fi
    printf '%s' "$val"
    return 0
  done < "$file"
  return 1
}

compute_sha256() {
  local target="$1"
  if command -v sha256sum >/dev/null 2>&1; then
    sha256sum "$target"
  elif command -v shasum >/dev/null 2>&1; then
    shasum -a 256 "$target"
  else
    die "Neither sha256sum nor shasum is installed."
  fi
}

while [[ $# -gt 0 ]]; do
  case "$1" in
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
    --backup-dir)
      [[ $# -ge 2 ]] || die "--backup-dir requires a path"
      BACKUP_DIR_OVERRIDE="$2"
      shift 2
      ;;
    --retention-days)
      [[ $# -ge 2 ]] || die "--retention-days requires an integer"
      RETENTION_OVERRIDE="$2"
      shift 2
      ;;
    --dry-run)
      DRY_RUN="true"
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

[[ -f "$ENV_FILE" ]] || die "Env file not found: $ENV_FILE"
[[ -f "$COMPOSE_FILE" ]] || die "Compose file not found: $COMPOSE_FILE"

command -v docker >/dev/null 2>&1 || die "docker is required."
command -v gzip >/dev/null 2>&1 || die "gzip is required."
command -v age >/dev/null 2>&1 || die "age is required for backup encryption."

AGE_RECIPIENT="$(read_env_value "$ENV_FILE" "AGE_RECIPIENT" || true)"
BACKUP_DIR="${BACKUP_DIR_OVERRIDE:-$(read_env_value "$ENV_FILE" "BACKUP_DIR" || true)}"
BACKUP_DIR="${BACKUP_DIR:-/var/backups/agentforge}"
RETENTION_DAYS="${RETENTION_OVERRIDE:-$(read_env_value "$ENV_FILE" "BACKUP_RETENTION_DAYS" || true)}"
RETENTION_DAYS="${RETENTION_DAYS:-14}"

[[ -n "$AGE_RECIPIENT" ]] || die "AGE_RECIPIENT is not set in $ENV_FILE"
case "$AGE_RECIPIENT" in
  AGE-SECRET-KEY-*)
    die "Refusing to use a secret identity as AGE_RECIPIENT. Store only the public age1... key on VPS."
    ;;
  age1REPLACE*)
    die "AGE_RECIPIENT still contains the placeholder key from .env.prod.example."
    ;;
  age1*)
    ;;
  *)
    die "AGE_RECIPIENT must be a valid age public key starting with 'age1'."
    ;;
esac

if ! [[ "$RETENTION_DAYS" =~ ^[0-9]+$ ]] || [[ "$RETENTION_DAYS" -lt 1 ]]; then
  die "BACKUP_RETENTION_DAYS must be a positive integer (got: $RETENTION_DAYS)."
fi

if [[ "$DRY_RUN" == "true" ]]; then
  printf 'DRY_RUN: PASS (compose=%s, env=%s, backup_dir=%s, retention_days=%s)\n' \
    "$COMPOSE_FILE" "$ENV_FILE" "$BACKUP_DIR" "$RETENTION_DAYS"
  exit 0
fi

mkdir -p "$BACKUP_DIR"
chmod 700 "$BACKUP_DIR"

TIMESTAMP="$(date -u +"%Y%m%dT%H%M%SZ")"
OUT_FILE="${BACKUP_DIR}/agentforge-mysql-${TIMESTAMP}.sql.gz.age"
CHECKSUM_FILE="${OUT_FILE}.sha256"
TMP_FILE="$(mktemp "${BACKUP_DIR}/.agentforge-mysql-${TIMESTAMP}.XXXXXX.tmp")"

cleanup() {
  if [[ -f "$TMP_FILE" ]]; then
    rm -f "$TMP_FILE"
  fi
}
trap cleanup EXIT

docker compose --env-file "$ENV_FILE" -f "$COMPOSE_FILE" exec -T mysql \
  sh -c 'MYSQL_PWD="$MYSQL_ROOT_PASSWORD" exec mysqldump -u root --single-transaction --routines --triggers --events --set-gtid-purged=OFF --no-tablespaces "$MYSQL_DATABASE"' \
  | gzip -c \
  | age -r "$AGE_RECIPIENT" -o "$TMP_FILE"

[[ -s "$TMP_FILE" ]] || die "Encrypted backup output is empty; aborting."

mv "$TMP_FILE" "$OUT_FILE"
chmod 600 "$OUT_FILE"

(cd "$BACKUP_DIR" && compute_sha256 "$(basename "$OUT_FILE")") > "$CHECKSUM_FILE"
chmod 600 "$CHECKSUM_FILE"

find "$BACKUP_DIR" -maxdepth 1 -type f -name 'agentforge-mysql-*.sql.gz.age' -mtime +"$RETENTION_DAYS" -delete
find "$BACKUP_DIR" -maxdepth 1 -type f -name 'agentforge-mysql-*.sql.gz.age.sha256' -mtime +"$RETENTION_DAYS" -delete

printf 'PASS: encrypted backup written to %s (checksum: %s)\n' "$OUT_FILE" "$CHECKSUM_FILE"
