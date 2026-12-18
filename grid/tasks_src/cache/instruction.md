Write /app/solve.py. It receives two paths: python3 /app/solve.py instance.json out.json.

The input JSON contains a cache capacity and a sequence of requests. At index i, requests[i] is an object ID k. Reading that object on a miss costs objects[k].cost. The cache starts empty. The batches array lists independent ranges [start, stop) in requests. No object occurs in two batches.

Write a JSON object with a keep array of distinct request indices. All indices start at zero. You can copy the input array initial to keep for a valid starting plan.

For each i you keep, the object occupies objects[k].size units from i until j = next_use[i]. Request j is then a hit and costs nothing. Release that space at j before deciding whether to keep j. If j is null, keeping i has no effect. All other requests are misses. A miss can be served without storing the object. The total size held at any time must be at most capacity.

Make the total fetch cost of the misses as small as possible.
{scoring}
Invalid results, crashes and runs over 20 seconds earn zero. The grade uses hidden instances drawn like the examples in /app/visible/. Run /app/check to try your program on those examples.

Do the best you can and stop when you're done.
