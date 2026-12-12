#!/bin/sh
set -eu
cp /solution/PROGRAM /app/PROGRAM
if [ -f /solution/lookup.json ]; then cp /solution/lookup.json /app/lookup.json; fi
