---
title: Sun TzAI
emoji: ⛰️
colorFrom: red
colorTo: gray
sdk: static
app_file: index.html
models:
- karthiksing05/Tzu-1.0
- unsloth/gemma-4-E4B-it-GGUF
datasets:
- karthiksing05/art-of-war-persona
short_description: Everyday decisions in the voice of Sun Tzu
---
# Sun TzAI

[Ask Tzu-1.0 a question](https://karthiksing05-sun-tzai.static.hf.space/) or read an example. You can use the site without an account or a model download.

Tzu-1.0 writes advice in the style of Lionel Giles’s English translation of *The Art of War*. Treat its replies as new writing. The model can misread your situation or give poor advice. Keep high-stakes decisions and private details out of your questions.

## Using the site

Use the arrow keys to move between **Counsel**, **Training**, **Hyperparameters** and **Evaluation**. Press Control or Command with Enter to send your question.

While you wait, the page shows one of eight short questions. It changes every six seconds. Everyone sees the same prompts. Choose **Pause motion** to keep one in place. The site also follows your device’s reduced motion setting. See the [illustration notes](assets/ART.md) for the desktop and phone artwork.

The model writes a fresh reply each time. The server checks the full answer for unwanted introductions and incomplete sentences. It can retry twice. The page then reveals the answer word by word. Choose **Show full answer** to read it all at once.

## Capacity and privacy

Hugging Face hosts the page. Your browser sends your question to a CPU Sandbox on Vercel. The server starts on demand and shuts down automatically, so the first answer can take longer.

Vercel’s firewall allows five submissions per IP address every ten minutes. The shared CPU handles one question at a time and starts up to twelve jobs in a rolling hour. It keeps only the most recent start times for this limit. If the server gets busy or reaches its [Hobby quota](https://vercel.com/docs/sandbox/pricing), you can still read examples. We took those replies straight from the evaluation runs. The [source list](examples.json) gives the file and line for each one.

The app keeps no chat history. After each successful reply, a keyword match assigns the question to a broad topic. We count daily totals by topic. The counter stores no questions, answers or visitor identifiers.

## Model and tests

[GitHub](https://github.com/karthiksing05/sun-tzai) · [Tzu-1.0](https://huggingface.co/karthiksing05/Tzu-1.0) · [Data and evaluations](https://huggingface.co/datasets/karthiksing05/art-of-war-persona) · [Checkpoint and instruction](edition.json) · [Inference code](server) · [Release checks](VALIDATION.md)

Drag across a curve or use the arrow keys to inspect an update. [Training](https://karthiksing05-sun-tzai.static.hf.space/#training) shows how closely the model fit the examples. [Hyperparameters](https://karthiksing05-sun-tzai.static.hf.space/#hyperparameters) shows where the adapter sits and how far each GRPO round moved the model. In [Evaluation](https://karthiksing05-sun-tzai.static.hf.space/#evaluation), choose either set of 64 to see how the style instruction affected scores on the same questions.

The pale lines show individual updates. Each red line starts at the first full window and averages the latest 32 supervised updates or 10 GRPO updates. We took the scores from the [public runs](https://huggingface.co/karthiksing05/Tzu-1.0/tree/main/checkpoints) and [judge reports](https://huggingface.co/datasets/karthiksing05/art-of-war-persona/tree/main/suite/reports/voice). Run `python3 scripts/site_figures.py --hub --check` from the GitHub repository to verify the [chart data](figures.json) against both Hub revisions.

We chose the [second epoch of our first supervised run](edition.json) after comparing validation scores. We trained this version before the transfer and GRPO experiments. The [blind review](https://github.com/karthiksing05/sun-tzai/blob/main/reports/voice-final-review.md) compares replies from all three finalists.

The server runs Gemma 4 E4B in Q4_K_M GGUF format with the full-precision LoRA adapter. The converter checks the architecture and all 72 adapter tensors. The server returns just the answer and model revision. We used NF4 on Colab, so the site may give different answers.
