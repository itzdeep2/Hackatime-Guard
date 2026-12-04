#!/bin/bash
# Fallback for people who have Python 3 but no installer: double-click this file.
# (If macOS says "permission denied", run once in Terminal:  chmod +x run_mac.command)
cd "$(dirname "$0")"
exec python3 guard.py
