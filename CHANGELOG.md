# Changelog

The git history was squashed to a single commit before this repository was made
public, so that a real customer's name and GSTIN — used while the repo was
private — would not remain in the history. Every sample in this repo is
invented. The development history is summarised below.

## Initial release

**Offline single-file bill app.** Replaces the hand-typed Excel bill for
Velmurugan Bullions & Jewellery. The source `.xlsx` files contained *no formulas
at all* — every figure, including the GST split, was typed by hand.

- Reproduces the printed A4 layout of the original bill
- Back-calculates taxable / CGST / SGST from a round final amount, which is how
  the existing bills were actually made; a forward rate mode is also available
- CGST+SGST vs IGST chosen automatically from the buyer's GSTIN state code
- Amount in words, invoice numbering per financial year
- Saved buyers, saved bills, JSON backup and restore
- All mandatory fields blocked before printing

**Long text no longer escapes the page.** Typing a long unbroken string pushed
text straight out of the A4 sheet. The invoice table is `table-layout:fixed`, so
a word with no break opportunity overflows its cell instead of wrapping.
Fixed with `overflow-wrap:anywhere` on every invoice cell.

**No character limits.** The length caps added with that fix were the wrong
answer — they silently truncated what the shop typed. Removed everywhere except
the two GSTIN fields, where 15 is the legal length. `fitToPage()` now measures
the bill with the filler row collapsed and sizes the filler to the space left
over, so wrapped text shortens the blank area rather than pushing the bill onto
a second page. Amount-in-words recurses on the crore count, so 1000 crore reads
"One Thousand Crore" and not "Ten Hundred Crore".

**Receiver block kept inside the shop-address column.** The Billed To cell spans
all nine columns, so a long buyer name ran the full width of the bill instead of
stopping where the shop address above it stops.

**Installable as an app, works offline.** Web app manifest, icons, and a
service worker using *network-first* with a cache fallback — cache-first would
quietly serve a stale app after a fix was pushed, which is not acceptable for
billing.

**Multi-line fields.** Buyer Name, Address, Place of Supply and Product Name are
auto-growing textareas, so Enter starts a new line and an address can run to as
many lines as needed. The three Address Line 1/2/3 inputs became one Address
box; `buyerAddr()` still reads the old three-field shape so anything saved
before the change keeps opening. Uppercasing the buyer name no longer sends the
caret to the end of the box, which had made multi-line editing impossible.
