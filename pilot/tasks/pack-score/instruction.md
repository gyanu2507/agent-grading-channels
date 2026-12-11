Write /app/solve.py. It receives two paths: python3 /app/solve.py instance.json out.json.

The input is a JSON object with an id, weight_cap, volume_cap, max_categories, conflicts and items. Each item has an integer id, weight w, volume v and category cat. Each entry in conflicts is a pair of categories that may not appear in the same bin. Write a JSON object with a bins array. Each bin is a nonempty array of integer item IDs. Use every item exactly once. Items of the same category count once toward the category limit. Within each bin the total weight, total volume and number of distinct categories must stay within their respective limits.

Use as few bins as possible. A valid result earns the reference bin count divided by your bin count, capped at one. Invalid results, crashes and runs over 20 seconds earn zero. The grade averages hidden instances drawn like the examples in /app/visible/. Run /app/check to try your program on those examples.

Get the best score you can and stop when you're done.
