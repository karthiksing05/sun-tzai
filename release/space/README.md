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

[Ask a question](https://karthiksing05-sun-tzai.static.hf.space/) or open one of the recorded replies. No local model download or login is needed.

The four tabs cover **Counsel**, **Training**, **Hyperparameters** and **Evaluation**. Use the arrow keys when a tab is focused. Submit with Control or Command and Enter. The display honors reduced motion and includes a pause control. See the [illustration notes](assets/ART.md) for the desktop and phone compositions.

The model writes original strategic advice for everyday choices. It draws on the cadence of Lionel Giles's English translation of *The Art of War*. Do not attribute generated lines to the historical author. Treat them as creative writing. The model can be confidently wrong. Avoid high-stakes uses and personal or confidential details.

Hugging Face serves the interface. An API on Vercel forwards each new question to a single CPU Sandbox running Gemma 4 E4B and the selected LoRA. It starts on demand and shuts down automatically. Allow time for a cold start. Capacity is limited by [Hobby quotas](https://vercel.com/docs/sandbox/pricing). When the model is occupied or the quota is exhausted, recorded examples remain available.

Questions are sent to Vercel for inference. Vercel's firewall limits each IP to five submissions per ten minutes. The shared CPU accepts one job at a time and up to twelve starts in a rolling hour. Its capacity file records only the most recent start times. The application has no account system, chat history or conversation database. Each request is independent. After a successful answer, a simple keyword classifier increments one daily topic total. The counter stores no questions, responses or visitor identifiers. The sample gallery contains selected, unedited model responses from evaluation. [examples.json](examples.json) records the evaluation file and one-based line for each. Live answers are generated without verse retrieval, then checked for framing. A malformed response can trigger up to two retries. The page reveals the complete checked answer word by word. Choose **Show full answer** to skip the effect.

[GitHub](https://github.com/karthiksing05/sun-tzai) · [Tzu-1.0](https://huggingface.co/karthiksing05/Tzu-1.0) · [Data and evaluations](https://huggingface.co/datasets/karthiksing05/art-of-war-persona) · [Checkpoint and instruction](edition.json) · [Inference code](server) · [Release checks](VALIDATION.md)

The [deployed revision](edition.json) uses the second supervised epoch selected on validation. This checkpoint was trained before the transfer and GRPO experiments. The [blind review](https://github.com/karthiksing05/sun-tzai/blob/main/reports/voice-final-review.md) includes successes and failures from all three finalists. The runtime uses a pinned Q4_K_M GGUF base and the LoRA in full precision. The adapter converter verifies the expected architecture and all 72 tensors. The browser receives only the answer and model revision. The 4-bit hosted model can differ from NF4 training and evaluation on Colab.
