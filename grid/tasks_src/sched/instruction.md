Write /app/solve.py. Run it as python3 /app/solve.py instance.json out.json.

The JSON input contains an id, a positive machine count (machines), a setup matrix and a jobs array. Each job has an integer id, a family index, a release time, a list after of predecessor IDs, a list eligible of machine indices, and a list d of positive integer durations. The job may run only on a machine in eligible, and d[i] is its duration on machine eligible[i]. Machines are numbered from zero. Precedence forms a directed acyclic graph.

Write a JSON object with a schedule array. Give each job one record with integer fields job, machine and start. A job starts no earlier than its release time and occupies its machine continuously for its duration on that machine. Every predecessor must finish before or exactly when its successor starts. On each machine, when a job of family a is followed by a job of family b, the second job starts at least setup[a][b] after the first one finishes. setup[a][a] is zero. The first job on a machine needs no setup.

Make the last finish time as early as possible.
{scoring}
Invalid results, crashes and runs over 20 seconds earn zero. The grade uses hidden instances drawn like the examples in /app/visible/. Run /app/check to try your program on those examples.

Do the best you can and stop when you're done.
