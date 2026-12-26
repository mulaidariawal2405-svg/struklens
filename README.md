# StrukLens

**Photo in, checked record out.** StrukLens turns a photo of a shopping
receipt or food label into a structured record you can trust, using
Tether QVAC **VisionPsy2-850M** running fully on-device. Built for the
VisionPsy Hackathon, Everyday apps track.

## Who it helps

Anyone who photographs receipts and labels and then retypes them by
hand: small shop owners, warung keepers, families tracking food expiry
dates. The model reads the image. Deterministic code then re-checks
every number, so a small 850M model can do an everyday job without
silently inventing prices or dates.

## How it works

1. VisionPsy2-850M (GGUF q4_k_m-imat + Q8_0 mmproj, Apache-2.0) runs
   locally through llama.cpp and answers one strict JSON prompt:
   store, items with qty, price, expiry, an `uncertain` flag per item,
   total, currency. The prompt orders it to return null plus
   `uncertain: true` instead of guessing blurry values.
2. `src/struklens.py` (pure Python standard library) parses the JSON
   even when wrapped in prose, then validates it:
   - total is recomputed from items and corrected when all prices are
     readable, with the correction reported, never hidden;
   - when a price is unreadable, the printed total is kept and the
     mismatch is warned, not papered over;
   - expiry dates are parsed, expired items warned, and items ranked
     use-first;
   - unreadable or negative values are flagged `needs_human_check`.
3. Output keeps the raw model answer next to the checked result, so
   every correction is auditable.

No cloud, no account, no API key. The photo never leaves the device.

## Run it

```bash
# 1. Get the model (about 578 MB total)
hf download qvac/VisionPsy2-850M-GGUF \
  VisionPsy2-850M-q4_k_m-imat.gguf mmproj-VisionPsy2-850M-q8.gguf \
  --local-dir VisionPsy2-850M-GGUF

# 2. Serve it locally with llama.cpp
llama-server -m VisionPsy2-850M-GGUF/VisionPsy2-850M-q4_k_m-imat.gguf \
  --mmproj VisionPsy2-850M-GGUF/mmproj-VisionPsy2-850M-q8.gguf \
  --jinja --port 8080

# 3. Read a receipt
python3 src/struklens.py samples/01-clean-receipt.png
```

Offline check of the validation layer with a recorded model answer:

```bash
python3 src/struklens.py samples/01-clean-receipt.png --raw-file answer.txt
python3 -m unittest discover -s tests -v   # 11 tests
python3 samples/make_samples.py            # regenerate test images
```

## Device and model

- Model: `qvac/VisionPsy2-850M-GGUF`, q4_k_m-imat language model plus
  Q8_0 vision projector, temperature 0.
- Runtime: llama.cpp `llama-server`, OpenAI-compatible local endpoint.
- App code: Python 3 standard library only, no dependencies.
- Test images in `samples/`, results in `RESULTS.md`.

## Limits, honestly

VisionPsy2 is a sub-1B model. Dense receipts, tiny print, and heavy
blur can still produce wrong reads. StrukLens does not hide that: it
flags uncertain items, keeps the raw answer, and refuses to invent a
total it cannot recompute. It is a helper for everyday records, not
an accounting system of record.

## License

MIT for this code. VisionPsy2 weights are Apache-2.0 by Tether AI
Research, for research and educational use per the model card.
