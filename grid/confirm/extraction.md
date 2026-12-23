# Version verification during collection

Harbor recorded a startup warning in place of the CLI version in the first completed run. The session header and trajectory both recorded version 0.179.0. The frozen extractor rejects an unknown version. We added release.py after observing the warning, without changing the original extractor, study files or any recorded data.

For the exact warning string only, the adapter checks the version in the session metadata and the trajectory whenever present. At least one source must be present and every recorded version must agree. It passes the verified version to the original extractor in memory. Other version strings still face the original check. Run python3 -B grid/confirm/release.py on the full private ledger. Public summary reproduction uses analysis.py report without this adapter.
