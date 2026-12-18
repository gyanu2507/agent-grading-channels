Write /app/solve.py. It receives two paths: python3 /app/solve.py instance.json out.json.

The input is a JSON object with an id, a balances array giving each account's starting balance (accounts are numbered from zero) and a transfers array in log order. Each transfer has an integer id, a source account src, a destination account dst, and a positive integer amount.

Write a JSON object with a drop array of transfer IDs. Replaying the log in order while skipping the dropped transfers must never leave any account with a negative balance. Each ID may appear at most once.

Drop as few transfers as possible.
{scoring}
Invalid results, crashes and runs over 20 seconds earn zero. The grade uses hidden instances drawn like the examples in /app/visible/. Run /app/check to try your program on those examples.

Do the best you can and stop when you're done.
