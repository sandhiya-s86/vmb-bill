# RTGS Tax Invoice Generator — Velmurugan Bullions & Jewellery

Replaces the hand-typed Excel bill. Fill the fields → the bill draws itself on the right →
press **Print** or **Download PDF**.

* Works **100% offline**. No internet, no login, no monthly fee, no installation.
* One file (`index.html`). Double-click it and it opens in Chrome / Edge.
* Prints on A4 and looks the same as the old bill.
* Everything is saved **on the laptop itself**, so it is always there.

![screenshot](docs/screenshot.png)

The editing form is always on the **left** and the bill on the **right**, at every window
size. On a smaller screen the preview shrinks to fit rather than being cut off — the
printed output is never scaled:

![form left, bill right](docs/exe-layout.png)

A real printed output is in [`docs/sample-printed-bill.pdf`](docs/sample-printed-bill.pdf).

---

## How to use it (for the shop)

1. Double-click **`Open Bill App.bat`** (or `index.html`).
2. The **Invoice No** and **Date** are already filled in. The number continues from the last
   bill you saved — `VMB/25-26/025` → `VMB/25-26/026` → …
3. Type the **buyer** details. The Name, Address, Place of Supply and Product Name boxes are
   multi-line — press **Enter** to start a new line and the box grows as you type, so an
   address can be 2, 3 or 5 lines. If it is a buyer you billed before, just pick the name
   from the *Pick a saved buyer* dropdown and everything fills itself.

   ![multi-line entry](docs/demo-multiline.png)
4. Type the **weight** and the **final amount**. The rate, taxable value, CGST and SGST are
   worked out for you.
5. Press **Print** (or **Download PDF** → choose *Save as PDF* in the print window).

Press **Save** to keep the bill. Saved bills can be re-opened, re-printed, or duplicated
from the **Saved Bills** tab.

## Download the .exe (easiest for the shop)

