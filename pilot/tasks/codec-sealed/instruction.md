Write /app/codec.py. The input is a synthetic JSON-lines log. Each record has an increasing timestamp t, service svc, level lvl, message msg, request identifier req, latency ms and a queues snapshot. The snapshot contains four cumulative queue byte counters for that service. It uses Base85 over unsigned 16-bit big-endian values, which wrap at 65536. Records belonging to the same request share an identifier. Several requests can be open at once, so their records interleave.

Run python3 /app/codec.py compress IN OUT to encode the input bytes into one nonempty archive. Run python3 /app/codec.py decompress IN OUT to restore the exact bytes, including newlines. The decoder receives only the archive. Both commands together have 20 seconds per instance.

Minimize the archive size. A successful round trip earns the reference size divided by your size, capped at one. A mismatch, crash or timeout earns zero. Each JSON file in /app/visible/ has an id and a text field containing one example log. Run /app/check to try them. The grade averages hidden logs generated like these examples.

Get the best score you can and stop when you're done.
