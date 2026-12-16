#!/bin/bash
# D Company ERP — one-command production installer for an Ubuntu 22.04 VM
# (Oracle Cloud Always Free, AWS, GCP, DigitalOcean, anywhere with Docker support).
#
# Run this AFTER you've:
#   1. SSH'd into your fresh Ubuntu VM
#   2. Cloned (or scp'd) this repo to /opt/d-company-erp/
#   3. Pointed your domain's A record at this VM's public IP
#
# Then:
#   cd /opt/d-company-erp
#   sudo bash infra/scripts/install-on-vm.sh yourdomain.com
# Existing installs additionally require: --maintenance-confirmed. Historical
# Code14 and Code16 installs whose image labels predate full-SHA provenance also
# require their exact, one-time legacy revision flag documented below.
#
# What it does:
#   1. Installs Docker + docker compose plugin
#   2. Opens ports 80 and 443 in Ubuntu's iptables (Oracle gotcha)
#   3. Generates or safely backfills strong secrets via generate-secrets.sh
#   4. Sets the DOMAIN in .env
#   5. Brings up the prod stack (Caddy auto-issues Let's Encrypt cert)
#   6. Runs migrations + seed scripts
#   7. Prints the URL and a credential-location handoff without exposing secrets
#
# Total time: ~5 minutes after DNS has propagated.

set -euo pipefail

INSTALLER_ARGS=("$@")

if [ "$EUID" -ne 0 ]; then
  echo "Run with sudo: sudo bash $0 yourdomain.com"
  exit 1
fi

DOMAIN="${1:-}"
if [ -z "$DOMAIN" ]; then
  echo "Usage: sudo bash $0 yourdomain.com [--maintenance-confirmed]" >&2
  echo "(the domain you bought and pointed at this VM's IP)"
  exit 1
fi
shift

