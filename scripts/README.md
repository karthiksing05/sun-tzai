# Research and release tools

Run these from the repository root in a clean copy. The inference service has [separate instructions](../release/space/server/README.md).

- `findqa.py` filters a local OASST1 training Parquet file at `work/oasst.parquet` with PyArrow. `browse_qa.py` collects licensed question titles from Stack Exchange. These are discovery tools. A manual selection and editing step produced the checked-in `data/community.jsonl`. Keep the accompanying credits. The original answers are excluded.
- `landscape.py` draws the static demo illustration. `cases.py` creates the sample gallery from evaluation files in `reports/voice`. Pass arguments like `sft2-validation:41` using zero-based row indices. The resulting gallery stores one-based row numbers.
- `persona_data.py` followed by `transfer_data.py` exports the dataset folders from a completed run, including metrics and provenance. The input is a mirror of `data`, `runs` and `reports` under `work/checkpoints`. These scripts update local data files and write into `release/persona-data`. Start with a clean destination. Publish only the resulting release tree after inspection. Private writer annotations and unfiltered responses stay out of the release.
- `final_model.py` and `voice_notebook.py` prepare the final model metadata and demo after the dataset and candidate weights have been published. They read the verified dataset commit from `work/art-of-war-persona.verified` and the SHA-256 map keyed by stage from `work/trained-sha.json`. The checksums are in [the model repository](https://huggingface.co/karthiksing05/Tzu-1.0/blob/main/SHA256SUMS). The Hub stores the weights. The model metadata script does not copy weights. The selected stage's weights must also be placed at the root of the model repository.
- `python scripts/edition.py grpo` writes the web deployment manifest using the verified model revision in `work/Tzu-1.0.verified` and the chosen run. Deployment requires an explicit server sync and Space upload.
- `node scripts/smoke.cjs` tests recorded and live answers, checks for unintended model downloads and takes screenshots. It needs Chrome, Playwright Core and a writable `work` directory. This sends a test question to the public demo.

## Earlier stages

Run `accept.py START STOP` to inspect the teacher pairs in judge order. `compile_edits.py` rebuilds the final edit manifest from `data/voice_revisions.txt` and the judged drafts. In each line the first field selects a draft. The next four fields optionally replace the second question, changed question, shared answer and contrasting answer.

The historical quotation experiment used `pilot_supplement.py`, `graded.py`, `provenance.py`, `model_release.py` and `notebook.py`. Its intermediate data and run layout are described in the [original collection](https://huggingface.co/datasets/karthiksing05/art-of-war-giles/tree/main/suite). `voice_model.py sft` packages the original supervised experiment from full checkpoints. Run weight export tools only on the training machine with the relevant weights present.

The maintainer's `final_update.py` promotes a checkpoint in the existing model repository using a server-side copy and verifies its SHA-256. It requires the publication account and an explicit publication argument. Inspect the destination and prepared release directory first.

Use `python scripts/publish_space.py username/space` to preview the committed site files in Git. Add `--publish` to upload them to your existing static Space. Update the API and origins before publishing your own instance.

For the public demo checks, run `python scripts/test_limits.py` and `node scripts/test-guards.cjs` from the repository root. The second script needs Chrome and Playwright Core. Its API responses are simulated so it consumes no live model capacity.
