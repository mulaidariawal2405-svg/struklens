# DoraHacks form draft, VisionPsy Hackathon

Track: Everyday apps. Project: StrukLens.
Submission window 11 Jan 2027 19:00 WIB to 17 Jan 2027 23:00 WIB.
Do not submit before the window opens. Repo must be public before submit.

## Q1. Who does it help, what did you build, what did you reuse?

StrukLens helps small shop owners, warung keepers, and families who
photograph receipts and food labels and then retype them by hand. You
take one photo, QVAC VisionPsy2-850M reads it on-device, and the app
returns a structured record: store, items, quantities, prices, expiry
dates, and a total. I built the strict JSON prompt, the parser, and a
deterministic validation layer in pure Python that recomputes the
total from the items, ranks food by expiry date, warns about expired
items, and flags anything unreadable as needs-human-check instead of
guessing. I reused the official VisionPsy2-850M GGUF weights and
llama.cpp for local inference. No cloud, no account, no API key, the
photo never leaves the device.

## Q2. How does VisionPsy2 do the work, and where does it fail?

VisionPsy2 does all of the seeing: one image plus one prompt returns
the whole record as JSON at temperature 0. The prompt forces null plus
an uncertain flag for blurry values. The model still fails on dense
receipts, tiny print, and heavy blur, and it can misread digits. That
is exactly why the validation layer exists: when every price is
readable, a wrong printed total is corrected and the correction is
shown. When a price is unreadable, the app keeps the printed total,
warns about the mismatch, and names the item a human must check. The
raw model answer is always kept next to the final result, so every
correction is auditable. RESULTS.md shows three cases, including one
blurry, rotated receipt with the total cut off.

## Q3. How can judges run it, and what are the results?

Clone the repo, download the two GGUF files with the command in the
README, start llama-server on port 8080, then run
`python3 src/struklens.py samples/01-clean-receipt.png`. The app code
is Python standard library only. Eleven unit tests cover parsing, total
correction, unreadable prices, expiry ranking, and bad dates, and all
pass. RESULTS.md records the three Everyday apps examples with the
image, the expected record, the original model answer, the final
checked result, and every correction marked.
