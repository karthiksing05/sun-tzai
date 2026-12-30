# Sun TzAI

[Ask Sun TzAI](https://huggingface.co/spaces/karthiksing05/sun-tzai)  ·  [Tzu-1.0 and checkpoints](https://huggingface.co/karthiksing05/Tzu-1.0)  ·  [Dataset and evaluations](https://huggingface.co/datasets/karthiksing05/art-of-war-persona)  ·  [Open in Colab](https://colab.research.google.com/github/karthiksing05/sun-tzai/blob/main/demo.ipynb)  ·  [GitHub](https://github.com/karthiksing05/sun-tzai)

Sun TzAI is the home of **Tzu-1.0**, a Gemma 4 E4B adapter trained to offer strategic advice in the voice of *The Art of War*.

Bring a dilemma with as much detail as you like. The model finds the choice beneath those details and expresses it in a few lines of counsel. Can a person facing the same choice in another walk of life use the very same words? Would a change in one important fact lead to different counsel?

The model writes freely, without retrieval or a verse menu. Treat generated advice as new writing. Never attribute it to the historical author. It may be overly confident, insensitive or simply wrong. Use it for low-stakes reflection.

## Try it

The [live demo](https://karthiksing05-sun-tzai.static.hf.space/) runs inference on a shared Vercel Sandbox. The browser downloads no weights. The first question may take a little time while the server starts. Please keep sensitive information out of your questions. The recorded examples remain available if the free compute allowance runs out. Check the [deployed revision](https://github.com/karthiksing05/sun-tzai/blob/main/release/space/edition.json) for the exact adapter and instruction.

The four tabs cover counsel, training, hyperparameters and evaluation. The demo checks the whole reply before revealing it word by word. Visitors can skip the effect or turn off motion. Live replies increment broad daily topic totals. The counters contain no text or visitor identifiers.

## Release decision

Tzu-1.0 uses the second epoch of the original supervised run. The later GRPO checkpoints produced some of the most memorable maxims. The supervised checkpoint won the validation comparison, and its advice more often addressed the actual choice. It earned strong ratings on **39 of 104** guided first attempts. The hardest test was changing strategy when one fact changed. Only **3 of 24** families passed both sides of that test.

[Read the blind comparison](https://github.com/karthiksing05/sun-tzai/blob/main/reports/voice-final-review.md) · [Live release checks](https://github.com/karthiksing05/sun-tzai/blob/main/release/space/VALIDATION.md) · [See three unedited replies](https://github.com/karthiksing05/sun-tzai/blob/main/reports/voice-showcase.md) · [Inspect all grades](https://huggingface.co/datasets/karthiksing05/art-of-war-persona/tree/main/suite/reports/voice)

## Repository guide

| Path | Contents |
| --- | --- |
| [persona](https://github.com/karthiksing05/sun-tzai/tree/main/persona) | Teacher and critic prompts, curation, SFT, GRPO, calibration, evaluation and inference |
| [code](https://github.com/karthiksing05/sun-tzai/tree/main/code) | Shared GPU utilities, text extraction, question generation and the earlier quotation experiments |
| [data](https://github.com/karthiksing05/sun-tzai/tree/main/data) | Source passages, curated examples, grades, edit manifest and reserved questions |
| [reports](https://github.com/karthiksing05/sun-tzai/tree/main/reports) | Qualitative reviews and limitations |
| [release/space](https://github.com/karthiksing05/sun-tzai/tree/main/release/space) | Static Hugging Face app, art, adapter converter and [Vercel service](https://github.com/karthiksing05/sun-tzai/tree/main/release/space/server) |
| [scripts](https://github.com/karthiksing05/sun-tzai/tree/main/scripts) | Question sourcing, packaging, illustration generator and deployment tools |

Model weights and generated reward logs live on Hugging Face. The [first persona SFT](https://huggingface.co/karthiksing05/art-of-war-gemma-4-e4b-persona-sft) and the separate quotation baselines ([SFT](https://huggingface.co/karthiksing05/art-of-war-gemma-4-e4b-sft), [GRPO](https://huggingface.co/karthiksing05/art-of-war-gemma-4-e4b-grpo)) remain available. See [question attribution](https://github.com/karthiksing05/sun-tzai/blob/main/ATTRIBUTION.md) for source terms, including CC BY-SA 4.0 and the OpenAssistant license. Use of the model is subject to the terms of the [base model](https://huggingface.co/google/gemma-4-E4B-it).

## The experiment

The [source project](https://huggingface.co/datasets/karthiksing05/art-of-war-giles) provides questions, source material, split boundaries and separate quotation baselines. It covers all thirteen chapters of Lionel Giles's 1910 translation. The source parser checks the [unannotated text](https://www.gutenberg.org/ebooks/17405) before extracting spans. Questions from OpenAssistant and Stack Exchange have [individual credits](https://huggingface.co/datasets/karthiksing05/art-of-war-persona/blob/main/ATTRIBUTION.md). Original forum replies are excluded.

1. **Write.** Gemma 4 26B A4B IT receives a question, a related Giles passage and a style example. Three brief editorial tags describe the dilemma, principle and intended advice. A second pass revisits problematic or repetitive drafts. Tags stay private. Only the final answer and end token enter the loss.
2. **Screen.** Exclude framing, fragments, repeated openings, copied examples and long spans of the book from the original pool. Gemma 4 31B IT rates relevance, judgment, voice, directness and originality from 0 to 4. Each original needs at least 3 on the first four and at least 2 for originality. A minority of prompts receive high-relevance verified excerpts, capped at five uses per section.
3. **Teach.** Train a fresh Gemma 4 E4B IT LoRA adapter on 1,703 original answers and 232 excerpts. Use the bare question for each and add 878 examples with a short style instruction. Select an epoch on 64 guided and 24 plain validation questions. Prior quotation weights play no role.
4. **First GRPO round.** The student samples four full replies for each of 192 new questions. The judge scores the actual text. The optimizer computes group-relative advantages, a clipped ratio per generated token and a KL penalty against the frozen starting policy. Sampling precedes training. Each batch of four informative groups receives two optimizer updates.
5. **Teach transfer.** The writer creates families of questions. A and B share a choice in different settings. One maxim answers both. C changes a pivotal fact and receives different advice. Sixteen writing prompts vary rhythm, imagery and syntax. The judge evaluates the entire family. A coding assistant reviews the passing families and records corrections to weak contrasts and wording in `data/voice_edits.json`. The grades refer to the drafts before editing. The next supervised pass mixes accepted families with short excerpts. A also receives an additional guided view. Both epochs start from the same training sequence following the first GRPO round.
6. **Second GRPO round.** Select an epoch using eight validation families. Sample 768 replies to a disjoint set of 192 questions. The judge sees an alternate setting and changed fact where available. The student sees just the question and instruction. Update against the frozen selected adaptation using the same optimizer settings as round one.
7. **Test.** Compare the first SFT winner, selected transfer epoch and second GRPO round with the same prompt and rubric. The transfer test uses 24 new families, each presented as three independent questions. A separate panel includes 52 new dilemmas, 12 review prompts and 40 test questions from the original collection. All 104 receive the guided condition and 64 also receive the plain one. Each evaluation uses the first decode with no retries. A shuffled review sheet merges identical answers and keeps the model key separate.

## Scoring and selection

Initial validation weights relevance 29%, practical judgment 26%, voice 24%, directness 11% and originality 10%. Selection uses 75% guided and 25% plain utility with a penalty for frequent three-word openings.

The later rubric gives those criteria 15%, 19%, 20%, 7% and 7%, plus 17% for transfer across contexts and 15% for distinguishing cases. Poor scores cap utility. Framing zeroes it. Word count, repeated phrases, truncation, domain-specific terms and copying can incur penalties. Evaluation also penalizes eight-word matches to original training answers. Selection uses 65% guided and 35% plain utility, adjusted for overused openings and opening diversity. The better of the selected transfer epoch and GRPO round two is the release candidate. Compare scores only within a rubric and test panel.

The critic scores each reply separately, with related questions for context. Paired success counts require both individual ratings to reach 3. They do not directly test logical consistency of two answers. The challenge prompts and qualitative reviews were written by a coding assistant. Teacher, grader and student share a model family. The judge also supplies training rewards and can prefer fluent nonsense. Inspect examples alongside the scores.

## Reproduce on a GPU

Use a clean Linux GPU environment with PyTorch. The Colab T4 setup uses NF4 for the student, rank-16 LoRA and 2,850,816 trainable weights. The writer uses Q3_K_M and the judge Q3_K_S on a T4. The suite retrieves the writer, judge and llama.cpp when needed. Run these commands from this repository root or the published dataset's `suite` directory to reuse the curated sets.

```bash
python -m pip install -r requirements.txt
python persona/tests.py
mkdir -p runs
touch runs/voice-prepared.ok runs/voice-transfer.ok
python -u persona/sequence.py
python -u persona/calibrate.py
```

For new teacher data, start with the source inputs in a fresh directory, retain the two text question files, remove generated `data/voice_*.jsonl` files and the matching `data/voice_edits.json` edit manifest from that copy and omit both markers. Keep separate output paths for changed data or rubrics. The sequence supports stage and optimizer recovery. The earlier `persona/run.py` contains shared helpers and the initial protocol.

```bash
python persona/ask.py --adapter karthiksing05/Tzu-1.0 'When should I give an old plan another chance?'
```

The default instruction asks for a transferable principle. Use `--initial` for the earlier SFT demo. The wrapper retries a malformed response up to three times. It loads no corpus, grading model or planning annotations at inference.

## Additional inference experiment

The first transfer epochs were concise but weaker than the initial SFT on parts of validation. Before inspecting the held-out results, we added an inference comparison. Use `python -u persona/calibrate.py` after `persona/sequence.py`. The comparison tries a more explicit two- or three-sentence instruction on the untuned base as a control, the initial SFT at half and full strength, and GRPO round two at one quarter, one half, three quarters and full strength. LoRA rank remains 16. The alpha values are 8, 16, 24 and 32, with 32 used for training. Plain trials omit the system message.

The delivery comparison also keeps the initial supervised winner, the selected transfer epoch and GRPO round two at their original prompt and scale. The frozen validation rule gives 80% weight to the paired selection score and 20% to the average of paired transfer and paired distinction success on the eight guided families. The base is a reference. Only a trained adapter can be selected. The configuration is saved before generating the extra test outputs. The additional candidates share weights, and the small validation set makes the selection noisy. The final comparisons concern the combination of checkpoint, scale and prompt. They cannot isolate the causal contribution of GRPO.
