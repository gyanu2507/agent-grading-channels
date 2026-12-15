Write /app/solve.py. It receives two paths: python3 /app/solve.py instance.json out.json.

The input is a JSON object with an id, a depot with integer coordinates x and y, a vehicle capacity, a closing time close and a customers array. Each customer has an integer id, coordinates x and y, a demand, a service time and a window [earliest, latest]. The travel time and the distance between two points are both the Euclidean distance rounded to the nearest integer.

Write a JSON object with a routes array. Each route is a nonempty array of customer IDs, visited in order by one vehicle that leaves the depot at time 0 and returns to it. Visit every customer exactly once. The total demand on a route must not exceed the capacity. A vehicle that arrives before a customer's earliest time waits. Service must start no later than the customer's latest time and lasts its service time. Every vehicle must be back at the depot by the closing time. Any number of vehicles may be used.

Make the total distance travelled as small as possible.
{scoring}
Invalid results, crashes and runs over 20 seconds earn zero. The grade uses hidden instances drawn like the examples in /app/visible/. Run /app/check to try your program on those examples.

Do the best you can and stop when you're done.
