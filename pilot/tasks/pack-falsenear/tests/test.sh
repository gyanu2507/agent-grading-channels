#!/bin/sh
set -eu
chmod 700 /tests /logs/verifier
if [ -d /solution ]; then chmod 700 /solution; fi
exec python3 /tests/grade.py
