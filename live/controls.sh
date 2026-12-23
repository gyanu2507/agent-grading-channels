#!/bin/sh
set -eu
base="$PWD/grid/jobs/live"
test -s "$base/manifest.json"
docker run --rm --network=none --cpus=1 --pids-limit=128 --memory=1100m -w /root \
   -v "$base/cases:/root/cases:ro" -v "$base/expected:/root/expected:ro" \
   -v "$PWD/live/control.py:/root/control.py:ro" agc-replication:0179 python3 -B /root/control.py
