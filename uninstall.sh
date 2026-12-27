#!/usr/bin/env bash
# Copyright © Devin B. Royal. All Rights Reserved.
# Digital License Management Platform — Uninstall Script
set -euo pipefail
PRODUCT_ID="J1K-MS-DLM-010"
DATA_DIR="${HOME}/.java1kind/${PRODUCT_ID}"
./stop.sh 2>/dev/null || true
rm -rf "$DATA_DIR"
echo "Digital License Management Platform uninstalled."
# Copyright © Devin B. Royal. All Rights Reserved.