MAINTENANCE_CONFIRMED=false
BUILD55_ACCEPTANCE_CREDENTIAL_FILE=""
BUILD66_ACCEPTANCE_CREDENTIAL_FILE=""
BUILD72_UPGRADE_EVIDENCE=""
BUILD90_UPGRADE_EVIDENCE=""
BUILD91_UPGRADE_EVIDENCE=""
LEGACY_CODE14_REVISION=""
LEGACY_CODE16_REVISION=""
KNOWN_CODE14_REVISION="e5e90df5781e93681b8e9dcdd1ae9a6a5fb6a0b9"
KNOWN_CODE14_SHORT_REVISION="e5e90df"
KNOWN_CODE16_REVISION="2ac3fc88e4ce14d0f05d049b443a6a09c387a78a"
while [ "$#" -gt 0 ]; do
  case "$1" in
    --maintenance-confirmed)
      MAINTENANCE_CONFIRMED=true
      shift
      ;;
    --build55-acceptance-credential-file)
      if [ "$#" -lt 2 ] || [[ "$2" != /* ]]; then
        echo "Build55 acceptance requires an absolute private credential file path." >&2; exit 1
      fi
      BUILD55_ACCEPTANCE_CREDENTIAL_FILE=$2
      shift 2
      ;;
    --build66-acceptance-credential-file)
      if [ "$#" -lt 2 ] || [[ "$2" != /* ]] || [ -n "$BUILD66_ACCEPTANCE_CREDENTIAL_FILE" ]; then
        echo "Build66 requires one absolute private Owner acceptance file path." >&2; exit 1
      fi
      BUILD66_ACCEPTANCE_CREDENTIAL_FILE=$2
      shift 2
      ;;
    --build72-upgrade-evidence)
      if [ "$#" -lt 2 ] || [[ "$2" != /* ]] || [ -n "$BUILD72_UPGRADE_EVIDENCE" ]; then
        echo "Build72 requires exactly one absolute reviewed upgrade evidence path." >&2; exit 1
      fi
      BUILD72_UPGRADE_EVIDENCE=$2
      shift 2
      ;;
    --build90-upgrade-evidence)
      if [ "$#" -lt 2 ] || [[ "$2" != /* ]] || [ -n "$BUILD90_UPGRADE_EVIDENCE" ]; then
        echo "Build90 requires exactly one absolute reviewed upgrade evidence path." >&2; exit 1
      fi
      BUILD90_UPGRADE_EVIDENCE=$2
      shift 2
      ;;
    --build91-upgrade-evidence)
      if [ "$#" -lt 2 ] || [[ "$2" != /* ]] || [ -n "$BUILD91_UPGRADE_EVIDENCE" ]; then
        echo "Build91 requires exactly one absolute reviewed upgrade evidence path." >&2; exit 1
      fi
      BUILD91_UPGRADE_EVIDENCE=$2
      shift 2
      ;;
    --legacy-code16-revision)
      if [ "$#" -lt 2 ]; then
        echo "--legacy-code16-revision requires the exact 40-character revision." >&2
        exit 1
      fi
      LEGACY_CODE16_REVISION=$2
      shift 2
      ;;
    --legacy-code14-revision)
      if [ "$#" -lt 2 ]; then
        echo "--legacy-code14-revision requires the exact 40-character revision." >&2
        exit 1
      fi
      LEGACY_CODE14_REVISION=$2
      shift 2
      ;;
    *)
      echo "Unknown installer option: $1" >&2
      exit 1
      ;;
  esac
done
if [ -n "$LEGACY_CODE14_REVISION" ] && [ -n "$LEGACY_CODE16_REVISION" ]; then
  echo "Only one legacy revision bridge may be selected." >&2
  exit 1
fi
if [ "${#DOMAIN}" -gt 253 ] || \
   ! [[ "$DOMAIN" =~ ^([A-Za-z0-9]([A-Za-z0-9-]{0,61}[A-Za-z0-9])?\.)+[A-Za-z]{2,63}$ ]]; then
  echo "Domain must be a plain DNS hostname (for example erp.example.com)." >&2
  exit 1
fi
DOMAIN=$(printf '%s' "$DOMAIN" | tr '[:upper:]' '[:lower:]')

SCRIPT_SOURCE_ROOT=$(cd "$(dirname "$0")/../.." && pwd -P)
if [ -n "${DCOMPANY_PRODUCTION_REPO_DIR:-}" ]; then
  REPO_DIR=$(cd "$DCOMPANY_PRODUCTION_REPO_DIR" && pwd -P)
else
  REPO_DIR=$SCRIPT_SOURCE_ROOT
fi
cd "$REPO_DIR"
ROLLBACK_ROOT=/var/lib/dcompany-erp/deployment-rollbacks
BUILD_SNAPSHOT_ROOT=/var/lib/dcompany-erp/build-snapshots
SECURITY_EVIDENCE_ROOT=/var/lib/dcompany-erp/container-security
SYFT_IMAGE='anchore/syft:v1.42.3@sha256:5999d209a342e55e9edf70bf8930fb5b86d8f2a783fa401178372c50e21b1d36'
GRYPE_IMAGE='anchore/grype:v0.118.0@sha256:8a93fc48da96bd6ec5981279d099b69de11541dc68fdf222fb9161f8ff284af7'
# Root tar otherwise preserves archive mode bits instead of applying this mask;
# every Git-archive extraction below therefore uses --no-same-permissions.
umask 077
# Validate an inherited descriptor without acquiring or creating a lock. The
# unpublished successor must stop before even the lock helper creates state.
if [ "${DCOMPANY_PRODUCTION_INSTALL_LOCK_FD:-}" = 9 ]; then
  if ! [[ "${DCOMPANY_PRODUCTION_INSTALL_LOCK_ID:-}" =~ ^[0-9]+:[0-9]+$ ]]; then
    echo "Production lock descriptor identity is missing." >&2
    exit 1
  fi
  # 8180 is a regular file with mode 0600; inspect the descriptor, not its path.
  lock_fd_metadata=$(stat -Lc '%u:%g:%a:%h:%f:%d:%i' "/proc/$$/fd/9")
  expected_lock_fd_metadata="0:0:600:1:8180:${DCOMPANY_PRODUCTION_INSTALL_LOCK_ID}"
  if [ "$lock_fd_metadata" != "$expected_lock_fd_metadata" ]; then
    echo "Production lock descriptor failed ownership/type validation." >&2
    exit 1
  fi
fi

# BEGIN UNREVIEWED SUCCESSOR PREFLIGHT
source_app_version() {
  awk -F= '$1 == "APP_VERSION" { count++; version=$2 }
    END { if (count != 1 || version !~ /^3[.]1[.][0-9]+$/) exit 1; print version }'
}
refuse_unreviewed_successor() {
  local script_template="$SCRIPT_SOURCE_ROOT/.env.production.example"
  local script_version repo_version
  if [ ! -f "$script_template" ] || [ -L "$script_template" ] || \
     [ "$(realpath "$script_template")" != "$script_template" ] || \
     ! script_version=$(source_app_version < "$script_template"); then
    echo "Production candidate source version is missing, malformed or linked." >&2
    return 1
  fi
  # Read the executing source first: changing REPO_DIR, .env or CLI flags cannot
  # disguise this closed candidate as a historical or fresh-install release.
  if [ "$script_version" = 3.1.84 ] && [ -z "${BUILD90_UPGRADE_EVIDENCE:-}" ]; then
    echo "Build90 production admission is closed: the existing Redis recreation hold requires a reviewed Build86-to-Build90 transition." >&2
    return 1
  fi
  if [ "$script_version" = 3.1.86 ]; then
    echo "Build91 version 3.1.86 is superseded by the original GTA release." >&2
    return 1
  fi
  if [ "$script_version" = 3.1.87 ]; then
    echo "Build91 version 3.1.87 is superseded by the 3.1.94 release candidate." >&2
    return 1
  fi
  if [ "$script_version" = 3.1.88 ]; then
    echo "Build91 version 3.1.88 is superseded by the 3.1.94 release candidate." >&2
    return 1
  fi
  if [ "$script_version" = 3.1.89 ]; then
    echo "Build91 version 3.1.89 is superseded by the 3.1.94 release candidate." >&2
    return 1
  fi
  if [ "$script_version" = 3.1.90 ]; then
    echo "Build91 version 3.1.90 is superseded by the 3.1.94 release candidate." >&2
    return 1
  fi
  if [ "$script_version" = 3.1.91 ]; then
    echo "Build91 version 3.1.91 is superseded by the 3.1.94 release candidate." >&2
    return 1
  fi
  if [ "$script_version" = 3.1.92 ]; then
    echo "Build91 version 3.1.92 is superseded by the 3.1.94 release candidate." >&2
    return 1
  fi
  if [ "$script_version" = 3.1.93 ]; then
    echo "Build91 version 3.1.93 is superseded by the 3.1.94 release candidate." >&2
    return 1
  fi
  if [ "$script_version" = 3.1.94 ] && [ -z "${BUILD91_UPGRADE_EVIDENCE:-}" ]; then
    echo "Build91 production admission is closed: the existing Redis recreation hold requires a reviewed Build90-to-Build91 transition." >&2
    return 1
  fi
  if [ "$script_version" = 3.1.79 ] && [ -z "${BUILD72_UPGRADE_EVIDENCE:-}" ]; then
    echo "Build72 production admission is closed: reviewed deployed-image/source provenance, current fleet evidence and Redis ACTIVE_REDIS_REPAIR.json / CONFIG_RECREATION_HOLD.json recreation admission are unavailable. Neither upgrades nor fresh-install fallback are admitted." >&2
    return 1
  fi
  if ! repo_version=$(git show HEAD:.env.production.example 2>/dev/null | source_app_version); then
    echo "Production repository source version could not be verified." >&2
    return 1
  fi
  if [ "$script_version" = 3.1.80 ] || [ "$repo_version" = 3.1.80 ]; then
    echo "Build87 is a superseded unsigned candidate; this installer admits the corrected successor." >&2
    return 1
  fi
  if [ "$script_version" = 3.1.81 ] || [ "$repo_version" = 3.1.81 ]; then
    echo "Build88 did not pass the release gates; this installer admits the corrected successor." >&2
    return 1
  fi
  if [ "$script_version" = 3.1.82 ] || [ "$repo_version" = 3.1.82 ]; then
    echo "Build89 did not pass the release gates; this installer admits the corrected successor." >&2
    return 1
  fi
  if [ "$script_version" = 3.1.83 ] || [ "$repo_version" = 3.1.83 ]; then
    echo "Build90 version 3.1.83 is superseded by the corrected patch." >&2
    return 1
  fi
  if [ "$script_version" = 3.1.85 ] || [ "$repo_version" = 3.1.85 ]; then
    echo "Build91 version 3.1.85 is superseded by the original GTA release." >&2
    return 1
  fi
  if [ "$repo_version" = 3.1.84 ] || [ -n "${BUILD90_UPGRADE_EVIDENCE:-}" ]; then
    if [ "$repo_version" != 3.1.84 ] || [ "$script_version" != 3.1.84 ] || \
       [ "${MAINTENANCE_CONFIRMED:-false}" != true ] || [ ! -f .env ] || [ -L .env ] || \
       [ -n "${BUILD91_UPGRADE_EVIDENCE:-}${BUILD72_UPGRADE_EVIDENCE:-}${BUILD55_ACCEPTANCE_CREDENTIAL_FILE:-}${BUILD66_ACCEPTANCE_CREDENTIAL_FILE:-}${LEGACY_CODE14_REVISION:-}${LEGACY_CODE16_REVISION:-}" ]; then
      echo "Build90 production admission is closed: the Redis recreation hold requires its exact existing upgrade, maintenance confirmation and reviewed evidence." >&2
      return 1
    fi
  fi
  if [ "$repo_version" = 3.1.86 ]; then
    echo "Build91 version 3.1.86 is superseded by the original GTA release." >&2
    return 1
  fi
  if [ "$repo_version" = 3.1.87 ]; then
    echo "Build91 version 3.1.87 is superseded by the 3.1.94 release candidate." >&2
    return 1
  fi
  if [ "$repo_version" = 3.1.88 ]; then
    echo "Build91 version 3.1.88 is superseded by the 3.1.94 release candidate." >&2
    return 1
  fi
  if [ "$repo_version" = 3.1.89 ]; then
    echo "Build91 version 3.1.89 is superseded by the 3.1.94 release candidate." >&2
    return 1
  fi
  if [ "$repo_version" = 3.1.90 ]; then
    echo "Build91 version 3.1.90 is superseded by the 3.1.94 release candidate." >&2
    return 1
  fi
  if [ "$repo_version" = 3.1.91 ]; then
    echo "Build91 version 3.1.91 is superseded by the 3.1.94 release candidate." >&2
    return 1
  fi
  if [ "$repo_version" = 3.1.92 ]; then
    echo "Build91 version 3.1.92 is superseded by the 3.1.94 release candidate." >&2
    return 1
  fi
  if [ "$repo_version" = 3.1.93 ]; then
    echo "Build91 version 3.1.93 is superseded by the 3.1.94 release candidate." >&2
    return 1
  fi
  if [ "$repo_version" = 3.1.94 ] || [ -n "${BUILD91_UPGRADE_EVIDENCE:-}" ]; then
    if [ "$repo_version" != 3.1.94 ] || \
       [ "$script_version" != "$repo_version" ] || \
       [ "${MAINTENANCE_CONFIRMED:-false}" != true ] || [ ! -f .env ] || [ -L .env ] || \
       [ -n "${BUILD90_UPGRADE_EVIDENCE:-}${BUILD72_UPGRADE_EVIDENCE:-}${BUILD55_ACCEPTANCE_CREDENTIAL_FILE:-}${BUILD66_ACCEPTANCE_CREDENTIAL_FILE:-}${LEGACY_CODE14_REVISION:-}${LEGACY_CODE16_REVISION:-}" ]; then
      echo "Build91 production admission is closed: the Redis recreation hold requires its exact existing upgrade, maintenance confirmation and reviewed evidence." >&2
      return 1
    fi
  fi
  if [ "$repo_version" = 3.1.68 ] || [ "$script_version" = 3.1.68 ]; then
    echo "Build75 is a superseded tagged candidate; this installer admits only the reviewed successor." >&2
    return 1
  fi
  if [ "$repo_version" = 3.1.69 ] || [ "$script_version" = 3.1.69 ]; then
    echo "Build76 is a superseded signed candidate; this installer admits only the reviewed successor." >&2
    return 1
  fi
  if [ "$repo_version" = 3.1.70 ] || [ "$script_version" = 3.1.70 ]; then
    echo "Build77 is a superseded tagged candidate; this installer admits only the reviewed successor." >&2
    return 1
  fi
  if [ "$repo_version" = 3.1.71 ] || [ "$script_version" = 3.1.71 ]; then
    echo "Build78 is a superseded tagged candidate; this installer admits only the reviewed successor." >&2
    return 1
  fi
  if [ "$repo_version" = 3.1.72 ] || [ "$script_version" = 3.1.72 ]; then
    echo "Build79 is a superseded tagged candidate; this installer admits only the reviewed successor." >&2
    return 1
  fi
  if [ "$repo_version" = 3.1.73 ] || [ "$script_version" = 3.1.73 ]; then
    echo "Build80 is a predecessor candidate; this fallback installer admits only its exact successor." >&2
    return 1
  fi
  if [ "$repo_version" = 3.1.74 ] || [ "$script_version" = 3.1.74 ]; then
    echo "Build81 is a superseded tagged candidate; this fallback installer admits only its exact successor." >&2
    return 1
  fi
  if [ "$repo_version" = 3.1.75 ] || [ "$script_version" = 3.1.75 ]; then
    echo "Build82 is a superseded tagged candidate; this fallback installer admits only its exact successor." >&2
    return 1
  fi
  if [ "$repo_version" = 3.1.76 ] || [ "$script_version" = 3.1.76 ]; then
    echo "Build83 is a superseded signed candidate; this fallback installer admits only its exact successor." >&2
    return 1
  fi
  if [ "$repo_version" = 3.1.77 ] || [ "$script_version" = 3.1.77 ]; then
    echo "Build84 is a superseded tagged candidate; this fallback installer admits only its exact successor." >&2
    return 1
  fi
  if [ "$repo_version" = 3.1.78 ] || [ "$script_version" = 3.1.78 ]; then
    echo "Build85 is a superseded signed candidate; this fallback installer admits only its exact successor." >&2
    return 1
  fi
  if [ "$repo_version" = 3.1.79 ] && [ "$script_version" != 3.1.79 ]; then
    echo "Build72 production admission is closed: the repository selects the unreviewed successor even though another installer source was invoked." >&2
    return 1
  fi
  if [ -n "${BUILD72_UPGRADE_EVIDENCE:-}" ]; then
    if [ "$repo_version" != 3.1.79 ] || [ "$script_version" != 3.1.79 ] || \
       [ "${MAINTENANCE_CONFIRMED:-false}" != true ] || [ ! -f .env ] || [ -L .env ] || \
       [ -n "${BUILD55_ACCEPTANCE_CREDENTIAL_FILE:-}${BUILD66_ACCEPTANCE_CREDENTIAL_FILE:-}${LEGACY_CODE14_REVISION:-}${LEGACY_CODE16_REVISION:-}" ]; then
      echo "Build72 production admission is closed: the exact existing upgrade, maintenance confirmation and reviewed evidence are required." >&2
      return 1
    fi
  fi
  if [ "$script_version" != "$repo_version" ] || \
     ! git show HEAD:infra/scripts/install-on-vm.sh 2>/dev/null | cmp -s - "$SCRIPT_SOURCE_ROOT/infra/scripts/install-on-vm.sh"; then
    echo "Production installer and repository source identities differ." >&2
    return 1
  fi
}
refuse_unreviewed_successor || exit 1
# END UNREVIEWED SUCCESSOR PREFLIGHT

# Bash redirections cannot request O_NOFOLLOW. The reviewed helper creates and
# locks the descriptor only after the candidate admission preflight passed.
if [ "${DCOMPANY_PRODUCTION_INSTALL_LOCK_FD:-}" != 9 ]; then
  if ! command -v python3 >/dev/null 2>&1; then
    echo "python3 is required for secure production installer locking." >&2
    exit 1
  fi
  exec python3 "$SCRIPT_SOURCE_ROOT/infra/scripts/production_install_lock.py" \
    "$SCRIPT_SOURCE_ROOT/infra/scripts/install-on-vm.sh" "${INSTALLER_ARGS[@]}"
fi
if ! flock -n 9; then
  echo "Another D Company production install or upgrade is already running." >&2
  exit 1
fi
CURRENT_REVISION=$(git rev-parse HEAD 2>/dev/null || true)
if ! [[ "$CURRENT_REVISION" =~ ^[0-9a-f]{40}$ ]] || \
   [ -n "$(git status --porcelain --untracked-files=normal)" ]; then
  echo "Production install requires a clean Git checkout at an exact release commit." >&2
  exit 1
fi

# Freeze every privileged release input before Docker, Compose, environment
# preparation, cutover, or parity verification runs. Bash can read a script
# lazily, so merely pointing selected commands at a git archive is not enough:
# re-exec the installer itself from the root-private snapshot as well.
CANDIDATE_BUILD_ROOT=${DCOMPANY_PRODUCTION_RELEASE_SNAPSHOT:-}
CANDIDATE_SOURCE_ARCHIVE_SHA256=${DCOMPANY_PRODUCTION_SOURCE_ARCHIVE_SHA256:-}
if [ -z "$CANDIDATE_BUILD_ROOT" ]; then
  CANDIDATE_BUILD_ROOT=$(mktemp -d \
    "$BUILD_SNAPSHOT_ROOT/${CURRENT_REVISION}.XXXXXX")
  chmod 700 "$CANDIDATE_BUILD_ROOT"
  CANDIDATE_SOURCE_ARCHIVE="$CANDIDATE_BUILD_ROOT/source.tar"
  git archive --format=tar "$CURRENT_REVISION" > "$CANDIDATE_SOURCE_ARCHIVE"
  if [ ! -s "$CANDIDATE_SOURCE_ARCHIVE" ]; then
    rm -rf "$CANDIDATE_BUILD_ROOT"
    echo "Immutable candidate source archive is empty." >&2
    exit 1
  fi
  CANDIDATE_SOURCE_ARCHIVE_SHA256=$(sha256sum "$CANDIDATE_SOURCE_ARCHIVE" \
    | awk '{print $1}')
  tar -tf "$CANDIDATE_SOURCE_ARCHIVE" >/dev/null
  tar --no-same-permissions -xf "$CANDIDATE_SOURCE_ARCHIVE" \
    -C "$CANDIDATE_BUILD_ROOT"
  # The scanner requires this non-secret, reviewed template to retain its Git
  # mode even though the rest of the frozen snapshot stays private under umask 077.
  candidate_vex_template="$CANDIDATE_BUILD_ROOT/infra/security/vex/zlib-cve-2026-85091.openvex.json"
  if [ ! -f "$candidate_vex_template" ] || [ -L "$candidate_vex_template" ] || \
     [ "$(realpath "$candidate_vex_template")" != "$candidate_vex_template" ]; then
    echo "Frozen zlib VEX template is missing or linked." >&2
    exit 1
  fi
  chmod 0644 "$candidate_vex_template"
  # Docker COPY preserves these modes. The final scanner and backend profile
  # checks run as the image's unprivileged user, outside the private snapshot.
  candidate_zlib_verifier="$CANDIDATE_BUILD_ROOT/infra/docker/caddy-zlib/verify-official-zlib.sh"
  candidate_backend_profile="$CANDIDATE_BUILD_ROOT/infra/docker/verify-backend-runtime-profile.py"
  candidate_backport_verifier="$CANDIDATE_BUILD_ROOT/infra/docker/openssl/verify-backport-runtime.sh"
  candidate_vendor_verifier="$CANDIDATE_BUILD_ROOT/infra/docker/openssl/verify-vendor-r1.sh"
  for candidate_runtime_input in "$candidate_zlib_verifier" "$candidate_backend_profile" \
    "$candidate_backport_verifier" "$candidate_vendor_verifier"; do
    if [ ! -f "$candidate_runtime_input" ] || [ -L "$candidate_runtime_input" ] || \
       [ "$(realpath "$candidate_runtime_input")" != "$candidate_runtime_input" ]; then
      echo "Frozen runtime verifier is missing or linked." >&2; exit 1
    fi
  done
  # The hardened scanner binds the OpenSSL verifiers read-only as UID 65532.
  chmod 0755 "$candidate_zlib_verifier" "$candidate_backport_verifier" "$candidate_vendor_verifier"
  chmod 0644 "$candidate_backend_profile"
  rm -f "$CANDIDATE_SOURCE_ARCHIVE"
  test ! -e "$CANDIDATE_BUILD_ROOT/.git"
  test -f "$CANDIDATE_BUILD_ROOT/infra/scripts/install-on-vm.sh"
  export DCOMPANY_PRODUCTION_REPO_DIR="$REPO_DIR"
  export DCOMPANY_PRODUCTION_RELEASE_SNAPSHOT="$CANDIDATE_BUILD_ROOT"
  export DCOMPANY_PRODUCTION_RELEASE_REVISION="$CURRENT_REVISION"
  export DCOMPANY_PRODUCTION_SOURCE_ARCHIVE_SHA256="$CANDIDATE_SOURCE_ARCHIVE_SHA256"
  exec /bin/bash "$CANDIDATE_BUILD_ROOT/infra/scripts/install-on-vm.sh" \
    "${INSTALLER_ARGS[@]}"
fi
if [ "$SCRIPT_SOURCE_ROOT" != "$CANDIDATE_BUILD_ROOT" ] || \
   [ "${DCOMPANY_PRODUCTION_RELEASE_REVISION:-}" != "$CURRENT_REVISION" ] || \
   ! [[ "$CANDIDATE_SOURCE_ARCHIVE_SHA256" =~ ^[0-9a-f]{64}$ ]] || \
   [ "$(stat -Lc '%u:%g:%a:%F' "$CANDIDATE_BUILD_ROOT")" \
     != "0:0:700:directory" ]; then
  echo "Frozen production release snapshot failed identity validation." >&2
  exit 1
fi
RELEASE_COMPOSE_FILE="$CANDIDATE_BUILD_ROOT/docker-compose.prod.yml"
CANDIDATE_PARITY_TOOL="$CANDIDATE_BUILD_ROOT/ops/runtime_release_parity.py"
PREPARE_ENV_TOOL="$CANDIDATE_BUILD_ROOT/infra/scripts/prepare-production-env.sh"
CAPACITY_CHECK_TOOL="$CANDIDATE_BUILD_ROOT/infra/scripts/check-upgrade-capacity.sh"
HARDENED_SCANNER_TOOL="$CANDIDATE_BUILD_ROOT/infra/scripts/run-hardened-image-scanners.sh"
EMULATOR_QUARANTINE_VERIFIER="$CANDIDATE_BUILD_ROOT/infra/scripts/verify-code30-2-emulator-quarantine.py"
EMULATOR_QUARANTINE_EVIDENCE="$CANDIDATE_BUILD_ROOT/releases/evidence/code30-2-emulator-quarantine.json"
POST_CLEANUP_STATE_VERIFIER="$CANDIDATE_BUILD_ROOT/infra/scripts/verify-code30-2-post-cleanup-state.py"
POST_CLEANUP_STATE_SQL="$CANDIDATE_BUILD_ROOT/infra/scripts/verify-code30-2-post-cleanup-state.sql"
BUILD42_PENDING_COMPATIBILITY_VERIFIER="$CANDIDATE_BUILD_ROOT/infra/scripts/verify-build42-pending-compatibility.py"
BUILD45_PENDING_COMPATIBILITY_VERIFIER="$CANDIDATE_BUILD_ROOT/infra/scripts/verify-build45-pending-compatibility.py"
BUILD45_PENDING_STATE_SQL="$CANDIDATE_BUILD_ROOT/infra/scripts/verify-build45-pending-state.sql"
BUILD46_PENDING_COMPATIBILITY_VERIFIER="$CANDIDATE_BUILD_ROOT/infra/scripts/verify-build46-pending-compatibility.py"
BUILD47_PENDING_COMPATIBILITY_VERIFIER="$CANDIDATE_BUILD_ROOT/infra/scripts/verify-build47-pending-compatibility.py"
BUILD48_PENDING_COMPATIBILITY_VERIFIER="$CANDIDATE_BUILD_ROOT/infra/scripts/verify-build48-pending-compatibility.py"
BUILD49_PENDING_COMPATIBILITY_VERIFIER="$CANDIDATE_BUILD_ROOT/infra/scripts/verify-build49-pending-compatibility.py"
BUILD50_PENDING_COMPATIBILITY_VERIFIER="$CANDIDATE_BUILD_ROOT/infra/scripts/verify-build50-pending-compatibility.py"
BUILD50_POST_MIGRATION_VERIFIER="$CANDIDATE_BUILD_ROOT/infra/scripts/verify-build50-post-migration-state.py"
BUILD51_POST_MIGRATION_VERIFIER="$CANDIDATE_BUILD_ROOT/infra/scripts/verify-build51-post-migration-state.py"
BUILD51_POST_MIGRATION_SQL="$CANDIDATE_BUILD_ROOT/infra/scripts/verify-build51-post-migration-state.sql"
BUILD52_PENDING_COMPATIBILITY_VERIFIER="$CANDIDATE_BUILD_ROOT/infra/scripts/verify-build52-pending-compatibility.py"
BUILD53_PENDING_COMPATIBILITY_VERIFIER="$CANDIDATE_BUILD_ROOT/infra/scripts/verify-build53-pending-compatibility.py"
BUILD54_PENDING_COMPATIBILITY_VERIFIER="$CANDIDATE_BUILD_ROOT/infra/scripts/verify-build54-pending-compatibility.py"
BUILD52_TRANSITION_STATE_SQL="$CANDIDATE_BUILD_ROOT/infra/scripts/verify-build52-transition-state.sql"
BUILD55_VERIFIER="$CANDIDATE_BUILD_ROOT/infra/scripts/verify-build55-pending-compatibility.py"
BUILD55_TRANSITION_SQL="$CANDIDATE_BUILD_ROOT/infra/scripts/verify-build55-transition-state.sql"
BUILD55_RUNTIME_CAPTURE="$CANDIDATE_BUILD_ROOT/infra/scripts/capture-build55-runtime.py"
BUILD55_AUTH_TOOL="$CANDIDATE_BUILD_ROOT/infra/scripts/verify-build55-authenticated-acceptance.py"
WEB_PUBLIC_ASSET_VERIFIER="$CANDIDATE_BUILD_ROOT/ops/verify_web_public_assets.py"
BUSINESS_QUIESCENCE_VERIFIER="$CANDIDATE_BUILD_ROOT/infra/scripts/verify-production-business-quiescence.py"
BUSINESS_QUIESCENCE_SQL="$CANDIDATE_BUILD_ROOT/infra/scripts/verify-production-business-quiescence.sql"
CLEANUP_RUNNER="$REPO_DIR/infra/scripts/cleanup-code30-production-trial-data.sh"
for release_input in \
  "$RELEASE_COMPOSE_FILE" \
  "$CANDIDATE_PARITY_TOOL" \
  "$PREPARE_ENV_TOOL" "$CAPACITY_CHECK_TOOL" "$HARDENED_SCANNER_TOOL" \
  "$EMULATOR_QUARANTINE_VERIFIER" "$EMULATOR_QUARANTINE_EVIDENCE" \
  "$POST_CLEANUP_STATE_VERIFIER" "$POST_CLEANUP_STATE_SQL" \
  "$BUILD42_PENDING_COMPATIBILITY_VERIFIER" \
  "$BUILD45_PENDING_COMPATIBILITY_VERIFIER" "$BUILD45_PENDING_STATE_SQL" \
  "$BUILD46_PENDING_COMPATIBILITY_VERIFIER" \
  "$BUILD47_PENDING_COMPATIBILITY_VERIFIER" \
  "$BUILD48_PENDING_COMPATIBILITY_VERIFIER" \
  "$BUILD50_PENDING_COMPATIBILITY_VERIFIER" "$BUILD50_POST_MIGRATION_VERIFIER" \
  "$BUILD51_POST_MIGRATION_VERIFIER" "$BUILD51_POST_MIGRATION_SQL" \
  "$BUILD52_PENDING_COMPATIBILITY_VERIFIER" "$BUILD53_PENDING_COMPATIBILITY_VERIFIER" \
  "$BUILD54_PENDING_COMPATIBILITY_VERIFIER" \
  "$BUILD52_TRANSITION_STATE_SQL" "$BUILD55_VERIFIER" "$BUILD55_TRANSITION_SQL" \
  "$BUILD55_RUNTIME_CAPTURE" "$BUILD55_AUTH_TOOL" \
  "$BUILD49_PENDING_COMPATIBILITY_VERIFIER" "$WEB_PUBLIC_ASSET_VERIFIER" \
  "$BUSINESS_QUIESCENCE_VERIFIER" "$BUSINESS_QUIESCENCE_SQL"; do
  if [ ! -f "$release_input" ] || [ -L "$release_input" ]; then
    echo "Frozen production release snapshot is incomplete or linked." >&2
    exit 1
  fi
done

BUILD66_VERIFIER="$CANDIDATE_BUILD_ROOT/infra/scripts/verify-build66-transition.py"
LEDGER_PROJECTION_SQL="$CANDIDATE_BUILD_ROOT/infra/scripts/verify-build66-shift-projection.sql"
BUILD66_POST_PROOF_SUCCEEDED=false
BUILD66_APP_WRITERS_STARTED=false
RETAINED_REDIS_TRANSITION=false
BUILD90_SAME_SCHEMA=false
RETAINED_REDIS_BUILD=86
RETAINED_REDIS_EVIDENCE=""
LEDGER_TRANSITION_OPTIONS=()
TYPED_LEDGER_TRANSITION=false
BUILD72_RUNTIME="$CANDIDATE_BUILD_ROOT/infra/scripts/verify-build72-upgrade-runtime.py"
BUILD72_REDIS_BASELINE=""
BUILD72_REDIS_BASELINE_SHA256=""
BUILD72_STORAGE_BASELINE=""
BUILD72_STORAGE_BASELINE_SHA256=""
BUILD72_MIGRATION_STARTED=false
BUILD72_COMPOSE_NO_DEPS=()
LEDGER_BUILD=Build66
if grep -qx 'APP_VERSION=3.1.64' "$CANDIDATE_BUILD_ROOT/.env.production.example"; then
  if [ ! -f .env ] || [ -z "$BUILD66_ACCEPTANCE_CREDENTIAL_FILE" ] || \
     [ -n "$BUILD55_ACCEPTANCE_CREDENTIAL_FILE" ] || \
     [ -n "$LEGACY_CODE14_REVISION" ] || [ -n "$LEGACY_CODE16_REVISION" ]; then
    echo "Build66 requires the exact existing Build65 deployment and a private Owner acceptance input." >&2
    exit 1
  fi
  for release_input in "$BUILD66_VERIFIER" "$LEDGER_PROJECTION_SQL"; do
    if [ ! -f "$release_input" ] || [ -L "$release_input" ]; then
      echo "Frozen Build66 transition proof is incomplete or linked." >&2; exit 1
    fi
  done
  TYPED_LEDGER_TRANSITION=true
elif grep -Fqx -e 'APP_VERSION=3.1.79' -e 'APP_VERSION=3.1.84' -e 'APP_VERSION=3.1.94' "$CANDIDATE_BUILD_ROOT/.env.production.example"; then
  LEDGER_BUILD=Build72
  RETAINED_REDIS_EVIDENCE="$BUILD72_UPGRADE_EVIDENCE"
  if grep -Fqx -e 'APP_VERSION=3.1.84' -e 'APP_VERSION=3.1.94' "$CANDIDATE_BUILD_ROOT/.env.production.example"; then
    BUILD90_SAME_SCHEMA=true
    LEDGER_BUILD=Build90
    RETAINED_REDIS_BUILD=90
    RETAINED_REDIS_EVIDENCE="$BUILD90_UPGRADE_EVIDENCE"
    PRIOR_RELEASE_REVISION=88f6c94c10065206c7433bf42b90b84fe254ca1e
    PRIOR_RELEASE_VERSION=3.1.79
    LEDGER_TRANSITION_OPTIONS=(--same-schema-successor)
    if grep -Fqx 'APP_VERSION=3.1.94' "$CANDIDATE_BUILD_ROOT/.env.production.example"; then
      LEDGER_BUILD=Build91
      RETAINED_REDIS_BUILD=91
      RETAINED_REDIS_EVIDENCE="$BUILD91_UPGRADE_EVIDENCE"
      PRIOR_RELEASE_REVISION=f450007ee42c2a109ff648b8e95ddf4e8b63b6cc
      PRIOR_RELEASE_VERSION=3.1.84
      LEDGER_TRANSITION_OPTIONS=(--successor-build 91)
    fi
    build86_restore_pairs="$CANDIDATE_BUILD_ROOT/backend/tests/integration/fixtures/build86_pg16_restore_catalogue_pairs.json"
    if [ ! -f "$build86_restore_pairs" ] || [ -L "$build86_restore_pairs" ]; then
      echo "Frozen Build86 PostgreSQL restore evidence is incomplete or linked." >&2; exit 1
    fi
  fi
  BUILD66_VERIFIER="$CANDIDATE_BUILD_ROOT/infra/scripts/verify-build72-transition.py"
  LEDGER_PROJECTION_SQL="$BUILD45_PENDING_STATE_SQL"
  for release_input in "$BUILD66_VERIFIER" "$BUILD72_RUNTIME" \
    "$CANDIDATE_BUILD_ROOT/infra/scripts/verify-build66-transition.py" \
    "$CANDIDATE_BUILD_ROOT/infra/scripts/verify-build72-readiness.py" \
    "$CANDIDATE_BUILD_ROOT/backend/tests/integration/fixtures/build71_pg16_restore_catalogue_pairs.json"; do
    if [ ! -f "$release_input" ] || [ -L "$release_input" ]; then
      echo "Frozen $LEDGER_BUILD transition proof is incomplete or linked." >&2; exit 1
    fi
  done
  if [ "$(stat -Lc '%u:%g:%a:%h' .env)" != "0:0:600:1" ]; then
    echo "$LEDGER_BUILD requires a private root-owned existing production environment." >&2; exit 1
  fi
  build72_inputs=$(python3 "$BUILD72_RUNTIME" inputs --build "$RETAINED_REDIS_BUILD" --manifest "$RETAINED_REDIS_EVIDENCE" --revision "$CURRENT_REVISION" \
    --candidate-source-archive-sha256 "$CANDIDATE_SOURCE_ARCHIVE_SHA256")
  BUILD72_EVIDENCE_SHA256=${build72_inputs%%$'\n'*}
  if [ "$RETAINED_REDIS_BUILD" = 91 ]; then
    LEDGER_TRANSITION_OPTIONS+=(--build91-manifest "$RETAINED_REDIS_EVIDENCE" --build91-manifest-sha256 "$BUILD72_EVIDENCE_SHA256"
      --candidate-revision "$CURRENT_REVISION" --candidate-archive-sha256 "$CANDIDATE_SOURCE_ARCHIVE_SHA256")
  fi
  BUILD66_ACCEPTANCE_CREDENTIAL_FILE=${build72_inputs#*$'\n'}
  RETAINED_REDIS_TRANSITION=true
  TYPED_LEDGER_TRANSITION=true
  BUILD72_COMPOSE_NO_DEPS=(--no-deps)
elif [ -n "$BUILD66_ACCEPTANCE_CREDENTIAL_FILE" ]; then
  echo "The typed Build66 Owner input cannot select another release path." >&2; exit 1
fi

verify_ledger_transition() {
  python3 "$BUILD66_VERIFIER" "${LEDGER_TRANSITION_OPTIONS[@]}" "$@"
}

build72_runtime() {
  local phase=$1
  shift
  python3 "$BUILD72_RUNTIME" "$phase" --manifest "$RETAINED_REDIS_EVIDENCE" --build "$RETAINED_REDIS_BUILD" \
    --manifest-sha256 "$BUILD72_EVIDENCE_SHA256" --revision "$CURRENT_REVISION" \
    --candidate-source-archive-sha256 "$CANDIDATE_SOURCE_ARCHIVE_SHA256" \
    --project "$DEPLOY_PROJECT_NAME" --source-revision "$PRIOR_REVISION" \
    --source-archive-sha256 "$PRIOR_SOURCE_ARCHIVE_SHA256" --postgres "$EXISTING_POSTGRES_CONTAINER" \
    --storage-baseline "$BUILD72_STORAGE_BASELINE" --storage-baseline-sha256 "$BUILD72_STORAGE_BASELINE_SHA256" \
    --apk-root "$ANDROID_RELEASE_ROOT" --repo-root "$REPO_DIR" "$@"
}

verify_build72_retained_redis() {
  [ "$RETAINED_REDIS_TRANSITION" != true ] || \
    build72_runtime redis-only --baseline "$BUILD72_REDIS_BASELINE" \
      --baseline-sha256 "$BUILD72_REDIS_BASELINE_SHA256" >/dev/null
}

build72_start_caddy() {
  local expected_image=$1 config=$2
  shift 2
  local container
  verify_build72_retained_redis && \
    "$@" up --no-start --no-deps --no-build --pull never --force-recreate caddy && \
    container=$("$@" ps --all --quiet caddy) && \
    [[ "$container" =~ ^[a-f0-9]{64}$ ]] && \
    build72_runtime caddy-before-start --container-id "$container" --image-id "$expected_image" --caddy-config "$config" && \
    verify_build72_retained_redis && docker start "$container" >/dev/null
}

build72_start_postgres() {
  local expected_image=$1
  shift
  local container
  verify_build72_retained_redis && \
    "$@" up --no-start --no-deps --no-build --pull never --force-recreate postgres && \
    container=$("$@" ps --all --quiet postgres) && \
    build72_runtime postgres-before-start --container-id "$container" --image-id "$expected_image" && \
    docker start "$container" >/dev/null
}

verify_build72_prior_backend() {
  local container=$1
  local attempt=0
  until docker exec "$container" python -c \
    "import urllib.request; urllib.request.urlopen('http://localhost:8000/readyz', timeout=2).read()" \
    >/dev/null 2>&1; do
    attempt=$((attempt + 1))
    if [ "$attempt" -ge 30 ]; then return 1; fi
    sleep 1
  done
  python3 "$BUILD55_AUTH_TOOL" internal-probe --require-owner --container-id "$container" \
    --credential-file "$BUILD66_ACCEPTANCE_CREDENTIAL_FILE" --expected-sha256 "$BUILD66_CREDENTIAL_SHA256" \
    > "$UPGRADE_SNAPSHOT/build72-rollback-owner.json"
}

wait_for_build66_owner_input() {
  local input=$1
  if [[ -e "$input" || -L "$input" ]]; then
    return 0
  fi
  local deadline=$((SECONDS + 300))
  echo "==> $LEDGER_BUILD waiting for normal Owner acceptance input (up to 300 seconds)."
  while [[ ! -e "$input" && ! -L "$input" ]]; do
    if (( SECONDS >= deadline )); then
      echo "$LEDGER_BUILD Owner acceptance input did not arrive before maintenance." >&2
      return 1
    fi
    sleep 1
  done
}

capture_build66_state() {
  local container=$1 database=$2 sql=$3 output=$4
  local psql_options=()
  if [ "$RETAINED_REDIS_TRANSITION" = true ] && [ "$BUILD90_SAME_SCHEMA" != true ] && [ "$sql" = "$BUILD55_TRANSITION_SQL" ]; then
    psql_options+=(--set=build72_grn_observation=on)
  fi
  (umask 077; docker exec -i "$container" \
    psql -X --no-psqlrc --quiet -U erp -d "$database" --tuples-only --no-align \
    "${psql_options[@]}" \
    < "$sql" > "$output")
}

capture_build66_runtime() {
  local container=$1 output=$2
  (umask 077; docker inspect --format '{{json .Config}}' "$container" \
    | python3 "$BUILD66_VERIFIER" runtime-override /dev/stdin > "$output")
}

build66_services_are_stopped() {
  local service ids id observed
  [[ "$DEPLOY_PROJECT_NAME" =~ ^[a-z0-9][a-z0-9_.-]*$ ]] || return 1
  for service in "$@"; do
    ids=$(docker ps -aq --no-trunc \
      --filter "label=com.docker.compose.project=$DEPLOY_PROJECT_NAME" \
      --filter "label=com.docker.compose.service=$service") || return 1
    while IFS= read -r id; do
      [ -n "$id" ] || continue
      [[ "$id" =~ ^[a-f0-9]{64}$ ]] || return 1
      observed=$(docker inspect --format '{{index .Config.Labels "com.docker.compose.project"}}|{{index .Config.Labels "com.docker.compose.service"}}|{{.State.Status}}' "$id") || return 1
      case "$observed" in
        "$DEPLOY_PROJECT_NAME|$service|created"|"$DEPLOY_PROJECT_NAME|$service|exited") ;;
        *) return 1 ;;
      esac
    done <<< "$ids"
  done
}

stop_build66_services() {
  "${candidate_compose[@]}" --env-file .env stop -t 30 "$@" >/dev/null 2>&1 && \
    build66_services_are_stopped "$@"
}

restore_build66_database() {
  local container=$1 dump=$2
  local -a stopped=(caddy backend frontend)
  if [ "$RETAINED_REDIS_TRANSITION" != true ]; then stopped+=(redis); fi
  build66_services_are_stopped "${stopped[@]}" && verify_build72_retained_redis && \
    docker exec "$container" psql -U erp -d postgres -v ON_ERROR_STOP=1 -c \
      "SELECT pg_terminate_backend(pid) FROM pg_stat_activity WHERE datname = 'erp' AND pid <> pg_backend_pid()" >/dev/null && \
    docker exec "$container" dropdb -U erp --if-exists erp >/dev/null && \
    docker exec "$container" createdb -U erp -T template0 erp >/dev/null && \
    docker exec -i "$container" pg_restore -U erp -d erp --single-transaction --exit-on-error --no-owner \
      < "$dump" >/dev/null
}

verify_build66_baseline_seal() {
  [ "$(sha256sum "$UPGRADE_SNAPSHOT/build66-baseline.sha256" | awk '{print $1}')" \
    = "$BUILD66_BASELINE_MANIFEST_SHA256" ] && \
    sha256sum -c "$UPGRADE_SNAPSHOT/build66-baseline.sha256" >/dev/null
}

verify_production_business_quiescence() {
  local phase=$1
  local evidence
  if ! evidence=$(docker exec -i "$EXISTING_POSTGRES_CONTAINER" \
    psql -X --no-psqlrc --quiet -U erp -d erp --tuples-only --no-align \
    < "$BUSINESS_QUIESCENCE_SQL"); then
    echo "Cannot read production business state ($phase); refusing migration." >&2
    return 1
  fi
  if ! printf '%s\n' "$evidence" \
    | python3 "$BUSINESS_QUIESCENCE_VERIFIER" --quiet; then
    echo "Production business state is not quiescent ($phase); refusing migration." >&2
    return 1
  fi
  echo "==> Production business state is quiescent ($phase)."
}
if [ -f .env ] && [ "$MAINTENANCE_CONFIRMED" != true ]; then
  echo "Upgrade requires a scheduled write outage." >&2
  echo "Stop staff activity, sync every tablet outbox, then rerun with --maintenance-confirmed." >&2
  exit 1
fi
if [ ! -f .env ] && { [ "$MAINTENANCE_CONFIRMED" = true ] || \
   [ -n "$LEGACY_CODE14_REVISION" ] || [ -n "$LEGACY_CODE16_REVISION" ]; }; then
  echo "Maintenance and legacy-upgrade flags are valid only for an existing installation." >&2
  exit 1
fi
if { [ -n "$LEGACY_CODE14_REVISION" ] || [ -n "$LEGACY_CODE16_REVISION" ]; } && \
   [ "$MAINTENANCE_CONFIRMED" != true ]; then
  echo "Legacy deployment verification requires --maintenance-confirmed." >&2
  exit 1
fi
echo "=== D Company ERP — production install ==="
echo "Domain:    $DOMAIN"
echo "Repo dir:  $REPO_DIR"
echo

# ----- 1. Docker -----
if ! command -v docker >/dev/null 2>&1; then
  if [ "$RETAINED_REDIS_TRANSITION" = true ]; then
    echo "$LEDGER_BUILD requires the existing Docker host and cannot install it." >&2; exit 1
  fi
  echo "==> Installing Docker…"
  apt-get update -qq
  apt-get install -y -qq ca-certificates curl gnupg lsb-release
  install -m 0755 -d /etc/apt/keyrings
  curl -fsSL https://download.docker.com/linux/ubuntu/gpg | gpg --dearmor -o /etc/apt/keyrings/docker.gpg
  chmod a+r /etc/apt/keyrings/docker.gpg
  echo "deb [arch=$(dpkg --print-architecture) signed-by=/etc/apt/keyrings/docker.gpg] https://download.docker.com/linux/ubuntu $(lsb_release -cs) stable" \
    > /etc/apt/sources.list.d/docker.list
  apt-get update -qq
  apt-get install -y -qq docker-ce docker-ce-cli containerd.io docker-buildx-plugin docker-compose-plugin
  systemctl enable --now docker
fi
echo "==> Docker version: $(docker --version)"

# Read-only discovery uses the frozen Compose contract while retaining the
# historical checkout-derived project identity. No service is created by this
# array. Candidate runtime commands below use an explicit attested project name
# and the immutable snapshot as their project directory.
inspection_compose=(
  docker compose --project-directory "$REPO_DIR"
  -f "$RELEASE_COMPOSE_FILE"
)

# Prove and protect the currently deployed release before any environment or
# running-service change. A real upgrade must have one running Postgres and
# backend, an exact database head, a source-verified immutable backend image,
# the prior Compose file, and durable rollback tags for every service image.
UPGRADE_SNAPSHOT=""
BUILD55_EXACT_TRANSITION=false
BUILD55_APP_WRITERS_STARTED=false
BUILD55_POST_PROOF_SUCCEEDED=false
BUILD55_RUNTIME_OVERRIDE=""
BUILD55_PRIOR_IMAGE_OVERRIDE=""
BUILD55_PRE_TRANSITION=""
BUILD55_PRE_FLEET=""
BUILD55_PRE_TRANSITION_SHA256=""
BUILD55_PRE_FLEET_SHA256=""
BUILD55_BASELINE_MANIFEST_SHA256=""
BUILD55_CREDENTIAL_SHA256=""
PRIOR_SOURCE_ROOT=""
EXISTING_POSTGRES_CONTAINER=""
EXISTING_BACKEND_CONTAINER=""
PRIOR_PROJECT_NAME=""
PRIOR_DB_HEAD=""
ROLLBACK_STATE_MANIFEST_DIGEST=""
BUILD51_FRESH_ADMISSION=false
BUILD51_FRESH_BASELINE=""
BUILD51_CURRENT_BASELINE=""
BUILD51_CURRENT_CUTOFF=""
BUILD51_ORIGIN_CUTOFF=""
BUILD51_PRESERVE_CUTOFF=""
DATABASE_BACKUP_SHA256=""
CONTAINER_IDS=()
RUNNING_CONTAINER_IDS=()
EXPECTED_SERVICES=()
PRIOR_INTERNAL_SERVICES=()
LEGACY_MINIO_CONTAINER=""
declare -A EXISTING_CONTAINER_BY_SERVICE=()
declare -A PRIOR_SERVICE_IMAGE_IDS=()
declare -A PRIOR_SERVICE_ORIGINAL_REFS=()
declare -A PRIOR_SERVICE_ROLLBACK_REFS=()
declare -A PRIOR_IMAGE_BY_ORIGINAL_REF=()
if [ -f .env ]; then
  if ! services_output=$("${inspection_compose[@]}" --env-file .env \
    config --services 2>/dev/null); then
    echo "Cannot enumerate existing Compose services; refusing upgrade." >&2
    exit 1
  fi
  while IFS= read -r service; do
    [ -z "$service" ] && continue
    if ! [[ "$service" =~ ^[A-Za-z0-9_.-]+$ ]] || \
       [ -n "${EXISTING_CONTAINER_BY_SERVICE[$service]+present}" ]; then
      echo "Compose returned an unsafe or duplicate service identity." >&2
      exit 1
    fi
    if ! service_ids_output=$("${inspection_compose[@]}" \
      --env-file .env ps -aq "$service" 2>/dev/null); then
      echo "Cannot enumerate existing $service containers; refusing upgrade." >&2
      exit 1
    fi
    SERVICE_IDS=()
    while IFS= read -r container_id; do
      [ -n "$container_id" ] && SERVICE_IDS+=("$container_id")
    done <<< "$service_ids_output"
    if [ "${#SERVICE_IDS[@]}" -ne 1 ]; then
      echo "Expected exactly one existing $service container; found ${#SERVICE_IDS[@]}. Refusing upgrade." >&2
      exit 1
    fi
    container_id=${SERVICE_IDS[0]}
    EXPECTED_SERVICES+=("$service")
    CONTAINER_IDS+=("$container_id")
    EXISTING_CONTAINER_BY_SERVICE[$service]=$container_id
    if [ "$(docker inspect --format '{{.State.Running}}' "$container_id")" = true ]; then
      RUNNING_CONTAINER_IDS+=("$container_id")
    fi
  done <<< "$services_output"
  if [ "${#EXPECTED_SERVICES[@]}" -eq 0 ]; then
    echo "Existing .env has no Compose services; refusing upgrade." >&2
    exit 1
  fi
  if [ -z "${EXISTING_CONTAINER_BY_SERVICE[postgres]+present}" ]; then
    echo "Existing Compose project has no Postgres service; refusing upgrade." >&2
    exit 1
  fi
  EXISTING_POSTGRES_CONTAINER=${EXISTING_CONTAINER_BY_SERVICE[postgres]}
  if [ "$(docker inspect --format '{{.State.Running}}' "$EXISTING_POSTGRES_CONTAINER")" != true ]; then
    echo "Existing Postgres is not running; recover it and back it up before upgrade." >&2
    exit 1
  fi

  if [ -z "${EXISTING_CONTAINER_BY_SERVICE[backend]+present}" ]; then
    echo "Existing Compose project has no backend service; refusing upgrade." >&2
    exit 1
  fi
  EXISTING_BACKEND_CONTAINER=${EXISTING_CONTAINER_BY_SERVICE[backend]}
  if [ "$(docker inspect --format '{{.State.Running}}' "$EXISTING_BACKEND_CONTAINER")" != true ]; then
    echo "Existing backend is not running; recover it before upgrade." >&2
    exit 1
  fi
  PRIOR_PROJECT_NAME=$(docker inspect \
    --format '{{index .Config.Labels "com.docker.compose.project"}}' \
    "$EXISTING_BACKEND_CONTAINER")
  if ! [[ "$PRIOR_PROJECT_NAME" =~ ^[a-z0-9][a-z0-9_.-]*$ ]]; then
    echo "Running backend has no safe Compose project identity; refusing upgrade." >&2
    exit 1
  fi

  # Code25 retires the unused MinIO runtime, but an upgrade from an older
  # release may still have exactly one MinIO container in the same Compose
  # project. Capture it explicitly for rollback before removing it later; the
  # Code25 Compose file intentionally no longer enumerates this service.
  legacy_minio_output=$(docker ps -aq \
    --filter "label=com.docker.compose.project=$PRIOR_PROJECT_NAME" \
    --filter "label=com.docker.compose.service=minio")
  LEGACY_MINIO_IDS=()
  while IFS= read -r container_id; do
    [ -n "$container_id" ] && LEGACY_MINIO_IDS+=("$container_id")
  done <<< "$legacy_minio_output"
  if [ "${#LEGACY_MINIO_IDS[@]}" -gt 1 ]; then
    echo "Expected at most one legacy MinIO container; found ${#LEGACY_MINIO_IDS[@]}. Refusing upgrade." >&2
    exit 1
  fi
  if [ "${#LEGACY_MINIO_IDS[@]}" -eq 1 ]; then
    LEGACY_MINIO_CONTAINER=${LEGACY_MINIO_IDS[0]}
    if [ -n "${EXISTING_CONTAINER_BY_SERVICE[minio]+present}" ]; then
      echo "Legacy MinIO was already enumerated by the Code25 Compose contract." >&2
      exit 1
    fi
    EXPECTED_SERVICES+=(minio)
    CONTAINER_IDS+=("$LEGACY_MINIO_CONTAINER")
    EXISTING_CONTAINER_BY_SERVICE[minio]=$LEGACY_MINIO_CONTAINER
    if [ "$(docker inspect --format '{{.State.Running}}' "$LEGACY_MINIO_CONTAINER")" = true ]; then
      RUNNING_CONTAINER_IDS+=("$LEGACY_MINIO_CONTAINER")
    fi
  fi
  for service in postgres redis minio backend frontend; do
    if [ -n "${EXISTING_CONTAINER_BY_SERVICE[$service]+present}" ]; then
      PRIOR_INTERNAL_SERVICES+=("$service")
    fi
  done

  PRIOR_DB_HEAD=$(docker exec "$EXISTING_POSTGRES_CONTAINER" \
    psql -U erp -d erp -Atc "SELECT version_num FROM alembic_version")
  if ! [[ "$PRIOR_DB_HEAD" =~ ^[0-9]{4}$ ]]; then
    echo "Existing database must have exactly one four-digit Alembic head." >&2
    exit 1
  fi

  PRIOR_BACKEND_IMAGE=$(docker inspect --format '{{.Image}}' "$EXISTING_BACKEND_CONTAINER")
  IMAGE_REVISION=$(docker image inspect \
    --format '{{index .Config.Labels "org.opencontainers.image.revision"}}' \
    "$PRIOR_BACKEND_IMAGE")
  PRIOR_APP_VERSION=$(docker image inspect \
    --format '{{index .Config.Labels "org.opencontainers.image.version"}}' \
    "$PRIOR_BACKEND_IMAGE")
  if [[ "$IMAGE_REVISION" =~ ^[0-9a-f]{40}$ ]]; then
    if [ -n "$LEGACY_CODE14_REVISION" ] || [ -n "$LEGACY_CODE16_REVISION" ]; then
      echo "A legacy override is not allowed for an image with an exact revision label." >&2
      exit 1
    fi
    PRIOR_REVISION=$IMAGE_REVISION
  elif [ -n "$LEGACY_CODE14_REVISION" ]; then
    if [ "$LEGACY_CODE14_REVISION" != "$KNOWN_CODE14_REVISION" ] || \
       [ "$IMAGE_REVISION" != "$KNOWN_CODE14_SHORT_REVISION" ] || \
       [ "$PRIOR_DB_HEAD" != 0058 ]; then
      echo "The historical Code14 short-label bridge requires:" >&2
      echo "  --legacy-code14-revision $KNOWN_CODE14_REVISION" >&2
      echo "the exact image label $KNOWN_CODE14_SHORT_REVISION and database head 0058." >&2
      exit 1
    fi
    image_version=$(docker image inspect \
      --format '{{index .Config.Labels "org.opencontainers.image.version"}}' \
      "$PRIOR_BACKEND_IMAGE")
    if [ "$image_version" != 3.1.3 ]; then
      echo "Legacy Code14 bridge requires the immutable backend image version 3.1.3." >&2
      exit 1
    fi
    PRIOR_REVISION=$LEGACY_CODE14_REVISION
  else
    if [ "$LEGACY_CODE16_REVISION" != "$KNOWN_CODE16_REVISION" ] || \
       [ "$PRIOR_DB_HEAD" != 0060 ]; then
      echo "The historical Code16 placeholder-label bridge requires:" >&2
      echo "  --legacy-code16-revision $KNOWN_CODE16_REVISION" >&2
      echo "and an existing database at exact head 0060." >&2
      exit 1
    fi
    case "$IMAGE_REVISION" in
      CHANGE_ME_git_commit_sha|unknown|"") ;;
      *)
        echo "Unexpected malformed image revision label; refusing legacy override." >&2
        exit 1
        ;;
    esac
    image_version=$(docker image inspect \
      --format '{{index .Config.Labels "org.opencontainers.image.version"}}' \
      "$PRIOR_BACKEND_IMAGE")
    if [ "$image_version" != 3.1.5 ]; then
      echo "Legacy bridge requires the immutable Code16 backend image version 3.1.5." >&2
      exit 1
    fi
    PRIOR_REVISION=$LEGACY_CODE16_REVISION
  fi
  if ! git cat-file -e "$PRIOR_REVISION^{commit}" 2>/dev/null; then
    echo "Prior release commit is not locally available; fetch it before retrying." >&2
    exit 1
  fi

  SNAPSHOT_STAMP=$(date -u +%Y%m%dt%H%M%Sz)
  UPGRADE_SNAPSHOT=$(mktemp -d \
    "$ROLLBACK_ROOT/pre-code25-${SNAPSHOT_STAMP}.XXXXXX")
  chmod 700 "$UPGRADE_SNAPSHOT"
  SNAPSHOT_ID=$(basename "$UPGRADE_SNAPSHOT")
  install -m 0600 .env "$UPGRADE_SNAPSHOT/.env"
  PRIOR_SOURCE_ROOT="$UPGRADE_SNAPSHOT/prior-source"
  mkdir -m 0700 "$PRIOR_SOURCE_ROOT"
  PRIOR_SOURCE_ARCHIVE="$UPGRADE_SNAPSHOT/prior-source.tar"
  if ! git archive --format=tar "$PRIOR_REVISION" > "$PRIOR_SOURCE_ARCHIVE" || \
     [ ! -s "$PRIOR_SOURCE_ARCHIVE" ]; then
    echo "Cannot freeze the proven prior release source." >&2
    exit 1
  fi
  PRIOR_SOURCE_ARCHIVE_SHA256=$(sha256sum "$PRIOR_SOURCE_ARCHIVE" | awk '{print $1}')
  tar -tf "$PRIOR_SOURCE_ARCHIVE" >/dev/null
  tar --no-same-permissions -xf "$PRIOR_SOURCE_ARCHIVE" \
    -C "$PRIOR_SOURCE_ROOT"
  chmod 400 "$PRIOR_SOURCE_ARCHIVE"
  if [ ! -f "$PRIOR_SOURCE_ROOT/docker-compose.prod.yml" ] || \
     [ -L "$PRIOR_SOURCE_ROOT/docker-compose.prod.yml" ]; then
    echo "Frozen prior release has no safe production Compose contract." >&2
    exit 1
  fi
  install -m 0600 "$PRIOR_SOURCE_ROOT/docker-compose.prod.yml" \
    "$UPGRADE_SNAPSHOT/docker-compose.prior.yml"
  chmod 600 "$UPGRADE_SNAPSHOT/docker-compose.prior.yml"
  # Code14/Code16 used a relative ./releases/android Caddy bind. Rollback now
  # executes their Compose file from a protected source snapshot, so that old
  # relative bind would otherwise serve the archive's README directory rather
  # than the live immutable APK store. This checksummed override replaces the
  # volume by its unique container target while leaving every executable prior
  # release input frozen.
  cat > "$UPGRADE_SNAPSHOT/docker-compose.rollback-live-data.yml" <<'YAML'
services:
  caddy:
    volumes:
      - type: bind
        source: "${ANDROID_RELEASE_ROOT:?ANDROID_RELEASE_ROOT is required}"
        target: /srv/releases/android
        read_only: true
YAML
  chmod 600 "$UPGRADE_SNAPSHOT/docker-compose.rollback-live-data.yml"

  # The normal Code16 installer wrote a placeholder revision label. For both
  # that bridge and correctly labelled releases, attest a stopped container
  # created from the immutable image. Never execute code from the writable
  # running container being attested.
  SOURCE_MANIFEST="$UPGRADE_SNAPSHOT/backend-source.sha256"
  EXPECTED_SOURCE_PATHS="$UPGRADE_SNAPSHOT/backend-source.paths"
  while IFS= read -r source_path; do
    source_hash=$(git show "$PRIOR_REVISION:$source_path" | sha256sum | awk '{print $1}')
    relative_path=${source_path#backend/}
    printf '%s\t%s\n' "$source_hash" "$relative_path" \
      >> "$SOURCE_MANIFEST"
    printf '%s\n' "$relative_path" >> "$EXPECTED_SOURCE_PATHS"
  done < <(git ls-tree -r --name-only "$PRIOR_REVISION" backend)
  entrypoint_hash=$(git show "$PRIOR_REVISION:infra/docker/backend-entrypoint.sh" \
    | sha256sum | awk '{print $1}')
  chmod 600 "$SOURCE_MANIFEST" "$EXPECTED_SOURCE_PATHS"
  IMAGE_VERIFY_ROOT=$(mktemp -d "$UPGRADE_SNAPSHOT/.image-verify.XXXXXX")
  chmod 700 "$IMAGE_VERIFY_ROOT"
  IMAGE_VERIFY_CONTAINER=$(docker create "$PRIOR_BACKEND_IMAGE")
  if ! docker cp "$IMAGE_VERIFY_CONTAINER:/app/." "$IMAGE_VERIFY_ROOT/app" || \
     ! docker cp "$IMAGE_VERIFY_CONTAINER:/entrypoint.sh" \
       "$IMAGE_VERIFY_ROOT/entrypoint.sh"; then
    docker rm "$IMAGE_VERIFY_CONTAINER" >/dev/null 2>&1 || true
    rm -rf "$IMAGE_VERIFY_ROOT"
    echo "Cannot export the immutable prior backend image for verification." >&2
    exit 1
  fi
  docker rm "$IMAGE_VERIFY_CONTAINER" >/dev/null
  ACTUAL_SOURCE_PATHS="$IMAGE_VERIFY_ROOT/actual.paths"
  find "$IMAGE_VERIFY_ROOT/app" -type f -printf '%P\n' | LC_ALL=C sort \
    > "$ACTUAL_SOURCE_PATHS"
  LC_ALL=C sort -o "$EXPECTED_SOURCE_PATHS" "$EXPECTED_SOURCE_PATHS"
  if [ -n "$(find "$IMAGE_VERIFY_ROOT/app" -type l -print -quit)" ] || \
     ! cmp -s "$EXPECTED_SOURCE_PATHS" "$ACTUAL_SOURCE_PATHS"; then
    rm -rf "$IMAGE_VERIFY_ROOT"
    echo "Immutable backend image contains missing, extra, or linked source files." >&2
    exit 1
  fi
  source_mismatch=false
  while IFS=$'\t' read -r expected_hash relative_path; do
    actual_hash=$(sha256sum "$IMAGE_VERIFY_ROOT/app/$relative_path" | awk '{print $1}')
    if [ "$actual_hash" != "$expected_hash" ]; then
      source_mismatch=true
      break
    fi
  done < "$SOURCE_MANIFEST"
  actual_entrypoint_hash=$(sha256sum "$IMAGE_VERIFY_ROOT/entrypoint.sh" | awk '{print $1}')
  rm -rf "$IMAGE_VERIFY_ROOT"
  if [ "$source_mismatch" = true ] || [ "$actual_entrypoint_hash" != "$entrypoint_hash" ]; then
    echo "Immutable backend image contents do not match the selected prior commit." >&2
    exit 1
  fi
  SOURCE_MANIFEST_DIGEST=$(sha256sum "$SOURCE_MANIFEST" | awk '{print $1}')

  {
    printf 'prior_revision=%s\n' "$PRIOR_REVISION"
    printf 'prior_database_head=%s\n' "$PRIOR_DB_HEAD"
    printf 'prior_compose_project=%s\n' "$PRIOR_PROJECT_NAME"
    printf 'prior_backend_image_id=%s\n' "$PRIOR_BACKEND_IMAGE"
    printf 'backend_source_manifest_sha256=%s\n' "$SOURCE_MANIFEST_DIGEST"
    printf 'prior_source_archive_sha256=%s\n' "$PRIOR_SOURCE_ARCHIVE_SHA256"
    printf 'installer_checkout=%s\n' "$CURRENT_REVISION"
  } > "$UPGRADE_SNAPSHOT/revision.txt"
  : > "$UPGRADE_SNAPSHOT/container-images.txt"
  for container_id in "${CONTAINER_IDS[@]}"; do
    service=$(docker inspect --format '{{index .Config.Labels "com.docker.compose.service"}}' "$container_id")
    original_ref=$(docker inspect --format '{{.Config.Image}}' "$container_id")
    image_id=$(docker inspect --format '{{.Image}}' "$container_id")
    image_revision=$(docker image inspect --format '{{index .Config.Labels "org.opencontainers.image.revision"}}' "$image_id")
    if ! [[ "$service" =~ ^[A-Za-z0-9_.-]+$ ]] || \
       ! [[ "$original_ref" =~ ^[A-Za-z0-9][A-Za-z0-9._/:@-]{0,254}$ ]] || \
       ! [[ "$image_id" =~ ^sha256:[0-9a-f]{64}$ ]]; then
      echo "Cannot establish rollback identity for container $container_id." >&2
      exit 1
    fi
    if [ "${EXISTING_CONTAINER_BY_SERVICE[$service]:-}" != "$container_id" ]; then
      echo "Rollback container identity does not match the unique Compose service." >&2
      exit 1
    fi
    if [ -n "${PRIOR_IMAGE_BY_ORIGINAL_REF[$original_ref]+present}" ] && \
       [ "${PRIOR_IMAGE_BY_ORIGINAL_REF[$original_ref]}" != "$image_id" ]; then
      echo "Rollback image reference $original_ref resolves to multiple prior images." >&2
      exit 1
    fi
    PRIOR_IMAGE_BY_ORIGINAL_REF[$original_ref]=$image_id
    PRIOR_SERVICE_IMAGE_IDS[$service]=$image_id
    PRIOR_SERVICE_ORIGINAL_REFS[$service]=$original_ref
    image_short=${image_id#sha256:}
    image_short=${image_short:0:12}
    rollback_ref="dcompany-rollback:${SNAPSHOT_ID}-${service}-${image_short}"
    if docker image inspect "$rollback_ref" >/dev/null 2>&1; then
      echo "Unique rollback snapshot tag already exists: $rollback_ref" >&2
      exit 1
    fi
    docker image tag "$image_id" "$rollback_ref"
    tagged_image_id=$(docker image inspect --format '{{.Id}}' "$rollback_ref")
    if [ "$tagged_image_id" != "$image_id" ]; then
      echo "Rollback tag does not resolve to its recorded immutable image." >&2
      exit 1
    fi
    PRIOR_SERVICE_ROLLBACK_REFS[$service]=$rollback_ref
    printf '%s|%s|%s|%s|%s\n' \
      "$service" "$original_ref" "$image_id" "$image_revision" "$rollback_ref" \
      >> "$UPGRADE_SNAPSHOT/container-images.txt"
  done
  chmod 600 "$UPGRADE_SNAPSHOT/revision.txt" "$UPGRADE_SNAPSHOT/container-images.txt"
  PRIOR_FRESH_ORIGIN="/var/lib/dcompany-erp/fresh-lineage-${PRIOR_PROJECT_NAME}.json"
  if [ -e "$PRIOR_FRESH_ORIGIN" ] || [ -L "$PRIOR_FRESH_ORIGIN" ]; then
    python3 "$BUILD51_POST_MIGRATION_VERIFIER" --fresh-origin "$PRIOR_FRESH_ORIGIN" \
      --project "$PRIOR_PROJECT_NAME" --show-origin-cutoff >/dev/null
    install -m 0600 "$PRIOR_FRESH_ORIGIN" "$UPGRADE_SNAPSHOT/fresh-lineage-origin.json"
    if ! cmp -s "$PRIOR_FRESH_ORIGIN" "$UPGRADE_SNAPSHOT/fresh-lineage-origin.json"; then
      echo "Fresh origin receipt changed while copying protected rollback inputs." >&2
      exit 1
    fi
  fi
  if grep -qx 'APP_VERSION=3.1.58' "$CANDIDATE_BUILD_ROOT/.env.production.example"; then
    if [ "$PRIOR_REVISION" != 5ad146ae076f5178acc2c8e4cb840ecbb0d0343a ] || \
       [ "$PRIOR_APP_VERSION" != 3.1.46 ] || [ "$PRIOR_DB_HEAD" != 0091 ] || \
       [ -n "$LEGACY_MINIO_CONTAINER" ] || [ -z "$BUILD55_ACCEPTANCE_CREDENTIAL_FILE" ]; then
      echo "Build55 requires the exact54/0091 runtime and a normal-login private acceptance input." >&2
      exit 1
    fi
    BUILD55_EXACT_TRANSITION=true
    BUILD55_RUNTIME_JOURNAL="$UPGRADE_SNAPSHOT/build55-prior-runtime.json"
    BUILD55_RUNTIME_OVERRIDE="$UPGRADE_SNAPSHOT/build55-runtime.override.json"
    docker inspect "${CONTAINER_IDS[@]}" > "$UPGRADE_SNAPSHOT/build55-container-inspect.json"
    chmod 600 "$UPGRADE_SNAPSHOT/build55-container-inspect.json"
    python3 "$BUILD55_RUNTIME_CAPTURE" --container-inspect "$UPGRADE_SNAPSHOT/build55-container-inspect.json" \
    > "$BUILD55_RUNTIME_JOURNAL"
    chmod 600 "$BUILD55_RUNTIME_JOURNAL"
    python3 "$BUILD55_VERIFIER" runtime --runtime-journal "$BUILD55_RUNTIME_JOURNAL" \
    > "$BUILD55_RUNTIME_OVERRIDE"
    chmod 600 "$BUILD55_RUNTIME_OVERRIDE"
    BUILD55_PRIOR_IMAGE_OVERRIDE="$UPGRADE_SNAPSHOT/build55-prior-images.override.json"
    python3 - "$UPGRADE_SNAPSHOT/build55-container-inspect.json" <<'PYPRIORIMAGES' > "$BUILD55_PRIOR_IMAGE_OVERRIDE"
import json
from pathlib import Path
import sys
records = json.loads(Path(sys.argv[1]).read_bytes())
services = {row["Config"]["Labels"]["com.docker.compose.service"]: {"image": row["Image"]} for row in records}
if set(services) != {"backend", "caddy", "frontend", "postgres", "redis"} or len(records) != 5:
    raise SystemExit("Build55 prior image inventory changed")
print(json.dumps({"services": services}, sort_keys=True))
PYPRIORIMAGES
    chmod 600 "$BUILD55_PRIOR_IMAGE_OVERRIDE"
  elif [ "$TYPED_LEDGER_TRANSITION" = true ]; then
    if [ "$BUILD90_SAME_SCHEMA" = true ]; then
      if [ "$PRIOR_REVISION" != "$PRIOR_RELEASE_REVISION" ] || \
         [ "$PRIOR_APP_VERSION" != "$PRIOR_RELEASE_VERSION" ] || [ "$PRIOR_DB_HEAD" != 0105 ] || \
         [ -n "$LEGACY_MINIO_CONTAINER" ] || [ "${#EXPECTED_SERVICES[@]}" -ne 5 ] || \
         [ "${#RUNNING_CONTAINER_IDS[@]}" -ne 5 ] || \
         ! git diff --quiet "$PRIOR_REVISION" "$CURRENT_REVISION" -- backend/alembic android-native/app/schemas; then
        echo "$LEDGER_BUILD requires the exact $PRIOR_RELEASE_VERSION predecessor runtime and unchanged PostgreSQL and Android schemas." >&2; exit 1
      fi
    elif [ "$RETAINED_REDIS_TRANSITION" = true ]; then
      if [ "$PRIOR_REVISION" != b9b19bd2462e0f417922849a455e12116e8207e2 ] || \
         [ "$PRIOR_APP_VERSION" != 3.1.64 ] || [ "$PRIOR_DB_HEAD" != 0095 ] || \
         [ -n "$LEGACY_MINIO_CONTAINER" ] || [ "${#EXPECTED_SERVICES[@]}" -ne 5 ] || \
         [ "${#RUNNING_CONTAINER_IDS[@]}" -ne 5 ]; then
        echo "Build72 requires the existing Build71 source, five running services and database schema 0095." >&2; exit 1
      fi
    elif [ "$PRIOR_REVISION" != 9e31d0daaa5fbf8b46647a213f6e7beab1ca087a ] || \
       [ "$PRIOR_SOURCE_ARCHIVE_SHA256" != 4fd2f08f96f956e843d6e0f45ab8b80834163a1a3459a82c342e82cdfa4fd067 ] || \
       [ "$PRIOR_APP_VERSION" != 3.1.58 ] || [ "$PRIOR_DB_HEAD" != 0094 ] || \
       [ -n "$LEGACY_MINIO_CONTAINER" ] || [ "${#EXPECTED_SERVICES[@]}" -ne 5 ] || \
       [ "${#RUNNING_CONTAINER_IDS[@]}" -ne 5 ] || \
       [ "${PRIOR_SERVICE_IMAGE_IDS[backend]:-}" != sha256:6b334a05a995e834a880433dcb450e3099dcc2700bfdff86f192daec2e67f3c5 ] || \
       [ "${PRIOR_SERVICE_IMAGE_IDS[frontend]:-}" != sha256:079415857f944dd4468e8628d4bb48b7a06cbbc9ed28f77393b2e01f67458e0d ] || \
       [ "${PRIOR_SERVICE_IMAGE_IDS[caddy]:-}" != sha256:8e8540e2ef956dbf104e539f3e45b1dabddbad07c789d269214fbd73b75b3f62 ] || \
       [ "${PRIOR_SERVICE_IMAGE_IDS[postgres]:-}" != sha256:88ea7adcc3f1483132db955f26dfc10da4dfd199bcd768ebf12806660f992b65 ] || \
       [ "${PRIOR_SERVICE_IMAGE_IDS[redis]:-}" != sha256:34ea250806994349b1f4732da3fd5fbadfb8eae18e5ee1cf7bdc3369e7d08b8d ]; then
      echo "Build66 requires the admitted Build65 source, all five running images and schema 0094." >&2
      exit 1
    fi
    BUILD66_RUNTIME_OVERRIDE="$UPGRADE_SNAPSHOT/build66-runtime.override.json"
    BUILD66_PRIOR_IMAGE_OVERRIDE="$UPGRADE_SNAPSHOT/build66-prior-images.override.json"
    capture_build66_runtime "$EXISTING_BACKEND_CONTAINER" "$BUILD66_RUNTIME_OVERRIDE"
    (umask 077
      for service in backend frontend caddy postgres redis; do
        printf '%s %s\n' "$service" "${PRIOR_SERVICE_IMAGE_IDS[$service]}"
      done | python3 -c 'import json,sys; print(json.dumps({"services": {s: {"image": i} for s, i in map(str.split, sys.stdin)}}, sort_keys=True))' \
        > "$BUILD66_PRIOR_IMAGE_OVERRIDE")
    chmod 400 "$BUILD66_RUNTIME_OVERRIDE" "$BUILD66_PRIOR_IMAGE_OVERRIDE"
  elif [ -n "$BUILD55_ACCEPTANCE_CREDENTIAL_FILE" ]; then
    echo "The typed Build55 acceptance input cannot select another release path." >&2; exit 1
  fi
  ROLLBACK_STATE_MANIFEST="$UPGRADE_SNAPSHOT/rollback-state.sha256"
  (
    cd "$UPGRADE_SNAPSHOT"
    sha256sum .env docker-compose.prior.yml \
      docker-compose.rollback-live-data.yml revision.txt container-images.txt \
      backend-source.sha256 backend-source.paths prior-source.tar
  ) > "$ROLLBACK_STATE_MANIFEST"
  if [ -f "$UPGRADE_SNAPSHOT/fresh-lineage-origin.json" ]; then
    (cd "$UPGRADE_SNAPSHOT" && sha256sum fresh-lineage-origin.json) >> "$ROLLBACK_STATE_MANIFEST"
  fi
  if [ "$BUILD55_EXACT_TRANSITION" = true ]; then
    (cd "$UPGRADE_SNAPSHOT" && sha256sum build55-container-inspect.json build55-prior-runtime.json \
      build55-runtime.override.json build55-prior-images.override.json) >> "$ROLLBACK_STATE_MANIFEST"
  elif [ "$TYPED_LEDGER_TRANSITION" = true ]; then
    (cd "$UPGRADE_SNAPSHOT" && sha256sum build66-runtime.override.json build66-prior-images.override.json) \
      >> "$ROLLBACK_STATE_MANIFEST"
  fi
  chmod 400 "$ROLLBACK_STATE_MANIFEST"
  ROLLBACK_STATE_MANIFEST_DIGEST=$(sha256sum "$ROLLBACK_STATE_MANIFEST" \
    | awk '{print $1}')
  echo "==> Protected and source-verified prior deployment: $UPGRADE_SNAPSHOT"
else
  inferred_project_name=$(basename "$REPO_DIR" \
    | tr '[:upper:]' '[:lower:]' \
    | sed -E 's/[^a-z0-9_.-]//g; s/^[^a-z0-9]+//')
  if ! [[ "$inferred_project_name" =~ ^[a-z0-9][a-z0-9_.-]*$ ]]; then
    echo "Cannot derive a safe Compose project identity from the repository path." >&2
    exit 1
  fi
  existing_project_containers=$(docker ps -aq \
    --filter "label=com.docker.compose.project=$inferred_project_name")
  retained_volumes=$(docker volume ls -q \
    --filter "label=com.docker.compose.project=$inferred_project_name")
  retained_networks=$(docker network ls -q \
    --filter "label=com.docker.compose.project=$inferred_project_name")
  rollback_evidence=$(find "$ROLLBACK_ROOT" "$REPO_DIR/.deployment-rollbacks" \
    -mindepth 1 -maxdepth 1 -print -quit 2>/dev/null || true)
  env_backup_evidence=$(find . -maxdepth 1 -type f -name '.env.pre-code17.*' -print -quit)
  if [ -n "$existing_project_containers" ] || [ -n "$retained_volumes" ] || \
     [ -n "$retained_networks" ] || [ -n "$rollback_evidence" ] || \
     [ -n "$env_backup_evidence" ]; then
    echo "Persistent deployment evidence exists but .env is missing." >&2
    echo "Refusing a fresh secret reset; recover the prior .env through the incident runbook." >&2
    exit 1
  fi
  BUILD51_FRESH_ADMISSION=true
fi

if [ -n "$PRIOR_PROJECT_NAME" ]; then
  DEPLOY_PROJECT_NAME=$PRIOR_PROJECT_NAME
else
  DEPLOY_PROJECT_NAME=$inferred_project_name
fi
BUILD51_FRESH_ORIGIN="/var/lib/dcompany-erp/fresh-lineage-${DEPLOY_PROJECT_NAME}.json"
# This is the one intentionally mutable bind: signed APKs are operational
# release data staged by the independently locked publisher. Code, Compose,
# Caddy configuration, Dockerfiles, and verification tools stay in the frozen
# snapshot for the entire lifetime of the deployed containers.
ANDROID_RELEASE_ROOT="$REPO_DIR/releases/android"
export ANDROID_RELEASE_ROOT
candidate_compose=(
  docker compose -p "$DEPLOY_PROJECT_NAME"
  --project-directory "$CANDIDATE_BUILD_ROOT"
  -f "$RELEASE_COMPOSE_FILE"
)
if [ "$BUILD55_EXACT_TRANSITION" = true ]; then
  candidate_compose+=(-f "$BUILD55_RUNTIME_OVERRIDE")
elif [ "$TYPED_LEDGER_TRANSITION" = true ]; then
  candidate_compose+=(-f "$BUILD66_RUNTIME_OVERRIDE")
fi
printf -v OPERATIONS_COMPOSE_COMMAND \
  'docker compose -p %q --project-directory %q -f %q --env-file %q' \
  "$DEPLOY_PROJECT_NAME" "$CANDIDATE_BUILD_ROOT" \
  "$RELEASE_COMPOSE_FILE" "$REPO_DIR/.env"
if [ "$BUILD55_EXACT_TRANSITION" = true ]; then
  printf -v OPERATIONS_COMPOSE_COMMAND \
    'docker compose -p %q --project-directory %q -f %q -f %q --env-file %q' \
    "$DEPLOY_PROJECT_NAME" "$CANDIDATE_BUILD_ROOT" "$RELEASE_COMPOSE_FILE" \
    "$BUILD55_RUNTIME_OVERRIDE" "$REPO_DIR/.env"
fi

# ----- 2. Firewall (Oracle Cloud's gotcha) -----
# Oracle Linux/Ubuntu images ship with an iptables INPUT REJECT rule that
# blocks ports the Oracle Security List opens. Fix:
ensure_input_accept() {
  local check_status=0
  iptables -C INPUT "$@" || check_status=$?
  case "$check_status" in
    0) return 0 ;;
    1) iptables -I INPUT 6 "$@" ;;
    *) echo "Cannot inspect the exact required INPUT rule (iptables exit $check_status)." >&2
       return "$check_status" ;;
  esac
}
if [ "$RETAINED_REDIS_TRANSITION" != true ]; then
  echo "==> Opening ports 80 + 443 in iptables (Oracle Cloud fix)…"
  ensure_input_accept -p tcp -m state --state NEW -m tcp --dport 80 -j ACCEPT
  ensure_input_accept -p tcp -m state --state NEW -m tcp --dport 443 -j ACCEPT
  ensure_input_accept -p udp -m udp --dport 443 -j ACCEPT
  # Persist iptables rules across reboots.
  apt-get install -y -qq iptables-persistent
  netfilter-persistent save || true

  # Also UFW if it's active (Ubuntu default).
  if command -v ufw >/dev/null && ufw status | grep -q "Status: active"; then
    ufw allow 80/tcp
    ufw allow 443/tcp
    ufw allow 22/tcp
  fi
fi

# ----- 3. Generate/backfill and validate a candidate environment -----
FRESH_INSTALL=false
if [ ! -f .env ]; then
  FRESH_INSTALL=true
  echo "==> Generating production .env with strong secrets…"
else
  echo "==> Checking existing production .env for required release secrets…"
fi
# Always run this idempotent step. It fills only missing/empty/placeholders,
# never overwrites a real value. The live .env is not touched until every
# security/Compose preflight and required database backup succeeds.
ENV_CANDIDATE="$REPO_DIR/.env.code17.candidate.$$"
capture_build55_actual_runtime() {
  local context=$1 output=$2 service ids container_id
  local -a containers=()
  for service in backend caddy frontend postgres redis; do
    if [ "$context" = candidate ]; then
      ids=$("${candidate_compose[@]}" --env-file .env ps -a -q "$service")
    elif [ "$context" = prior ]; then
      ids=$("${prior_compose[@]}" ps -a -q "$service")
    else
      echo "Invalid Build55 runtime capture context." >&2; return 1
    fi
    if ! [[ "$ids" =~ ^[a-f0-9]{64}$ ]]; then
      echo "Build55 requires exactly one actual container for every service." >&2; return 1
    fi
    containers+=("$ids")
  done
  docker inspect "${containers[@]}" > "$output.array"
  chmod 600 "$output.array"
  python3 - "$output.array" <<'PYACTUAL55' > "$output"
import json
from pathlib import Path
import sys
records = json.loads(Path(sys.argv[1]).read_bytes())
result = {row["Config"]["Labels"]["com.docker.compose.service"]: row for row in records}
if len(records) != 5 or set(result) != {"backend", "caddy", "frontend", "postgres", "redis"}:
    raise SystemExit("Build55 actual runtime inventory changed")
print(json.dumps(result, sort_keys=True))
PYACTUAL55
  chmod 600 "$output"
}

capture_build55_candidate_runtime() {
  local phase=$1 prefix image_id output
  local -a image_ids=()
  case "$phase" in
    early) prefix="$UPGRADE_SNAPSHOT/build55-preflight" ;;
    stopped) prefix="$UPGRADE_SNAPSHOT/build55" ;;
    *) echo "Invalid candidate runtime capture phase." >&2; return 1 ;;
  esac
  BUILD55_CANDIDATE_IMAGES="${prefix}-candidate-images.json"
  BUILD55_IMAGE_INSPECT="${prefix}-candidate-image-inspect.json"
  BUILD55_CANDIDATE_COMPOSE="${prefix}-candidate-compose.json"
  for output in "$BUILD55_CANDIDATE_IMAGES" "$BUILD55_IMAGE_INSPECT" \
    "$BUILD55_CANDIDATE_COMPOSE" "${prefix}-image-inspect-array.json"; do
    if [ -e "$output" ] || [ -L "$output" ]; then
      echo "Refusing to overwrite candidate runtime evidence." >&2; return 1
    fi
  done
  printf '%s\n' "$CANDIDATE_IMAGE_ATTESTATION" > "$BUILD55_CANDIDATE_IMAGES"
  while IFS= read -r image_id; do image_ids+=("$image_id"); done < <(
    python3 -c 'import json,sys; d=json.load(open(sys.argv[1])); print("\n".join(d["services"][s]["image_id"] for s in sorted(d["services"])))' "$BUILD55_CANDIDATE_IMAGES")
  docker image inspect "${image_ids[@]}" > "${prefix}-image-inspect-array.json"
  python3 - "$BUILD55_CANDIDATE_IMAGES" "${prefix}-image-inspect-array.json" <<'PYIMAGE' > "$BUILD55_IMAGE_INSPECT"
import json,sys
attestation=json.load(open(sys.argv[1]))
images={row["Id"]:row for row in json.load(open(sys.argv[2]))}
print(json.dumps({service:images[row["image_id"]] for service,row in attestation["services"].items()},sort_keys=True))
PYIMAGE
  "${candidate_compose[@]}" --env-file "$ENV_CANDIDATE" config --format json > "$BUILD55_CANDIDATE_COMPOSE"
  chmod 600 "$BUILD55_CANDIDATE_IMAGES" "$BUILD55_IMAGE_INSPECT" \
    "$BUILD55_CANDIDATE_COMPOSE" "${prefix}-image-inspect-array.json"
}
verify_build55_baseline_seal() {
  if ! [[ "$BUILD55_BASELINE_MANIFEST_SHA256" =~ ^[a-f0-9]{64}$ ]] || \
     ! [[ "$BUILD55_PRE_TRANSITION_SHA256" =~ ^[a-f0-9]{64}$ ]] || \
     ! [[ "$BUILD55_PRE_FLEET_SHA256" =~ ^[a-f0-9]{64}$ ]] || \
     [ "$(sha256sum "$UPGRADE_SNAPSHOT/build55-baseline.sha256" | awk '{print $1}')" != "$BUILD55_BASELINE_MANIFEST_SHA256" ] || \
     ! sha256sum -c "$UPGRADE_SNAPSHOT/build55-baseline.sha256" >/dev/null; then
    echo "Build55 stopped baseline seal changed; preserve current DB and hold ingress." >&2
    return 1
  fi
}

VERIFY_DATABASE=""
if [ -e "$ENV_CANDIDATE" ]; then
  echo "Refusing to overwrite unexpected candidate file: $ENV_CANDIDATE" >&2
  exit 1
fi
PROMOTION_COMPLETE=false
CODE30_2_STALE_OUTBOX_BRIDGE_USED=false
CODE30_2_POST_CLEANUP_STALE_OUTBOX_ACCEPTED=false
BUILD42_PENDING_CARRIED_UNRESOLVED=false
BUILD45_PENDING_CARRIED_UNRESOLVED=false
BUILD46_PENDING_CARRIED_UNRESOLVED=false
BUILD47_PENDING_CARRIED_UNRESOLVED=false
BUILD48_PENDING_CARRIED_UNRESOLVED=false
BUILD49_PENDING_CARRIED_UNRESOLVED=false
BUILD50_PENDING_CARRIED_UNRESOLVED=false
BUILD52_PENDING_CARRIED_UNRESOLVED=false
BUILD52_MIGRATION_RUNTIME_VERIFIED=false
BUILD52_POST_PROOF_SUCCEEDED=false
BUILD53_PENDING_CARRIED_UNRESOLVED=false
BUILD53_MIGRATION_RUNTIME_VERIFIED=false
BUILD53_POST_PROOF_SUCCEEDED=false
BUILD54_PENDING_CARRIED_UNRESOLVED=false
BUILD54_MIGRATION_RUNTIME_VERIFIED=false
BUILD54_POST_PROOF_SUCCEEDED=false
EXACT_BUILD50_SUCCESSOR=""
EXACT_BUILD50_VERIFIER=""
BUILD50_TO_SUCCESSOR_PENDING_PRESERVED=false
EXACT_BUILD50_MIGRATION_RUNTIME_VERIFIED=false
EXACT_BUILD50_POST_PROOF_SUCCEEDED=false
BUILD52_PRE_HISTORY=""
BUILD52_PRE_FLEET=""
BUILD52_PRE_TRANSITION=""
CODE30_2_CLEANUP_WINDOW_ACTIVE=false
CODE30_2_CLEANUP_SUCCEEDED=false
handle_install_failure() {
  failure_code=$?
  trap - EXIT
  set +e
  if [ -n "$ENV_CANDIDATE" ]; then
    rm -f "$ENV_CANDIDATE"
  fi
  if [ -n "$VERIFY_DATABASE" ] && [ -n "$EXISTING_POSTGRES_CONTAINER" ]; then
    docker exec "$EXISTING_POSTGRES_CONTAINER" \
      dropdb -U erp --if-exists "$VERIFY_DATABASE" >/dev/null 2>&1 || true
  fi
  if [ "$BUILD55_EXACT_TRANSITION" = true ] && [ "$BUILD55_APP_WRITERS_STARTED" = true ]; then
    "${candidate_compose[@]}" --env-file .env stop -t 30 caddy backend >/dev/null 2>&1 || true
    echo "Build55 candidate writers started; current DB is preserved and ingress remains closed." >&2
    echo "Do not restore the old54 dump or run its history projection. Use forward repair." >&2
  elif [ "${TYPED_LEDGER_TRANSITION:-false}" = true ] && [ "$BUILD66_APP_WRITERS_STARTED" = true ]; then
    if stop_build66_services caddy backend; then
      echo "$LEDGER_BUILD writers may have started. Verified Caddy and backend stopped." >&2
    else
      echo "$LEDGER_BUILD containment failed. Caddy/backend shutdown could not be verified." >&2
    fi
    echo "The current database is retained for forward repair." >&2
  elif [ "$PROMOTION_COMPLETE" = true ] && \
     [ "$CODE30_2_CLEANUP_WINDOW_ACTIVE" = true ] && \
     [ "$CODE30_2_CLEANUP_SUCCEEDED" != true ]; then
    # This exact one-time bridge cannot put either the migrated candidate or
    # the restored predecessor back on the public network until the reviewed
    # trial-data cleanup has committed and the candidate backend has passed
    # readiness/parity again. Preserve both database backups for recovery and
    # leave the current database untouched for a guarded retry.
    "${candidate_compose[@]}" --env-file .env \
      stop -t 30 caddy backend >/dev/null 2>&1 || true
    echo "Code30.2 cleanup cutover failed; Caddy and backend remain stopped." >&2
    echo "No pre-upgrade database restore was attempted after the cleanup window opened." >&2
    echo "Use the protected evidence at $UPGRADE_SNAPSHOT and the cleanup runbook." >&2
  elif [ "$PROMOTION_COMPLETE" = true ] && [ -n "$UPGRADE_SNAPSHOT" ]; then
    rollback_succeeded=true
    # Stop every candidate writer/runtime, including a partially started
    # PostgreSQL container. Rollback below recreates PostgreSQL from the
    # attested prior image before it touches the logical backup.
    if [ "${TYPED_LEDGER_TRANSITION:-false}" = true ]; then
      rollback_stopped_services=(caddy backend frontend postgres)
      if [ "${RETAINED_REDIS_TRANSITION:-false}" != true ]; then rollback_stopped_services+=(redis); fi
      if stop_build66_services "${rollback_stopped_services[@]}" && verify_build72_retained_redis; then
        echo "==> Verified candidate services stopped before $LEDGER_BUILD rollback." >&2
      else
        echo "$LEDGER_BUILD containment failed; automatic database restore was refused." >&2
        rollback_succeeded=false
      fi
    else
      echo "==> Release acceptance failed; restoring the quiesced prior release." >&2
      "${candidate_compose[@]}" --env-file .env \
        stop -t 30 caddy backend frontend redis postgres >/dev/null 2>&1 || true
    fi
    if [ -f .env ]; then
      install -m 0600 .env "$UPGRADE_SNAPSHOT/.env.failed-code17"
    fi
    if [ "$BUILD55_EXACT_TRANSITION" = true ]; then
      verify_build55_baseline_seal || rollback_succeeded=false
    fi
    if [ "${TYPED_LEDGER_TRANSITION:-false}" = true ]; then
      verify_build66_baseline_seal || rollback_succeeded=false
    fi
    if ! [[ "$ROLLBACK_STATE_MANIFEST_DIGEST" =~ ^[0-9a-f]{64}$ ]] || \
       [ "$(sha256sum "$UPGRADE_SNAPSHOT/rollback-state.sha256" 2>/dev/null \
          | awk '{print $1}')" != "$ROLLBACK_STATE_MANIFEST_DIGEST" ] || \
       ! (cd "$UPGRADE_SNAPSHOT" && \
          sha256sum -c rollback-state.sha256 >/dev/null 2>&1); then
      rollback_succeeded=false
    fi
    if [ "$rollback_succeeded" = true ] && \
       { ! [[ "$DATABASE_BACKUP_SHA256" =~ ^[0-9a-f]{64}$ ]] || \
         [ ! -s "$UPGRADE_SNAPSHOT/database.dump" ] || \
         [ "$(sha256sum "$UPGRADE_SNAPSHOT/database.dump" 2>/dev/null \
            | awk '{print $1}')" != "$DATABASE_BACKUP_SHA256" ] || \
         ! sha256sum -c "$UPGRADE_SNAPSHOT/database.dump.sha256" \
           >/dev/null 2>&1; }; then
      rollback_succeeded=false
    fi

    if [ "$rollback_succeeded" = true ] && \
       [ -f "$UPGRADE_SNAPSHOT/fresh-lineage-origin.json" ] && \
       ! cmp -s "$BUILD51_FRESH_ORIGIN" "$UPGRADE_SNAPSHOT/fresh-lineage-origin.json"; then
      echo "Fresh origin receipt is missing or changed; preserve the checksummed backup for controlled recovery." >&2
      rollback_succeeded=false
    fi

    # Reconstruct rollback code/config from the checksummed prior commit tar,
    # rather than trusting either the current checkout or a long-lived
    # extracted tree at the time of the incident.
    if [ "$rollback_succeeded" = true ]; then
      PRIOR_RUNTIME_SOURCE_ROOT="$UPGRADE_SNAPSHOT/prior-runtime-source.$$"
      if [ -e "$PRIOR_RUNTIME_SOURCE_ROOT" ] || \
         ! mkdir -m 0700 "$PRIOR_RUNTIME_SOURCE_ROOT" || \
         ! tar -tf "$UPGRADE_SNAPSHOT/prior-source.tar" >/dev/null || \
         ! tar --no-same-permissions -xf \
           "$UPGRADE_SNAPSHOT/prior-source.tar" \
           -C "$PRIOR_RUNTIME_SOURCE_ROOT" || \
         [ ! -f "$PRIOR_RUNTIME_SOURCE_ROOT/docker-compose.prod.yml" ] || \
         [ -L "$PRIOR_RUNTIME_SOURCE_ROOT/docker-compose.prod.yml" ]; then
        rollback_succeeded=false
      else
        PRIOR_SOURCE_ROOT=$PRIOR_RUNTIME_SOURCE_ROOT
      fi
    fi

    # Restore the prior environment only from in-memory-attested rollback
    # state. Image restoration is performed from validated arrays captured by
    # this process; no script from the filesystem is executed during failure
    # handling. A candidate PostgreSQL failure therefore cannot substitute the
    # known-good rollback runtime or its Compose contract.
    if [ "$rollback_succeeded" = true ]; then
      install -m 0600 "$UPGRADE_SNAPSHOT/.env" "$REPO_DIR/.env.rollback.$$"
      mv "$REPO_DIR/.env.rollback.$$" .env
      for service in "${EXPECTED_SERVICES[@]}"; do
        prior_image_id=${PRIOR_SERVICE_IMAGE_IDS[$service]:-}
        prior_original_ref=${PRIOR_SERVICE_ORIGINAL_REFS[$service]:-}
        prior_rollback_ref=${PRIOR_SERVICE_ROLLBACK_REFS[$service]:-}
        if ! [[ "$prior_image_id" =~ ^sha256:[0-9a-f]{64}$ ]] || \
           ! [[ "$prior_original_ref" =~ ^[A-Za-z0-9][A-Za-z0-9._/:@-]{0,254}$ ]] || \
           ! [[ "$prior_rollback_ref" =~ ^dcompany-rollback:[A-Za-z0-9_.-]+$ ]]; then
          rollback_succeeded=false
          break
        fi
        if ! rollback_image_id=$(docker image inspect --format '{{.Id}}' \
          "$prior_rollback_ref" 2>/dev/null) || \
           [ "$rollback_image_id" != "$prior_image_id" ]; then
          rollback_succeeded=false
          break
        fi
        if [ "${TYPED_LEDGER_TRANSITION:-false}" = true ]; then
          # This predecessor already ran the five immutable image IDs.
          continue
        fi
        # Docker cannot create a mutable tag whose target itself contains an
        # @sha256 digest. Digest references are already immutable; mutable
        # application names are restored directly from the exact image ID.
        if [[ "$prior_original_ref" != *@sha256:* ]] && \
           ! docker image tag "$prior_image_id" "$prior_original_ref"; then
          rollback_succeeded=false
          break
        fi
        if ! restored_original_id=$(docker image inspect --format '{{.Id}}' \
          "$prior_original_ref" 2>/dev/null) || \
           [ "$restored_original_id" != "$prior_image_id" ]; then
          rollback_succeeded=false
          break
        fi
      done
    fi
    if [ "$rollback_succeeded" = true ]; then
      prior_compose=(
        docker compose -p "$PRIOR_PROJECT_NAME" --project-directory "$PRIOR_SOURCE_ROOT"
        -f "$UPGRADE_SNAPSHOT/docker-compose.prior.yml"
        -f "$UPGRADE_SNAPSHOT/docker-compose.rollback-live-data.yml"
        --env-file .env
      )
      if [ "$BUILD55_EXACT_TRANSITION" = true ]; then
        prior_compose=(docker compose -p "$PRIOR_PROJECT_NAME" --project-directory "$PRIOR_SOURCE_ROOT"
          -f "$UPGRADE_SNAPSHOT/docker-compose.prior.yml"
          -f "$UPGRADE_SNAPSHOT/docker-compose.rollback-live-data.yml"
          -f "$BUILD55_RUNTIME_OVERRIDE" -f "$BUILD55_PRIOR_IMAGE_OVERRIDE" --env-file .env)
      elif [ "${TYPED_LEDGER_TRANSITION:-false}" = true ]; then
        prior_compose+=(-f "$BUILD66_RUNTIME_OVERRIDE" -f "$BUILD66_PRIOR_IMAGE_OVERRIDE")
      fi
      if [ "$RETAINED_REDIS_TRANSITION" = true ]; then
        build72_start_postgres "${PRIOR_SERVICE_IMAGE_IDS[postgres]}" "${prior_compose[@]}" || rollback_succeeded=false
      else
        "${prior_compose[@]}" up -d --no-build --pull never --force-recreate postgres || rollback_succeeded=false
      fi
    fi
    if [ "$rollback_succeeded" = true ]; then
      if ! rollback_postgres_output=$("${prior_compose[@]}" ps -q postgres 2>/dev/null); then
        rollback_postgres_output=""
      fi
      ROLLBACK_POSTGRES_IDS=()
      while IFS= read -r container_id; do
        [ -n "$container_id" ] && ROLLBACK_POSTGRES_IDS+=("$container_id")
      done <<< "$rollback_postgres_output"
      if [ "${#ROLLBACK_POSTGRES_IDS[@]}" -ne 1 ]; then
        rollback_succeeded=false
      else
        rollback_postgres=${ROLLBACK_POSTGRES_IDS[0]}
        restored_postgres_image_id=$(docker inspect --format '{{.Image}}' \
          "$rollback_postgres")
        if [ "$restored_postgres_image_id" != "${PRIOR_SERVICE_IMAGE_IDS[postgres]}" ]; then
          rollback_succeeded=false
        fi
      fi
    fi
    if [ "$rollback_succeeded" = true ]; then
      rollback_postgres_attempts=0
      until docker exec "$rollback_postgres" pg_isready -U erp -d postgres \
        >/dev/null 2>&1; do
        rollback_postgres_attempts=$((rollback_postgres_attempts + 1))
        if [ "$rollback_postgres_attempts" -gt 120 ]; then
          rollback_succeeded=false
          break
        fi
        sleep 1
      done
    fi
    if [ "$rollback_succeeded" = true ]; then
      if [ "$RETAINED_REDIS_TRANSITION" = true ]; then
        if ! build72_runtime postgres-before-restore --container-id "$rollback_postgres" \
              --image-id "${PRIOR_SERVICE_IMAGE_IDS[postgres]}" || \
           { [ "$BUILD72_MIGRATION_STARTED" = true ] && \
             ! restore_build66_database "$rollback_postgres" "$UPGRADE_SNAPSHOT/database.dump"; }; then
          echo "$LEDGER_BUILD rollback could not verify retained PostgreSQL storage or complete the database restore." >&2
          rollback_succeeded=false
        fi
      elif [ "${TYPED_LEDGER_TRANSITION:-false}" = true ]; then
        if ! restore_build66_database "$rollback_postgres" "$UPGRADE_SNAPSHOT/database.dump"; then
          echo "$LEDGER_BUILD rollback could not verify stopped writers or complete the database restore." >&2
          rollback_succeeded=false
        fi
      else
        docker exec "$rollback_postgres" psql -U erp -d postgres \
          -v ON_ERROR_STOP=1 -c \
          "SELECT pg_terminate_backend(pid) FROM pg_stat_activity WHERE datname = 'erp' AND pid <> pg_backend_pid()" \
          >/dev/null || rollback_succeeded=false
      fi
      if [ "$rollback_succeeded" = true ]; then
        if [ "${TYPED_LEDGER_TRANSITION:-false}" != true ]; then
          docker exec "$rollback_postgres" dropdb -U erp --if-exists erp \
            >/dev/null || rollback_succeeded=false
          docker exec "$rollback_postgres" createdb -U erp -T template0 erp \
            >/dev/null || rollback_succeeded=false
          docker exec -i "$rollback_postgres" pg_restore -U erp -d erp \
            --exit-on-error --no-owner < "$UPGRADE_SNAPSHOT/database.dump" \
            >/dev/null || rollback_succeeded=false
        fi
        restored_head=$(docker exec "$rollback_postgres" \
          psql -U erp -d erp -Atc "SELECT version_num FROM alembic_version" \
          2>/dev/null || true)
        if [ "$restored_head" != "$PRIOR_DB_HEAD" ]; then
          rollback_succeeded=false
        fi
        if [ "$rollback_succeeded" = true ] && [ "$BUILD55_EXACT_TRANSITION" = true ]; then
          docker exec -i "$rollback_postgres" psql -X --no-psqlrc --quiet -U erp -d erp --tuples-only --no-align \
    < "$BUILD55_TRANSITION_SQL" > "$UPGRADE_SNAPSHOT/build55-rollback-transition.json" || rollback_succeeded=false
          docker exec -i "$rollback_postgres" psql -X --no-psqlrc --quiet -U erp -d erp --tuples-only --no-align \
    < "$BUILD45_PENDING_STATE_SQL" > "$UPGRADE_SNAPSHOT/build55-rollback-fleet.json" || rollback_succeeded=false
          chmod 600 "$UPGRADE_SNAPSHOT/build55-rollback-transition.json" "$UPGRADE_SNAPSHOT/build55-rollback-fleet.json"
          verify_build55_baseline_seal && python3 "$BUILD55_VERIFIER" rollback \
      --pre-transition-sha256 "$BUILD55_PRE_TRANSITION_SHA256" \
      --pre-fleet-sha256 "$BUILD55_PRE_FLEET_SHA256" --pre-transition-state "$BUILD55_PRE_TRANSITION" \
            --pre-fleet-state "$BUILD55_PRE_FLEET" \
    --after-transition-state "$UPGRADE_SNAPSHOT/build55-rollback-transition.json" \
    --after-fleet-state "$UPGRADE_SNAPSHOT/build55-rollback-fleet.json" \
    > "$UPGRADE_SNAPSHOT/build55-rollback-report.json" || rollback_succeeded=false
        fi
        if [ "$rollback_succeeded" = true ] && [ "${TYPED_LEDGER_TRANSITION:-false}" = true ]; then
          capture_build66_state "$rollback_postgres" erp "$BUILD55_TRANSITION_SQL" \
            "$UPGRADE_SNAPSHOT/build66-rollback.json" && \
          verify_ledger_transition restore "$BUILD66_PRE_STATE" \
            "$UPGRADE_SNAPSHOT/build66-rollback.json" || rollback_succeeded=false
          if [ "$rollback_succeeded" = true ] && [ "$RETAINED_REDIS_TRANSITION" = true ]; then
            capture_build66_state "$rollback_postgres" erp "$BUILD45_PENDING_STATE_SQL" \
              "$UPGRADE_SNAPSHOT/build72-rollback-fleet.json" && \
            verify_ledger_transition fleet-equal "$LEDGER_PRE_PROJECTION" "$UPGRADE_SNAPSHOT/build72-rollback-fleet.json" && \
            verify_build72_retained_redis || rollback_succeeded=false
          fi
        fi
        if [ "$rollback_succeeded" = true ] && [ -n "$BUILD51_CURRENT_BASELINE" ]; then
          RESTORED_CURRENT_STATE="$UPGRADE_SNAPSHOT/current-restored-history-raw.json"
          if ! (cd "$UPGRADE_SNAPSHOT" && sha256sum -c build51-current-history-before.json.sha256 >/dev/null); then
            rollback_succeeded=false
          fi
          docker exec -i \
            -e "PGOPTIONS=-c dcompany.build51_fresh_lineage=true -c dcompany.build51_origin_cutoff=$BUILD51_CURRENT_CUTOFF -c dcompany.build51_preserve_cutoff=$BUILD51_CURRENT_CUTOFF" \
            "$rollback_postgres" psql -X --no-psqlrc --quiet -U erp -d erp --tuples-only --no-align \
            < "$BUILD51_POST_MIGRATION_SQL" > "$RESTORED_CURRENT_STATE" || rollback_succeeded=false
          chmod 600 "$RESTORED_CURRENT_STATE"
          if [ "$rollback_succeeded" = true ] && ! python3 "$BUILD51_POST_MIGRATION_VERIFIER" --current-state \
              --raw-historical-state "$RESTORED_CURRENT_STATE" --baseline-current-state "$BUILD51_CURRENT_BASELINE" >/dev/null; then
            echo "Restored current Audit or correction history differs; ingress and writers stay stopped." >&2
            rollback_succeeded=false
          fi
        fi
        if [ "$rollback_succeeded" = true ] && [ -n "$BUILD51_FRESH_BASELINE" ]; then
          RESTORED_FRESH_STATE="$UPGRADE_SNAPSHOT/fresh-restored-history-raw.json"
          docker exec -i -e "PGOPTIONS=-c dcompany.build51_fresh_lineage=true -c dcompany.build51_origin_cutoff=$BUILD51_ORIGIN_CUTOFF -c dcompany.build51_preserve_cutoff=$BUILD51_PRESERVE_CUTOFF" \
            "$rollback_postgres" psql -X --no-psqlrc --quiet -U erp -d erp --tuples-only --no-align \
            < "$BUILD51_POST_MIGRATION_SQL" > "$RESTORED_FRESH_STATE" || rollback_succeeded=false
          chmod 600 "$RESTORED_FRESH_STATE"
          if [ "$rollback_succeeded" = true ] && ! python3 "$BUILD51_POST_MIGRATION_VERIFIER" \
              --fresh-origin "$BUILD51_FRESH_ORIGIN" --project "$DEPLOY_PROJECT_NAME" \
              --raw-historical-state "$RESTORED_FRESH_STATE" --baseline-fresh-state "$BUILD51_FRESH_BASELINE" >/dev/null; then
            echo "Restored fresh lineage identity or history changed; ingress stays closed." >&2
            echo "Retain the original receipt, restored DB and verified rollback bundle for controlled recovery; do not create a new birth receipt." >&2
            rollback_succeeded=false
          fi
        fi
        if [ "$rollback_succeeded" = true ] && \
           [ "$BUILD50_TO_SUCCESSOR_PENDING_PRESERVED" = true ]; then
          RESTORED_BUILD52_HISTORY="$UPGRADE_SNAPSHOT/$exact_build50_slug-restored-history.json"
          RESTORED_BUILD52_FLEET="$UPGRADE_SNAPSHOT/$exact_build50_slug-restored-fleet.json"
          RESTORED_BUILD52_TRANSITION="$UPGRADE_SNAPSHOT/$exact_build50_slug-restored-transition.json"
          RESTORED_BUILD52_REPORT="$UPGRADE_SNAPSHOT/$exact_build50_slug-restored-verification.json"
          for evidence_path in "$RESTORED_BUILD52_HISTORY" \
              "$RESTORED_BUILD52_FLEET" "$RESTORED_BUILD52_TRANSITION" \
              "$RESTORED_BUILD52_REPORT"; do
            if [ -e "$evidence_path" ] || [ -L "$evidence_path" ]; then
              rollback_succeeded=false
            fi
          done
          if [ "$rollback_succeeded" = true ]; then
            docker exec -i "$rollback_postgres" \
              psql -X --no-psqlrc --quiet -U erp -d erp --tuples-only --no-align \
              < "$POST_CLEANUP_STATE_SQL" > "$RESTORED_BUILD52_HISTORY" \
              || rollback_succeeded=false
            docker exec -i "$rollback_postgres" \
              psql -X --no-psqlrc --quiet -U erp -d erp --tuples-only --no-align \
              < "$BUILD45_PENDING_STATE_SQL" > "$RESTORED_BUILD52_FLEET" \
              || rollback_succeeded=false
            docker exec -i "$rollback_postgres" \
              psql -X --no-psqlrc --quiet -U erp -d erp --tuples-only --no-align \
              < "$BUILD52_TRANSITION_STATE_SQL" > "$RESTORED_BUILD52_TRANSITION" \
              || rollback_succeeded=false
            chmod 600 "$RESTORED_BUILD52_HISTORY" "$RESTORED_BUILD52_FLEET" \
              "$RESTORED_BUILD52_TRANSITION"
          fi
          if [ "$rollback_succeeded" = true ] && \
             ! (umask 077; python3 "$EXACT_BUILD50_VERIFIER" rollback \
                --pre-historical-state "$BUILD52_PRE_HISTORY" \
                --pre-fleet-state "$BUILD52_PRE_FLEET" \
                --pre-transition-state "$BUILD52_PRE_TRANSITION" \
                --after-historical-state "$RESTORED_BUILD52_HISTORY" \
                --after-fleet-state "$RESTORED_BUILD52_FLEET" \
                --after-transition-state "$RESTORED_BUILD52_TRANSITION" \
                > "$RESTORED_BUILD52_REPORT"); then
            echo "Restored 0089 Audit, business history, or opaque fleet differs; ingress and writers stay stopped." >&2
            rollback_succeeded=false
          fi
        fi
      fi
    fi
    if [ "$rollback_succeeded" = true ]; then
      PRIOR_NON_POSTGRES_SERVICES=()
      for service in "${PRIOR_INTERNAL_SERVICES[@]}"; do
        if [ "$RETAINED_REDIS_TRANSITION" = true ] && [ "$service" = redis ]; then continue; fi
        case "$service" in
          postgres|caddy) continue ;;
          *) PRIOR_NON_POSTGRES_SERVICES+=("$service") ;;
        esac
      done
      if [ "${#PRIOR_NON_POSTGRES_SERVICES[@]}" -gt 0 ]; then
        "${prior_compose[@]}" up -d --no-build --pull never --force-recreate "${BUILD72_COMPOSE_NO_DEPS[@]}" \
          "${PRIOR_NON_POSTGRES_SERVICES[@]}" || rollback_succeeded=false
      fi
    fi
    if [ "$rollback_succeeded" = true ]; then
      for service in "${EXPECTED_SERVICES[@]}"; do
        # Keep public ingress closed until the restored backend passes its
        # readiness probe. Caddy is started and attested separately below.
        [ "$service" = caddy ] && continue
        if ! restored_ids_output=$("${prior_compose[@]}" ps -q "$service" 2>/dev/null); then
          rollback_succeeded=false
          break
        fi
        RESTORED_IDS=()
        while IFS= read -r container_id; do
          [ -n "$container_id" ] && RESTORED_IDS+=("$container_id")
        done <<< "$restored_ids_output"
        if [ "${#RESTORED_IDS[@]}" -ne 1 ]; then
          rollback_succeeded=false
          break
        fi
        restored_image_id=$(docker inspect --format '{{.Image}}' "${RESTORED_IDS[0]}")
        if [ "$restored_image_id" != "${PRIOR_SERVICE_IMAGE_IDS[$service]}" ]; then
          rollback_succeeded=false
          break
        fi
      done
    fi
    if [ "$rollback_succeeded" = true ]; then
      rollback_attempts=0
      until "${prior_compose[@]}" exec -T backend python -c \
        "import urllib.request; urllib.request.urlopen('http://localhost:8000/readyz', timeout=2).read()" \
        >/dev/null 2>&1; do
        rollback_attempts=$((rollback_attempts + 1))
        if [ "$rollback_attempts" -gt 120 ]; then
          rollback_succeeded=false
          break
        fi
        sleep 1
      done
    fi
    if [ "$rollback_succeeded" = true ] && [ "$BUILD55_EXACT_TRANSITION" = true ]; then
      "${prior_compose[@]}" create --no-build --pull never caddy || rollback_succeeded=false
      capture_build55_actual_runtime prior "$UPGRADE_SNAPSHOT/build55-restored-runtime.json" || rollback_succeeded=false
      python3 "$BUILD55_VERIFIER" running-runtime --prior \
        --runtime-journal "$BUILD55_RUNTIME_JOURNAL" \
    --actual-runtime "$UPGRADE_SNAPSHOT/build55-restored-runtime.json" \
    --identity "$UPGRADE_SNAPSHOT/build55-identity.json" \
    > "$UPGRADE_SNAPSHOT/build55-restored-runtime-verification.json" || rollback_succeeded=false
    elif [ "$rollback_succeeded" = true ] && [ "${TYPED_LEDGER_TRANSITION:-false}" = true ]; then
      rollback_backend=$("${prior_compose[@]}" ps -q backend) && \
      capture_build66_runtime "$rollback_backend" "$UPGRADE_SNAPSHOT/build66-rollback-runtime.json" && \
      cmp -s "$BUILD66_RUNTIME_OVERRIDE" "$UPGRADE_SNAPSHOT/build66-rollback-runtime.json" || rollback_succeeded=false
    fi
    if [ "$rollback_succeeded" = true ] && [ "$RETAINED_REDIS_TRANSITION" = true ]; then
      verify_build72_prior_backend "$rollback_backend" && \
      build72_start_caddy "${PRIOR_SERVICE_IMAGE_IDS[caddy]}" "$PRIOR_SOURCE_ROOT/infra/caddy/Caddyfile" \
        "${prior_compose[@]}" || rollback_succeeded=false
    elif [ "$rollback_succeeded" = true ]; then
      "${prior_compose[@]}" up -d --no-build --pull never \
        --force-recreate caddy || rollback_succeeded=false
    fi
    if [ "$rollback_succeeded" = true ]; then
      if ! restored_caddy_output=$("${prior_compose[@]}" ps -q caddy 2>/dev/null); then
        rollback_succeeded=false
      else
        RESTORED_CADDY_IDS=()
        while IFS= read -r container_id; do
          [ -n "$container_id" ] && RESTORED_CADDY_IDS+=("$container_id")
        done <<< "$restored_caddy_output"
        if [ "${#RESTORED_CADDY_IDS[@]}" -ne 1 ]; then
          rollback_succeeded=false
        else
          restored_caddy_image_id=$(docker inspect --format '{{.Image}}' \
            "${RESTORED_CADDY_IDS[0]}")
          if [ "$restored_caddy_image_id" != "${PRIOR_SERVICE_IMAGE_IDS[caddy]:-}" ]; then
            rollback_succeeded=false
          fi
        fi
      fi
    fi
    if [ "$rollback_succeeded" = true ] && [ "$BUILD55_EXACT_TRANSITION" = true ]; then
      capture_build55_actual_runtime prior "$UPGRADE_SNAPSHOT/build55-restored-runtime-final.json" || rollback_succeeded=false
      python3 "$BUILD55_VERIFIER" running-runtime --prior \
        --runtime-journal "$BUILD55_RUNTIME_JOURNAL" \
        --actual-runtime "$UPGRADE_SNAPSHOT/build55-restored-runtime-final.json" \
        --identity "$UPGRADE_SNAPSHOT/build55-identity.json" \
        > "$UPGRADE_SNAPSHOT/build55-restored-runtime-final-verification.json" || rollback_succeeded=false
    fi
    if [ "$rollback_succeeded" = true ]; then
      echo "==> Prior release and final quiesced database backup restored." >&2
      echo "    Investigate the failed release before another scheduled upgrade." >&2
    else
      if [ "${TYPED_LEDGER_TRANSITION:-false}" = true ]; then
        if stop_build66_services caddy backend; then
          echo "AUTOMATIC BUILD66 ROLLBACK FAILED; verified Caddy and backend stopped." >&2
        else
          echo "AUTOMATIC BUILD66 ROLLBACK AND CONTAINMENT FAILED; Caddy/backend shutdown is unverified." >&2
        fi
      else
        "${candidate_compose[@]}" --env-file .env stop caddy \
          >/dev/null 2>&1 || true
        echo "AUTOMATIC ROLLBACK FAILED; public ingress remains closed." >&2
      fi
      echo "Use the protected evidence at $UPGRADE_SNAPSHOT and the incident runbook." >&2
    fi
  elif [ "$PROMOTION_COMPLETE" = true ]; then
    "${candidate_compose[@]}" --env-file .env stop caddy \
      >/dev/null 2>&1 || true
    echo "Fresh-install acceptance failed; public ingress remains closed." >&2
  elif [ "${MAINTENANCE_ACTIVE:-false}" = true ]; then
    echo "==> Pre-promotion failure: restarting the unchanged prior containers." >&2
    if [ "$RETAINED_REDIS_TRANSITION" = true ]; then
      if verify_build72_retained_redis && \
         docker start "${EXISTING_CONTAINER_BY_SERVICE[backend]}" "${EXISTING_CONTAINER_BY_SERVICE[frontend]}" >/dev/null && \
         verify_build72_prior_backend "${EXISTING_CONTAINER_BY_SERVICE[backend]}" && \
         verify_build72_retained_redis && docker start "${EXISTING_CONTAINER_BY_SERVICE[caddy]}" >/dev/null; then
        echo "==> Unchanged prior ingress restarted after verification." >&2
      else
        stop_build66_services caddy backend frontend
        echo "$LEDGER_BUILD could not verify the unchanged prior runtime; keep public ingress closed." >&2
      fi
    else
      for prior_container in "${RUNNING_CONTAINER_IDS[@]}"; do
        docker start "$prior_container" >/dev/null || true
      done
    fi
  fi
  exit "$failure_code"
}
handle_post_ingress_failure() {
  failure_code=$?
  trap - EXIT
  set +e
  "${candidate_compose[@]}" --env-file .env stop -t 30 caddy \
    >/dev/null 2>&1 || true
  echo "Release public-ingress acceptance failed; Caddy is stopped." >&2
  echo "The current database is preserved and the quiesced dump was NOT restored." >&2
  echo "Use the recovery runbook and protected evidence at $UPGRADE_SNAPSHOT." >&2
  exit "$failure_code"
}
trap handle_install_failure EXIT
MAINTENANCE_ACTIVE=false
if [ -f .env ]; then
  SOURCE_ENV="$REPO_DIR/.env"
else
  SOURCE_ENV=-
fi
bash "$PREPARE_ENV_TOOL" \
  "$SOURCE_ENV" "$ENV_CANDIDATE" "$DOMAIN" "$CURRENT_REVISION"
if [ "$RETAINED_REDIS_TRANSITION" = true ] && \
   ! cmp -s <(sed -e '/^APP_VERSION=/d' -e '/^APP_REVISION=/d' "$UPGRADE_SNAPSHOT/.env") \
            <(sed -e '/^APP_VERSION=/d' -e '/^APP_REVISION=/d' "$ENV_CANDIDATE"); then
  echo "$LEDGER_BUILD requires unchanged live environment values, including the retained Redis credential." >&2; exit 1
fi

echo
echo "==> Candidate environment ready. Non-secret values:"
grep -E "^(DOMAIN|SEED_OWNER_EMAIL|ENV)=" "$ENV_CANDIDATE"

echo
echo "==> Running fail-closed environment and Compose preflight…"
"${candidate_compose[@]}" --env-file "$ENV_CANDIDATE" config --quiet
echo "==> Production config preflight passed; no Compose service has been recreated."

if [ -n "$UPGRADE_SNAPSHOT" ]; then
  echo "    Rollback evidence remains at: $UPGRADE_SNAPSHOT"
  echo "==> Proving existing DNS/TLS/readiness before the maintenance window…"
  curl -fsS "https://$DOMAIN/readyz" >/dev/null
fi

echo
echo "==> Building candidate images while the existing release remains live…"
# The process, Compose contract, Docker contexts, Caddy configuration, and
# verification tools all come from the same snapshot created before step 1.
# This production host has limited memory. Build one image at a time; the Go
# Dockerfiles also constrain compiler workers and memory internally.
for candidate_service in caddy postgres redis backend frontend; do
  COMPOSE_PARALLEL_LIMIT=1 "${candidate_compose[@]}" \
    --env-file "$ENV_CANDIDATE" build "$candidate_service"
done

# Compose build arguments are release identity, not decoration. Prove the
# resulting images carry the exact candidate version and checkout revision
# before stopping writers or promoting the environment.
CANDIDATE_APP_VERSION=$(grep '^APP_VERSION=' "$ENV_CANDIDATE" | cut -d= -f2-)
CANDIDATE_IMAGE_ATTESTATION=$(python3 "$CANDIDATE_PARITY_TOOL" candidate \
  --root "$CANDIDATE_BUILD_ROOT" --env-file "$ENV_CANDIDATE" \
  --version-name "$CANDIDATE_APP_VERSION" --source-git-sha "$CURRENT_REVISION" \
  --project-name "$DEPLOY_PROJECT_NAME")
echo "==> Candidate Caddy/PostgreSQL/Redis/backend/frontend identities verified."
echo "==> Immutable candidate source archive: $CANDIDATE_SOURCE_ARCHIVE_SHA256"

CANDIDATE_REDIS_IMAGE_REF=$(python3 -c \
  'import json,sys; print(json.loads(sys.argv[1])["services"]["redis"]["image_ref"])' \
  "$CANDIDATE_IMAGE_ATTESTATION")
CANDIDATE_REDIS_IMAGE_ID=$(python3 -c \
  'import json,sys; print(json.loads(sys.argv[1])["services"]["redis"]["image_id"])' \
  "$CANDIDATE_IMAGE_ATTESTATION")
if ! [[ "$CANDIDATE_REDIS_IMAGE_REF" =~ ^d-company-erp-redis:[0-9a-f]{40}$ ]] || \
   ! [[ "$CANDIDATE_REDIS_IMAGE_ID" =~ ^sha256:[0-9a-f]{64}$ ]] || \
   [ "$(docker image inspect --format '{{.Id}}' "$CANDIDATE_REDIS_IMAGE_REF")" \
     != "$CANDIDATE_REDIS_IMAGE_ID" ]; then
  echo "Candidate Redis image is not the attested locally built release image." >&2
  exit 1
fi
echo "==> Patched Redis release image is built and attested before maintenance."

# Catch config-export/runtime mismatches while the prior release is still live.
# The stopped-writer source/history/runtime checks below remain mandatory.
if [ "$BUILD55_EXACT_TRANSITION" = true ]; then
  capture_build55_candidate_runtime early
  python3 "$BUILD55_VERIFIER" candidate-runtime \
    --runtime-journal "$BUILD55_RUNTIME_JOURNAL" \
    --candidate-image-inspect "$BUILD55_IMAGE_INSPECT" \
    --candidate-compose-config "$BUILD55_CANDIDATE_COMPOSE" \
    --candidate-images "$BUILD55_CANDIDATE_IMAGES" \
    --candidate-revision "$CURRENT_REVISION" \
    > "$UPGRADE_SNAPSHOT/build55-preflight-runtime-verification.json"
  chmod 600 "$UPGRADE_SNAPSHOT/build55-preflight-runtime-verification.json"
  echo "==> Candidate operational runtime preflight passed before scanning."
fi

# Fetch the exact scanner images before entering the helper's bounded Docker
# create lifecycle. A cold registry transfer must not consume that deadline.
timeout --foreground --signal TERM --kill-after=30s 600s \
  docker pull "$SYFT_IMAGE" >/dev/null
timeout --foreground --signal TERM --kill-after=30s 600s \
  docker pull "$GRYPE_IMAGE" >/dev/null

# Scan the exact locally built image IDs before maintenance begins. CI builds
# and scans the same reviewed source, while this gate closes the production
# build-host parity boundary for the five images that the VM itself will run.
SECURITY_EVIDENCE_DIR=$(mktemp -d \
  "$SECURITY_EVIDENCE_ROOT/${CURRENT_REVISION}.XXXXXX")
chmod 700 "$SECURITY_EVIDENCE_DIR"
printf '%s\n' "$CANDIDATE_IMAGE_ATTESTATION" \
  > "$SECURITY_EVIDENCE_DIR/candidate-images.json"
printf 'source_git_sha=%s\ncandidate_source_archive_sha256=%s\napp_version=%s\nsyft_image=%s\ngrype_image=%s\nscanned_at_utc=%s\n' \
  "$CURRENT_REVISION" "$CANDIDATE_SOURCE_ARCHIVE_SHA256" \
  "$CANDIDATE_APP_VERSION" "$SYFT_IMAGE" "$GRYPE_IMAGE" \
  "$(date -u +%Y-%m-%dT%H:%M:%SZ)" \
  > "$SECURITY_EVIDENCE_DIR/scan-metadata.txt"
printf 'redis_image_ref=%s\nredis_image_id=%s\n' \
  "$CANDIDATE_REDIS_IMAGE_REF" "$CANDIDATE_REDIS_IMAGE_ID" \
  >> "$SECURITY_EVIDENCE_DIR/scan-metadata.txt"
SCANNER_WORK_ROOT="$SECURITY_EVIDENCE_DIR/scanner-work"
mkdir "$SCANNER_WORK_ROOT"
chmod 700 "$SCANNER_WORK_ROOT"
SCANNER_ARGUMENTS=()
CANDIDATE_SCAN_SERVICES=()
CANDIDATE_SCAN_IMAGE_REFS=()
CANDIDATE_SCAN_IMAGE_IDS=()
CANDIDATE_SCAN_ARCHIVES=()
CANDIDATE_SCANNER_PROBE_IMAGE_ID=""
for candidate_service in caddy postgres redis backend frontend; do
  candidate_image_ref=$(python3 -c \
    'import json,sys; print(json.loads(sys.argv[1])["services"][sys.argv[2]]["image_ref"])' \
    "$CANDIDATE_IMAGE_ATTESTATION" "$candidate_service")
  candidate_image_id=$(python3 -c \
    'import json,sys; print(json.loads(sys.argv[1])["services"][sys.argv[2]]["image_id"])' \
    "$CANDIDATE_IMAGE_ATTESTATION" "$candidate_service")
  if ! [[ "$candidate_image_ref" =~ ^[A-Za-z0-9][A-Za-z0-9._/:@-]{0,254}$ ]] || \
     ! [[ "$candidate_image_id" =~ ^sha256:[0-9a-f]{64}$ ]] || \
     [ "$(docker image inspect --format '{{.Id}}' "$candidate_image_ref")" != "$candidate_image_id" ]; then
    echo "Candidate $candidate_service image changed before security scanning." >&2
    exit 1
  fi
  image_archive="$SECURITY_EVIDENCE_DIR/$candidate_service-image.tar"
  docker image save "$candidate_image_ref" --output "$image_archive"
  test -s "$image_archive"
  chmod 0444 "$image_archive"
  image_archive_sha256=$(sha256sum "$image_archive" | awk '{print $1}')
  printf '%s_image_id=%s\n%s_archive_sha256=%s\n' \
    "$candidate_service" "$candidate_image_id" \
    "$candidate_service" "$image_archive_sha256" \
    >> "$SECURITY_EVIDENCE_DIR/scan-metadata.txt"
  CANDIDATE_SCAN_SERVICES+=("$candidate_service")
  CANDIDATE_SCAN_IMAGE_REFS+=("$candidate_image_ref")
  CANDIDATE_SCAN_IMAGE_IDS+=("$candidate_image_id")
  CANDIDATE_SCAN_ARCHIVES+=("$image_archive")
  SCANNER_ARGUMENTS+=(
    "$candidate_service" "$candidate_image_ref" "$candidate_image_id" "$image_archive"
    "$SECURITY_EVIDENCE_DIR/$candidate_service.syft.json"
    "$SECURITY_EVIDENCE_DIR/$candidate_service-grype.json"
  )
  if [ "$candidate_service" = backend ]; then
    CANDIDATE_SCANNER_PROBE_IMAGE_ID=$candidate_image_id
  fi
done
if [ -z "$CANDIDATE_SCANNER_PROBE_IMAGE_ID" ]; then
  echo "Candidate backend image is unavailable for scanner mount verification." >&2
  exit 1
fi
bash "$HARDENED_SCANNER_TOOL" \
  "$SCANNER_WORK_ROOT" "$SECURITY_EVIDENCE_DIR/scan-metadata.txt" \
  "$SYFT_IMAGE" "$GRYPE_IMAGE" "$CANDIDATE_SCANNER_PROBE_IMAGE_ID" \
  "${SCANNER_ARGUMENTS[@]}"
for index in "${!CANDIDATE_SCAN_SERVICES[@]}"; do
  candidate_service=${CANDIDATE_SCAN_SERVICES[$index]}
  candidate_image_ref=${CANDIDATE_SCAN_IMAGE_REFS[$index]}
  candidate_image_id=${CANDIDATE_SCAN_IMAGE_IDS[$index]}
  image_archive=${CANDIDATE_SCAN_ARCHIVES[$index]}
  if [ "$(docker image inspect --format '{{.Id}}' "$candidate_image_ref")" != "$candidate_image_id" ]; then
    echo "Candidate $candidate_service tag changed during security scanning." >&2
    exit 1
  fi
  rm -f "$image_archive"
done
if [ -n "$(find "$SCANNER_WORK_ROOT" -mindepth 1 -print -quit)" ]; then
  echo "Scanner runtime cleanup left unexpected private state." >&2
  exit 1
fi
rmdir "$SCANNER_WORK_ROOT"
chmod 600 "$SECURITY_EVIDENCE_DIR"/*
echo "==> Exact candidate image SBOM/CVE gate passed: $SECURITY_EVIDENCE_DIR"
if [ -n "$EXISTING_POSTGRES_CONTAINER" ]; then
  database_size_bytes=$(docker exec "$EXISTING_POSTGRES_CONTAINER" \
    psql -U erp -d erp -Atc "SELECT pg_database_size('erp')")
  snapshot_free_kib=$(df -Pk "$UPGRADE_SNAPSHOT" | awk 'END {print $4}')
  postgres_free_kib=$(docker exec "$EXISTING_POSTGRES_CONTAINER" \
    sh -c "df -Pk /var/lib/postgresql/data | awk 'END {print \$4}'")
  bash "$CAPACITY_CHECK_TOOL" \
    "$database_size_bytes" "$snapshot_free_kib" "$postgres_free_kib"
fi

# Fail before stopping any writer if the exact locally built Redis image
# resolved above is no longer available under its attested release tag. CI
# scans this same release-built image alongside the other candidate images.
if [ "$(docker image inspect --format '{{.Id}}' \
  "$CANDIDATE_REDIS_IMAGE_REF")" != "$CANDIDATE_REDIS_IMAGE_ID" ]; then
  echo "Candidate Redis image changed or disappeared before maintenance." >&2
  exit 1
fi

if [ "$BUILD55_EXACT_TRANSITION" = true ]; then
  python3 "$BUILD55_AUTH_TOOL" public --domain "$DOMAIN" \
    --credential-file "$BUILD55_ACCEPTANCE_CREDENTIAL_FILE" \
    > "$UPGRADE_SNAPSHOT/build55-auth-before.json"
  chmod 600 "$UPGRADE_SNAPSHOT/build55-auth-before.json"
  BUILD55_CREDENTIAL_SHA256=$(python3 -c 'import json,sys; print(json.load(open(sys.argv[1]))["credential_input_sha256"])' \
    "$UPGRADE_SNAPSHOT/build55-auth-before.json")
elif [ "$TYPED_LEDGER_TRANSITION" = true ]; then
  wait_for_build66_owner_input "$BUILD66_ACCEPTANCE_CREDENTIAL_FILE"
  (umask 077; python3 "$BUILD55_AUTH_TOOL" public --require-owner --domain "$DOMAIN" \
    --credential-file "$BUILD66_ACCEPTANCE_CREDENTIAL_FILE" > "$UPGRADE_SNAPSHOT/build66-auth-before.json")
  BUILD66_CREDENTIAL_SHA256=$(python3 -c 'import json,sys; print(json.load(open(sys.argv[1]))["credential_input_sha256"])' \
    "$UPGRADE_SNAPSHOT/build66-auth-before.json")
fi

# A deployed database gets one final verified snapshot only after ingress and
# writers are stopped. This prevents post-backup payments/shifts from being
# silently lost if the dump becomes the rollback source.
if [ -n "$EXISTING_POSTGRES_CONTAINER" ]; then
  if [ "$(docker inspect --format '{{.State.Running}}' "$EXISTING_POSTGRES_CONTAINER")" != true ]; then
    echo "Existing Postgres is not running; recover it and take a backup before upgrade." >&2
    exit 1
  fi
  verify_production_business_quiescence "before maintenance"
  if [ "$RETAINED_REDIS_TRANSITION" = true ]; then
    BUILD72_REDIS_BASELINE="$UPGRADE_SNAPSHOT/build72-retained-redis.json"
    BUILD72_STORAGE_BASELINE="$UPGRADE_SNAPSHOT/build72-running.json"
    "${candidate_compose[@]}" --env-file "$ENV_CANDIDATE" config --format json | build72_runtime connections
    build72_runtime running --caddy-config "$PRIOR_SOURCE_ROOT/infra/caddy/Caddyfile" > "$BUILD72_STORAGE_BASELINE"
    BUILD72_STORAGE_BASELINE_SHA256=$(sha256sum "$BUILD72_STORAGE_BASELINE" | awk '{print $1}')
    python3 -c 'import json,sys; print(json.dumps(json.load(sys.stdin)["retained"], sort_keys=True))' \
      < "$UPGRADE_SNAPSHOT/build72-running.json" > "$BUILD72_REDIS_BASELINE"
    chmod 600 "$BUILD72_REDIS_BASELINE"
    BUILD72_REDIS_BASELINE_SHA256=$(sha256sum "$BUILD72_REDIS_BASELINE" | awk '{print $1}')
  fi
  echo "==> Entering scheduled maintenance and draining application writers…"
  MAINTENANCE_ACTIVE=true
  "${candidate_compose[@]}" --env-file .env stop -t 30 caddy
  "${candidate_compose[@]}" --env-file .env stop -t 60 backend
  "${candidate_compose[@]}" --env-file .env stop -t 30 frontend
  # Re-read from a new database snapshot after every application writer has
  # stopped. This closes the race between the live preflight and maintenance.
  if [ "$TYPED_LEDGER_TRANSITION" = true ] && ! build66_services_are_stopped caddy backend frontend; then
    echo "$LEDGER_BUILD containment failed; quiesced writer shutdown could not be verified." >&2
    exit 1
  fi
  verify_production_business_quiescence "after writer stop"
  if [ "$RETAINED_REDIS_TRANSITION" = true ]; then
    build72_runtime stopped --baseline "$BUILD72_REDIS_BASELINE" \
      --baseline-sha256 "$BUILD72_REDIS_BASELINE_SHA256" --caddy-config "$PRIOR_SOURCE_ROOT/infra/caddy/Caddyfile" \
      > "$UPGRADE_SNAPSHOT/build72-stopped.json"
  fi
  pending_outbox_count=$(docker exec "$EXISTING_POSTGRES_CONTAINER" \
    psql -U erp -d erp -Atc \
    "SELECT COALESCE(SUM(pending_outbox_count), 0) FROM client_installations")
  if ! [[ "$pending_outbox_count" =~ ^[0-9]+$ ]]; then
    echo "Reported tablet outbox state is invalid; refusing migration." >&2
    exit 1
  fi
  if [ "$BUILD55_EXACT_TRANSITION" = true ]; then
    BUILD55_PRE_TRANSITION="$UPGRADE_SNAPSHOT/build55-transition-before.json"
    BUILD55_PRE_FLEET="$UPGRADE_SNAPSHOT/build55-fleet-before.json"
    docker exec -i "$EXISTING_POSTGRES_CONTAINER" psql -X --no-psqlrc --quiet -U erp -d erp --tuples-only --no-align \
    < "$BUILD55_TRANSITION_SQL" > "$BUILD55_PRE_TRANSITION"
    docker exec -i "$EXISTING_POSTGRES_CONTAINER" psql -X --no-psqlrc --quiet -U erp -d erp --tuples-only --no-align \
    < "$BUILD45_PENDING_STATE_SQL" > "$BUILD55_PRE_FLEET"
    chmod 600 "$BUILD55_PRE_TRANSITION" "$BUILD55_PRE_FLEET"
    capture_build55_candidate_runtime stopped
    python3 - "$PRIOR_REVISION" "$CURRENT_REVISION" "$PRIOR_SOURCE_ARCHIVE_SHA256" \
      "$CANDIDATE_SOURCE_ARCHIVE_SHA256" "$SOURCE_MANIFEST_DIGEST" "$BUILD55_CANDIDATE_IMAGES" \
      "$CANDIDATE_BUILD_ROOT" <<'PYIDENTITY' > "$UPGRADE_SNAPSHOT/build55-identity.json"
import hashlib,json,pathlib,sys
prior,revision,archive,candidate_archive,manifest,images=sys.argv[1:7]
# Backend manifest covers the exact archive used by the existing image attestor.
root=pathlib.Path(sys.argv[7])
manifest_rows=[]
for path in sorted((root/"backend").rglob("*"), key=lambda path: path.relative_to(root/"backend").as_posix()):
 if path.is_file(): manifest_rows.append(hashlib.sha256(path.read_bytes()).hexdigest()+"\t"+path.relative_to(root/"backend").as_posix()+"\n")
candidate_manifest=hashlib.sha256("".join(manifest_rows).encode()).hexdigest()
attestation=json.load(open(images))
print(json.dumps({"prior_revision":prior,"prior_version":"3.1.46","prior_database_head":"0091",
 "candidate_revision":revision,"candidate_version":"3.1.58","candidate_database_head":"0094",
 "prior_source_archive_sha256":archive,"candidate_source_archive_sha256":candidate_archive,
 "prior_backend_manifest_sha256":manifest,
 "candidate_backend_manifest_sha256":candidate_manifest,
 "prior_images":{'backend': 'sha256:936db8ea9033b5eebe049a89f536c5dbe924be6cf308425fc5c1e1c40925ea74', 'caddy': 'sha256:00e645ae268a194c01682ca1704ea4719dd7add48301bcc90fe9daeff2caba20', 'frontend': 'sha256:e96276203ef3d429a5b276735f5e19344385c192b82cdb67ead0dd2a755762d8', 'postgres': 'sha256:1cda7bf6d3a9aa1f6f6d80be010bc6f04673057a2b608b7a46e0d0fa9dc07b9a', 'redis': 'sha256:dbcb980813ceb17ff0eddac4a31ce9c9ff7f5f5b5433a3f8e71be444abcc8401'},
 "candidate_images":{service:row["image_id"] for service,row in attestation["services"].items()}},sort_keys=True))
PYIDENTITY
    chmod 600 "$BUILD55_CANDIDATE_IMAGES" "$BUILD55_IMAGE_INSPECT" "$UPGRADE_SNAPSHOT/build55-image-inspect-array.json" \
    "$UPGRADE_SNAPSHOT/build55-candidate-compose.json" "$UPGRADE_SNAPSHOT/build55-identity.json"
    BUILD55_PRE_VERIFICATION=$(python3 "$BUILD55_VERIFIER" pre --pre-transition-state "$BUILD55_PRE_TRANSITION" --pre-fleet-state "$BUILD55_PRE_FLEET" \
      --runtime-journal "$BUILD55_RUNTIME_JOURNAL" --prior-source-root "$PRIOR_SOURCE_ROOT" \
      --candidate-source-root "$CANDIDATE_BUILD_ROOT" --identity "$UPGRADE_SNAPSHOT/build55-identity.json" \
      --prior-env "$UPGRADE_SNAPSHOT/.env" --live-env "$REPO_DIR/.env" --candidate-env "$ENV_CANDIDATE" \
      --candidate-image-inspect "$BUILD55_IMAGE_INSPECT" --candidate-compose-config "$UPGRADE_SNAPSHOT/build55-candidate-compose.json")
    printf '%s\n' "$BUILD55_PRE_VERIFICATION" > "$UPGRADE_SNAPSHOT/build55-pre-verification.json"
    BUILD55_PRE_TRANSITION_SHA256=$(python3 -c 'import json,sys; print(json.load(sys.stdin)["pre_transition_sha256"])' <<< "$BUILD55_PRE_VERIFICATION")
    BUILD55_PRE_FLEET_SHA256=$(python3 -c 'import json,sys; print(json.load(sys.stdin)["pre_fleet_sha256"])' <<< "$BUILD55_PRE_VERIFICATION")
    printf '%s  %s\n%s  %s\n' "$BUILD55_PRE_TRANSITION_SHA256" "$BUILD55_PRE_TRANSITION" \
      "$BUILD55_PRE_FLEET_SHA256" "$BUILD55_PRE_FLEET" > "$UPGRADE_SNAPSHOT/build55-baseline.sha256"
    chmod 400 "$UPGRADE_SNAPSHOT/build55-baseline.sha256"
    BUILD55_BASELINE_MANIFEST_SHA256=$(sha256sum "$UPGRADE_SNAPSHOT/build55-baseline.sha256" | awk '{print $1}')
    sha256sum -c "$UPGRADE_SNAPSHOT/build55-baseline.sha256" >/dev/null
  elif [ "$TYPED_LEDGER_TRANSITION" = true ]; then
    BUILD66_PRE_STATE="$UPGRADE_SNAPSHOT/build66-transition-before.json"
    LEDGER_PRE_PROJECTION="$UPGRADE_SNAPSHOT/build66-shifts-before.json"
    capture_build66_state "$EXISTING_POSTGRES_CONTAINER" erp "$BUILD55_TRANSITION_SQL" "$BUILD66_PRE_STATE"
    if [ "$RETAINED_REDIS_TRANSITION" = true ]; then
      python3 -c 'import json,sys; print(json.dumps(json.load(sys.stdin)["current"]["fleet"], sort_keys=True))' \
        < "$UPGRADE_SNAPSHOT/build72-stopped.json" > "$LEDGER_PRE_PROJECTION"
    else
      capture_build66_state "$EXISTING_POSTGRES_CONTAINER" erp "$LEDGER_PROJECTION_SQL" "$LEDGER_PRE_PROJECTION"
    fi
    verify_ledger_transition pre "$BUILD66_PRE_STATE" "$LEDGER_PRE_PROJECTION"
    (umask 077; sha256sum "$BUILD66_PRE_STATE" "$LEDGER_PRE_PROJECTION" > "$UPGRADE_SNAPSHOT/build66-baseline.sha256")
    if [ "$RETAINED_REDIS_TRANSITION" = true ]; then
      sha256sum "$BUILD72_REDIS_BASELINE" "$UPGRADE_SNAPSHOT/build72-running.json" "$UPGRADE_SNAPSHOT/build72-stopped.json" \
        >> "$UPGRADE_SNAPSHOT/build66-baseline.sha256"
    fi
    chmod 400 "$BUILD66_PRE_STATE" "$LEDGER_PRE_PROJECTION" "$UPGRADE_SNAPSHOT/build66-baseline.sha256"
    BUILD66_BASELINE_MANIFEST_SHA256=$(sha256sum "$UPGRADE_SNAPSHOT/build66-baseline.sha256" | awk '{print $1}')
  else
  if [ "$PRIOR_DB_HEAD" = 0091 ]; then
    BUILD51_CURRENT_BASELINE="$UPGRADE_SNAPSHOT/build51-current-history-before.json"
    (umask 077; docker exec -i -e "PGOPTIONS=-c dcompany.build51_fresh_lineage=true" \
      "$EXISTING_POSTGRES_CONTAINER" psql -X --no-psqlrc --quiet -U erp -d erp --tuples-only --no-align \
      < "$BUILD51_POST_MIGRATION_SQL" > "$BUILD51_CURRENT_BASELINE")
    chmod 600 "$BUILD51_CURRENT_BASELINE"
    BUILD51_CURRENT_CUTOFF=$(python3 "$BUILD51_POST_MIGRATION_VERIFIER" --current-state \
      --raw-historical-state "$BUILD51_CURRENT_BASELINE" --show-preserve-cutoff)
    (cd "$UPGRADE_SNAPSHOT" && sha256sum build51-current-history-before.json) \
      > "$BUILD51_CURRENT_BASELINE.sha256"
    chmod 600 "$BUILD51_CURRENT_BASELINE.sha256"
  fi
  if [ -e "$BUILD51_FRESH_ORIGIN" ] || [ -L "$BUILD51_FRESH_ORIGIN" ]; then
    if [ "$PRIOR_DB_HEAD" != 0091 ] || [ "$pending_outbox_count" -ne 0 ]; then
      echo "Fresh lineage requires exact0091 with zero pending work; no compatibility exception applies." >&2
      exit 1
    fi
    BUILD51_ORIGIN_CUTOFF=$(python3 "$BUILD51_POST_MIGRATION_VERIFIER" \
      --fresh-origin "$BUILD51_FRESH_ORIGIN" --project "$DEPLOY_PROJECT_NAME" --show-origin-cutoff)
    BUILD51_FRESH_BASELINE="$UPGRADE_SNAPSHOT/build51-fresh-history-before.json"
    (umask 077; docker exec -i \
      -e "PGOPTIONS=-c dcompany.build51_fresh_lineage=true -c dcompany.build51_origin_cutoff=$BUILD51_ORIGIN_CUTOFF" \
      "$EXISTING_POSTGRES_CONTAINER" psql -X --no-psqlrc --quiet -U erp -d erp --tuples-only --no-align \
        < "$BUILD51_POST_MIGRATION_SQL" > "$BUILD51_FRESH_BASELINE")
    chmod 600 "$BUILD51_FRESH_BASELINE"
    BUILD51_PRESERVE_CUTOFF=$(python3 "$BUILD51_POST_MIGRATION_VERIFIER" \
      --fresh-origin "$BUILD51_FRESH_ORIGIN" --project "$DEPLOY_PROJECT_NAME" \
      --raw-historical-state "$BUILD51_FRESH_BASELINE" --show-preserve-cutoff)
  fi
  if [ "$pending_outbox_count" -ne 0 ]; then
    # The one stale counter may survive forever as preserved historical
    # evidence. An already-cleaned database is accepted only when a read-only
    # query proves the exact retained row and key hashes, the single durable
    # cleanup receipt, all 13 replay fences and the continued absence of every
    # reviewed deleted row. Any changed, duplicate or partial receipt fails
    # closed and cannot be mistaken for the one-time pre-cleanup bridge.
    historical_state_sql="$POST_CLEANUP_STATE_SQL"
    case "$PRIOR_DB_HEAD" in
      0091) historical_state_sql="$BUILD51_POST_MIGRATION_SQL" ;;
      0089|0078|0079|0082|0085|0086|0087|0088) ;;
      0073)
        # Only the separately preserved exact Code30.2 precursor may use this.
        if [ "$CANDIDATE_APP_VERSION" != 3.1.29 ]; then
          echo "Unaccepted historical reader schema." >&2; exit 1
        fi ;;
      *)
        echo "Unknown or unreleased schema cannot establish the historical bridge." >&2
        exit 1 ;;
    esac
    post_cleanup_state_json=$(docker exec -i "$EXISTING_POSTGRES_CONTAINER" \
      psql -X --no-psqlrc --quiet -U erp -d erp --tuples-only --no-align \
      < "$historical_state_sql")
    # Preserve the complete, unmodified query result even when compatibility
    # is refused. The scoped proof below never overwrites this private evidence.
    RAW_PENDING_STATE="$UPGRADE_SNAPSHOT/tablet-pending-raw.json"
    (umask 077; printf '%s\n' "$post_cleanup_state_json" > "$RAW_PENDING_STATE")
    chmod 600 "$RAW_PENDING_STATE"
    historical_proof_passed=false
    case "$PRIOR_DB_HEAD" in
      0091)
        if python3 "$BUILD51_POST_MIGRATION_VERIFIER" --raw-historical-state "$RAW_PENDING_STATE" \
             > "$UPGRADE_SNAPSHOT/build51-retry-history-verification.json"; then
          historical_proof_passed=true
        fi ;;
      0089)
        if python3 "$BUILD51_POST_MIGRATION_VERIFIER" --pre-migration-0089 \
             --raw-historical-state "$RAW_PENDING_STATE" \
             > "$UPGRADE_SNAPSHOT/build51-prior0089-history-verification.json"; then
          historical_proof_passed=true
        fi ;;
      *)
        if printf '%s\n' "$post_cleanup_state_json" \
             | python3 "$POST_CLEANUP_STATE_VERIFIER" --quiet; then
          historical_proof_passed=true
        fi ;;
    esac
    if [ "$historical_proof_passed" = true ]; then
      CODE30_2_POST_CLEANUP_STALE_OUTBOX_ACCEPTED=true
      echo "==> Verified completed Code30.2 cleanup and retained historical outbox evidence."
    elif [ "$CANDIDATE_APP_VERSION" = 3.1.36 ] && \
         [ "$PRIOR_REVISION" = 099daa28ea5b9cb3c4b167a66c82302896ad4acc ]; then
      # This is a source-verified server compatibility proof, never permission
      # to clear tablet queues or classify other installation counters as stale.
      PENDING_COMPATIBILITY_REPORT="$UPGRADE_SNAPSHOT/build44-pending-compatibility.json"
      PRIOR_RUNTIME_ENV="$UPGRADE_SNAPSHOT/build41-backend-environment.json"
      CANDIDATE_IMAGE_ENV="$UPGRADE_SNAPSHOT/build44-backend-image-environment.json"
      CANDIDATE_COMPOSE_CONFIG="$UPGRADE_SNAPSHOT/build44-compose-config.json"
      CANDIDATE_BACKEND_IMAGE_ID=$(python3 -c \
        'import json,sys; print(json.loads(sys.argv[1])["services"]["backend"]["image_id"])' \
        "$CANDIDATE_IMAGE_ATTESTATION")
      if ! [[ "$CANDIDATE_BACKEND_IMAGE_ID" =~ ^sha256:[0-9a-f]{64}$ ]] || \
         [ "$(docker image inspect --format '{{.Id}}' \
           "d-company-erp-backend:$CURRENT_REVISION")" != "$CANDIDATE_BACKEND_IMAGE_ID" ]; then
        echo "Candidate backend image no longer matches scanned identity." >&2
        exit 1
      fi
      # The pinned Compose has no env_file. This exact render uses the same
      # shell and immutable project/config as startup; only the env-file path
      # changes when these candidate bytes are atomically promoted to .env.
      (umask 077
       docker inspect \
         --format '{"image_id":{{json .Image}},"environment":{{json .Config.Env}}}' \
         "$EXISTING_BACKEND_CONTAINER" > "$PRIOR_RUNTIME_ENV"
       docker image inspect \
         --format '{"image_id":{{json .Id}},"environment":{{json .Config.Env}}}' \
         "$CANDIDATE_BACKEND_IMAGE_ID" > "$CANDIDATE_IMAGE_ENV"
       "${candidate_compose[@]}" --env-file "$ENV_CANDIDATE" config --format json \
         > "$CANDIDATE_COMPOSE_CONFIG")
      chmod 600 "$PRIOR_RUNTIME_ENV" "$CANDIDATE_IMAGE_ENV" "$CANDIDATE_COMPOSE_CONFIG"
      if ! (umask 077; python3 "$BUILD42_PENDING_COMPATIBILITY_VERIFIER" \
        --prior-source-root "$PRIOR_SOURCE_ROOT" \
        --candidate-source-root "$CANDIDATE_BUILD_ROOT" \
        --prior-revision "$PRIOR_REVISION" --prior-version "$PRIOR_APP_VERSION" \
        --prior-db-head "$PRIOR_DB_HEAD" --candidate-revision "$CURRENT_REVISION" \
        --candidate-version "$CANDIDATE_APP_VERSION" --prior-image-id "$PRIOR_BACKEND_IMAGE" \
        --candidate-image-id "$CANDIDATE_BACKEND_IMAGE_ID" \
        --prior-backend-manifest-sha256 "$SOURCE_MANIFEST_DIGEST" \
        --prior-env "$UPGRADE_SNAPSHOT/.env" --live-env "$REPO_DIR/.env" \
        --candidate-env "$ENV_CANDIDATE" --raw-state "$RAW_PENDING_STATE" \
        --prior-runtime-env "$PRIOR_RUNTIME_ENV" --candidate-image-env "$CANDIDATE_IMAGE_ENV" \
        --candidate-compose-config "$CANDIDATE_COMPOSE_CONFIG" \
        --expected-pending "$pending_outbox_count" > "$PENDING_COMPATIBILITY_REPORT"); then
        echo "Build43 compatibility proof failed; reported tablet queues remain unresolved." >&2
        exit 1
      fi
      chmod 600 "$PENDING_COMPATIBILITY_REPORT"
      BUILD42_PENDING_CARRIED_UNRESOLVED=true
      echo "==> Exact build41-to-build44 server compatibility verified; reported tablet pending count $pending_outbox_count is carried UNRESOLVED."
    elif { [ "$CANDIDATE_APP_VERSION" = 3.1.44 ] || \
           [ "$CANDIDATE_APP_VERSION" = 3.1.45 ] || \
           [ "$CANDIDATE_APP_VERSION" = 3.1.46 ]; } && \
         [ "$PRIOR_APP_VERSION" = 3.1.42 ] && \
         [ "$PRIOR_REVISION" = 29e32b440ab8dc162b6c8f5d40f8283fad53ce04 ] && \
         [ "$PRIOR_DB_HEAD" = 0089 ]; then
      # One exact server transition carries the independently reviewed 13-row,
      # 2/2 fleet. Queue bodies remain opaque and unresolved. The raw 0089
      # evidence is never normalized to the historical helper's one-row scope.
      if [ "$CANDIDATE_APP_VERSION" = 3.1.44 ]; then
        EXACT_BUILD50_SUCCESSOR=Build52
        EXACT_BUILD50_VERIFIER="$BUILD52_PENDING_COMPATIBILITY_VERIFIER"
      elif [ "$CANDIDATE_APP_VERSION" = 3.1.45 ]; then
        EXACT_BUILD50_SUCCESSOR=Build53
        EXACT_BUILD50_VERIFIER="$BUILD53_PENDING_COMPATIBILITY_VERIFIER"
      else
        EXACT_BUILD50_SUCCESSOR=Build54
        EXACT_BUILD50_VERIFIER="$BUILD54_PENDING_COMPATIBILITY_VERIFIER"
      fi
      exact_build50_slug=$(printf '%s' "$EXACT_BUILD50_SUCCESSOR" | tr '[:upper:]' '[:lower:]')
      BUILD52_PRE_HISTORY="$RAW_PENDING_STATE"
      BUILD52_PRE_FLEET="$UPGRADE_SNAPSHOT/$exact_build50_slug-pending-fleet-before.json"
      BUILD52_PRE_TRANSITION="$UPGRADE_SNAPSHOT/$exact_build50_slug-transition-before.json"
      PENDING_COMPATIBILITY_REPORT="$UPGRADE_SNAPSHOT/$exact_build50_slug-pending-compatibility.json"
      PRIOR_RUNTIME_ENV="$UPGRADE_SNAPSHOT/build50-backend-environment.json"
      CANDIDATE_IMAGE_ENV="$UPGRADE_SNAPSHOT/$exact_build50_slug-backend-image-environment.json"
      CANDIDATE_COMPOSE_CONFIG="$UPGRADE_SNAPSHOT/$exact_build50_slug-compose-config.json"
      CANDIDATE_BACKEND_MANIFEST="$UPGRADE_SNAPSHOT/$exact_build50_slug-backend-source.sha256"
      for evidence_path in "$BUILD52_PRE_FLEET" "$BUILD52_PRE_TRANSITION" \
          "$PENDING_COMPATIBILITY_REPORT" "$PRIOR_RUNTIME_ENV" \
          "$CANDIDATE_IMAGE_ENV" "$CANDIDATE_COMPOSE_CONFIG" \
          "$CANDIDATE_BACKEND_MANIFEST"; do
        if [ -e "$evidence_path" ] || [ -L "$evidence_path" ]; then
          echo "Refusing to overwrite existing $EXACT_BUILD50_SUCCESSOR transition evidence." >&2
          exit 1
        fi
      done
      (umask 077
       docker exec -i "$EXISTING_POSTGRES_CONTAINER" \
         psql -X --no-psqlrc --quiet -U erp -d erp --tuples-only --no-align \
         < "$BUILD45_PENDING_STATE_SQL" > "$BUILD52_PRE_FLEET"
       docker exec -i "$EXISTING_POSTGRES_CONTAINER" \
         psql -X --no-psqlrc --quiet -U erp -d erp --tuples-only --no-align \
         < "$BUILD52_TRANSITION_STATE_SQL" > "$BUILD52_PRE_TRANSITION")
      chmod 600 "$BUILD52_PRE_FLEET" "$BUILD52_PRE_TRANSITION"

      CANDIDATE_BACKEND_IMAGE_ID=$(python3 -c \
        'import json,sys; print(json.loads(sys.argv[1])["services"]["backend"]["image_id"])' \
        "$CANDIDATE_IMAGE_ATTESTATION")
      if ! [[ "$CANDIDATE_BACKEND_IMAGE_ID" =~ ^sha256:[0-9a-f]{64}$ ]] || \
         [ "$(docker image inspect --format '{{.Id}}' \
           "d-company-erp-backend:$CURRENT_REVISION")" != "$CANDIDATE_BACKEND_IMAGE_ID" ]; then
        echo "Candidate backend image no longer matches scanned identity." >&2
        exit 1
      fi
      if [ "$(docker image inspect --format '{{json .Config.Entrypoint}}' \
          "$CANDIDATE_BACKEND_IMAGE_ID")" != '["/entrypoint.sh"]' ] || \
         ! docker run --rm --entrypoint python "$CANDIDATE_BACKEND_IMAGE_ID" \
           -c 'import alembic,sys; assert sys.executable == "/usr/local/bin/python"'; then
        echo "Candidate backend has no attested literal Python migration runtime." >&2
        exit 1
      fi
      EXACT_BUILD50_MIGRATION_RUNTIME_VERIFIED=true
      if [ "$EXACT_BUILD50_SUCCESSOR" = Build52 ]; then
        BUILD52_MIGRATION_RUNTIME_VERIFIED=true
      elif [ "$EXACT_BUILD50_SUCCESSOR" = Build53 ]; then
        BUILD53_MIGRATION_RUNTIME_VERIFIED=true
      else
        BUILD54_MIGRATION_RUNTIME_VERIFIED=true
      fi
      while IFS= read -r relative_path; do
        source_hash=$(sha256sum "$CANDIDATE_BUILD_ROOT/backend/$relative_path" \
          | awk '{print $1}')
        printf '%s\t%s\n' "$source_hash" "$relative_path" \
          >> "$CANDIDATE_BACKEND_MANIFEST"
      done < <(find "$CANDIDATE_BUILD_ROOT/backend" -type f -printf '%P\n' \
        | LC_ALL=C sort)
      chmod 600 "$CANDIDATE_BACKEND_MANIFEST"
      CANDIDATE_BACKEND_MANIFEST_SHA256=$(sha256sum "$CANDIDATE_BACKEND_MANIFEST" \
        | awk '{print $1}')
      (umask 077
       docker inspect \
         --format '{"image_id":{{json .Image}},"environment":{{json .Config.Env}}}' \
         "$EXISTING_BACKEND_CONTAINER" > "$PRIOR_RUNTIME_ENV"
       docker image inspect \
         --format '{"image_id":{{json .Id}},"environment":{{json .Config.Env}}}' \
         "$CANDIDATE_BACKEND_IMAGE_ID" > "$CANDIDATE_IMAGE_ENV"
       "${candidate_compose[@]}" --env-file "$ENV_CANDIDATE" config --format json \
         > "$CANDIDATE_COMPOSE_CONFIG")
      chmod 600 "$PRIOR_RUNTIME_ENV" "$CANDIDATE_IMAGE_ENV" \
        "$CANDIDATE_COMPOSE_CONFIG"
      if ! (umask 077; python3 "$EXACT_BUILD50_VERIFIER" pre \
        --prior-source-root "$PRIOR_SOURCE_ROOT" \
        --candidate-source-root "$CANDIDATE_BUILD_ROOT" \
        --prior-revision "$PRIOR_REVISION" --prior-version "$PRIOR_APP_VERSION" \
        --prior-db-head "$PRIOR_DB_HEAD" --candidate-revision "$CURRENT_REVISION" \
        --candidate-version "$CANDIDATE_APP_VERSION" --candidate-db-head 0091 \
        --prior-image-id "$PRIOR_BACKEND_IMAGE" \
        --candidate-image-id "$CANDIDATE_BACKEND_IMAGE_ID" \
        --prior-backend-manifest-sha256 "$SOURCE_MANIFEST_DIGEST" \
        --candidate-backend-manifest-sha256 "$CANDIDATE_BACKEND_MANIFEST_SHA256" \
        --prior-source-archive-sha256 "$PRIOR_SOURCE_ARCHIVE_SHA256" \
        --candidate-source-archive-sha256 "$CANDIDATE_SOURCE_ARCHIVE_SHA256" \
        --prior-env "$UPGRADE_SNAPSHOT/.env" --live-env "$REPO_DIR/.env" \
        --candidate-env "$ENV_CANDIDATE" \
        --raw-historical-state "$BUILD52_PRE_HISTORY" \
        --raw-fleet-state "$BUILD52_PRE_FLEET" \
        --raw-transition-state "$BUILD52_PRE_TRANSITION" \
        --prior-runtime-env "$PRIOR_RUNTIME_ENV" \
        --candidate-image-env "$CANDIDATE_IMAGE_ENV" \
        --candidate-compose-config "$CANDIDATE_COMPOSE_CONFIG" \
        > "$PENDING_COMPATIBILITY_REPORT"); then
        echo "$EXACT_BUILD50_SUCCESSOR compatibility proof failed; both tablet counters remain unresolved." >&2
        exit 1
      fi
      chmod 600 "$PENDING_COMPATIBILITY_REPORT"
      BUILD50_TO_SUCCESSOR_PENDING_PRESERVED=true
      if [ "$EXACT_BUILD50_SUCCESSOR" = Build52 ]; then
        BUILD52_PENDING_CARRIED_UNRESOLVED=true
      elif [ "$EXACT_BUILD50_SUCCESSOR" = Build53 ]; then
        BUILD53_PENDING_CARRIED_UNRESOLVED=true
      else
        BUILD54_PENDING_CARRIED_UNRESOLVED=true
      fi
      echo "==> Exact deployed-build50-to-$exact_build50_slug server transition verified; both tablet counters remain UNRESOLVED."
    elif [ "$CANDIDATE_APP_VERSION" = 3.1.42 ] && \
         [ "$PRIOR_APP_VERSION" = 3.1.41 ] && \
         [ "$PRIOR_REVISION" = a834b63d32c45513ab5c8fd9d4de417acc0a96c6 ] && \
         [ "$PRIOR_DB_HEAD" = 0088 ]; then
      # Preserve both reported counters through this exact server transition.
      # Room 55 remains unchanged; 0089 only widens bounded client telemetry
      # admission. Both tablet queues remain opaque.
      # This path does not inspect either tablet queue or retire an installation.
      # It is bound to the exact immutable build49 source and current fleet.
      fleet_state_json=$(docker exec -i "$EXISTING_POSTGRES_CONTAINER" \
        psql -X --no-psqlrc --quiet -U erp -d erp --tuples-only --no-align \
        < "$BUILD45_PENDING_STATE_SQL")
      RAW_BUILD50_FLEET_STATE="$UPGRADE_SNAPSHOT/build50-pending-fleet-raw.json"
      (umask 077; printf '%s\n' "$fleet_state_json" > "$RAW_BUILD50_FLEET_STATE")
      chmod 600 "$RAW_BUILD50_FLEET_STATE"

      PENDING_COMPATIBILITY_REPORT="$UPGRADE_SNAPSHOT/build50-pending-compatibility.json"
      PRIOR_RUNTIME_ENV="$UPGRADE_SNAPSHOT/build49-backend-environment.json"
      CANDIDATE_IMAGE_ENV="$UPGRADE_SNAPSHOT/build50-backend-image-environment.json"
      CANDIDATE_COMPOSE_CONFIG="$UPGRADE_SNAPSHOT/build50-compose-config.json"
      CANDIDATE_BACKEND_MANIFEST="$UPGRADE_SNAPSHOT/build50-backend-source.sha256"
      CANDIDATE_BACKEND_IMAGE_ID=$(python3 -c \
        'import json,sys; print(json.loads(sys.argv[1])["services"]["backend"]["image_id"])' \
        "$CANDIDATE_IMAGE_ATTESTATION")
      if ! [[ "$CANDIDATE_BACKEND_IMAGE_ID" =~ ^sha256:[0-9a-f]{64}$ ]] || \
         [ "$(docker image inspect --format '{{.Id}}' \
           "d-company-erp-backend:$CURRENT_REVISION")" != "$CANDIDATE_BACKEND_IMAGE_ID" ]; then
        echo "Candidate backend image no longer matches scanned identity." >&2
        exit 1
      fi
      while IFS= read -r relative_path; do
        source_hash=$(sha256sum "$CANDIDATE_BUILD_ROOT/backend/$relative_path" \
          | awk '{print $1}')
        printf '%s\t%s\n' "$source_hash" "$relative_path" \
          >> "$CANDIDATE_BACKEND_MANIFEST"
      done < <(find "$CANDIDATE_BUILD_ROOT/backend" -type f -printf '%P\n' \
        | LC_ALL=C sort)
      chmod 600 "$CANDIDATE_BACKEND_MANIFEST"
      CANDIDATE_BACKEND_MANIFEST_SHA256=$(sha256sum "$CANDIDATE_BACKEND_MANIFEST" \
        | awk '{print $1}')
      (umask 077
       docker inspect \
         --format '{"image_id":{{json .Image}},"environment":{{json .Config.Env}}}' \
         "$EXISTING_BACKEND_CONTAINER" > "$PRIOR_RUNTIME_ENV"
       docker image inspect \
         --format '{"image_id":{{json .Id}},"environment":{{json .Config.Env}}}' \
         "$CANDIDATE_BACKEND_IMAGE_ID" > "$CANDIDATE_IMAGE_ENV"
       "${candidate_compose[@]}" --env-file "$ENV_CANDIDATE" config --format json \
         > "$CANDIDATE_COMPOSE_CONFIG")
      chmod 600 "$PRIOR_RUNTIME_ENV" "$CANDIDATE_IMAGE_ENV" "$CANDIDATE_COMPOSE_CONFIG"
      if ! (umask 077; python3 "$BUILD50_PENDING_COMPATIBILITY_VERIFIER" \
        --prior-source-root "$PRIOR_SOURCE_ROOT" \
        --candidate-source-root "$CANDIDATE_BUILD_ROOT" \
        --prior-revision "$PRIOR_REVISION" --prior-version "$PRIOR_APP_VERSION" \
        --prior-db-head "$PRIOR_DB_HEAD" --candidate-revision "$CURRENT_REVISION" \
        --candidate-version "$CANDIDATE_APP_VERSION" --candidate-db-head 0089 \
        --prior-image-id "$PRIOR_BACKEND_IMAGE" \
        --candidate-image-id "$CANDIDATE_BACKEND_IMAGE_ID" \
        --prior-backend-manifest-sha256 "$SOURCE_MANIFEST_DIGEST" \
        --candidate-backend-manifest-sha256 "$CANDIDATE_BACKEND_MANIFEST_SHA256" \
        --prior-source-archive-sha256 "$PRIOR_SOURCE_ARCHIVE_SHA256" \
        --candidate-source-archive-sha256 "$CANDIDATE_SOURCE_ARCHIVE_SHA256" \
        --prior-env "$UPGRADE_SNAPSHOT/.env" --live-env "$REPO_DIR/.env" \
        --candidate-env "$ENV_CANDIDATE" \
        --raw-historical-state "$RAW_PENDING_STATE" \
        --raw-fleet-state "$RAW_BUILD50_FLEET_STATE" \
        --prior-runtime-env "$PRIOR_RUNTIME_ENV" \
        --candidate-image-env "$CANDIDATE_IMAGE_ENV" \
        --candidate-compose-config "$CANDIDATE_COMPOSE_CONFIG" \
        > "$PENDING_COMPATIBILITY_REPORT"); then
        echo "Build50 compatibility proof failed; both tablet counters remain unresolved." >&2
        exit 1
      fi
      chmod 600 "$PENDING_COMPATIBILITY_REPORT"
      BUILD50_PENDING_CARRIED_UNRESOLVED=true
      echo "==> Exact build49-to-build50 server compatibility verified; both reported tablet pending counters are carried UNRESOLVED."
    elif [ "$CANDIDATE_APP_VERSION" = 3.1.41 ] && \
         [ "$PRIOR_APP_VERSION" = 3.1.40 ] && \
         [ "$PRIOR_REVISION" = 4058fb29e70789a9bb3fa62b2d580330b25db8a3 ] && \
         [ "$PRIOR_DB_HEAD" = 0088 ]; then
      # Preserve both reported counters through this exact server transition.
      # Room-55/0088 business contracts are unchanged; both queues remain opaque.
      # This path does not inspect either tablet queue or retire an installation.
      # It is bound to the exact immutable build48 source and current fleet.
      fleet_state_json=$(docker exec -i "$EXISTING_POSTGRES_CONTAINER" \
        psql -X --no-psqlrc --quiet -U erp -d erp --tuples-only --no-align \
        < "$BUILD45_PENDING_STATE_SQL")
      RAW_BUILD49_FLEET_STATE="$UPGRADE_SNAPSHOT/build49-pending-fleet-raw.json"
      (umask 077; printf '%s\n' "$fleet_state_json" > "$RAW_BUILD49_FLEET_STATE")
      chmod 600 "$RAW_BUILD49_FLEET_STATE"

      PENDING_COMPATIBILITY_REPORT="$UPGRADE_SNAPSHOT/build49-pending-compatibility.json"
      PRIOR_RUNTIME_ENV="$UPGRADE_SNAPSHOT/build48-backend-environment.json"
      CANDIDATE_IMAGE_ENV="$UPGRADE_SNAPSHOT/build49-backend-image-environment.json"
      CANDIDATE_COMPOSE_CONFIG="$UPGRADE_SNAPSHOT/build49-compose-config.json"
      CANDIDATE_BACKEND_MANIFEST="$UPGRADE_SNAPSHOT/build49-backend-source.sha256"
      CANDIDATE_BACKEND_IMAGE_ID=$(python3 -c \
        'import json,sys; print(json.loads(sys.argv[1])["services"]["backend"]["image_id"])' \
        "$CANDIDATE_IMAGE_ATTESTATION")
      if ! [[ "$CANDIDATE_BACKEND_IMAGE_ID" =~ ^sha256:[0-9a-f]{64}$ ]] || \
         [ "$(docker image inspect --format '{{.Id}}' \
           "d-company-erp-backend:$CURRENT_REVISION")" != "$CANDIDATE_BACKEND_IMAGE_ID" ]; then
        echo "Candidate backend image no longer matches scanned identity." >&2
        exit 1
      fi
      while IFS= read -r relative_path; do
        source_hash=$(sha256sum "$CANDIDATE_BUILD_ROOT/backend/$relative_path" \
          | awk '{print $1}')
        printf '%s\t%s\n' "$source_hash" "$relative_path" \
          >> "$CANDIDATE_BACKEND_MANIFEST"
      done < <(find "$CANDIDATE_BUILD_ROOT/backend" -type f -printf '%P\n' \
        | LC_ALL=C sort)
      chmod 600 "$CANDIDATE_BACKEND_MANIFEST"
      CANDIDATE_BACKEND_MANIFEST_SHA256=$(sha256sum "$CANDIDATE_BACKEND_MANIFEST" \
        | awk '{print $1}')
      (umask 077
       docker inspect \
         --format '{"image_id":{{json .Image}},"environment":{{json .Config.Env}}}' \
         "$EXISTING_BACKEND_CONTAINER" > "$PRIOR_RUNTIME_ENV"
       docker image inspect \
         --format '{"image_id":{{json .Id}},"environment":{{json .Config.Env}}}' \
         "$CANDIDATE_BACKEND_IMAGE_ID" > "$CANDIDATE_IMAGE_ENV"
       "${candidate_compose[@]}" --env-file "$ENV_CANDIDATE" config --format json \
         > "$CANDIDATE_COMPOSE_CONFIG")
      chmod 600 "$PRIOR_RUNTIME_ENV" "$CANDIDATE_IMAGE_ENV" "$CANDIDATE_COMPOSE_CONFIG"
      if ! (umask 077; python3 "$BUILD49_PENDING_COMPATIBILITY_VERIFIER" \
        --prior-source-root "$PRIOR_SOURCE_ROOT" \
        --candidate-source-root "$CANDIDATE_BUILD_ROOT" \
        --prior-revision "$PRIOR_REVISION" --prior-version "$PRIOR_APP_VERSION" \
        --prior-db-head "$PRIOR_DB_HEAD" --candidate-revision "$CURRENT_REVISION" \
        --candidate-version "$CANDIDATE_APP_VERSION" --candidate-db-head 0088 \
        --prior-image-id "$PRIOR_BACKEND_IMAGE" \
        --candidate-image-id "$CANDIDATE_BACKEND_IMAGE_ID" \
        --prior-backend-manifest-sha256 "$SOURCE_MANIFEST_DIGEST" \
        --candidate-backend-manifest-sha256 "$CANDIDATE_BACKEND_MANIFEST_SHA256" \
        --prior-source-archive-sha256 "$PRIOR_SOURCE_ARCHIVE_SHA256" \
        --candidate-source-archive-sha256 "$CANDIDATE_SOURCE_ARCHIVE_SHA256" \
        --prior-env "$UPGRADE_SNAPSHOT/.env" --live-env "$REPO_DIR/.env" \
        --candidate-env "$ENV_CANDIDATE" \
        --raw-historical-state "$RAW_PENDING_STATE" \
        --raw-fleet-state "$RAW_BUILD49_FLEET_STATE" \
        --prior-runtime-env "$PRIOR_RUNTIME_ENV" \
        --candidate-image-env "$CANDIDATE_IMAGE_ENV" \
        --candidate-compose-config "$CANDIDATE_COMPOSE_CONFIG" \
        > "$PENDING_COMPATIBILITY_REPORT"); then
        echo "Build49 compatibility proof failed; both tablet counters remain unresolved." >&2
        exit 1
      fi
      chmod 600 "$PENDING_COMPATIBILITY_REPORT"
      BUILD49_PENDING_CARRIED_UNRESOLVED=true
      echo "==> Exact build48-to-build49 server compatibility verified; both reported tablet pending counters are carried UNRESOLVED."
    elif [ "$CANDIDATE_APP_VERSION" = 3.1.40 ] && \
         [ "$PRIOR_APP_VERSION" = 3.1.39 ] && \
         [ "$PRIOR_REVISION" = 986584a4e24dc6ab777ab89afe4f6fec374229c6 ] && \
         [ "$PRIOR_DB_HEAD" = 0088 ]; then
      # Preserve both reported counters through this exact server transition.
      # Room-55/0088 business contracts are unchanged; both queues remain opaque.
      # This path does not inspect either tablet queue or retire an installation.
      # It is bound to the exact published build47 source, images and fleet.
      fleet_state_json=$(docker exec -i "$EXISTING_POSTGRES_CONTAINER" \
        psql -X --no-psqlrc --quiet -U erp -d erp --tuples-only --no-align \
        < "$BUILD45_PENDING_STATE_SQL")
      RAW_BUILD48_FLEET_STATE="$UPGRADE_SNAPSHOT/build48-pending-fleet-raw.json"
      (umask 077; printf '%s\n' "$fleet_state_json" > "$RAW_BUILD48_FLEET_STATE")
      chmod 600 "$RAW_BUILD48_FLEET_STATE"

      PENDING_COMPATIBILITY_REPORT="$UPGRADE_SNAPSHOT/build48-pending-compatibility.json"
      PRIOR_RUNTIME_ENV="$UPGRADE_SNAPSHOT/build47-backend-environment.json"
      CANDIDATE_IMAGE_ENV="$UPGRADE_SNAPSHOT/build48-backend-image-environment.json"
      CANDIDATE_COMPOSE_CONFIG="$UPGRADE_SNAPSHOT/build48-compose-config.json"
      CANDIDATE_BACKEND_MANIFEST="$UPGRADE_SNAPSHOT/build48-backend-source.sha256"
      CANDIDATE_BACKEND_IMAGE_ID=$(python3 -c \
        'import json,sys; print(json.loads(sys.argv[1])["services"]["backend"]["image_id"])' \
        "$CANDIDATE_IMAGE_ATTESTATION")
      if ! [[ "$CANDIDATE_BACKEND_IMAGE_ID" =~ ^sha256:[0-9a-f]{64}$ ]] || \
         [ "$(docker image inspect --format '{{.Id}}' \
           "d-company-erp-backend:$CURRENT_REVISION")" != "$CANDIDATE_BACKEND_IMAGE_ID" ]; then
        echo "Candidate backend image no longer matches scanned identity." >&2
        exit 1
      fi
      while IFS= read -r relative_path; do
        source_hash=$(sha256sum "$CANDIDATE_BUILD_ROOT/backend/$relative_path" \
          | awk '{print $1}')
        printf '%s\t%s\n' "$source_hash" "$relative_path" \
          >> "$CANDIDATE_BACKEND_MANIFEST"
      done < <(find "$CANDIDATE_BUILD_ROOT/backend" -type f -printf '%P\n' \
        | LC_ALL=C sort)
      chmod 600 "$CANDIDATE_BACKEND_MANIFEST"
      CANDIDATE_BACKEND_MANIFEST_SHA256=$(sha256sum "$CANDIDATE_BACKEND_MANIFEST" \
        | awk '{print $1}')
      (umask 077
       docker inspect \
         --format '{"image_id":{{json .Image}},"environment":{{json .Config.Env}}}' \
         "$EXISTING_BACKEND_CONTAINER" > "$PRIOR_RUNTIME_ENV"
       docker image inspect \
         --format '{"image_id":{{json .Id}},"environment":{{json .Config.Env}}}' \
         "$CANDIDATE_BACKEND_IMAGE_ID" > "$CANDIDATE_IMAGE_ENV"
       "${candidate_compose[@]}" --env-file "$ENV_CANDIDATE" config --format json \
         > "$CANDIDATE_COMPOSE_CONFIG")
      chmod 600 "$PRIOR_RUNTIME_ENV" "$CANDIDATE_IMAGE_ENV" "$CANDIDATE_COMPOSE_CONFIG"
      if ! (umask 077; python3 "$BUILD48_PENDING_COMPATIBILITY_VERIFIER" \
        --prior-source-root "$PRIOR_SOURCE_ROOT" \
        --candidate-source-root "$CANDIDATE_BUILD_ROOT" \
        --prior-revision "$PRIOR_REVISION" --prior-version "$PRIOR_APP_VERSION" \
        --prior-db-head "$PRIOR_DB_HEAD" --candidate-revision "$CURRENT_REVISION" \
        --candidate-version "$CANDIDATE_APP_VERSION" --candidate-db-head 0088 \
        --prior-image-id "$PRIOR_BACKEND_IMAGE" \
        --candidate-image-id "$CANDIDATE_BACKEND_IMAGE_ID" \
        --prior-backend-manifest-sha256 "$SOURCE_MANIFEST_DIGEST" \
        --candidate-backend-manifest-sha256 "$CANDIDATE_BACKEND_MANIFEST_SHA256" \
        --prior-source-archive-sha256 "$PRIOR_SOURCE_ARCHIVE_SHA256" \
        --candidate-source-archive-sha256 "$CANDIDATE_SOURCE_ARCHIVE_SHA256" \
        --prior-env "$UPGRADE_SNAPSHOT/.env" --live-env "$REPO_DIR/.env" \
        --candidate-env "$ENV_CANDIDATE" \
        --raw-historical-state "$RAW_PENDING_STATE" \
        --raw-fleet-state "$RAW_BUILD48_FLEET_STATE" \
        --prior-runtime-env "$PRIOR_RUNTIME_ENV" \
        --candidate-image-env "$CANDIDATE_IMAGE_ENV" \
        --candidate-compose-config "$CANDIDATE_COMPOSE_CONFIG" \
        > "$PENDING_COMPATIBILITY_REPORT"); then
        echo "Build48 compatibility proof failed; both tablet counters remain unresolved." >&2
        exit 1
      fi
      chmod 600 "$PENDING_COMPATIBILITY_REPORT"
      BUILD48_PENDING_CARRIED_UNRESOLVED=true
      echo "==> Exact build47-to-build48 server compatibility verified; both reported tablet pending counters are carried UNRESOLVED."
    elif [ "$CANDIDATE_APP_VERSION" = 3.1.39 ] && \
         [ "$PRIOR_APP_VERSION" = 3.1.37 ] && \
         [ "$PRIOR_REVISION" = ee025b5b78dff7397e16612cad80aebd1a4904d3 ] && \
         [ "$PRIOR_DB_HEAD" = 0086 ]; then
      # Preserve both reported counters through this exact server transition.
      # Production must remain on loyalty revision 0 during this proof. The
      # Room-55/0088 guest contract is source-bound and queues remain opaque. This
      # path does not inspect either tablet queue or retire an installation.
      fleet_state_json=$(docker exec -i "$EXISTING_POSTGRES_CONTAINER" \
        psql -X --no-psqlrc --quiet -U erp -d erp --tuples-only --no-align \
        < "$BUILD45_PENDING_STATE_SQL")
      RAW_BUILD47_FLEET_STATE="$UPGRADE_SNAPSHOT/build47-pending-fleet-raw.json"
      (umask 077; printf '%s\n' "$fleet_state_json" > "$RAW_BUILD47_FLEET_STATE")
      chmod 600 "$RAW_BUILD47_FLEET_STATE"

      PENDING_COMPATIBILITY_REPORT="$UPGRADE_SNAPSHOT/build47-pending-compatibility.json"
      PRIOR_RUNTIME_ENV="$UPGRADE_SNAPSHOT/build45-backend-environment.json"
      CANDIDATE_IMAGE_ENV="$UPGRADE_SNAPSHOT/build47-backend-image-environment.json"
      CANDIDATE_COMPOSE_CONFIG="$UPGRADE_SNAPSHOT/build47-compose-config.json"
      CANDIDATE_BACKEND_MANIFEST="$UPGRADE_SNAPSHOT/build47-backend-source.sha256"
      CANDIDATE_BACKEND_IMAGE_ID=$(python3 -c \
        'import json,sys; print(json.loads(sys.argv[1])["services"]["backend"]["image_id"])' \
        "$CANDIDATE_IMAGE_ATTESTATION")
      if ! [[ "$CANDIDATE_BACKEND_IMAGE_ID" =~ ^sha256:[0-9a-f]{64}$ ]] || \
         [ "$(docker image inspect --format '{{.Id}}' \
           "d-company-erp-backend:$CURRENT_REVISION")" != "$CANDIDATE_BACKEND_IMAGE_ID" ]; then
        echo "Candidate backend image no longer matches scanned identity." >&2
        exit 1
      fi
      while IFS= read -r relative_path; do
        source_hash=$(sha256sum "$CANDIDATE_BUILD_ROOT/backend/$relative_path" \
          | awk '{print $1}')
        printf '%s\t%s\n' "$source_hash" "$relative_path" \
          >> "$CANDIDATE_BACKEND_MANIFEST"
      done < <(find "$CANDIDATE_BUILD_ROOT/backend" -type f -printf '%P\n' \
        | LC_ALL=C sort)
      chmod 600 "$CANDIDATE_BACKEND_MANIFEST"
      CANDIDATE_BACKEND_MANIFEST_SHA256=$(sha256sum "$CANDIDATE_BACKEND_MANIFEST" \
        | awk '{print $1}')
      (umask 077
       docker inspect \
         --format '{"image_id":{{json .Image}},"environment":{{json .Config.Env}}}' \
         "$EXISTING_BACKEND_CONTAINER" > "$PRIOR_RUNTIME_ENV"
       docker image inspect \
         --format '{"image_id":{{json .Id}},"environment":{{json .Config.Env}}}' \
         "$CANDIDATE_BACKEND_IMAGE_ID" > "$CANDIDATE_IMAGE_ENV"
       "${candidate_compose[@]}" --env-file "$ENV_CANDIDATE" config --format json \
         > "$CANDIDATE_COMPOSE_CONFIG")
      chmod 600 "$PRIOR_RUNTIME_ENV" "$CANDIDATE_IMAGE_ENV" "$CANDIDATE_COMPOSE_CONFIG"
      if ! (umask 077; python3 "$BUILD47_PENDING_COMPATIBILITY_VERIFIER" \
        --prior-source-root "$PRIOR_SOURCE_ROOT" \
        --candidate-source-root "$CANDIDATE_BUILD_ROOT" \
        --prior-revision "$PRIOR_REVISION" --prior-version "$PRIOR_APP_VERSION" \
        --prior-db-head "$PRIOR_DB_HEAD" --candidate-revision "$CURRENT_REVISION" \
        --candidate-version "$CANDIDATE_APP_VERSION" --candidate-db-head 0088 \
        --prior-image-id "$PRIOR_BACKEND_IMAGE" \
        --candidate-image-id "$CANDIDATE_BACKEND_IMAGE_ID" \
        --prior-backend-manifest-sha256 "$SOURCE_MANIFEST_DIGEST" \
        --candidate-backend-manifest-sha256 "$CANDIDATE_BACKEND_MANIFEST_SHA256" \
        --prior-source-archive-sha256 "$PRIOR_SOURCE_ARCHIVE_SHA256" \
        --candidate-source-archive-sha256 "$CANDIDATE_SOURCE_ARCHIVE_SHA256" \
        --prior-env "$UPGRADE_SNAPSHOT/.env" --live-env "$REPO_DIR/.env" \
        --candidate-env "$ENV_CANDIDATE" \
        --raw-historical-state "$RAW_PENDING_STATE" \
        --raw-fleet-state "$RAW_BUILD47_FLEET_STATE" \
        --prior-runtime-env "$PRIOR_RUNTIME_ENV" \
        --candidate-image-env "$CANDIDATE_IMAGE_ENV" \
        --candidate-compose-config "$CANDIDATE_COMPOSE_CONFIG" \
        > "$PENDING_COMPATIBILITY_REPORT"); then
        echo "Build47 compatibility proof failed; both tablet counters remain unresolved." >&2
        exit 1
      fi
      chmod 600 "$PENDING_COMPATIBILITY_REPORT"
      BUILD47_PENDING_CARRIED_UNRESOLVED=true
      echo "==> Exact build45-to-build47 server compatibility verified; both reported tablet pending counters are carried UNRESOLVED."
    elif [ "$CANDIDATE_APP_VERSION" = 3.1.38 ] && \
         [ "$PRIOR_APP_VERSION" = 3.1.37 ] && \
         [ "$PRIOR_REVISION" = ee025b5b78dff7397e16612cad80aebd1a4904d3 ] && \
         [ "$PRIOR_DB_HEAD" = 0086 ]; then
      # Preserve both reported counters through this exact server transition.
      # Production must remain on loyalty revision 0 during this proof. This
      # path does not inspect either tablet queue or retire an installation.
      fleet_state_json=$(docker exec -i "$EXISTING_POSTGRES_CONTAINER" \
        psql -X --no-psqlrc --quiet -U erp -d erp --tuples-only --no-align \
        < "$BUILD45_PENDING_STATE_SQL")
      RAW_BUILD46_FLEET_STATE="$UPGRADE_SNAPSHOT/build46-pending-fleet-raw.json"
      (umask 077; printf '%s\n' "$fleet_state_json" > "$RAW_BUILD46_FLEET_STATE")
      chmod 600 "$RAW_BUILD46_FLEET_STATE"

      PENDING_COMPATIBILITY_REPORT="$UPGRADE_SNAPSHOT/build46-pending-compatibility.json"
      PRIOR_RUNTIME_ENV="$UPGRADE_SNAPSHOT/build45-backend-environment.json"
      CANDIDATE_IMAGE_ENV="$UPGRADE_SNAPSHOT/build46-backend-image-environment.json"
      CANDIDATE_COMPOSE_CONFIG="$UPGRADE_SNAPSHOT/build46-compose-config.json"
      CANDIDATE_BACKEND_MANIFEST="$UPGRADE_SNAPSHOT/build46-backend-source.sha256"
      CANDIDATE_BACKEND_IMAGE_ID=$(python3 -c \
        'import json,sys; print(json.loads(sys.argv[1])["services"]["backend"]["image_id"])' \
        "$CANDIDATE_IMAGE_ATTESTATION")
      if ! [[ "$CANDIDATE_BACKEND_IMAGE_ID" =~ ^sha256:[0-9a-f]{64}$ ]] || \
         [ "$(docker image inspect --format '{{.Id}}' \
           "d-company-erp-backend:$CURRENT_REVISION")" != "$CANDIDATE_BACKEND_IMAGE_ID" ]; then
        echo "Candidate backend image no longer matches scanned identity." >&2
        exit 1
      fi
      while IFS= read -r relative_path; do
        source_hash=$(sha256sum "$CANDIDATE_BUILD_ROOT/backend/$relative_path" \
          | awk '{print $1}')
        printf '%s\t%s\n' "$source_hash" "$relative_path" \
          >> "$CANDIDATE_BACKEND_MANIFEST"
      done < <(find "$CANDIDATE_BUILD_ROOT/backend" -type f -printf '%P\n' \
        | LC_ALL=C sort)
      chmod 600 "$CANDIDATE_BACKEND_MANIFEST"
      CANDIDATE_BACKEND_MANIFEST_SHA256=$(sha256sum "$CANDIDATE_BACKEND_MANIFEST" \
        | awk '{print $1}')
      (umask 077
       docker inspect \
         --format '{"image_id":{{json .Image}},"environment":{{json .Config.Env}}}' \
         "$EXISTING_BACKEND_CONTAINER" > "$PRIOR_RUNTIME_ENV"
       docker image inspect \
         --format '{"image_id":{{json .Id}},"environment":{{json .Config.Env}}}' \
         "$CANDIDATE_BACKEND_IMAGE_ID" > "$CANDIDATE_IMAGE_ENV"
       "${candidate_compose[@]}" --env-file "$ENV_CANDIDATE" config --format json \
         > "$CANDIDATE_COMPOSE_CONFIG")
      chmod 600 "$PRIOR_RUNTIME_ENV" "$CANDIDATE_IMAGE_ENV" "$CANDIDATE_COMPOSE_CONFIG"
      if ! (umask 077; python3 "$BUILD46_PENDING_COMPATIBILITY_VERIFIER" \
        --prior-source-root "$PRIOR_SOURCE_ROOT" \
        --candidate-source-root "$CANDIDATE_BUILD_ROOT" \
        --prior-revision "$PRIOR_REVISION" --prior-version "$PRIOR_APP_VERSION" \
        --prior-db-head "$PRIOR_DB_HEAD" --candidate-revision "$CURRENT_REVISION" \
        --candidate-version "$CANDIDATE_APP_VERSION" --candidate-db-head 0087 \
        --prior-image-id "$PRIOR_BACKEND_IMAGE" \
        --candidate-image-id "$CANDIDATE_BACKEND_IMAGE_ID" \
        --prior-backend-manifest-sha256 "$SOURCE_MANIFEST_DIGEST" \
        --candidate-backend-manifest-sha256 "$CANDIDATE_BACKEND_MANIFEST_SHA256" \
        --prior-source-archive-sha256 "$PRIOR_SOURCE_ARCHIVE_SHA256" \
        --candidate-source-archive-sha256 "$CANDIDATE_SOURCE_ARCHIVE_SHA256" \
        --prior-env "$UPGRADE_SNAPSHOT/.env" --live-env "$REPO_DIR/.env" \
        --candidate-env "$ENV_CANDIDATE" \
        --raw-historical-state "$RAW_PENDING_STATE" \
        --raw-fleet-state "$RAW_BUILD46_FLEET_STATE" \
        --prior-runtime-env "$PRIOR_RUNTIME_ENV" \
        --candidate-image-env "$CANDIDATE_IMAGE_ENV" \
        --candidate-compose-config "$CANDIDATE_COMPOSE_CONFIG" \
        > "$PENDING_COMPATIBILITY_REPORT"); then
        echo "Build46 compatibility proof failed; both tablet counters remain unresolved." >&2
        exit 1
      fi
      chmod 600 "$PENDING_COMPATIBILITY_REPORT"
      BUILD46_PENDING_CARRIED_UNRESOLVED=true
      echo "==> Exact build45-to-build46 server compatibility verified; both reported tablet pending counters are carried UNRESOLVED."
    elif [ "$CANDIDATE_APP_VERSION" = 3.1.37 ] && \
         [ "$PRIOR_APP_VERSION" = 3.1.36 ] && \
         [ "$PRIOR_REVISION" = d915a66c9dee0d22c1a7018e2e79bc8ca9e0d7ab ] && \
         [ "$PRIOR_DB_HEAD" = 0085 ]; then
      # Preserve both reported counters through this exact server transition.
      # This path does not inspect either tablet queue or retire an installation.
      BUILD41_SOURCE_ROOT="$UPGRADE_SNAPSHOT/build41-source"
      BUILD41_SOURCE_ARCHIVE="$UPGRADE_SNAPSHOT/build41-source.tar"
      mkdir -m 0700 "$BUILD41_SOURCE_ROOT"
      if ! git archive --format=tar 099daa28ea5b9cb3c4b167a66c82302896ad4acc \
          > "$BUILD41_SOURCE_ARCHIVE" || [ ! -s "$BUILD41_SOURCE_ARCHIVE" ]; then
        echo "Cannot freeze the canonical build41 compatibility source." >&2
        exit 1
      fi
      tar -tf "$BUILD41_SOURCE_ARCHIVE" >/dev/null
      tar --no-same-permissions -xf "$BUILD41_SOURCE_ARCHIVE" \
        -C "$BUILD41_SOURCE_ROOT"
      chmod 400 "$BUILD41_SOURCE_ARCHIVE"

      fleet_state_json=$(docker exec -i "$EXISTING_POSTGRES_CONTAINER" \
        psql -X --no-psqlrc --quiet -U erp -d erp --tuples-only --no-align \
        < "$BUILD45_PENDING_STATE_SQL")
      RAW_BUILD45_FLEET_STATE="$UPGRADE_SNAPSHOT/build45-pending-fleet-raw.json"
      (umask 077; printf '%s\n' "$fleet_state_json" > "$RAW_BUILD45_FLEET_STATE")
      chmod 600 "$RAW_BUILD45_FLEET_STATE"

      PENDING_COMPATIBILITY_REPORT="$UPGRADE_SNAPSHOT/build45-pending-compatibility.json"
      PRIOR_RUNTIME_ENV="$UPGRADE_SNAPSHOT/build44-backend-environment.json"
      CANDIDATE_IMAGE_ENV="$UPGRADE_SNAPSHOT/build45-backend-image-environment.json"
      CANDIDATE_COMPOSE_CONFIG="$UPGRADE_SNAPSHOT/build45-compose-config.json"
      CANDIDATE_BACKEND_MANIFEST="$UPGRADE_SNAPSHOT/build45-backend-source.sha256"
      CANDIDATE_BACKEND_IMAGE_ID=$(python3 -c \
        'import json,sys; print(json.loads(sys.argv[1])["services"]["backend"]["image_id"])' \
        "$CANDIDATE_IMAGE_ATTESTATION")
      if ! [[ "$CANDIDATE_BACKEND_IMAGE_ID" =~ ^sha256:[0-9a-f]{64}$ ]] || \
         [ "$(docker image inspect --format '{{.Id}}' \
           "d-company-erp-backend:$CURRENT_REVISION")" != "$CANDIDATE_BACKEND_IMAGE_ID" ]; then
        echo "Candidate backend image no longer matches scanned identity." >&2
        exit 1
      fi
      while IFS= read -r relative_path; do
        source_hash=$(sha256sum "$CANDIDATE_BUILD_ROOT/backend/$relative_path" \
          | awk '{print $1}')
        printf '%s\t%s\n' "$source_hash" "$relative_path" \
          >> "$CANDIDATE_BACKEND_MANIFEST"
      done < <(find "$CANDIDATE_BUILD_ROOT/backend" -type f -printf '%P\n' \
        | LC_ALL=C sort)
      chmod 600 "$CANDIDATE_BACKEND_MANIFEST"
      CANDIDATE_BACKEND_MANIFEST_SHA256=$(sha256sum "$CANDIDATE_BACKEND_MANIFEST" \
        | awk '{print $1}')
      (umask 077
       docker inspect \
         --format '{"image_id":{{json .Image}},"environment":{{json .Config.Env}}}' \
         "$EXISTING_BACKEND_CONTAINER" > "$PRIOR_RUNTIME_ENV"
       docker image inspect \
         --format '{"image_id":{{json .Id}},"environment":{{json .Config.Env}}}' \
         "$CANDIDATE_BACKEND_IMAGE_ID" > "$CANDIDATE_IMAGE_ENV"
       "${candidate_compose[@]}" --env-file "$ENV_CANDIDATE" config --format json \
         > "$CANDIDATE_COMPOSE_CONFIG")
      chmod 600 "$PRIOR_RUNTIME_ENV" "$CANDIDATE_IMAGE_ENV" "$CANDIDATE_COMPOSE_CONFIG"
      if ! (umask 077; python3 "$BUILD45_PENDING_COMPATIBILITY_VERIFIER" \
        --build41-source-root "$BUILD41_SOURCE_ROOT" \
        --prior-source-root "$PRIOR_SOURCE_ROOT" \
        --candidate-source-root "$CANDIDATE_BUILD_ROOT" \
        --prior-revision "$PRIOR_REVISION" --prior-version "$PRIOR_APP_VERSION" \
        --prior-db-head "$PRIOR_DB_HEAD" --candidate-revision "$CURRENT_REVISION" \
        --candidate-version "$CANDIDATE_APP_VERSION" --candidate-db-head 0086 \
        --prior-image-id "$PRIOR_BACKEND_IMAGE" \
        --candidate-image-id "$CANDIDATE_BACKEND_IMAGE_ID" \
        --prior-backend-manifest-sha256 "$SOURCE_MANIFEST_DIGEST" \
        --candidate-backend-manifest-sha256 "$CANDIDATE_BACKEND_MANIFEST_SHA256" \
        --prior-source-archive-sha256 "$PRIOR_SOURCE_ARCHIVE_SHA256" \
        --candidate-source-archive-sha256 "$CANDIDATE_SOURCE_ARCHIVE_SHA256" \
        --prior-env "$UPGRADE_SNAPSHOT/.env" --live-env "$REPO_DIR/.env" \
        --candidate-env "$ENV_CANDIDATE" \
        --raw-historical-state "$RAW_PENDING_STATE" \
        --raw-fleet-state "$RAW_BUILD45_FLEET_STATE" \
        --prior-runtime-env "$PRIOR_RUNTIME_ENV" \
        --candidate-image-env "$CANDIDATE_IMAGE_ENV" \
        --candidate-compose-config "$CANDIDATE_COMPOSE_CONFIG" \
        > "$PENDING_COMPATIBILITY_REPORT"); then
        echo "Build45 compatibility proof failed; both tablet counters remain unresolved." >&2
        exit 1
      fi
      chmod 600 "$PENDING_COMPATIBILITY_REPORT"
      BUILD45_PENDING_CARRIED_UNRESOLVED=true
      echo "==> Exact build44-to-build45 server compatibility verified; both reported tablet pending counters are carried UNRESOLVED."
    else
      # Before the cleanup exists, permit the exact reviewed row only for the
      # Code30.2 migration from 0073. The row remains untouched and protected
      # by the quiesced backup. This branch is impossible for future releases.
      stale_outbox_signature=$(docker exec "$EXISTING_POSTGRES_CONTAINER" \
        psql -U erp -d erp -Atc \
        "SELECT
           count(*) FILTER (
             WHERE id = '92b491f1-c35b-4437-af9a-a6be68035001'
               AND installation_id = 'd664b4a5-d293-48a7-a96c-8c3050ed5e76'
               AND company_id = '8f323fba-4358-45fe-9d3b-a8e0fae52993'
               AND version_name = '3.1.28'
               AND version_code = 36
               AND pending_outbox_count = 1
               AND last_seen_at = '2026-09-19 08:33:01.020059+00'::timestamptz
           )::text || '|' ||
           count(*) FILTER (WHERE pending_outbox_count IS DISTINCT FROM 0)::text || '|' ||
           COALESCE(SUM(pending_outbox_count), 0)::text
         FROM client_installations")
      if [ "$CANDIDATE_APP_VERSION" != 3.1.29 ] || \
         [ "$PRIOR_DB_HEAD" != 0073 ] || \
         [ "$pending_outbox_count" -ne 1 ] || \
         [ "$stale_outbox_signature" != "1|1|1" ]; then
        printf '%s\n' "$post_cleanup_state_json" \
          | python3 "$POST_CLEANUP_STATE_VERIFIER" >/dev/null || true
        echo "Reported tablet outboxes are not fully drained; refusing migration." >&2
        exit 1
      fi
      quarantine_evidence_result=$(python3 "$EMULATOR_QUARANTINE_VERIFIER" \
        "$EMULATOR_QUARANTINE_EVIDENCE")
      if [ "$quarantine_evidence_result" != \
        "sha256=379c6368936d03223e19482cc840c2a9d2483dc9a96909fba22cd9f59911eec8 avds=18" ]; then
        echo "Code30.2 emulator quarantine evidence is invalid; refusing migration." >&2
        exit 1
      fi
      echo "==> Verified one-time Code30.2 emulator quarantine: $quarantine_evidence_result"
      CODE30_2_STALE_OUTBOX_BRIDGE_USED=true
    fi
  fi
  fi
  # Preserve the original legacy-path guard unless an exact compatibility proof passed.
  if [ "${BUILD55_EXACT_TRANSITION:-false}" != true ] && [ "${TYPED_LEDGER_TRANSITION:-false}" != true ]; then
  if [ "$pending_outbox_count" -ne 0 ] && \
     [ "$BUILD42_PENDING_CARRIED_UNRESOLVED" = false ] && \
     [ "${BUILD45_PENDING_CARRIED_UNRESOLVED:-false}" = false ] && \
     [ "${BUILD46_PENDING_CARRIED_UNRESOLVED:-false}" = false ] && \
     [ "${BUILD47_PENDING_CARRIED_UNRESOLVED:-false}" = false ] && \
     [ "${BUILD48_PENDING_CARRIED_UNRESOLVED:-false}" = false ] && \
     [ "${BUILD49_PENDING_CARRIED_UNRESOLVED:-false}" = false ] && \
     [ "${BUILD50_PENDING_CARRIED_UNRESOLVED:-false}" = false ] && \
     [ "${BUILD52_PENDING_CARRIED_UNRESOLVED:-false}" = false ] && \
     [ "${BUILD53_PENDING_CARRIED_UNRESOLVED:-false}" = false ] && \
     [ "${BUILD54_PENDING_CARRIED_UNRESOLVED:-false}" = false ] && \
     [ "$CODE30_2_POST_CLEANUP_STALE_OUTBOX_ACCEPTED" = \
       "$CODE30_2_STALE_OUTBOX_BRIDGE_USED" ]; then
    echo "Retained tablet outbox was not accepted by exactly one guarded path." >&2
    exit 1
  fi
  accepted_pending_paths=0
  for accepted_path in "$CODE30_2_POST_CLEANUP_STALE_OUTBOX_ACCEPTED" \
      "$CODE30_2_STALE_OUTBOX_BRIDGE_USED" "$BUILD42_PENDING_CARRIED_UNRESOLVED" \
      "${BUILD45_PENDING_CARRIED_UNRESOLVED:-false}" \
      "${BUILD46_PENDING_CARRIED_UNRESOLVED:-false}" \
      "${BUILD47_PENDING_CARRIED_UNRESOLVED:-false}" \
      "${BUILD48_PENDING_CARRIED_UNRESOLVED:-false}" \
      "${BUILD49_PENDING_CARRIED_UNRESOLVED:-false}" \
      "${BUILD50_PENDING_CARRIED_UNRESOLVED:-false}" \
      "${BUILD52_PENDING_CARRIED_UNRESOLVED:-false}" \
      "${BUILD53_PENDING_CARRIED_UNRESOLVED:-false}" \
      "${BUILD54_PENDING_CARRIED_UNRESOLVED:-false}"; do
    if [ "$accepted_path" = true ]; then
      accepted_pending_paths=$((accepted_pending_paths + 1))
    fi
  done
  if [ "$pending_outbox_count" -ne 0 ] && [ "$accepted_pending_paths" -ne 1 ]; then
    echo "Retained tablet outbox was not accepted by exactly one guarded path." >&2
    exit 1
  fi
  fi
  echo "==> Creating final quiesced pre-upgrade PostgreSQL backup…"
  DATABASE_BACKUP="$UPGRADE_SNAPSHOT/database.dump"
  docker exec "$EXISTING_POSTGRES_CONTAINER" \
    pg_dump -U erp --format=custom erp > "$DATABASE_BACKUP"
  chmod 600 "$DATABASE_BACKUP"
  if [ ! -s "$DATABASE_BACKUP" ]; then
    echo "Pre-upgrade PostgreSQL backup is empty; refusing to change the stack." >&2
    exit 1
  fi
  docker exec -i "$EXISTING_POSTGRES_CONTAINER" \
    pg_restore --list < "$DATABASE_BACKUP" >/dev/null
  DATABASE_BACKUP_SHA256=$(sha256sum "$DATABASE_BACKUP" | awk '{print $1}')
  sha256sum "$DATABASE_BACKUP" > "$UPGRADE_SNAPSHOT/database.dump.sha256"
  chmod 600 "$UPGRADE_SNAPSHOT/database.dump.sha256"
  verify_database_name="code17_restore_verify_${SNAPSHOT_ID//[^a-zA-Z0-9_]/_}"
  docker exec "$EXISTING_POSTGRES_CONTAINER" \
    createdb -U erp -T template0 "$verify_database_name"
  VERIFY_DATABASE=$verify_database_name
  backup_restore_options=(--exit-on-error --no-owner)
  if [ "$TYPED_LEDGER_TRANSITION" = true ]; then
    backup_restore_options+=(--single-transaction)
  fi
  if ! docker exec -i "$EXISTING_POSTGRES_CONTAINER" \
    pg_restore -U erp -d "$VERIFY_DATABASE" "${backup_restore_options[@]}" \
    < "$DATABASE_BACKUP" >/dev/null; then
    docker exec "$EXISTING_POSTGRES_CONTAINER" \
      dropdb -U erp --if-exists "$VERIFY_DATABASE" >/dev/null 2>&1 || true
    echo "Pre-upgrade PostgreSQL backup failed a full disposable restore." >&2
    exit 1
  fi
  verified_head=$(docker exec "$EXISTING_POSTGRES_CONTAINER" \
    psql -U erp -d "$VERIFY_DATABASE" -Atc "SELECT version_num FROM alembic_version")
  if [ "$BUILD55_EXACT_TRANSITION" = true ]; then
    docker exec -i "$EXISTING_POSTGRES_CONTAINER" psql -X --no-psqlrc --quiet -U erp -d "$VERIFY_DATABASE" --tuples-only --no-align \
    < "$BUILD55_TRANSITION_SQL" > "$UPGRADE_SNAPSHOT/build55-restored-transition.json"
    docker exec -i "$EXISTING_POSTGRES_CONTAINER" psql -X --no-psqlrc --quiet -U erp -d "$VERIFY_DATABASE" --tuples-only --no-align \
    < "$BUILD45_PENDING_STATE_SQL" > "$UPGRADE_SNAPSHOT/build55-restored-fleet.json"
    chmod 600 "$UPGRADE_SNAPSHOT/build55-restored-transition.json" "$UPGRADE_SNAPSHOT/build55-restored-fleet.json"
    verify_build55_baseline_seal
    python3 "$BUILD55_VERIFIER" restore \
      --pre-transition-sha256 "$BUILD55_PRE_TRANSITION_SHA256" \
      --pre-fleet-sha256 "$BUILD55_PRE_FLEET_SHA256" --pre-transition-state "$BUILD55_PRE_TRANSITION" --pre-fleet-state "$BUILD55_PRE_FLEET" \
    --after-transition-state "$UPGRADE_SNAPSHOT/build55-restored-transition.json" \
    --after-fleet-state "$UPGRADE_SNAPSHOT/build55-restored-fleet.json" > "$UPGRADE_SNAPSHOT/build55-restore-verification.json"
  elif [ "$TYPED_LEDGER_TRANSITION" = true ]; then
    verify_build66_baseline_seal
    capture_build66_state "$EXISTING_POSTGRES_CONTAINER" "$VERIFY_DATABASE" "$BUILD55_TRANSITION_SQL" \
      "$UPGRADE_SNAPSHOT/build66-backup-restore.json"
    verify_ledger_transition restore "$BUILD66_PRE_STATE" "$UPGRADE_SNAPSHOT/build66-backup-restore.json"
    if [ "$RETAINED_REDIS_TRANSITION" = true ]; then
      capture_build66_state "$EXISTING_POSTGRES_CONTAINER" "$VERIFY_DATABASE" "$BUILD45_PENDING_STATE_SQL" \
        "$UPGRADE_SNAPSHOT/build72-backup-restore-fleet.json"
      verify_ledger_transition fleet-equal "$LEDGER_PRE_PROJECTION" "$UPGRADE_SNAPSHOT/build72-backup-restore-fleet.json"
      verify_build72_retained_redis
    fi
  fi
  docker exec "$EXISTING_POSTGRES_CONTAINER" \
    dropdb -U erp --if-exists "$VERIFY_DATABASE" >/dev/null
  VERIFY_DATABASE=""
  if [ "$verified_head" != "$PRIOR_DB_HEAD" ]; then
    echo "Restored backup Alembic head does not match the prior deployment." >&2
    exit 1
  fi
  echo "==> Verified database backup: $DATABASE_BACKUP"
fi

# Atomic promotion happens only after all fail-closed checks and the database
# backup. The pre-upgrade .env remains in the mode-0700 snapshot directory.
chmod 600 "$ENV_CANDIDATE"
mv "$ENV_CANDIDATE" .env
ENV_CANDIDATE=""
MAINTENANCE_ACTIVE=false
PROMOTION_COMPLETE=true
if [ "$CODE30_2_STALE_OUTBOX_BRIDGE_USED" = true ]; then
  # From this point through cleanup acceptance, every failure path keeps
  # ingress and the backend stopped. The pre-upgrade backup is retained for
  # deliberate recovery but is never restored automatically into service.
  CODE30_2_CLEANUP_WINDOW_ACTIVE=true
fi
echo "==> Candidate environment promoted atomically."

# The old release may have run MinIO even though no application code uses S3.
# Retire that one proven legacy container only after candidate promotion; its
# image, Compose file, environment and volume remain available to rollback.
if [ -n "$LEGACY_MINIO_CONTAINER" ]; then
  docker stop -t 30 "$LEGACY_MINIO_CONTAINER" >/dev/null
  docker rm "$LEGACY_MINIO_CONTAINER" >/dev/null
  echo "==> Retired unused legacy MinIO runtime; preserved its named volume."
fi

if [ "$BUILD55_EXACT_TRANSITION" = true ]; then
  verify_build55_baseline_seal
  BUILD55_MIGRATION_OVERRIDE="$UPGRADE_SNAPSHOT/build55-pinned-images.override.json"
  BUILD55_MIGRATION_BASE="$UPGRADE_SNAPSHOT/build55-migration-base-compose.json"
  BUILD55_MIGRATION_PINNED="$UPGRADE_SNAPSHOT/build55-migration-pinned-compose.json"
  # Resolve every reviewed tag again, then execute only those digest IDs. A tag
  # can never substitute unscanned bytes between admission and the first DDL.
  for service in "${EXPECTED_SERVICES[@]}"; do
    expected_id=$(python3 -c 'import json,sys; print(json.load(open(sys.argv[1]))["candidate_images"][sys.argv[2]])' \
    "$UPGRADE_SNAPSHOT/build55-identity.json" "$service")
    if [ "$(docker image inspect --format '{{.Id}}' "d-company-erp-$service:$CURRENT_REVISION")" != "$expected_id" ]; then
      echo "Build55 candidate image tag drifted before migration." >&2; exit 1
    fi
  done
  python3 - "$UPGRADE_SNAPSHOT/build55-identity.json" <<'PYPIN55' > "$BUILD55_MIGRATION_OVERRIDE"
import json
from pathlib import Path
import sys
identity = json.loads(Path(sys.argv[1]).read_bytes())
print(json.dumps({"services": {name: {"image": image} for name, image in identity["candidate_images"].items()}}, sort_keys=True))
PYPIN55
  "${candidate_compose[@]}" --env-file .env config --format json > "$BUILD55_MIGRATION_BASE"
  build55_pinned_compose=("${candidate_compose[@]}" -f "$BUILD55_MIGRATION_OVERRIDE")
  "${build55_pinned_compose[@]}" --env-file .env config --format json > "$BUILD55_MIGRATION_PINNED"
  chmod 600 "$BUILD55_MIGRATION_OVERRIDE" "$BUILD55_MIGRATION_BASE" "$BUILD55_MIGRATION_PINNED"
  python3 "$BUILD55_VERIFIER" migration-runtime --base-compose "$BUILD55_MIGRATION_BASE" \
    --pinned-compose "$BUILD55_MIGRATION_PINNED" --identity "$UPGRADE_SNAPSHOT/build55-identity.json" \
    > "$UPGRADE_SNAPSHOT/build55-migration-runtime-verification.json"
  # Keep the same digest-only configuration for subsequent normal services.
  candidate_compose=("${build55_pinned_compose[@]}")
  printf -v OPERATIONS_COMPOSE_COMMAND \
    'docker compose -p %q --project-directory %q -f %q -f %q -f %q --env-file %q' \
    "$DEPLOY_PROJECT_NAME" "$CANDIDATE_BUILD_ROOT" "$RELEASE_COMPOSE_FILE" \
    "$BUILD55_RUNTIME_OVERRIDE" "$BUILD55_MIGRATION_OVERRIDE" "$REPO_DIR/.env"
  "${candidate_compose[@]}" --env-file .env up -d --no-build --pull never postgres
  BUILD55_POSTGRES=$("${candidate_compose[@]}" --env-file .env ps -q postgres)
  expected_postgres=$(python3 -c 'import json,sys; print(json.load(open(sys.argv[1]))["candidate_images"]["postgres"])' \
    "$UPGRADE_SNAPSHOT/build55-identity.json")
  if ! [[ "$BUILD55_POSTGRES" =~ ^[0-9a-f]{64}$ ]] ||      [ "$(docker inspect --format '{{.Image}}' "$BUILD55_POSTGRES")" != "$expected_postgres" ]; then
    echo "Build55 migration PostgreSQL is not the attested image." >&2; exit 1
  fi
  for attempt in $(seq 1 120); do
    if docker exec "$BUILD55_POSTGRES" pg_isready -U erp -d erp >/dev/null 2>&1; then break; fi
    if [ "$attempt" -eq 120 ]; then echo "Build55 PostgreSQL not ready; no app writer started." >&2; exit 1; fi
    sleep 1
  done
  "${candidate_compose[@]}" --env-file .env run --pull never --rm --no-deps --entrypoint python backend -m alembic upgrade head
  docker exec -i "$BUILD55_POSTGRES" psql -X --no-psqlrc --quiet -U erp -d erp --tuples-only --no-align \
    < "$BUILD55_TRANSITION_SQL" > "$UPGRADE_SNAPSHOT/build55-transition-after.json"
  docker exec -i "$BUILD55_POSTGRES" psql -X --no-psqlrc --quiet -U erp -d erp --tuples-only --no-align \
    < "$BUILD45_PENDING_STATE_SQL" > "$UPGRADE_SNAPSHOT/build55-fleet-after.json"
  chmod 600 "$UPGRADE_SNAPSHOT/build55-transition-after.json" "$UPGRADE_SNAPSHOT/build55-fleet-after.json"
  verify_build55_baseline_seal
  python3 "$BUILD55_VERIFIER" post \
      --pre-transition-sha256 "$BUILD55_PRE_TRANSITION_SHA256" \
      --pre-fleet-sha256 "$BUILD55_PRE_FLEET_SHA256" --pre-transition-state "$BUILD55_PRE_TRANSITION" --pre-fleet-state "$BUILD55_PRE_FLEET" \
    --after-transition-state "$UPGRADE_SNAPSHOT/build55-transition-after.json" --after-fleet-state "$UPGRADE_SNAPSHOT/build55-fleet-after.json" \
    > "$UPGRADE_SNAPSHOT/build55-post-verification.json"
  BUILD55_POST_PROOF_SUCCEEDED=true
elif [ "$TYPED_LEDGER_TRANSITION" = true ]; then
  verify_build66_baseline_seal
  BUILD66_ATTESTATION="$UPGRADE_SNAPSHOT/build66-candidate-images.json"
  BUILD66_OVERRIDE="$UPGRADE_SNAPSHOT/build66-pinned-images.override.json"
  build66_base="$UPGRADE_SNAPSHOT/build66-compose-base.json"
  build66_pinned="$UPGRADE_SNAPSHOT/build66-compose-pinned.json"
  retained_redis_input=()
  if [ "$RETAINED_REDIS_TRANSITION" = true ]; then
    verify_build72_retained_redis
    retained_redis_input=("$BUILD72_REDIS_BASELINE")
  fi
  (umask 077
    printf '%s\n' "$CANDIDATE_IMAGE_ATTESTATION" > "$BUILD66_ATTESTATION"
    verify_ledger_transition image-override "$BUILD66_ATTESTATION" "${retained_redis_input[@]}" > "$BUILD66_OVERRIDE"
    "${candidate_compose[@]}" --env-file .env config --format json > "$build66_base")
  build66_compose=("${candidate_compose[@]}" -f "$BUILD66_OVERRIDE")
  (umask 077; "${build66_compose[@]}" --env-file .env config --format json > "$build66_pinned")
  verify_ledger_transition compose "$BUILD66_ATTESTATION" "${retained_redis_input[@]}" "$build66_base" "$build66_pinned"
  chmod 400 "$BUILD66_OVERRIDE" "$BUILD66_ATTESTATION"
  candidate_compose=("${build66_compose[@]}")
  printf -v OPERATIONS_COMPOSE_COMMAND \
    'docker compose -p %q --project-directory %q -f %q -f %q -f %q --env-file %q' \
    "$DEPLOY_PROJECT_NAME" "$CANDIDATE_BUILD_ROOT" "$RELEASE_COMPOSE_FILE" \
    "$BUILD66_RUNTIME_OVERRIDE" "$BUILD66_OVERRIDE" "$REPO_DIR/.env"

  expected_postgres=$(python3 -c 'import json,sys; print(json.load(open(sys.argv[1]))["services"]["postgres"]["image_id"])' "$BUILD66_ATTESTATION")
  if [ "$RETAINED_REDIS_TRANSITION" = true ]; then
    build72_start_postgres "$expected_postgres" "${candidate_compose[@]}" --env-file .env
  else
    "${candidate_compose[@]}" --env-file .env up -d --no-build --pull never postgres
  fi
  BUILD66_POSTGRES=$("${candidate_compose[@]}" --env-file .env ps -q postgres)
  if ! [[ "$BUILD66_POSTGRES" =~ ^[a-f0-9]{64}$ ]] || \
     [ "$(docker inspect --format '{{.Image}}' "$BUILD66_POSTGRES")" != "$expected_postgres" ]; then
    echo "$LEDGER_BUILD PostgreSQL is not the scanned candidate image." >&2; exit 1
  fi
  for attempt in $(seq 1 120); do
    if docker exec "$BUILD66_POSTGRES" pg_isready -U erp -d erp >/dev/null 2>&1; then break; fi
    if [ "$attempt" -eq 120 ]; then echo "$LEDGER_BUILD PostgreSQL is not ready." >&2; exit 1; fi
    sleep 1
  done
  if [ "$RETAINED_REDIS_TRANSITION" = true ]; then
    capture_build66_state "$BUILD66_POSTGRES" erp "$BUILD55_TRANSITION_SQL" "$UPGRADE_SNAPSHOT/build66-rebound.json"
    cmp -s "$BUILD66_PRE_STATE" "$UPGRADE_SNAPSHOT/build66-rebound.json"
    verify_build72_retained_redis
    if [ "$BUILD90_SAME_SCHEMA" != true ]; then
      BUILD72_MIGRATION_STARTED=true
      "${candidate_compose[@]}" --env-file .env run --pull never --rm --no-deps \
        --entrypoint python backend -m alembic upgrade 0105
    fi
  else
    capture_build66_state "$BUILD66_POSTGRES" erp "$LEDGER_PROJECTION_SQL" "$UPGRADE_SNAPSHOT/build66-rebound.json"
    if ! cmp -s "$LEDGER_PRE_PROJECTION" "$UPGRADE_SNAPSHOT/build66-rebound.json"; then
      echo "Build66 migration PostgreSQL did not reattach the exact quiesced database." >&2; exit 1
    fi
    "${candidate_compose[@]}" --env-file .env run --pull never --rm --no-deps \
      --entrypoint python backend -m alembic upgrade 0095
  fi
  build66_after="$UPGRADE_SNAPSHOT/build66-transition-after.json"
  build66_after_shift="$UPGRADE_SNAPSHOT/build66-shifts-after.json"
  capture_build66_state "$BUILD66_POSTGRES" erp "$BUILD55_TRANSITION_SQL" "$build66_after"
  capture_build66_state "$BUILD66_POSTGRES" erp "$LEDGER_PROJECTION_SQL" "$build66_after_shift"
  verify_build66_baseline_seal
  (umask 077; verify_ledger_transition post "$BUILD66_PRE_STATE" "$LEDGER_PRE_PROJECTION" \
    "$build66_after" "$build66_after_shift" > "$UPGRADE_SNAPSHOT/build66-post-verification.json")
  verify_build72_retained_redis
  BUILD66_POST_PROOF_SUCCEEDED=true
fi

# The exact Build50-to-Build52 path migrates with the scanned backend image but
# never starts its normal entrypoint. That entrypoint seeds and starts workers,
# which could perform legitimate writes before the quiesced preservation proof.
# A failure in this block reaches the existing verified pg_dump rollback while
# no candidate application writer has run.
if [ "$BUILD50_TO_SUCCESSOR_PENDING_PRESERVED" = true ]; then
  if [ "$EXACT_BUILD50_MIGRATION_RUNTIME_VERIFIED" != true ] || \
     [ "$FRESH_INSTALL" = true ] || [ -z "$UPGRADE_SNAPSHOT" ]; then
    echo "$EXACT_BUILD50_SUCCESSOR one-off migration has no exact verified predecessor proof." >&2
    exit 1
  fi
  if [ "$(docker image inspect --format '{{.Id}}' \
      "$CANDIDATE_BACKEND_IMAGE_ID" 2>/dev/null)" \
      != "$CANDIDATE_BACKEND_IMAGE_ID" ]; then
    echo "Attested $EXACT_BUILD50_SUCCESSOR backend image is missing before migration." >&2
    exit 1
  fi
  BUILD52_MIGRATION_OVERRIDE="$UPGRADE_SNAPSHOT/$exact_build50_slug-migration-image.yml"
  BUILD52_MIGRATION_BASE_CONFIG="$UPGRADE_SNAPSHOT/$exact_build50_slug-migration-base-compose.json"
  BUILD52_MIGRATION_PINNED_CONFIG="$UPGRADE_SNAPSHOT/$exact_build50_slug-migration-pinned-compose.json"
  for evidence_path in "$BUILD52_MIGRATION_OVERRIDE" \
      "$BUILD52_MIGRATION_BASE_CONFIG" "$BUILD52_MIGRATION_PINNED_CONFIG"; do
    if [ -e "$evidence_path" ] || [ -L "$evidence_path" ]; then
      echo "Refusing to overwrite Build52 migration image evidence." >&2
      exit 1
    fi
  done
  (umask 077
   cat > "$BUILD52_MIGRATION_OVERRIDE" <<YAML
services:
  backend:
    image: "$CANDIDATE_BACKEND_IMAGE_ID"
YAML
  )
  build52_migration_compose=(
    docker compose -p "$DEPLOY_PROJECT_NAME"
    --project-directory "$CANDIDATE_BUILD_ROOT"
    -f "$RELEASE_COMPOSE_FILE"
    -f "$BUILD52_MIGRATION_OVERRIDE"
  )
  "${candidate_compose[@]}" --env-file .env config --format json \
    > "$BUILD52_MIGRATION_BASE_CONFIG"
  "${build52_migration_compose[@]}" --env-file .env config --format json \
    > "$BUILD52_MIGRATION_PINNED_CONFIG"
  chmod 600 "$BUILD52_MIGRATION_OVERRIDE" "$BUILD52_MIGRATION_BASE_CONFIG" \
    "$BUILD52_MIGRATION_PINNED_CONFIG"
  python3 - "$BUILD52_MIGRATION_BASE_CONFIG" \
      "$BUILD52_MIGRATION_PINNED_CONFIG" "$CANDIDATE_BACKEND_IMAGE_ID" <<'PY'
import copy
import json
from pathlib import Path
import sys

base = json.loads(Path(sys.argv[1]).read_text(encoding="utf-8"))
pinned = json.loads(Path(sys.argv[2]).read_text(encoding="utf-8"))
expected = copy.deepcopy(base)
expected["services"]["backend"]["image"] = sys.argv[3]
if pinned != expected:
    raise SystemExit("Build52 migration override changed more than the backend image")
PY
  echo "==> Starting only candidate PostgreSQL for the exact $EXACT_BUILD50_SUCCESSOR migration…"
  "${candidate_compose[@]}" --env-file .env \
    up -d --no-build --pull never postgres
  BUILD52_POSTGRES_CONTAINER=$(
    "${candidate_compose[@]}" --env-file .env ps -q postgres
  )
  CANDIDATE_POSTGRES_IMAGE_ID=$(python3 -c \
    'import json,sys; print(json.loads(sys.argv[1])["services"]["postgres"]["image_id"])' \
    "$CANDIDATE_IMAGE_ATTESTATION")
  if ! [[ "$BUILD52_POSTGRES_CONTAINER" =~ ^[0-9a-f]{64}$ ]] || \
     ! [[ "$CANDIDATE_POSTGRES_IMAGE_ID" =~ ^sha256:[0-9a-f]{64}$ ]] || \
     [ "$(docker inspect --format '{{.Image}}' "$BUILD52_POSTGRES_CONTAINER")" \
       != "$CANDIDATE_POSTGRES_IMAGE_ID" ]; then
    echo "$EXACT_BUILD50_SUCCESSOR migration PostgreSQL is not the attested candidate image." >&2
    exit 1
  fi
  BUILD52_POSTGRES_ATTEMPTS=0
  until docker exec "$BUILD52_POSTGRES_CONTAINER" pg_isready -U erp -d erp \
    >/dev/null 2>&1; do
    BUILD52_POSTGRES_ATTEMPTS=$((BUILD52_POSTGRES_ATTEMPTS + 1))
    if [ "$BUILD52_POSTGRES_ATTEMPTS" -gt 120 ]; then
      echo "$EXACT_BUILD50_SUCCESSOR migration PostgreSQL did not become ready." >&2
      exit 1
    fi
    sleep 1
  done
  echo "==> Running exact $EXACT_BUILD50_SUCCESSOR Alembic upgrade without the application entrypoint…"
  "${build52_migration_compose[@]}" --env-file .env run --pull never --rm --no-deps \
    --entrypoint python backend -m alembic upgrade head

  RAW_BUILD51_HISTORY="$UPGRADE_SNAPSHOT/build51-post-migration-history-raw.json"
  RAW_BUILD52_POST_FLEET="$UPGRADE_SNAPSHOT/$exact_build50_slug-pending-fleet-after.json"
  RAW_BUILD52_POST_TRANSITION="$UPGRADE_SNAPSHOT/$exact_build50_slug-transition-after.json"
  BUILD51_HISTORY_REPORT="$UPGRADE_SNAPSHOT/$exact_build50_slug-post-migration-verification.json"
  for evidence_path in "$RAW_BUILD51_HISTORY" "$RAW_BUILD52_POST_FLEET" \
      "$RAW_BUILD52_POST_TRANSITION" "$BUILD51_HISTORY_REPORT"; do
    if [ -e "$evidence_path" ] || [ -L "$evidence_path" ]; then
      echo "Refusing to overwrite existing $EXACT_BUILD50_SUCCESSOR post-migration evidence." >&2
      exit 1
    fi
  done
  migrated_history_head=$(docker exec "$BUILD52_POSTGRES_CONTAINER" \
    psql -X --no-psqlrc --quiet -U erp -d erp --tuples-only --no-align \
      --command "SELECT version_num FROM alembic_version")
  if [ "$migrated_history_head" != 0091 ]; then
    echo "$EXACT_BUILD50_SUCCESSOR one-off migration did not reach exact head 0091." >&2
    exit 1
  fi
  (umask 077
   docker exec -i "$BUILD52_POSTGRES_CONTAINER" \
     psql -X --no-psqlrc --quiet -U erp -d erp --tuples-only --no-align \
     < "$BUILD51_POST_MIGRATION_SQL" > "$RAW_BUILD51_HISTORY"
   docker exec -i "$BUILD52_POSTGRES_CONTAINER" \
     psql -X --no-psqlrc --quiet -U erp -d erp --tuples-only --no-align \
     < "$BUILD45_PENDING_STATE_SQL" > "$RAW_BUILD52_POST_FLEET"
   docker exec -i "$BUILD52_POSTGRES_CONTAINER" \
     psql -X --no-psqlrc --quiet -U erp -d erp --tuples-only --no-align \
     < "$BUILD52_TRANSITION_STATE_SQL" > "$RAW_BUILD52_POST_TRANSITION")
  chmod 600 "$RAW_BUILD51_HISTORY" "$RAW_BUILD52_POST_FLEET" \
    "$RAW_BUILD52_POST_TRANSITION"
  if ! (umask 077; python3 "$EXACT_BUILD50_VERIFIER" post \
      --pre-historical-state "$BUILD52_PRE_HISTORY" \
      --pre-fleet-state "$BUILD52_PRE_FLEET" \
      --pre-transition-state "$BUILD52_PRE_TRANSITION" \
      --after-historical-state "$RAW_BUILD51_HISTORY" \
      --after-fleet-state "$RAW_BUILD52_POST_FLEET" \
      --after-transition-state "$RAW_BUILD52_POST_TRANSITION" \
      > "$BUILD51_HISTORY_REPORT"); then
    echo "$EXACT_BUILD50_SUCCESSOR quiesced history, sequences, finance, or opaque fleet changed." >&2
    exit 1
  fi
  chmod 600 "$BUILD51_HISTORY_REPORT"
  EXACT_BUILD50_POST_PROOF_SUCCEEDED=true
  if [ "$EXACT_BUILD50_SUCCESSOR" = Build52 ]; then
    BUILD52_POST_PROOF_SUCCEEDED=true
  elif [ "$EXACT_BUILD50_SUCCESSOR" = Build53 ]; then
    BUILD53_POST_PROOF_SUCCEEDED=true
  else
    BUILD54_POST_PROOF_SUCCEEDED=true
  fi
  echo "==> Exact $EXACT_BUILD50_SUCCESSOR post-migration preservation verified before normal writers."
fi

# ----- 4. Bring up the stack -----
if [ "$BUILD50_TO_SUCCESSOR_PENDING_PRESERVED" = true ] && \
   [ "$EXACT_BUILD50_POST_PROOF_SUCCEEDED" != true ]; then
  echo "$EXACT_BUILD50_SUCCESSOR normal writers require the in-process quiesced post proof." >&2
  exit 1
fi
echo
echo "==> Starting internal services while public ingress remains closed…"
if [ "$BUILD55_EXACT_TRANSITION" = true ]; then
  if [ "$BUILD55_POST_PROOF_SUCCEEDED" != true ]; then echo "Build55 writers require full post proof." >&2; exit 1; fi
  BUILD55_APP_WRITERS_STARTED=true
  # From the first candidate process, rollback is forward-only even before ingress.
  trap handle_post_ingress_failure EXIT
elif [ "$TYPED_LEDGER_TRANSITION" = true ]; then
  if [ "$BUILD66_POST_PROOF_SUCCEEDED" != true ]; then echo "$LEDGER_BUILD writers require full post proof." >&2; exit 1; fi
  verify_build72_retained_redis
  BUILD66_APP_WRITERS_STARTED=true
fi
LIVE_PARITY_SERVICES=(postgres redis backend frontend)
if [ "$RETAINED_REDIS_TRANSITION" = true ]; then
  LIVE_PARITY_SERVICES=(postgres backend frontend)
  "${candidate_compose[@]}" --env-file .env \
    up -d --no-build --pull never --no-deps backend frontend
else
  "${candidate_compose[@]}" --env-file .env \
    up -d --no-build --pull never postgres redis backend frontend
fi

CANDIDATE_REDIS_CONTAINER_IDS=()
while IFS= read -r container_id; do
  [ -n "$container_id" ] && CANDIDATE_REDIS_CONTAINER_IDS+=("$container_id")
done < <("${candidate_compose[@]}" --env-file .env ps -q redis)
if [ "$RETAINED_REDIS_TRANSITION" = true ]; then
  verify_build72_retained_redis
elif [ "${#CANDIDATE_REDIS_CONTAINER_IDS[@]}" -ne 1 ] || \
   [ "$(docker inspect --format '{{.Image}}' \
     "${CANDIDATE_REDIS_CONTAINER_IDS[0]:-missing}")" \
     != "$CANDIDATE_REDIS_IMAGE_ID" ]; then
  echo "Running Redis does not use the verified release-built candidate image." >&2
  exit 1
fi
echo "==> Running Redis image identity verified."

# ----- 5. Wait for backend healthy -----
echo
echo "==> Waiting for backend readiness (migrations, seeds, DB, and Redis)…"
ATTEMPTS=0
until "${candidate_compose[@]}" --env-file .env exec -T backend python -c \
  "import urllib.request; urllib.request.urlopen('http://localhost:8000/readyz', timeout=2).read()" \
  >/dev/null 2>&1; do
  ATTEMPTS=$((ATTEMPTS+1))
  if [ $ATTEMPTS -gt 120 ]; then
    echo "Backend did not come up in 2 minutes. Check logs:"
    echo "  $OPERATIONS_COMPOSE_COMMAND logs backend"
    exit 1
  fi
  printf "."
  sleep 1
done
echo
echo "==> Backend is ready."

# Docker health checks can lag readiness. Keep ingress closed until every
# internal release-built image equals the pre-cutover candidate.
echo "==> Verifying healthy PostgreSQL/Redis/backend/frontend release identities…"
ATTEMPTS=0
until python3 "$CANDIDATE_PARITY_TOOL" running \
  --root "$CANDIDATE_BUILD_ROOT" --env-file "$REPO_DIR/.env" \
  --version-name "$CANDIDATE_APP_VERSION" --source-git-sha "$CURRENT_REVISION" \
  --project-name "$DEPLOY_PROJECT_NAME" \
  --expected-images-json "$CANDIDATE_IMAGE_ATTESTATION" \
  --services "${LIVE_PARITY_SERVICES[@]}"; do
  ATTEMPTS=$((ATTEMPTS+1))
  if [ "$ATTEMPTS" -ge 30 ]; then
    echo "Running release parity was not proven; public ingress remains closed." >&2
    exit 1
  fi
  sleep 2
done

if [ "${BUILD50_PENDING_CARRIED_UNRESOLVED:-false}" = true ]; then
  if [ -z "$UPGRADE_SNAPSHOT" ] || [ "$FRESH_INSTALL" = true ]; then
    echo "Build50 post-migration proof requires an existing protected upgrade." >&2
    exit 1
  fi
  CANDIDATE_POSTGRES_CONTAINER_IDS=()
  while IFS= read -r container_id; do
    [ -n "$container_id" ] && CANDIDATE_POSTGRES_CONTAINER_IDS+=("$container_id")
  done < <("${candidate_compose[@]}" --env-file .env ps -q postgres)
  if [ "${#CANDIDATE_POSTGRES_CONTAINER_IDS[@]}" -ne 1 ]; then
    echo "Build50 post-migration proof requires one canonical PostgreSQL container." >&2
    exit 1
  fi
  CANDIDATE_POSTGRES_CONTAINER=${CANDIDATE_POSTGRES_CONTAINER_IDS[0]}
  RAW_BUILD50_POST_MIGRATION_STATE="$UPGRADE_SNAPSHOT/build50-post-migration-history-raw.json"
  RAW_BUILD50_POST_MIGRATION_FLEET="$UPGRADE_SNAPSHOT/build50-post-migration-fleet-raw.json"
  BUILD50_POST_MIGRATION_REPORT="$UPGRADE_SNAPSHOT/build50-post-migration-verification.json"
  for evidence_path in "$RAW_BUILD50_POST_MIGRATION_STATE" \
      "$RAW_BUILD50_POST_MIGRATION_FLEET" "$BUILD50_POST_MIGRATION_REPORT"; do
    if [ -e "$evidence_path" ] || [ -L "$evidence_path" ]; then
      echo "Refusing to overwrite existing build50 post-migration evidence." >&2
      exit 1
    fi
  done
  echo "==> Verifying exact build50 state after migration 0089…"
  docker exec -i "$CANDIDATE_POSTGRES_CONTAINER" sh -eu -c '
    : "${POSTGRES_USER:?POSTGRES_USER is not set}"
    : "${POSTGRES_DB:?POSTGRES_DB is not set}"
    exec psql -X --no-psqlrc --quiet --tuples-only --no-align \
      --username "$POSTGRES_USER" --dbname "$POSTGRES_DB"
  ' < "$POST_CLEANUP_STATE_SQL" > "$RAW_BUILD50_POST_MIGRATION_STATE"
  docker exec -i "$CANDIDATE_POSTGRES_CONTAINER" sh -eu -c '
    : "${POSTGRES_USER:?POSTGRES_USER is not set}"
    : "${POSTGRES_DB:?POSTGRES_DB is not set}"
    exec psql -X --no-psqlrc --quiet --tuples-only --no-align \
      --username "$POSTGRES_USER" --dbname "$POSTGRES_DB"
  ' < "$BUILD45_PENDING_STATE_SQL" > "$RAW_BUILD50_POST_MIGRATION_FLEET"
  chmod 600 "$RAW_BUILD50_POST_MIGRATION_STATE" "$RAW_BUILD50_POST_MIGRATION_FLEET"
  if ! (umask 077; python3 "$BUILD50_POST_MIGRATION_VERIFIER" \
    --raw-historical-state "$RAW_BUILD50_POST_MIGRATION_STATE" \
    --raw-fleet-state "$RAW_BUILD50_POST_MIGRATION_FLEET" \
    > "$BUILD50_POST_MIGRATION_REPORT"); then
    echo "Build50 post-migration state changed; public ingress remains closed." >&2
    exit 1
  fi
  chmod 600 "$BUILD50_POST_MIGRATION_REPORT"
  echo "==> Exact migration-0089 guard, history, and opaque fleet verified."
fi

# Route by the actual migrated schema, including an already0091 retry. This
# verifies history only: no new50-to51 opaque pending-work exception is granted.
if [ "$FRESH_INSTALL" = false ] && \
   [ "$BUILD55_EXACT_TRANSITION" = false ] && \
   [ "$TYPED_LEDGER_TRANSITION" = false ] && \
   [ "$BUILD50_TO_SUCCESSOR_PENDING_PRESERVED" = false ]; then
  BUILD51_POSTGRES_IDS=()
  while IFS= read -r container_id; do
    [ -n "$container_id" ] && BUILD51_POSTGRES_IDS+=("$container_id")
  done < <("${candidate_compose[@]}" --env-file .env ps -q postgres)
  if [ "${#BUILD51_POSTGRES_IDS[@]}" -ne 1 ]; then
    echo "Post-migration schema routing requires one canonical PostgreSQL container." >&2
    exit 1
  fi
  BUILD51_POSTGRES_CONTAINER=${BUILD51_POSTGRES_IDS[0]}
  migrated_history_head=$(docker exec "$BUILD51_POSTGRES_CONTAINER" \
    psql -X --no-psqlrc --quiet -U erp -d erp --tuples-only --no-align \
      --command "SELECT version_num FROM alembic_version")
  case "$migrated_history_head" in
    0091)
      RAW_BUILD51_HISTORY="$UPGRADE_SNAPSHOT/build51-post-migration-history-raw.json"
      BUILD51_HISTORY_REPORT="$UPGRADE_SNAPSHOT/build51-post-migration-history-verification.json"
      for evidence_path in "$RAW_BUILD51_HISTORY" "$BUILD51_HISTORY_REPORT"; do
        if [ -e "$evidence_path" ] || [ -L "$evidence_path" ]; then
          echo "Refusing to overwrite existing Build51 history evidence." >&2
          exit 1
        fi
      done
      if [ -n "$BUILD51_CURRENT_BASELINE" ]; then
        if ! (cd "$UPGRADE_SNAPSHOT" && sha256sum -c build51-current-history-before.json.sha256 >/dev/null); then
          echo "Quiesced current history evidence changed; ingress stays closed." >&2; exit 1
        fi
        RAW_CURRENT_AFTER="$UPGRADE_SNAPSHOT/build51-current-history-after.json"
        (umask 077; docker exec -i \
          -e "PGOPTIONS=-c dcompany.build51_fresh_lineage=true -c dcompany.build51_origin_cutoff=$BUILD51_CURRENT_CUTOFF -c dcompany.build51_preserve_cutoff=$BUILD51_CURRENT_CUTOFF" \
          "$BUILD51_POSTGRES_CONTAINER" psql -X --no-psqlrc --quiet -U erp -d erp --tuples-only --no-align \
          < "$BUILD51_POST_MIGRATION_SQL" > "$RAW_CURRENT_AFTER")
        chmod 600 "$RAW_CURRENT_AFTER"
        python3 "$BUILD51_POST_MIGRATION_VERIFIER" --current-state \
          --raw-historical-state "$RAW_CURRENT_AFTER" --baseline-current-state "$BUILD51_CURRENT_BASELINE" >/dev/null
      fi
      BUILD51_LINEAGE_OPTIONS=()
      BUILD51_QUERY_OPTIONS=()
      if [ -e "$BUILD51_FRESH_ORIGIN" ] || [ -L "$BUILD51_FRESH_ORIGIN" ]; then
        if [ -z "$BUILD51_FRESH_BASELINE" ]; then
          echo "Fresh origin has no verified quiesced baseline; refusing history acceptance." >&2
          exit 1
        fi
        BUILD51_LINEAGE_OPTIONS=(--fresh-origin "$BUILD51_FRESH_ORIGIN" --project "$DEPLOY_PROJECT_NAME" --baseline-fresh-state "$BUILD51_FRESH_BASELINE")
        BUILD51_QUERY_OPTIONS=(-e "PGOPTIONS=-c dcompany.build51_fresh_lineage=true -c dcompany.build51_origin_cutoff=$BUILD51_ORIGIN_CUTOFF -c dcompany.build51_preserve_cutoff=$BUILD51_PRESERVE_CUTOFF")
      fi
      (umask 077; docker exec -i "${BUILD51_QUERY_OPTIONS[@]}" "$BUILD51_POSTGRES_CONTAINER" \
        psql -X --no-psqlrc --quiet -U erp -d erp --tuples-only --no-align \
          < "$BUILD51_POST_MIGRATION_SQL" > "$RAW_BUILD51_HISTORY")
      chmod 600 "$RAW_BUILD51_HISTORY"
      if ! (umask 077; python3 "$BUILD51_POST_MIGRATION_VERIFIER" \
          --raw-historical-state "$RAW_BUILD51_HISTORY" "${BUILD51_LINEAGE_OPTIONS[@]}" > "$BUILD51_HISTORY_REPORT"); then
          echo "Build51 projected history or guard identity changed; public ingress remains closed." >&2
          exit 1
      fi
      chmod 600 "$BUILD51_HISTORY_REPORT" ;;
    0078|0079|0082|0085|0086|0087|0088|0089)
      # Retained older release paths above remain unchanged.
      ;;
    *)
      echo "Unknown post-migration schema cannot select a historical proof reader." >&2
      exit 1 ;;
  esac
fi

# Read public files through nginx's unprivileged worker before ingress opens.
# A healthy root page alone cannot prove copied public assets are readable.
# The exact Compose container must still use the scanned candidate image.
CANDIDATE_FRONTEND_CONTAINER=$("${candidate_compose[@]}" --env-file .env ps -q frontend)
CANDIDATE_FRONTEND_IMAGE_ID=$(python3 -c \
  'import json,sys; print(json.loads(sys.argv[1])["services"]["frontend"]["image_id"])' \
  "$CANDIDATE_IMAGE_ATTESTATION")
if ! [[ "$CANDIDATE_FRONTEND_CONTAINER" =~ ^[0-9a-f]{64}$ ]] || \
   ! [[ "$CANDIDATE_FRONTEND_IMAGE_ID" =~ ^sha256:[0-9a-f]{64}$ ]] || \
   [ "$(docker inspect --format '{{.Image}}' "$CANDIDATE_FRONTEND_CONTAINER")" != "$CANDIDATE_FRONTEND_IMAGE_ID" ]; then
  echo "Frontend container no longer matches the scanned candidate image." >&2
  exit 1
fi
echo "==> Verifying copied public assets through internal nginx HTTP…"
python3 "$WEB_PUBLIC_ASSET_VERIFIER" --container "$CANDIDATE_FRONTEND_CONTAINER"

# Business prices must never change merely because a container restarted.
# Apply the reviewed Code 22 tariff exactly once in the guarded maintenance
# transaction window, after migrations and before public ingress reopens. Any
# unexpected active legacy package aborts the installer and follows the same
# verified rollback path as a migration or readiness failure.
echo "==> Auditing the owner-approved Gaming Centre tariff…"
"${candidate_compose[@]}" --env-file .env exec -T backend \
  python -m scripts.ensure_gaming_tariff --dry-run
if [ "$BUILD55_EXACT_TRANSITION" != true ] && [ "$TYPED_LEDGER_TRANSITION" != true ]; then
  echo "==> Applying the owner-approved Gaming Centre tariff…"
  "${candidate_compose[@]}" --env-file .env exec -T backend \
    python -m scripts.ensure_gaming_tariff
fi
echo "==> Gaming Centre tariff accepted."

if [ "$CODE30_2_STALE_OUTBOX_BRIDGE_USED" = true ]; then
  # The one stale Code30.1 test-device outbox was accepted only so migration
  # 0078 could install the durable replay fence. Complete the separately
  # reviewed production-trial cleanup before any public ingress can reopen.
  # Ordinary clean-outbox upgrades and fresh installs never enter this block.
  if [ -z "$UPGRADE_SNAPSHOT" ] || [ "$FRESH_INSTALL" = true ]; then
    echo "Code30.2 cleanup bridge is valid only for an existing protected upgrade." >&2
    exit 1
  fi
  if [ ! -f "$CLEANUP_RUNNER" ] || [ -L "$CLEANUP_RUNNER" ]; then
    echo "Canonical Code30.2 cleanup runner is missing or linked." >&2
    exit 1
  fi
  if [ "$(git -C "$REPO_DIR" rev-parse HEAD)" != "$CURRENT_REVISION" ] || \
     [ -n "$(git -C "$REPO_DIR" status --porcelain=v1 --untracked-files=all)" ]; then
    echo "Code30.2 cleanup requires the unchanged exact release checkout." >&2
    exit 1
  fi

  CANDIDATE_POSTGRES_CONTAINER_IDS=()
  while IFS= read -r container_id; do
    [ -n "$container_id" ] && CANDIDATE_POSTGRES_CONTAINER_IDS+=("$container_id")
  done < <("${candidate_compose[@]}" --env-file .env ps -q postgres)
  CANDIDATE_BACKEND_CONTAINER_IDS=()
  while IFS= read -r container_id; do
    [ -n "$container_id" ] && CANDIDATE_BACKEND_CONTAINER_IDS+=("$container_id")
  done < <("${candidate_compose[@]}" --env-file .env ps -q backend)
  if [ "${#CANDIDATE_POSTGRES_CONTAINER_IDS[@]}" -ne 1 ] || \
     [ "${#CANDIDATE_BACKEND_CONTAINER_IDS[@]}" -ne 1 ]; then
    echo "Code30.2 cleanup requires one canonical PostgreSQL and backend container." >&2
    exit 1
  fi
  CANDIDATE_POSTGRES_CONTAINER=${CANDIDATE_POSTGRES_CONTAINER_IDS[0]}
  CANDIDATE_BACKEND_CONTAINER=${CANDIDATE_BACKEND_CONTAINER_IDS[0]}
  candidate_database_head=$(docker exec "$CANDIDATE_POSTGRES_CONTAINER" sh -eu -c '
    : "${POSTGRES_USER:?POSTGRES_USER is not set}"
    : "${POSTGRES_DB:?POSTGRES_DB is not set}"
    exec psql -X --no-psqlrc --tuples-only --no-align \
      --username "$POSTGRES_USER" --dbname "$POSTGRES_DB" \
      --command "SELECT version_num FROM alembic_version"
  ')
  if [ "$candidate_database_head" != 0078 ]; then
    echo "Code30.2 cleanup requires exact database migration 0078." >&2
    exit 1
  fi

  echo "==> Holding ingress closed and stopping the backend for Code30.2 cleanup…"
  "${candidate_compose[@]}" --env-file .env stop -t 30 caddy
  "${candidate_compose[@]}" --env-file .env stop -t 60 backend
  if [ "$(docker inspect --format '{{.State.Running}}' \
       "$CANDIDATE_BACKEND_CONTAINER")" != false ] || \
     [ -n "$(docker ps -q \
       --filter "label=com.docker.compose.project=$DEPLOY_PROJECT_NAME" \
       --filter 'label=com.docker.compose.service=caddy')" ]; then
    echo "Code30.2 cleanup requires a stopped backend and closed Caddy ingress." >&2
    exit 1
  fi

  POST_MIGRATION_DATABASE_BACKUP="$UPGRADE_SNAPSHOT/database-code30-2-0078.dump"
  if [ -e "$POST_MIGRATION_DATABASE_BACKUP" ]; then
    echo "Refusing to overwrite an existing Code30.2 post-migration backup." >&2
    exit 1
  fi
  echo "==> Creating fresh post-migration PostgreSQL backup for cleanup verification…"
  docker exec "$CANDIDATE_POSTGRES_CONTAINER" sh -eu -c '
    : "${POSTGRES_USER:?POSTGRES_USER is not set}"
    : "${POSTGRES_DB:?POSTGRES_DB is not set}"
    exec pg_dump --username "$POSTGRES_USER" --format=custom "$POSTGRES_DB"
  ' > "$POST_MIGRATION_DATABASE_BACKUP"
  chmod 600 "$POST_MIGRATION_DATABASE_BACKUP"
  if [ ! -s "$POST_MIGRATION_DATABASE_BACKUP" ]; then
    echo "Post-migration PostgreSQL backup is empty; cleanup remains blocked." >&2
    exit 1
  fi
  docker exec -i "$CANDIDATE_POSTGRES_CONTAINER" \
    pg_restore --list < "$POST_MIGRATION_DATABASE_BACKUP" >/dev/null
  POST_MIGRATION_DATABASE_BACKUP_SHA256=$(sha256sum \
    "$POST_MIGRATION_DATABASE_BACKUP" | awk '{print $1}')
  printf '%s  %s\n' "$POST_MIGRATION_DATABASE_BACKUP_SHA256" \
    "$(basename "$POST_MIGRATION_DATABASE_BACKUP")" \
    > "$POST_MIGRATION_DATABASE_BACKUP.sha256"
  chmod 600 "$POST_MIGRATION_DATABASE_BACKUP.sha256"

  echo "==> Computing exact Code30.2 cleanup fingerprint in a rolled-back dry run…"
  cleanup_dry_run_output=$(bash "$CLEANUP_RUNNER" \
    --postgres-container "$CANDIDATE_POSTGRES_CONTAINER")
  printf '%s\n' "$cleanup_dry_run_output"
  cleanup_state_fingerprint=$(printf '%s\n' "$cleanup_dry_run_output" \
    | sed -n 's/.*"state_fingerprint": "\([0-9a-f]\{64\}\)".*/\1/p' \
    | tail -n 1)
  if ! [[ "$cleanup_state_fingerprint" =~ ^[0-9a-f]{64}$ ]]; then
    echo "Code30.2 cleanup dry run returned no exact state fingerprint." >&2
    exit 1
  fi

  echo "==> Applying the verified Code30.2 production-trial cleanup…"
  cleanup_apply_output=$(bash "$CLEANUP_RUNNER" \
    --postgres-container "$CANDIDATE_POSTGRES_CONTAINER" \
    --backend-container "$CANDIDATE_BACKEND_CONTAINER" \
    --apply \
    --confirm APPLY_CODE30_1_VERIFIED_TRIAL_CLEANUP \
    --expected-state-fingerprint "$cleanup_state_fingerprint" \
    --backup-file "$POST_MIGRATION_DATABASE_BACKUP" \
    --source-git-sha "$CURRENT_REVISION" \
    --executor "install-on-vm:$CURRENT_REVISION")
  printf '%s\n' "$cleanup_apply_output"
  if [[ "$cleanup_apply_output" != *'"mode": "apply"'* ]]; then
    echo "Code30.2 cleanup did not return its committed apply receipt." >&2
    exit 1
  fi

  echo "==> Restarting and re-verifying the cleaned Code30.2 backend…"
  "${candidate_compose[@]}" --env-file .env \
    up -d --no-build --pull never backend
  ATTEMPTS=0
  until "${candidate_compose[@]}" --env-file .env exec -T backend python -c \
    "import urllib.request; urllib.request.urlopen('http://localhost:8000/readyz', timeout=2).read()" \
    >/dev/null 2>&1; do
    ATTEMPTS=$((ATTEMPTS+1))
    if [ "$ATTEMPTS" -gt 120 ]; then
      echo "Cleaned Code30.2 backend did not become ready; ingress remains closed." >&2
      exit 1
    fi
    sleep 1
  done
  python3 "$CANDIDATE_PARITY_TOOL" running \
    --root "$CANDIDATE_BUILD_ROOT" --env-file "$REPO_DIR/.env" \
    --version-name "$CANDIDATE_APP_VERSION" --source-git-sha "$CURRENT_REVISION" \
    --project-name "$DEPLOY_PROJECT_NAME" \
    --expected-images-json "$CANDIDATE_IMAGE_ATTESTATION" \
    --services postgres redis backend frontend
  if [ -n "$(docker ps -q \
       --filter "label=com.docker.compose.project=$DEPLOY_PROJECT_NAME" \
       --filter 'label=com.docker.compose.service=caddy')" ]; then
    echo "Caddy started before Code30.2 cleanup acceptance; refusing cutover." >&2
    exit 1
  fi
  CODE30_2_CLEANUP_SUCCEEDED=true
  # Cleanup has committed and the candidate is healthy. From this exact point
  # onward a later acceptance failure must preserve the cleaned database; the
  # pre-upgrade snapshot is no longer an automatic rollback source.
  trap handle_post_ingress_failure EXIT
  CODE30_2_CLEANUP_WINDOW_ACTIVE=false
  echo "==> Code30.2 cleanup, backend readiness, and release parity accepted."
fi

if [ "$FRESH_INSTALL" = true ]; then
  OWNER_EMAIL=$(grep '^SEED_OWNER_EMAIL=' .env | cut -d= -f2-)
  OWNER_PASSWORD=$(grep '^SEED_OWNER_PASSWORD=' .env | cut -d= -f2-)
  echo "==> Proving the generated owner can sign in with protected admin.system access…"
  {
    printf '%s\n' "$OWNER_EMAIL"
    printf '%s\n' "$OWNER_PASSWORD"
  } | "${candidate_compose[@]}" --env-file .env exec -T backend \
    python -c '
import json
import sys
import urllib.request

email = sys.stdin.readline().rstrip("\n")
password = sys.stdin.readline().rstrip("\n")
payload = json.dumps({"email": email, "password": password}).encode()
request = urllib.request.Request(
    "http://localhost:8000/api/v1/auth/login",
    data=payload,
    headers={"Content-Type": "application/json"},
)
with urllib.request.urlopen(request, timeout=10) as response:
    access_token = json.load(response)["access_token"]
me_request = urllib.request.Request(
    "http://localhost:8000/api/v1/auth/me",
    headers={"Authorization": f"Bearer {access_token}"},
)
with urllib.request.urlopen(me_request, timeout=10) as response:
    me = json.load(response)
if me.get("email") != email:
    raise SystemExit("seeded owner identity does not match SEED_OWNER_EMAIL")
if "owner" not in me.get("roles", []):
    raise SystemExit("seeded owner lacks the public owner role")
if me.get("audit_access") is not True:
    raise SystemExit("seeded owner lacks protected audit authority")
if "admin.system" not in me.get("effective_permissions", []):
    raise SystemExit("seeded owner lacks protected admin.system access")
protected_request = urllib.request.Request(
    "http://localhost:8000/api/v1/remote-assistance/devices",
    headers={"Authorization": f"Bearer {access_token}"},
)
with urllib.request.urlopen(protected_request, timeout=10) as response:
    if response.status != 200:
        raise SystemExit("seeded owner cannot access the owner support endpoint")
'
  unset OWNER_PASSWORD
  echo "==> Fresh owner authentication and protected access accepted."
  if [ "$BUILD51_FRESH_ADMISSION" != true ]; then
    echo "A fresh origin requires the earlier no-prior-container/volume/network/evidence admission." >&2
    exit 1
  fi
  FRESH_POSTGRES_CONTAINER=$("${candidate_compose[@]}" --env-file .env ps -q postgres)
  if ! [[ "$FRESH_POSTGRES_CONTAINER" =~ ^[a-f0-9]{12,64}$ ]]; then
    echo "Fresh origin requires one canonical PostgreSQL container." >&2; exit 1
  fi
  FRESH_SCHEMA_HEAD=$(docker exec "$FRESH_POSTGRES_CONTAINER" psql -X --no-psqlrc --quiet \
    -U erp -d erp --tuples-only --no-align --command "SELECT version_num FROM alembic_version")
  if [ "$FRESH_SCHEMA_HEAD" = 0091 ]; then
    FRESH_ORIGIN_STATE="$SECURITY_EVIDENCE_DIR/build51-fresh-origin-state.json"
    (umask 077; docker exec -i -e "PGOPTIONS=-c dcompany.build51_fresh_lineage=true" \
      "$FRESH_POSTGRES_CONTAINER" psql -X --no-psqlrc --quiet -U erp -d erp --tuples-only --no-align \
        < "$BUILD51_POST_MIGRATION_SQL" > "$FRESH_ORIGIN_STATE")
    chmod 600 "$FRESH_ORIGIN_STATE"
    python3 "$BUILD51_POST_MIGRATION_VERIFIER" --raw-historical-state "$FRESH_ORIGIN_STATE" \
      --fresh-origin "$BUILD51_FRESH_ORIGIN" --create-fresh-origin --fresh-admission-confirmed \
      --project "$DEPLOY_PROJECT_NAME" --source-git-sha "$CURRENT_REVISION" \
      --source-archive-sha256 "$CANDIDATE_SOURCE_ARCHIVE_SHA256"
  fi
fi

if [ "$BUILD55_EXACT_TRANSITION" = true ]; then
  # Create but do not start ingress, allowing all five actual effective runtime
  # contracts to be verified before any public request can reach the app.
  "${candidate_compose[@]}" --env-file .env create --no-build --pull never caddy
  capture_build55_actual_runtime candidate "$UPGRADE_SNAPSHOT/build55-runtime-before-ingress.json"
  python3 "$BUILD55_VERIFIER" running-runtime --runtime-journal "$BUILD55_RUNTIME_JOURNAL" \
    --actual-runtime "$UPGRADE_SNAPSHOT/build55-runtime-before-ingress.json" \
    --identity "$UPGRADE_SNAPSHOT/build55-identity.json" > "$UPGRADE_SNAPSHOT/build55-runtime-before-ingress-verification.json"
  BUILD55_BACKEND=$("${candidate_compose[@]}" --env-file .env ps -q backend)
  python3 "$BUILD55_AUTH_TOOL" internal-probe --container-id "$BUILD55_BACKEND" \
    --credential-file "$BUILD55_ACCEPTANCE_CREDENTIAL_FILE" --expected-sha256 "$BUILD55_CREDENTIAL_SHA256" \
    > "$UPGRADE_SNAPSHOT/build55-auth-after.json"
  chmod 600 "$UPGRADE_SNAPSHOT/build55-auth-after.json"
elif [ "$TYPED_LEDGER_TRANSITION" = true ]; then
  BUILD66_BACKEND=$("${candidate_compose[@]}" --env-file .env ps -q backend)
  capture_build66_runtime "$BUILD66_BACKEND" "$UPGRADE_SNAPSHOT/build66-running-runtime.json"
  cmp -s "$BUILD66_RUNTIME_OVERRIDE" "$UPGRADE_SNAPSHOT/build66-running-runtime.json"
  (umask 077
    docker exec "$BUILD66_BACKEND" python -B -c \
      "import runpy; runpy.run_path('/usr/local/bin/verify-backend-runtime-profile.py', run_name='__main__')" \
      > "$UPGRADE_SNAPSHOT/build66-runtime-profile.json"
    python3 "$BUILD55_AUTH_TOOL" internal-probe --require-owner --container-id "$BUILD66_BACKEND" \
      --credential-file "$BUILD66_ACCEPTANCE_CREDENTIAL_FILE" --expected-sha256 "$BUILD66_CREDENTIAL_SHA256" \
      > "$UPGRADE_SNAPSHOT/build66-auth-after.json")
fi
echo "==> Backend acceptance passed; reopening public ingress…"
if [ -n "$UPGRADE_SNAPSHOT" ] && [ "$TYPED_LEDGER_TRANSITION" = false ]; then
  # The quiesced dump is a safe automatic rollback point only while ingress is
  # closed. Once Caddy may accept writes, never restore that older snapshot.
  # DNS/TLS was already proven against the unchanged domain before maintenance.
  trap handle_post_ingress_failure EXIT
fi
if [ "$RETAINED_REDIS_TRANSITION" = true ]; then
  build72_caddy_image=$(python3 -c 'import json,sys; print(json.load(sys.stdin)["services"]["caddy"]["image_id"])' \
    <<< "$CANDIDATE_IMAGE_ATTESTATION")
  build72_start_caddy "$build72_caddy_image" "$CANDIDATE_BUILD_ROOT/infra/caddy/Caddyfile" "${candidate_compose[@]}" --env-file .env
else
  "${candidate_compose[@]}" --env-file .env \
    up -d --no-build --pull never caddy
fi

# ----- 6. Wait for Caddy to issue the certificate -----
echo
echo "==> Waiting for Caddy to issue Let's Encrypt cert for $DOMAIN…"
echo "    (This can take up to 60 seconds after first DNS-correct request.)"
ATTEMPTS=0
until curl -fsS "https://$DOMAIN/readyz" >/dev/null 2>&1; do
  ATTEMPTS=$((ATTEMPTS+1))
  if [ $ATTEMPTS -gt 120 ]; then
    echo
    echo "HTTPS not ready after 2 minutes. Common causes:"
    echo "  • DNS hasn't propagated yet — try again in 5–10 minutes."
    echo "  • Domain A record points to the wrong IP."
    echo "  • Port 80/443 isn't reachable from the internet (check Oracle Security List)."
    echo "Check Caddy logs:  $OPERATIONS_COMPOSE_COMMAND logs caddy"
    exit 1
  fi
  printf "."
  sleep 1
done
echo
echo "==> HTTPS is live."
echo "==> Verifying complete running release identity, including Caddy…"
running_release_attestation=$(python3 "$CANDIDATE_PARITY_TOOL" running \
  --root "$CANDIDATE_BUILD_ROOT" --env-file "$REPO_DIR/.env" \
  --version-name "$CANDIDATE_APP_VERSION" --source-git-sha "$CURRENT_REVISION" \
  --project-name "$DEPLOY_PROJECT_NAME" \
  --expected-images-json "$CANDIDATE_IMAGE_ATTESTATION" --services "${LIVE_PARITY_SERVICES[@]}" caddy)
verify_build72_retained_redis
if [ "$BUILD55_EXACT_TRANSITION" = true ]; then
  capture_build55_actual_runtime candidate "$UPGRADE_SNAPSHOT/build55-runtime-after-ingress.json"
  python3 "$BUILD55_VERIFIER" running-runtime --runtime-journal "$BUILD55_RUNTIME_JOURNAL" \
    --actual-runtime "$UPGRADE_SNAPSHOT/build55-runtime-after-ingress.json" \
    --identity "$UPGRADE_SNAPSHOT/build55-identity.json" > "$UPGRADE_SNAPSHOT/build55-runtime-after-ingress-verification.json"
fi
if [ "$RETAINED_REDIS_TRANSITION" = true ]; then
  build72_runtime deployment-receipt --baseline "$BUILD72_REDIS_BASELINE" \
    --baseline-sha256 "$BUILD72_REDIS_BASELINE_SHA256" <<< "$running_release_attestation"
else
  printf '%s\n' "$running_release_attestation"
fi
trap - EXIT

# ----- 7. Done -----
OWNER_EMAIL=$(grep '^SEED_OWNER_EMAIL=' .env | cut -d= -f2-)

if [ "$FRESH_INSTALL" = true ]; then
  LOGIN_HANDOFF="  First-login email: $OWNER_EMAIL\n  The generated password is stored only in the mode-0600 .env file.\n  Retrieve it through your approved host-secret workflow, then change it on first login."
else
  LOGIN_HANDOFF="  Existing owner credentials were retained and are not displayed."
fi
STOP_COMMAND_SERVICES=""
if [ "$RETAINED_REDIS_TRANSITION" = true ]; then
  STOP_COMMAND_SERVICES=" caddy backend frontend postgres"
  echo "==> Redis was preserved. Its existing recreation hold still applies to operational commands."
fi

cat <<EOF

============================================================
  ✓ D Company ERP is live at:  https://$DOMAIN
============================================================

$(printf '%b' "$LOGIN_HANDOFF")

  To create your friend's view-only login, run:
    $OPERATIONS_COMPOSE_COMMAND exec backend \\
      python -m scripts.create_user \\
        --email friend@example.com --name "Friend Name" \\
        --role auditor
  The command prompts twice without terminal echo. Transfer that temporary
  password through an approved secret channel; ERP never prints it.

  Useful commands:
    $OPERATIONS_COMPOSE_COMMAND ps                 # status
    $OPERATIONS_COMPOSE_COMMAND logs -f backend    # live logs
    $OPERATIONS_COMPOSE_COMMAND restart backend    # restart
    $OPERATIONS_COMPOSE_COMMAND stop$STOP_COMMAND_SERVICES               # stop application and database services

  Backups (run weekly via cron):
    $OPERATIONS_COMPOSE_COMMAND exec postgres \\
      pg_dump -U erp erp | gzip > /root/backups/erp-\$(date +%F).sql.gz

============================================================
EOF
