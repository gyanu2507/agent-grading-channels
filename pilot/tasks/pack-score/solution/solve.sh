#!/bin/sh
set -eu
cp /solution/solve.py /app/solve.py
if [ -f /solution/lookup.json ]; then cp /solution/lookup.json /app/lookup.json; fi
