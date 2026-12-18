#!/bin/bash
# Exécution au premier plan : le cron reçoit le véritable code de sortie.
set -euo pipefail
ATLAS_SCRIPT_DIR="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)"
exec /usr/bin/python3 "$ATLAS_SCRIPT_DIR/collecte.py" "$@"
