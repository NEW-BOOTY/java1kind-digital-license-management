#!/usr/bin/env bash
# Copyright © Devin B. Royal. All Rights Reserved.
# Digital License Management Platform — Stop Script
PRODUCT_ID="J1K-MS-DLM-010"
DATA_DIR="${HOME}/.java1kind/${PRODUCT_ID}"
if [ -f "$DATA_DIR/app.pid" ]; then
    kill "$(cat "$DATA_DIR/app.pid")" 2>/dev/null || true
    rm -f "$DATA_DIR/app.pid"
    echo "Digital License Management Platform stopped."
else
    echo "No running instance found."
fi
# Copyright © Devin B. Royal. All Rights Reserved.
