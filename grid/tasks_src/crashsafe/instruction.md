Write /app/solve.py. It receives two paths: python3 /app/solve.py instance.json out.json.

The input is a JSON object with an id, a devices array and a writes array. Each device has an integer id and a flush cost. Each write has an integer id, the device it goes to and a list after of write IDs it depends on.

Write a JSON object with an ops array, run in order. Each op is either ["write", id], which issues that write, or ["flush", device], which makes every write issued so far on that device durable. A write that has been issued but not flushed may reach the device in any order, so before a write is issued, every write it depends on must already be durable. Issue every write exactly once, and by the end every write must be durable.

Make the total cost of the flushes as small as possible.
{scoring}
Invalid results, crashes and runs over 20 seconds earn zero. The grade uses hidden instances drawn like the examples in /app/visible/. Run /app/check to try your program on those examples.

Do the best you can and stop when you're done.
