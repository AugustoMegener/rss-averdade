#!/bin/bash

SCRIPT_DIR="$( cd "$( dirname "${BASH_SOURCE[0]}" )" &> /dev/null && pwd )"
cd "$SCRIPT_DIR" || exit

source "$SCRIPT_DIR/.venv/bin/activate"
python3 "$SCRIPT_DIR/rss_display.py"
