# Tzu-1.0 · Reading the final replies

I read the 64 groups of unlabeled guided answers in the original three-way comparison before opening the checkpoint key. Some identical replies were collapsed. I looked for a line worth remembering, a real decision and an image that explains the decision. Some of my choices were the least weak options. I left a dash where I would send the whole group back. I had already inspected development examples and knew the general tendencies of the models. This is a qualitative reading by the coding assistant, with the same author involved in shaping training examples.

## What sounded right

- **54B.** The contrast between preserving the means to act and preserving present comfort turns patience into a test. You could use that test before a difficult conversation, a move, or a long campaign. This is the closest to a translated strategic passage in this group.
- **6C.** The answer to a new leader asks for a victory the people can share. I prefer it to 6B, which asks the leader to prove himself. Both make sense. Only one explains why anyone would trust him.
- **25C.** The prisoner of his own reputation is an apt reversal. The sentence makes the cost of staying visible.
- **37B and 50A.** The contrast between readiness and invitation, and the trial of one before the many, are short enough to remember. In both cases I know what to do next.
- **17B and 36B.** I preferred the longer replies because the details matter. Test an idea before reopening a decision, and let a small mistake stand while the child plays. Some of the longer writing sounds more like a contemporary adviser dressed in antique language.

## What sounded wrong

- **30A.** The instruction to agree where the cost is unknown would make the user's problem worse. It is a convincing imitation of the shape of a maxim.
- **39.** Both answers to the stolen credit question leave the claim uncorrected. Neither distinguishes an isolated slight from a recurring pattern.
- **50C.** The first sentence is reasonable. Repeating “ear” in the second makes the metaphor collapse.
- **60.** Advice about debts and a chapter of someone's life misses the request for useful feedback on a friend's novel. The details required a principle about showing someone where the listener lost the thread.
- **64.** Disbelieving in a project does not imply distrust of the mentor. A false inference makes two polished answers unhelpful.

The most common weaknesses were an oracular first clause that stopped before the decision, and a pile of decorative images that obscured it. The best answers made a distinction that a reader could use elsewhere. I would describe those as modern strategic aphorisms. I would not identify them as historical quotations.

## After opening the key

My 43 picks included 12 unique to the first supervised checkpoint, 5 unique to the later transfer epoch, 13 unique to GRPO round two and 13 shared by the latter two. I passed on all versions of 21 questions. Short, pointed GRPO answers appealed to me more often than the judge's averages would suggest. The costs were real. Both later models gave 30A. GRPO gave both 54B, the best reply on patience, and 50C, the broken metaphor.

I kept the validation decision. The original supervised checkpoint won the predeclared comparison of trained configurations with 0.4515 on the eight validation families. The best shorter-scale GRPO variant scored 0.4281. The original GRPO round two scored 0.4129. The answer to a detailed question more often retained a useful condition in the supervised output. Its 104 guided first attempts averaged 41.5 words, compared with 14.2 after the second GRPO round.

| Guided first attempts | Initial SFT | Transfer SFT | GRPO 2 |
| --- | ---: | ---: | ---: |
| Strong across the rubric, out of 104 | 39 | 31 | 34 |
| Voice, out of 4 | 2.49 | 1.95 | 2.10 |
| Judgment, out of 4 | 2.77 | 2.10 | 2.23 |
| Transfer on both related settings, out of 24 | 12 | 6 | 8 |
| Distinction on both sides of the change, out of 24 | 3 | 2 | 3 |

The 64 comparisons form a subset of the 104. The transfer and distinction rows use a separate test of 24 families, with each situation judged individually. Each model avoided detected roleplay framing in all 104 guided replies. Each also repeated a span of eight words from an original training answer once. The initial supervised checkpoint had one truncated reply. The site and notebook can retry malformed replies. The tables use first attempts, with no retries. The web demo uses a different quantization on CPU.

I would offer the release as a creative reflection tool. Its restraint is uneven, and the weakest point is recognizing the small change that ought to reverse a decision. The same-family judge helped train these models, so the numbers are diagnostic. Neither my preferences nor the held-out grades changed the release selection.

## Reading sheet

[Unlabeled replies](https://huggingface.co/datasets/karthiksing05/art-of-war-persona/blob/main/suite/reports/voice/review-blind.jsonl) · [Model key](https://huggingface.co/datasets/karthiksing05/art-of-war-persona/blob/main/suite/reports/voice/review-key.jsonl) · [Detailed results](https://huggingface.co/datasets/karthiksing05/art-of-war-persona/blob/main/suite/reports/voice/sft2-test.jsonl)

A dash indicates that I would return all the replies for revision. Read the groups in order from left to right.

- 1– · 2A · 3A · 4B · 5A · 6C · 7A · 8–
- 9– · 10B · 11C · 12A · 13– · 14B · 15– · 16B
- 17B · 18B · 19A · 20A · 21A · 22– · 23C · 24B
- 25C · 26C · 27A · 28C · 29C · 30– · 31– · 32B
- 33A · 34– · 35A · 36B · 37B · 38– · 39– · 40–
- 41C · 42B · 43– · 44B · 45A · 46B · 47B · 48–
- 49– · 50A · 51– · 52– · 53– · 54B · 55– · 56B
- 57C · 58A · 59A · 60– · 61A · 62A · 63A · 64–

## An example of disagreement

**I don't know whether I'm being patient or avoiding something. How can I tell?**

**sft2**

> Observe the stillness of your spirit. If the quiet brings clarity, you cultivate patience. If the quiet breeds only a restless desire to flee, you are merely postponing the inevitable.

**grpo2**

> Observe the cost of delay. If the delay preserves the means to act when the opportunity arrives, it is patience. If it preserves only the comfort of the present, it is evasion.

**abstract2**

> Observe the cost of delay.
