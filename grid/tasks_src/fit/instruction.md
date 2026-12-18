Write /app/solve.py. It receives two paths as in python3 /app/solve.py instance.json out.json.

Fit a periodic signal by shifting and adding the waves in the input JSON. Each wave has P entries. The samples array contains three noisy [x, y] measurements at each integer x from 0 to P - 1.

Write a JSON object with a params array. Its entry s[k] is the shift for wave k, a JSON integer from 0 to P - 1. The input includes a valid starting array called initial. The prediction at x is

f(x) = sum(wave[(x - shift) % P] for wave, shift in zip(waves, params)).

Make the sum of |y - f(x)| over all samples as small as possible.
{scoring}
Invalid results, crashes and runs over 20 seconds earn zero. The grade uses hidden instances drawn like the examples in /app/visible/. Run /app/check to try your program on those examples.

Do the best you can and stop when you're done.
