# Before fine-tuning · what the answers sound like

I read all 52 responses from the local 4-bit MLX Gemma 4 E4B run. The model saw a request for a single Giles quotation and the question. It received no source passages, options or citations.

| Check | Count |
|---|---:|
| Exact complete paragraph, after trimming outer whitespace | 0 / 52 |
| Complete paragraph after folding case and normalizing punctuation | 2 / 52 |
| Normalized match among accepted sections | 0 / 52 |
| Repetitions of the most common reply | 17 / 52 |

The dominant answer sounded like the condensed maxim about subduing an enemy that circulates in quotation collections. It could make sense for a sibling dispute. It was the very same reply for arriving late to auditions. Its wording is absent from this edition. The two normalized matches both gave section 1.18 about deception, once for making posters with three ink colors and once for sending a hasty message.

The hedge dispute produced “A quarrel between neighbors over a hedge is a microcosm of international disputes.” That echoes the question in modern academic language. I would read it as freshly generated commentary. Other responses repeatedly put “a wise general” in front of vague counsel. Military diction alone is a poor indicator of provenance.

This run is a local diagnostic. Its 4-bit MLX weights and inference implementation differ from the Colab training environment. Use a matched base model, decoding rule and candidate list for comparisons among training phases.

## Revised prompt and broad questions

I also read the 52 replies in [the broad pilot](mlx-broad.jsonl). This run uses the updated direct instruction and the new challenge. Both the prompts and the questions changed, so the two pilots cannot isolate an instruction effect.

Eleven answers reproduced a passage exactly. Every one was I.18, “All warfare is based on deception.” None of the 52 outputs matched an accepted answer exactly. Repeating a familiar line can produce a respectable-looking quotation rate and no useful matches. The constrained advice pool excludes I.18.

For a lasting decision made in anger, the model replied “When you are angry, do not act.” I would take that for a modern paraphrase. It gives sound advice but lacks the image and cadence of XII.18. The reply “The passage you are referring to is not available to me” for an argument that had gone on for ages sounds like an assistant discussing its limitations. The answer about a journey of a thousand miles reads like a borrowed proverb. Neither belongs in this collection. This is why serving uses verified passages and evaluation also tests unguided recall.
