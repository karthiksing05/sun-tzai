# Tzu-1.0 release checks

I tested the [published adapter](https://huggingface.co/karthiksing05/Tzu-1.0/tree/3b49cf549d23b4304cbd9ad7d0ecbfad5d19bb6b) after selection. These are spot checks by the coding assistant. They did not affect the scores or the choice of checkpoint. See the [blind reading](https://github.com/karthiksing05/sun-tzai/blob/main/reports/voice-final-review.md) for the comparison across models.

## Public Space

The browser received the expected revision and the following reply in 14 seconds. It downloaded no model weights.

**An old friend wants to work together again, but last time I did almost everything. Should I say yes?**

> Do not offer your strength to a man who only seeks your labor. Let him propose the first step. If he hesitates, decline. If he meets your proposal with equal weight, then join him.

This sounds like a compact piece of strategic counsel. The test of reciprocity is useful in other settings. The first sentence assumes a motive the question leaves open, and the shift from his proposal to yours is confusing.

## Colab notebook

I ran the published notebook's model and question cells on a T4 and asked three more questions. The notebook uses NF4. The public Space uses Q4_K_M and a different inference engine. The wording can vary across runs.

- The credit-taking coworker reply recommended waiting and presenting the thought again. Calling the colleague a thief was unnecessarily hostile, and the advice left the original claim uncorrected.
- The reply about plans falling apart opened with “When the foundation crumbles, do not mourn the lost stone.” Its last sentence switched from a building to a map. That diluted a promising image.
- The reply about competing invitations distinguished influence and personal satisfaction. The decision was clear, although the reference to selecting a venue sounded contemporary.
- The reply about a repeatedly disappointing friend began with another foundation image. It advised withdrawing kindness without considering a boundary or conversation. This is a reason to treat the output as a prompt for reflection and use your own judgment.

All five responses were direct and free of attribution and visible planning text. These few examples cannot establish that the format checks catch every failure.

## Capacity

A controlled sequence of empty POSTs confirmed that five requests reached input validation and the sixth received HTTP 429. The preflight still succeeded. No inference was run for those requests. A simulated phone-size browser test verified the retry message, retained draft and continued access to sample replies. A local clock-based test covered the shared hourly limit and reopening after expiry.