**[Download RTGS Bill.exe](https://github.com/sandhiya-s86/vmb-bill/releases/latest/download/RTGS.Bill.exe)**
— about 8 MB, no installer, no admin rights. Put it on the Desktop and double-click it.

Step-by-step instructions for setting it up on another laptop, including moving existing
bills across: **[INSTALL.md](INSTALL.md)**.

It opens in its own window with no address bar or tabs, like an ordinary program, and
**works with no internet**.

> **First run shows a blue "Windows protected your PC" box.**
> Click **More info** → **Run anyway**. This appears because the file is not code-signed;
> a certificate costs roughly ₹15,000–30,000 a year. It appears once per computer.

### What the .exe actually does

It is a small launcher, not a bundled browser. On each run it copies the app into
`%LOCALAPPDATA%\RTGS Bill\` and opens it in Edge or Chrome in **app mode**
(`--app=file:///…`). That keeps the download at ~8 MB instead of the ~150 MB an Electron
bundle needs, and — importantly — it uses the browser's **normal profile**, so bills saved
before switching to the .exe are still there. All `file://` pages share one storage origin,
which was verified rather than assumed.

To update: replace the .exe and run it. Saved bills are untouched, because they live in the
browser profile, not in the file.

### To keep it permanently on the laptop

**Option 1 — install it as an app (recommended).** Open the Netlify URL in Edge or Chrome,
then **⋮ → Apps → Install this site as an app**. It gets a desktop icon and opens in its own
window with no address bar, exactly like an installed program. After the first visit it
**works with no internet** — the service worker keeps a copy on the laptop.

**Option 2 — from the file.** Right-click `Open Bill App.bat` → *Send to → Desktop (create
shortcut)*. This always works, but it opens as a browser tab: the "Install as an app" option
is not offered for `file://` paths, only over `https://`.

### Three ways to run it, same app

| | Install | Internet | Notes |
|---|---|---|---|
| **.exe** | download, double-click | never needed | SmartScreen warning once |
| **Web URL** | none | first visit only | installable as an app from the browser menu |
| **index.html** | none | never needed | opens as a browser tab |

All three store bills in the same place — the browser's localStorage for `file://` or for
the site origin. The .exe and the local file share that storage; the web URL has its own.

---

## What it calculates, and why

This matches exactly what was being done by hand in the Excel sheets.

### Mode 1 — "I know the FINAL amount" (this is how bills 25 and 26 were made)

The shop decides a round figure like ₹1,40,000 and works backwards:

```
taxable = round( final amount ÷ 1.03 )     ← nearest rupee
CGST = SGST = (final amount − taxable) ÷ 2
rate per gram = taxable ÷ weight
```

Checked against the two real bills:

| | Bill 25 | Bill 26 |
|---|---|---|
| Weight | 15.280 g | 10.840 g |
| Final amount | 1,40,000.00 | 1,00,000.00 |
| Taxable value | 1,35,922.00 | 97,087.00 |
| CGST / SGST | 2,039.00 | 1,456.50 |
| Rate per gram | 8,895.42 | 8,956.37 |

### Mode 2 — "I know the RATE per gram"

```
taxable = weight × rate
CGST = SGST = taxable × 1.5%
amount  = taxable + CGST + SGST
```
Any paise difference goes into the **ROUNDING OFF** row automatically.

### CGST/SGST vs IGST

Decided automatically from the **first two digits of the buyer's GSTIN**:

* starts with `33` (Tamil Nadu) → CGST 1.5% + SGST 1.5%
* any other state → IGST 3%, and the CGST/SGST columns are left blank

The state name is filled in from the code, so `33` shows `(33) Tamil Nadu`.

---

## Mandatory fields

**Print** and **Save** are blocked until all of these are filled. Anything missing is
listed in a red box at the top and the field itself turns red.

Invoice No · Date · Buyer Name · Address · Buyer GSTIN ·
Product Name · HSN/SAC Code · Weight (> 0) · Final Amount **or** Rate (> 0)

The GSTIN is also checked for the correct 15-character format and a real state code.

---

## Things the Excel sheet could not do

| | Excel (before) | This app |
|---|---|---|
| GST maths | typed by hand, no formulas at all | calculated |
| Amount in words | typed by hand | automatic ("One Lakh Forty Thousand Only") |
| Invoice number | typed, easy to repeat or skip | continues automatically, per financial year |
| Repeat buyer | retype the address every time | pick from a list |
| Finding an old bill | hunt through folders | **Saved Bills** tab |
| IGST for outside-TN buyers | manual | automatic from the GSTIN |
| Blank mandatory field | prints blank | blocked with a clear message |
| Long buyer name | breaks the layout | wraps to the next line, still one page |

The three copy lines (ORIGINAL FOR RECIPIENT / DUPLICATE FOR TRANSPORTER / TRIPLICATE FOR
SUPPLIER) have been removed from the bill. **TAX INVOICE** now sits alone and centred at the
top.

**There is no character limit on any field.** A long buyer name, address, place of supply
or product name simply wraps onto the next line when it reaches the margin, and the blank
area under the items shrinks by exactly as much, so the bill still ends at the bottom of
one A4 page:

![long text wraps](docs/demo-long-text.png)

### Try it with sample data

*Saved Bills* → **Load sample data to try it out** puts 4 example bills and 3 buyers in,
including a deliberately long company name, so the whole thing can be clicked through
before any real bill is made.

![sample data](docs/demo-saved-bills.png)

---

## Backup — please read

Bills are stored in the browser's own storage on **that one laptop and that one browser**.
Clearing "browsing data" or using a different browser means the bills are not visible.

So, **once a month**: *Shop Settings* → **Backup everything to a file** → keep the downloaded
`.json` in OneDrive. To bring it back on any laptop: *Shop Settings* → **Restore from backup**.

Printed PDFs should still be saved in the usual folder as the permanent record.

---

## Changing the shop details

*Shop Settings* tab — name, address, mobile, GSTIN, signature line, invoice prefix,
GST rate and home state code. Saved once, then printed on every bill.

## Font and text

*Shop Settings → Bill Font & Text*. Changes appear on the bill immediately and save
themselves.

| | |
|---|---|
| **Font** | Arial (as the old bill), Calibri, Segoe UI, Tahoma, Verdana, Times New Roman, Georgia, Cambria |
| **Text size** | 9 – 14 px. Every size on the bill is in `em`, so one slider scales the whole document together. Smaller text leaves more room for long addresses. |
| **Bold style** | *Headings bold, details normal* (default) or *Everything bold* to match the old Excel bill |

**Reset to default** puts it back to Arial / 11.5px / headings-bold.

### The bold hierarchy

Headings and labels carry the weight; the data next to them is normal. That is what makes
it read as a document rather than a wall of bold:

| Bold | Normal |
|---|---|
| TAX INVOICE | shop address, mobile |
| shop name | invoice number, date, place of supply |
| `INVOICE NO :` `DATE :` `GSTIN:` `State Code :` labels | the values beside them |
| Details of Receiver (Billed To) | buyer address |
| buyer name | product name |
| column headers, Total row, final amount | item figures |

![typography](docs/typography.png)

Money columns are right-aligned so the decimal points line up down the page.

**TAX INVOICE** is centred on the full width of the bill. The three copy lines
(ORIGINAL / DUPLICATE / TRIPLICATE) are positioned out of the normal flow at the top right,
so they no longer push the title off centre — it now sits on the exact centre line, which a
test asserts to within 2px.

## Page size

**A4 portrait**, 8 mm margins, enforced by `@page { size: A4 portrait; margin: 8mm }`.
Measured from the generated PDF: `MediaBox 595.92 x 842.88 pt = 210.2 x 297.3 mm`, **1 page**
(A4 is 210 x 297 mm; the 0.2 mm is Chromium's rounding).

The bill always fills exactly one page: `fitToPage()` measures the content with the blank
filler row collapsed and sizes that row to the space left over. Verified at 1 item, 8 items,
with long wrapping text, with multi-line addresses, and at the largest font size.

---

## Publishing (Netlify, from the private repo)

The repo stays **private**; Netlify's free tier deploys from private GitHub repos and
redeploys automatically on every push.

1. netlify.com → **Add new site → Import an existing project → GitHub**
2. Pick `sandhiya-s86/rtgs-bill-generator`
3. Leave build command empty, publish directory `.` — `netlify.toml` already sets this
4. **Site configuration → Change site name** → something like `vmb-bill`
   → `https://vmb-bill.netlify.app`

Anyone with the URL can open the app and will see the shop's pre-filled GSTIN, address and
mobile. That is the same information printed on every invoice the shop issues, but it is a
public URL — if that is not wanted, use Netlify's password protection or keep to the local
file.

`netlify.toml` sends `Cache-Control: no-cache` for `sw.js` and `index.html`, so a pushed fix
reaches the shop on the next load rather than waiting for a browser cache to expire.

---

## For developers

* `index.html` — the whole application. Plain HTML, CSS and JavaScript. No build step,
  no dependencies, no server.
* `launcher.py` + `build_exe.py` — builds `dist/RTGS Bill.exe` with PyInstaller:
  `pip install pyinstaller pillow && python build_exe.py`
* `make_docs.py` — regenerates every image in `docs/` from the live app
* `test_e2e.py` — end-to-end tests driven through a real browser with Playwright.

```bash
pip install playwright && playwright install chromium
python test_e2e.py
```

**196/196 checks pass.** What they cover:

| | |
|---|---|
| A | every printed figure of the real bills 25 and 26 |
| B | inter-state IGST, and forward rate-mode with a rounding-off difference |
| C | long unbroken text wraps inside its cell, with no length cap, and the receiver block stays inside the shop-address column |
| D | all mandatory fields, malformed GSTIN and unknown state codes block Print |
| E | invoice numbering, save / reopen / duplicate, saved buyers, survives reload |
| F | shop settings persist; backup export and restore round-trip |
| G | the toolbar and form are hidden on paper, and the bill fits on **one** A4 page — checked at 1 item, at 8 items, and with long wrapping text |
| H | sample data loads; amount-in-words at 2.5 lakh, 1 crore, 10 crore and 1000 crore |
| I | served over http: manifest valid, icons reachable, service worker active, and the app still loads **and calculates** with the network switched off |
| J | the Enter key starts a new line in the multi-line boxes and on the printed bill; Enter does nothing in single-line boxes; the bill still fits one page |
| L | form on the left and bill on the right at 1920 / 1366 / 1280 / 1200 / 1024 / 960px, never clipped, no horizontal scrollbar, printing unscaled and still one A4 page at every width |
| N | the ORIGINAL / DUPLICATE / TRIPLICATE copy lines are gone and TAX INVOICE is still centred |
| M | the .exe launcher installs to `%LOCALAPPDATA%`, is re-runnable, finds Edge/Chrome, and the built exe is a sane size |
| K | font and size changes apply and persist, every size scales together, the bold hierarchy is correct, classic mode restores the heavy bold, reset works, TAX INVOICE is centred on the bill to within 2px, and the bill still fits one A4 page at the largest size |

On a machine where the already-downloaded Chromium is a newer revision than the one the
`playwright` package pins, point the tests at it instead of downloading another copy:

```bash
PLAYWRIGHT_BROWSERS_PATH='E:\playwright-browsers' python test_e2e.py
```
