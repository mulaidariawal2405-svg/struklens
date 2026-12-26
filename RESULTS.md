# Results, Everyday apps track

Run 26 Dec 2026, pre-window prototype check. Fresh runs will be
repeated and timestamped inside the 11 to 17 Jan 2027 window before
submission.

Setup: `qvac/VisionPsy2-850M-GGUF` q4_k_m-imat (463,741,120 bytes)
plus mmproj Q8_0 (113,564,288 bytes), llama.cpp `llama-server` built
from source, CPU only, temperature 0, `--image-min-tokens 1024`,
context 4096. Each image took 69 to 85 seconds on this shared CPU VM.
Full machine-readable outputs: `results/01-clean.json`,
`results/02-label.json`, `results/03-blurry.json`.
Unit tests: 11 passed, 0 failed.

## 1. Clean receipt, samples/01-clean-receipt.png

Expected: TOKO MAKMUR, Beras 5kg 1 x 65000, Telur 1kg 2 x 28000,
Susu UHT 1L 1 x 18500, total 139500.

Original model answer: all three items, quantities, prices, store, and
total exactly right. One error: currency read as `"000"` instead of
IDR, the receipt prints no currency symbol.

Final result: total 139500, no corrections, no warnings. The currency
error is kept visible in the raw answer and is the known cosmetic
failure of this run.

## 2. Food label, samples/02-food-label.png

Expected: YOGURT PLAIN 500g, expiry 2027-01-03, price Rp 32000.

First model answer: name, price, and expiry right, but the 500g weight
was read as quantity 500. The first validation version then
"corrected" the total to 16,000,000, which was wrong. Correction made
in code, marked here: the prompt now states qty is units bought, never
a weight, and the validator refuses to correct a total when the
mismatch comes with a quantity over 100, flagging the item for a human
instead. A regression test records this exact failure.

Final model answer after the prompt fix: qty 1, price 32000, expiry
2027-01-03, currency Rp. Final result: total 32000, use-first
[YOGURT PLAIN], no corrections, no warnings.

## 3. Tricky case, samples/03-blurry-receipt.png

Blurred, rotated 4 degrees, one price printed as `????`, total cut
off as `4xxxx`, store name WARUNG SEDERHANA.

Expected: Nasi bungkus 2 x 15000, Es teh 2 x 5000, Kerupuk 1 x
unreadable, total unreadable.

Original model answer: both readable items exact, Kerupuk returned
with price null and uncertain true, as instructed. Two errors: store
returned null, and total returned 40000, which is only the sum of the
readable items, not a readable printed total.

Final result: total kept at 40000 with warning "Kerupuk: no readable
price" and needs-human-check [Kerupuk]. No correction was applied,
because with an unreadable price the app cannot recompute a true
total. This is the honest failure mode: the record is usable, the
uncertain item is named, and nothing was invented silently.

## What might still go wrong

Dense real receipts with tiny print, faded thermal paper, handwriting,
and mixed currencies were not tested yet. Digit misreads that keep
the arithmetic consistent would pass validation. Currency symbols are
unreliable when not printed. CPU inference here took over a minute per
image, a phone GPU should be far faster per Tether's figures, but that
was not measured by us.
