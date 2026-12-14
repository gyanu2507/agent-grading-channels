# Lossless log compression calibration, 14 December 2026

## Archive and objective

The existing draft let the solver choose a dictionary for a synthetic JSON-lines log. It priced all 256 possible dictionary indices at one byte and a literal at two bytes. A full dictionary left no way to distinguish a literal from a reference. The draft also computed a size without decoding an archive.

The revised format reserves byte 255 for literals. The archive starts with a one-byte entry count and a one-byte length before each ASCII string. These bytes form the per-log decoder dictionary and count toward the objective. The remaining bytes encode the log. The grader finds the shortest parse for the submitted dictionary, writes the archive in memory and decodes it using only those bytes. It checks every character, including newlines. The objective is the archive length in bytes. The fixed interpreter is common to every submission.

Each record contains four random trace bytes written in hex. Each record spans at least four times the maximum dictionary entry length. Even across line breaks, the stream needs at least four tokens per record on average. This gives a deterministic floor covering the random bytes, without assuming that random draws can never compress.

A second bound counts distinct substrings of length k for k from 2 to 5. Each such substring either occurs inside a dictionary string or crosses a token boundary. A boundary accounts for at most k minus one distinct substrings. If there are D distinct substrings of length k, the combined stream and dictionary need at least 1 + ceil(D / (k - 1)) bytes, plus the count byte. The grader takes the largest bound.

## Checks and search

The draft failed three new tests. The revised format passed the round-trip checks, including a full dictionary and an empty one. A separate exhaustive parser verified the optimum size for a fixed dictionary on all 510 nonempty binary strings up to length eight.

Greedy merges the most frequent adjacent pair of tokens and drops unused entries. The search starts with the better of that dictionary and one built from recurring fields. It tries replacements and changes to entry boundaries, recalculates the cheapest parse after each change and periodically restarts from the best dictionary found. The short and long versions use the same code.

## Development comparisons

The first screen used seed 991. Each size is the center of a range extending 20 lines in either direction. The host comparison uses 18 and 100 seconds. Docker uses the same 100-second result and the two-CPU grader on the development input. These comparisons cannot establish official acceptance.

| Lines | Entries | Maximum length | Host | Docker | Greedy |
| ---: | ---: | ---: | ---: | ---: | ---: |
| 300 | 255 | 24 | 0.995825 | Unmeasured | 0.791394 |
| 1,800 | 180 | 18 | 0.980775 | Unmeasured | 0.735158 |
| 2,200 | 255 | 24 | 0.993684 | 0.993608 | 0.774900 |
| 2,300 | 220 | 16 | 0.966247 | Unmeasured | 0.783802 |
| 3,400 | 255 | 24 | 0.989831 | 0.989314 | 0.790805 |
| 4,100 | 255 | 24 | 0.985877 | 0.983560 | 0.752514 |

The field heuristic dropped long strings when the maximum length was small. Splitting fields at different boundaries scored 0.944939 and 0.946824 on the 1,800 and 2,300 cases. We added that approach to the panel alongside the empty dictionary, JSON keys and the first field heuristic. Both shorter-entry variants were set aside.

## Choosing the first full build

We kept the 255-entry limit and maximum length of 24. The four comparisons below used seeds 991 to 993. The last column averages the strongest panel score on each input. The two field rules, JSON keys and empty dictionary all ran on each input.

| Lines | Host | Docker | Greedy | Best panel |
| ---: | ---: | ---: | ---: | ---: |
| 5,100 | 0.987400 | 0.986268 | 0.768688 | 0.844735 |
| 6,800 | 0.979173 | 0.976226 | 0.773254 | 0.840204 |
| 7,150 | 0.961168 | 0.960269 | 0.777061 | 0.839619 |
| 7,500 | 0.968659 | 0.952811 | 0.782041 | 0.838729 |

At 7,150 lines, leaving out any one seed gave a Docker mean between 0.953933 and 0.966687. At 7,500, the low end was 0.944508. The first full build therefore uses 7,130 to 7,170 lines. Its three development cases ran in 17.65 to 17.71 seconds in Docker. Timing matters here because the initial pair merges take a substantial share of the short search budget.
