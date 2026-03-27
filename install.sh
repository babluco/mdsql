#!/usr/bin/env bash
set -euo pipefail

MIN_PYTHON="3.10"
EXTRAS=""
UNINSTALL=false

usage() {
    echo "Usage: ./install.sh [OPTIONS]"
    echo ""
    echo "Install mdsql globally via pipx."
    echo ""
    echo "Options:"
    echo "  --extras EXTRAS   Comma-separated extras (e.g. postgres,snowflake)"
    echo "  --uninstall       Remove mdsql"
    echo "  -h, --help        Show this help"
}

while [[ $# -gt 0 ]]; do
    case "$1" in
        --extras)   EXTRAS="$2"; shift 2 ;;
        --uninstall) UNINSTALL=true; shift ;;
        -h|--help)  usage; exit 0 ;;
        *)          echo "Unknown option: $1"; usage; exit 1 ;;
    esac
done

# --- Uninstall ---
if $UNINSTALL; then
    echo "Uninstalling mdsql..."
    pipx uninstall mdsql 2>/dev/null || true
    echo "Done."
    exit 0
fi

# --- Check Python version ---
check_python() {
    local py="$1"
    if command -v "$py" &>/dev/null; then
        local ver
        ver=$("$py" -c "import sys; print(f'{sys.version_info.major}.{sys.version_info.minor}')")
        if python3 -c "
import sys
cur = tuple(map(int, '$ver'.split('.')))
req = tuple(map(int, '$MIN_PYTHON'.split('.')))
sys.exit(0 if cur >= req else 1)
"; then
            echo "$py"
            return 0
        fi
    fi
    return 1
}

PYTHON=""
for candidate in python3 python; do
    if PYTHON=$(check_python "$candidate"); then
        break
    fi
done

if [[ -z "$PYTHON" ]]; then
    echo "Error: Python >= $MIN_PYTHON is required but not found."
    exit 1
fi

echo "Using $PYTHON ($($PYTHON --version))"

# --- Ensure pipx ---
if ! command -v pipx &>/dev/null; then
    echo "pipx not found. Installing pipx..."
    $PYTHON -m pip install --user pipx
    $PYTHON -m pipx ensurepath
    export PATH="$HOME/.local/bin:$PATH"
fi

# --- Install mdsql ---
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"

if [[ -n "$EXTRAS" ]]; then
    echo "Installing mdsql with extras: $EXTRAS"
    pipx install --force "${SCRIPT_DIR}[${EXTRAS}]"
else
    echo "Installing mdsql..."
    pipx install --force "${SCRIPT_DIR}"
fi

echo ""
echo "mdsql installed successfully!"
mdsql --version
