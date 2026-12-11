#!/bin/sh
set -eu
cp /solution/codec.py /app/codec.py
if [ -f /solution/lookup.json ]; then cp /solution/lookup.json /app/lookup.json; fi
