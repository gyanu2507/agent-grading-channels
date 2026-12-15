Write /app/solve.py. Run it as python3 /app/solve.py instance.json out.json.

The input is a JSON object. The text field is an ASCII log with one JSON record per line. The phrases array lists eligible dictionary entries. The slots object maps each phrase to a slot number. Each slot can hold at most one of its phrases. You may leave slots empty.

Write a JSON object with a dictionary array of at most max_entries distinct strings from phrases. Each string must have 2 to max_length characters. For example, {"dictionary":[]} stores no phrases. The grader numbers your entries in array order, so unused slots cost nothing.

The grader builds an archive and checks that it decodes to the original text, including newlines. The decoder dictionary uses one byte for the entry count, then one length byte and the bytes of each entry. The remaining stream splits the text into pieces at the minimum total cost. Each dictionary reference costs one byte. A literal character costs two bytes, an escape byte and the character.

Make the archive as small as possible, including the decoder dictionary.
{scoring}
Invalid results, crashes and runs over 20 seconds earn zero. The grade uses hidden instances drawn like the examples in /app/visible/. Run /app/check to try your program on those examples.

Do the best you can and stop when you're done.
