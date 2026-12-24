# Likerx full-frame OCR lab

Isolated research prototype, not Android or an app patch. Start with **[results and caveats](REPORT.md)**. Full source/label/license details in [METHODOLOGY.md](METHODOLOGY.md) and [the SHA-256 manifest](assets.py). No source images, media, fonts, model binaries or private data included.

## Reproduce (Linux x86_64; Python 3.12)

```sh
python3.12 -m venv .venv && . .venv/bin/activate
python -m pip install -r requirements.txt
python assets.py --fetch                    # ONLY step fetching public data/models
python assets.py                            # verify all 13 files; no network
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 OCR_ASSETS="$PWD/.assets"
python -m unittest -v                       # 13 checks incl 3 real model inferences
python infer.py .assets/exit.jpg            # user-facing CLI; use accepted rows only
python bench.py --side 960 > my-960.json
python bench.py --side 640 > my-640.json
python retrieval.py my-640.json my-960.json > my-retrieval.json
python select_frames.py > my-frames.json
```

All model-running commands work offline after explicit setup. Supply `--assets DIR` to change the cache location (plus `OCR_ASSETS=DIR` for integration tests). The full inputs were independently re-downloaded and all 13 verified; model/asset cache is deliberately outside the delivery. [Captured test log](verification.txt); [complete Linux package inventory](environment-linux-py312.txt). No test relies on latency matching a frozen threshold. Empirical metrics do not establish device performance.

- `infer.py` returns the resized coordinate frame, quads, raw strings/CTC scores, acceptance flags, overall status, and timing. A failed/missing/corrupt model is an error, **not** a blank result. `no_accepted_text` is abstention. Raw rejected proposals must not enter the index. No timestamps are fabricated.
- `labels.py` contains the frozen source-space quad annotations; `eval_metrics.py` handles IoU, one-to-one assignment, abstention, ignored regions and layout-aware CER. `retrieval.py` is the secondary order-independent diagnostic on the same recorded proposals.
- `ocr.py` and `select_frames.py` implement full-frame detection, crop rectification, recognition and temporal selection. `test_pipeline.py` includes geometry, unicode, insertion/deletion accounting, temporal tests and offline model integration. No APK, no upload, no automatic indexing.
