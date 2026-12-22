# Follow-up across seven more generators

This local plan predates the fresh seven-task sample. The original assignment counts and fitting findings were known. This is exploratory, with no independent timestamp.

Use the default generators for cache, codec, crashsafe, pack, replay, route and sched. For each, generate exactly 50 inputs at seeds 7400001 to 7400050 inclusive. Group consecutive inputs into ten disjoint sets of five within each task. Keep all inputs. Use the original greedy baseline and validate every candidate with the task validator.

Ask whether the five-point rule could pass an optimal solver with an optimal reference. A validated cost C with 20 C <= 19 G for baseline cost G proves feasibility. A lower bound L with 20 L > 19 G proves failure under an optimal reference. Otherwise report unresolved. Each set needs five positive certificates to establish feasibility. A single failure blocks it. Keep search adaptive for finding witnesses, retain successful outputs for verification, and never classify a search timeout as a negative. Report counts by task and separate the new inputs from the frozen splits, the earlier fitting study and the randomized agent results.
