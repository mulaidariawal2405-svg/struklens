# StrukLens demo video script, max 2 minutes

Target about 100 seconds. Voiceover in English, word for word.
No subtitles. Screen recording of the real app and real model output.
Do not record the final video before the user approves this script.

## Scene 1, hook (0:00 to 0:15)
Screen: a paper receipt next to a phone, then the StrukLens command.
Voiceover: "Every small shop ends the day with a pile of receipts, and someone retypes them by hand. StrukLens reads the photo instead, entirely on this device."

## Scene 2, clean receipt (0:15 to 0:45)
Screen: run samples/01-clean-receipt.png, JSON result appears.
Voiceover: "VisionPsy2, an 850 million parameter model from Tether, reads the store, the items, and the prices. Then plain code re-checks the arithmetic. The total is recomputed from the items, not trusted from the photo."

## Scene 3, expiry (0:45 to 1:05)
Screen: run samples/02-food-label.png, use-first list appears.
Voiceover: "Point it at a food label and it pulls the expiry date, then ranks what to use first. Expired items get a warning, not silence."

## Scene 4, tricky case (1:05 to 1:35)
Screen: run samples/03-blurry-receipt.png, warnings appear.
Voiceover: "Here is the hard one. Blurry, rotated, total cut off. The model marks what it cannot read, the app keeps the printed total, warns about the mismatch, and names the item a human must check. It never invents a number to look complete."

## Scene 5, close (1:35 to 1:50)
Screen: README run commands, then the result JSON.
Voiceover: "No cloud, no account, no API key. One photo in, one checked record out. StrukLens, built with VisionPsy2 for the Everyday apps track."
