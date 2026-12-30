# The Art of War · Advice in the words of Giles

Ask an everyday question like “My friend and I keep arguing over the same thing. Should I try to win this one?” A possible reply from III.2 is

> Hence to fight and conquer in all your battles is not supreme excellence; supreme excellence consists in breaking the enemy’s resistance without fighting.

This example illustrates the format. The goal is to find a passage that changes how someone sees a decision. Read military language as historical metaphor. This literary experiment is for low-stakes reflection. It is unsuitable for high-stakes decisions, crisis support or advice about harming others.

## Source and questions

The [Hub dataset](https://huggingface.co/datasets/karthiksing05/art-of-war-giles) covers all 13 chapters, 383 paragraphs and 385 numbers. The [1910 Giles text](https://www.gutenberg.org/ebooks/17405) combines 1.5–6 and 2.13–14. The parser checks the file digest and numbering, joins whitespace and removes emphasis delimiters. In 28 paragraphs it also removes attribution, introductory language or stand-alone list labels. Each possible answer is a contiguous excerpt. The original paragraphs remain available in the provenance files.

[Gemma 4 26B A4B IT](https://huggingface.co/google/gemma-4-26B-A4B-it) saw each historical paragraph in three passes. A second series of eight prompts on 120 selected passages asks for broader personal dilemmas. The first collection includes specific contexts like a friend, a creative project or a struggling team. Separate book-study questions document the entire work. They never train the advice model.

The 86 public questions came from answered threads on OpenAssistant and Stack Exchange. We kept the original wording of 38 prompts and adapted 48 for everyday decisions. Each record has a source ID, author, original prompt, link and license. No original replies appear in the training examples. See [attribution](../ATTRIBUTION.md) and [source records](../data/community.jsonl). Candidate passages for these prompts were proposed by the coding assistant.

The advice pool allows 157 passages across all chapters, including 37 additional options for situational questions. This editorial filter excludes many historical descriptions, fragments and instructions with poor modern applications. The filter cannot guarantee an appropriate response. The broad and situational sets are both checked for duplicates and overlap with the challenge questions.

[Gemma 4 31B IT](https://huggingface.co/google/gemma-4-31B-it) scores the entire response from 0 to 4. A useful score requires guidance someone could apply without further explanation. Fact lookup and book analysis earn zero even if the quotation supplies the correct information. Eight positive/negative controls and eight factual controls check the rubric. Only scores of 3 and 4 qualify. A spot check also excluded [16 weak or unsuitable matches](../data/editorial.jsonl) before splitting. This is a partial manual review by the coding assistant. For public prompts the best of the proposed passages wins. The teacher and judge are separate models in the same family. They may share biases.

## Training and inference

[Gemma 4 E4B IT](https://huggingface.co/google/gemma-4-E4B-it) has 4.5B effective parameters and about 8B total including embeddings. We train rank-16 LoRA adapters on the query and output projections of the last 18 text layers.

**SFT** teaches the same exact passage in three contexts. Each question appears alone, with a short quotation instruction and with eight candidate verses. Only the completion and end token contribute to the loss. No option IDs, citations, explanations, roleplay, attributions or reasoning traces are targets.

**GRPO** uses separate prompts. MiniLM retrieves eight passages from the eligible source and training questions. The student assigns probability to each complete verse under a prefix constraint. At each shared prefix the next-token distribution is normalized over the valid continuations. The resulting probabilities sum to one over complete passages. Deterministic continuations require no model call. The 31B grader scores every available reply in advance. For each prompt the policy samples 16 complete answers with replacement, normalizes rewards within the group and takes two clipped updates with an exact categorical KL penalty to the frozen SFT policy. Flat reward groups provide no preference signal.

**Serving** returns only the highest-probability passage. This guarantees text fidelity within the application. Assess relevance separately. Free generation in the evaluation script tests what the student learned without a list of verses or an output constraint. It can invent or misattribute text.

## Reproduction on Colab

Use a Linux GPU runtime. Colab supplies PyTorch. Run in the suite directory. The T4 path uses bitsandbytes NF4, a Q3_K_M teacher and a Q3_K_S judge. The engine checks the official llama.cpp archive and installs CUDA 12 libraries under the working directory. Model revisions and generation seeds are in the code. Model downloads, quantization and hardware can affect reproducibility.

```sh
python -m pip install -r requirements.txt
python code/source.py
python code/test_pipeline.py
python -u code/run_suite.py --quant
```

To use archived batches, copy `../provenance/generations.jsonl` and `../provenance/general_generations.jsonl`, when available, to `data/` before running. Use `--data-only` to stop after grading the RL choices. Resume by running the same command in the same working directory. Completed stages have markers in `runs/`. Use a fresh working directory if changing inputs or the grading rubric.

```sh
python code/ask.py --adapter PATH_TO_SELECTED_ADAPTER --quant "Should I answer while I'm still angry?"
```

Inference needs the exact training split in `data/train.jsonl`, the reference in `data/verses.json` and the matching adapter. The optional Apple Silicon pilot uses mlx-lm and the earlier situational prompts in `data/pilot_challenge.jsonl`.

## How to read the evaluation

The validation and test splits keep entire generation calls together. The unseen split reserves whole answer sections. Those sections remain accessible in the reference text. A seeded shuffle assigns up to a third of naturally retrieved synthetic training prompts to RL, capped at 512. Only training questions enter the search index. Self-matches are removed for training retrieval. Candidate order is shuffled. Supervised training may insert the target, while evaluation and RL use natural retrieval only. Two epochs per stage are compared on validation. Passage selection accuracy decides, followed by unassisted target hits and unassisted exact quotations as tie-breakers.

The challenge also measures what happens with the plain question and no instruction. The 52 broad challenge questions were prepared separately by the coding assistant with the source visible. Multiple sections can be valid and the references are incomplete. Compare retrieval recall, the nearest-neighbor baseline, constrained relevance, unassisted exactness, response diversity and framing. The blinded review combines identical answers and stores their origins separately. Do not conflate a guaranteed exact quotation with useful advice.

## Retrieval experiment

The SFT and reward pools use the initial MiniLM search over the text and training questions. On validation it found the reference in the top eight for 321 of 687 prompts. For the seven sections with no training examples in the unseen test it returned zero of the 146 references. This motivated an additional search experiment before any student evaluation.

The coding assistant wrote short [theme descriptions](../data/themes.txt) for every eligible section. These are search metadata. They are never shown to the student and never become part of an answer. The writer had already seen evaluation material. Treat these results as assisted retrieval diagnostics. The broad challenge is especially susceptible to shared phrasing.

We tested 21 blends on validation. The best top-eight recall came from 40% nearest example or verse, 40% theme or verse and 20% average training-question embedding. A separate five-fold validation test hid entire sections from the search examples to compare ways of handling a missing example. Falling back to the theme or verse instead of the verse alone improved recall from 41 to 133 out of 687. That fallback is used in the locked search lists for base, SFT and GRPO. Performance on unseen sections remains poor.

| Top-eight reference recall | Initial search | First theme blend | Final blend |
|---|---:|---:|---:|
| Validation | 321 / 687 | 383 / 687 | 383 / 687 |
| Test | 273 / 650 | 355 / 650 | 354 / 650 |
| Unseen | 0 / 146 | 5 / 146 | 11 / 146 |
| Broad challenge | 39 / 52 | 49 / 52 | 49 / 52 |

The match counts above measure retrieval only. Compare the final blend's top result with the student's selection from the same eight. The training options were generated before this retrieval change. Use `python code/theme_search.py --tune` and `python code/cold_validation.py` to repeat the validation studies. Run `python code/judge_eval.py` after the main suite to grade selected replies against the question itself. The same 31B model supplies the reward and secondary ratings, so these ratings are not independent confirmation.

## Execution details

Colab ran the teacher and judge sequentially on a Tesla T4. Student loading uses the default attention implementation for each component. Forcing SDPA on the Gemma audio tower failed before inference. Supervised training groups similarly sized examples within each eight-example update and evaluates the mean loss per example. Evaluation batches shared prefixes and uses left padding with an attention mask.

In a diagnostic before training, the first 57 validation examples were evaluated with two batch layouts. The selected section agreed on 57/57 and the raw text on 43/57. Both layouts had identical exact-hit flags on those examples. Quantized free generation can be sensitive to batching. All reported Colab phase comparisons use the same batched evaluator.

To use a cached search index in a Python session, import `VerseAdvisor` from `code/demo.py` with the code directory on the module path. Its top search result and eight-item candidate set were checked against all 52 precomputed challenge lists.
