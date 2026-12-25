"""
End-to-end tests for the RTGS tax invoice app, driven through a real browser.

Covers:
  A. the printed numbers, against the two real bills (25 and 26)
  B. inter-state IGST, and forward rate-mode with a rounding-off difference
  C. long / hostile text staying inside the page   <-- the reported bug
  D. mandatory-field validation blocking Print
  E. invoice numbering, saved bills, saved buyers
  F. shop settings and backup/restore persistence
  G. print layout: form hidden, and the bill fits on ONE A4 page

Run:
    set PLAYWRIGHT_BROWSERS_PATH=E:\\playwright-browsers
    python test_e2e.py
"""
import os, pathlib, sys, json, tempfile

sys.stdout.reconfigure(encoding="utf-8", errors="replace")
from playwright.sync_api import sync_playwright

HERE = pathlib.Path(__file__).parent.resolve()
URL = (HERE / "index.html").as_uri()

# The pip playwright package pins an exact browser revision; reuse whatever
# Chromium is already downloaded rather than fetching another few hundred MB.
_root = os.environ.get("PLAYWRIGHT_BROWSERS_PATH", "")
EXE = os.environ.get("CHROME_EXE") or (
    next((str(p) for p in pathlib.Path(_root).glob("chromium-*/chrome-win64/chrome.exe")), None)
    if _root else None)

RESULTS = []


def check(name, ok, detail=""):
    RESULTS.append((name, ok, detail))
    print(f"  {'PASS' if ok else 'FAIL'}  {name}" + (f"   [{detail}]" if detail and not ok else ""))


def eq(name, got, want):
    check(name, got == want, f"expected {want!r}, got {got!r}")


# --------------------------------------------------------------------------
# helpers
# --------------------------------------------------------------------------
BUYER_TN = dict(name="SAMPLE JEWELLERS",
                addr="12, Example Street,\nCoimbatore - 641001.",
                gstin="33ABCDE1234F1Z5")


def fresh(page):
    """Load the app with empty storage."""
    page.goto(URL)
    page.evaluate("localStorage.clear()")
    page.reload()


def fill_buyer(page, b=BUYER_TN):
    page.fill("#bName", b["name"])
    page.fill("#bAddr", b["addr"])
    page.fill("#bGstin", b["gstin"])


def fill_item(page, product="99.50 GOLD BAR", hsn="71081200",
              weight="15.280", amount=None, rate=None, idx=0):
    page.fill(f'[data-i="{idx}"][data-f="product"]', product)
    page.fill(f'[data-i="{idx}"][data-f="hsn"]', hsn)
    page.fill(f'[data-i="{idx}"][data-f="weight"]', weight)
    if rate is not None:
        page.fill(f'[data-i="{idx}"][data-f="rate"]', rate)
    else:
        page.fill(f'[data-i="{idx}"][data-f="amount"]', amount)
    page.wait_for_timeout(100)


def sheet(page, key):
    return page.inner_text("#" + key).strip()


# ==========================================================================
# A + B — the printed numbers
# ==========================================================================
NUMERIC_CASES = [
    ("Bill 25 (real, 28/03/2025)", dict(weight="15.280", amount="140000"), BUYER_TN, {
        "tWeight": "15.280", "tRate": "8895.42", "tTaxable": "135922.00",
        "tCgst": "2039.00", "tSgst": "2039.00", "tIgst": "",
        "tFigure": "140000.00", "tWords": "One Lakh Forty Thousand Only"}),
    ("Bill 26 (real, 29/03/2025)", dict(weight="10.840", amount="100000"), BUYER_TN, {
        "tWeight": "10.840", "tRate": "8956.37", "tTaxable": "97087.00",
        "tCgst": "1456.50", "tSgst": "1456.50", "tIgst": "",
        "tFigure": "100000.00", "tWords": "One Lakh Only"}),
    ("Inter-state buyer -> IGST", dict(weight="10.000", amount="100000"),
     dict(name="TEST BULLION TRADERS", addr="12, MG Road,\nBengaluru - 560001.",
          gstin="29LMNOP9012Q1Z7"), {
        "tWeight": "10.000", "tRate": "9708.70", "tTaxable": "97087.00",
        "tCgst": "", "tSgst": "", "tIgst": "2913.00",
        "tFigure": "100000.00", "tWords": "One Lakh Only"}),
]


def test_numbers(page):
    print("\n[A] Printed numbers match the real bills")
    for label, item, buyer, expect in NUMERIC_CASES:
        fresh(page)
        fill_buyer(page, buyer)
        fill_item(page, **item)
        for k, want in expect.items():
            eq(f"{label} / {k}", sheet(page, k), want)


def test_rate_mode(page):
    print("\n[B] Forward rate mode + rounding-off row")
    fresh(page)
    fill_buyer(page)
    page.click("#mRate")
    fill_item(page, weight="15.280", rate="8895.42")
    for k, want in {"tTaxable": "135922.02", "tCgst": "2038.83", "tSgst": "2038.83",
                    "tAmount": "139999.68", "tRound": "+0.32",
                    "tFigure": "140000.00"}.items():
        eq("rate mode / " + k, sheet(page, k), want)


# ==========================================================================
# C — the reported bug: long text escaping the page
# ==========================================================================
def test_overflow(page):
    print("\n[C] Long / unbroken text stays inside the page")
    fresh(page)
    junk = "u" * 120 + "y" * 120            # no spaces: cannot wrap on whitespace
    page.fill("#placeSupply", junk)
    page.fill("#bName", junk)
    page.fill("#bAddr", junk)
    page.fill("#bGstin", "33ABCDE1234F1Z5")
    fill_item(page, product=junk, hsn="7" * 40, weight="15.280", amount="140000")
    page.wait_for_timeout(200)

    m = page.evaluate("""() => {
        const sh = document.getElementById('sheet');
        const tb = document.querySelector('.inv table');
        const cs = getComputedStyle(sh);
        const inner = sh.clientWidth
            - parseFloat(cs.paddingLeft) - parseFloat(cs.paddingRight);
        const cell = document.getElementById('pPlace');
        return {
            pageOverflow: document.documentElement.scrollWidth - window.innerWidth,
            tableW: Math.round(tb.getBoundingClientRect().width),
            innerW: Math.round(inner),
            placeText: cell.textContent,
            cellOverflow: cell.scrollWidth - cell.clientWidth,
            nameText: document.getElementById('pBName').textContent,
        };
    }""")
    check("no horizontal page overflow", m["pageOverflow"] <= 0,
          f"page scrolls {m['pageOverflow']}px wider than the window")
    check("invoice table stays within the A4 sheet", m["tableW"] <= m["innerW"] + 2,
          f"table {m['tableW']}px vs sheet {m['innerW']}px")
    check("text wraps inside its cell rather than spilling out",
          m["cellOverflow"] <= 1, f"cell content is {m['cellOverflow']}px wider than the cell")

    # No character limit anywhere: every character typed must reach the bill.
    check("no length cap on Place of Supply", page.input_value("#placeSupply") == junk,
          f'kept {len(page.input_value("#placeSupply"))} of {len(junk)} chars')
    check("no length cap on Buyer Name", page.input_value("#bName") == junk.upper(),
          f'kept {len(page.input_value("#bName"))} of {len(junk)} chars')
    check("every character is printed on the bill", junk in m["placeText"])
    check("long buyer name printed in full", junk.upper() in m["nameText"])

    # ...and it got there by wrapping onto more lines, not by running off the edge
    lines = page.evaluate("""() => {
        const c = document.getElementById('pPlace');
        const cs = getComputedStyle(c);
        let lh = parseFloat(cs.lineHeight);              // 'normal' -> NaN
        if (!isFinite(lh)) lh = parseFloat(cs.fontSize) * 1.2;
        return Math.round(c.getBoundingClientRect().height / lh);
    }""")
    check(f"long text wrapped onto {lines} lines", lines >= 3, f"only {lines} line(s)")

    # the receiver block must stop at the same edge as the shop address above it
    edges = page.evaluate("""() => {
        const r = el => el.getBoundingClientRect();
        const seller = r(document.getElementById('pAddr2'));      // shop address line
        return {
            sellerRight: Math.round(seller.right),
            nameRight:   Math.round(r(document.getElementById('pBName')).right),
            addrRight:   Math.round(r(document.getElementById('pBAddr')).right),
            gstRight:    Math.round(r(document.getElementById('pBGstin')).right),
        };
    }""")
    for k in ("nameRight", "addrRight", "gstRight"):
        check(f"receiver {k[:-5]} stays within the shop-address column",
              edges[k] <= edges["sellerRight"] + 4,
              f"{edges[k]}px vs shop address edge {edges['sellerRight']}px")

    # numbers must still be correct with hostile text present
    eq("overflow / taxable still correct", sheet(page, "tTaxable"), "135922.00")


# ==========================================================================
# D — mandatory fields
# ==========================================================================
def test_validation(page):
    print("\n[D] Mandatory fields block Print")
    fresh(page)
    page.evaluate("() => { window.__printed = 0; window.print = () => { window.__printed++ } }")

    page.click("#btnPrint")                      # nothing filled at all
    page.wait_for_timeout(150)
    check("Print blocked when the form is empty", page.evaluate("window.__printed") == 0)
    check("error box is shown", page.is_visible("#errbox"))
    for f in ["bName", "bAddr", "bGstin"]:
        check(f"{f} marked red", "bad" in (page.get_attribute("#" + f, "class") or ""))

    err = page.inner_text("#errbox")
    for want in ["Buyer Name", "Buyer GSTIN", "Weight", "Final Amount"]:
        check(f"error list names '{want}'", want in err)

    # malformed GSTIN
    fill_buyer(page, dict(BUYER_TN, gstin="33ABCDE1234F1Z"))    # 14 chars
    fill_item(page, weight="15.280", amount="140000")
    page.click("#btnPrint")
    page.wait_for_timeout(150)
    check("Print blocked on a malformed GSTIN", page.evaluate("window.__printed") == 0)
    check("GSTIN format error reported",
          "valid 15-character GSTIN" in page.inner_text("#errbox"))

    # unknown state code
    page.fill("#bGstin", "99ABCDE1234F1Z5")
    page.click("#btnPrint")
    page.wait_for_timeout(150)
    check("Print blocked on an unknown state code", page.evaluate("window.__printed") == 0)

    # zero weight
    page.fill("#bGstin", BUYER_TN["gstin"])
    page.fill('[data-f="weight"]', "0")
    page.click("#btnPrint")
    page.wait_for_timeout(150)
    check("Print blocked when weight is 0", page.evaluate("window.__printed") == 0)

    # now make it valid
    page.fill('[data-f="weight"]', "15.280")
    page.click("#btnPrint")
    page.wait_for_timeout(250)
    check("Print allowed once everything is filled", page.evaluate("window.__printed") == 1)
    check("error box hidden again", not page.is_visible("#errbox"))


# ==========================================================================
# E — numbering, saved bills, saved buyers
# ==========================================================================
def test_numbering_and_history(page):
    print("\n[E] Invoice numbering, saved bills and buyers")
    fresh(page)
    first = page.input_value("#invNo")
    check("opens with an auto invoice number", first.endswith("/001"), first)

    fill_buyer(page)
    fill_item(page, weight="15.280", amount="140000")
    page.click("#btnSave")
    page.wait_for_timeout(200)

    page.click("#btnNew")
    page.wait_for_timeout(200)
    second = page.input_value("#invNo")
    check("number advances after saving", second.endswith("/002"), f"{first} -> {second}")
    check("buyer fields cleared on New Bill",
          page.input_value("#bName") == "" and page.input_value("#bAddr") == "")

    # buyer was remembered
    opts = page.eval_on_selector_all("#buyerPick option", "els => els.map(e => e.textContent)")
    check("buyer saved to the dropdown",
          any("SAMPLE JEWELLERS" in o for o in opts), str(opts))

    page.select_option("#buyerPick", BUYER_TN["gstin"])
    page.wait_for_timeout(150)
    eq("picking a buyer refills the address", page.input_value("#bAddr"), BUYER_TN["addr"])

    # reopen the saved bill
    page.click('.tabbtn[data-tab="hist"]')
    page.wait_for_timeout(150)
    rows = page.eval_on_selector_all("#histList .listrow .t", "els => els.map(e => e.textContent)")
    check("saved bill is listed", len(rows) == 1 and first in rows[0], str(rows))

    page.click("#histList .listrow >> text=Open")
    page.wait_for_timeout(250)
    eq("reopened bill keeps its number", page.input_value("#invNo"), first)
    eq("reopened bill keeps its total", sheet(page, "tFigure"), "140000.00")

    # duplicate gets a new number
    page.click('.tabbtn[data-tab="hist"]')
    page.wait_for_timeout(150)
    page.click("#histList .listrow >> text=Duplicate")
    page.wait_for_timeout(250)
    dup = page.input_value("#invNo")
    check("duplicate gets a fresh number", dup != first, f"{first} -> {dup}")
    eq("duplicate keeps the buyer", page.input_value("#bName"), BUYER_TN["name"])

    # survives a reload
    page.reload()
    page.wait_for_timeout(250)
    page.click('.tabbtn[data-tab="hist"]')
    page.wait_for_timeout(150)
    rows = page.eval_on_selector_all("#histList .listrow .t", "els => els.map(e => e.textContent)")
    check("saved bill survives a browser restart", len(rows) >= 1, str(rows))


# ==========================================================================
# F — settings + backup / restore
# ==========================================================================
def test_settings_and_backup(page):
    print("\n[F] Shop settings and backup / restore")
    fresh(page)
    page.click('.tabbtn[data-tab="set"]')
    page.wait_for_timeout(150)
    page.fill("#sMobile", "Mobile: 9000000000")
    page.fill("#sPrefix", "VMB")
    page.click("#btnSaveSettings")
    page.wait_for_timeout(200)
    page.reload()
    page.wait_for_timeout(250)
    eq("settings persist across reload",
       page.inner_text("#pMobile").strip(), "Mobile: 9000000000")

    # make a bill, then export
    fill_buyer(page)
    fill_item(page, weight="15.280", amount="140000")
    page.click("#btnSave")
    page.wait_for_timeout(200)

    page.click('.tabbtn[data-tab="set"]')     # reload returned us to the Bill tab
    page.wait_for_timeout(150)
    with page.expect_download() as dl:
        page.click("#btnBackup")
    path = pathlib.Path(tempfile.gettempdir()) / "rtgs-backup.json"
    dl.value.save_as(str(path))
    data = json.loads(path.read_text())
    check("backup contains the bill", len(data.get("bills", [])) == 1, str(data.keys()))
    check("backup contains the buyer", len(data.get("buyers", [])) == 1)
    check("backup contains the settings", data["settings"]["mobile"] == "Mobile: 9000000000")

    # wipe, then restore
    page.evaluate("localStorage.clear()")
    page.reload()
    page.wait_for_timeout(250)
    page.click('.tabbtn[data-tab="set"]')
    page.wait_for_timeout(150)
    page.on("dialog", lambda d: d.accept())
    page.set_input_files("#impFile", str(path))
    page.wait_for_timeout(500)
    page.click('.tabbtn[data-tab="hist"]')
    page.wait_for_timeout(200)
    rows = page.eval_on_selector_all("#histList .listrow .t", "els => els.map(e => e.textContent)")
    check("restore brings the bill back", len(rows) == 1, str(rows))
    eq("restore brings the settings back",
       page.inner_text("#pMobile").strip(), "Mobile: 9000000000")


# ==========================================================================
# G — print layout
# ==========================================================================
A4_PRINTABLE_PX = (297 - 16) * 96 / 25.4      # A4 height minus 8mm top+bottom margins


def test_print_layout(page):
    print("\n[G] Print layout")
    fresh(page)
    fill_buyer(page)
    fill_item(page, weight="15.280", amount="140000")
    page.emulate_media(media="print")
    page.wait_for_timeout(200)

    check("form is hidden on paper", not page.is_visible("#form"))
    check("toolbar is hidden on paper", not page.is_visible("#topbar"))
    check("the bill itself is visible", page.is_visible(".inv"))

    h = page.evaluate("document.querySelector('.inv').getBoundingClientRect().height")
    check(f"single page: bill is {h:.0f}px of {A4_PRINTABLE_PX:.0f}px available",
          h <= A4_PRINTABLE_PX, f"{h:.0f}px > {A4_PRINTABLE_PX:.0f}px — would spill to page 2")
    check("bill fills most of the page (not a short stub)", h >= A4_PRINTABLE_PX * 0.80,
          f"only {h / A4_PRINTABLE_PX:.0%} of the page")

    # many items must not spill either
    page.emulate_media(media="screen")
    for _ in range(7):
        page.click("#btnAddItem")
    page.wait_for_timeout(200)
    for i in range(1, 8):
        fill_item(page, weight="1.000", amount="10000", idx=i)
    page.emulate_media(media="print")
    page.wait_for_timeout(250)
    h8 = page.evaluate("document.querySelector('.inv').getBoundingClientRect().height")
    check(f"8 items still fit on one page ({h8:.0f}px)", h8 <= A4_PRINTABLE_PX,
          f"{h8:.0f}px > {A4_PRINTABLE_PX:.0f}px")
    eq("8-item total is summed correctly", sheet(page, "tFigure"), "210000.00")
    page.emulate_media(media="screen")

    # long wrapping text must not push the bill onto a second page either
    fresh(page)
    long_name = "EXAMPLE GRAND GOLD PALACE AND BULLION TRADING COMPANY PRIVATE LIMITED"
    fill_buyer(page, dict(BUYER_TN, name=long_name,
                          addr="45/1A, Example Main Road, Near Town Hall Bus Stand, Opposite to the Old Market,"
                               "\nCoimbatore - 641001, Tamil Nadu, India."))
    page.fill("#placeSupply", "Tamil Nadu (33) " * 6)
    fill_item(page, product="99.50 FINE GOLD BAR WITH ASSAY CERTIFICATE", weight="15.280", amount="140000")
    page.emulate_media(media="print")
    page.wait_for_timeout(250)
    hl = page.evaluate("document.querySelector('.inv').getBoundingClientRect().height")
    check(f"long wrapped text still fits one page ({hl:.0f}px)", hl <= A4_PRINTABLE_PX,
          f"{hl:.0f}px > {A4_PRINTABLE_PX:.0f}px")
    check("page still well filled with long text", hl >= A4_PRINTABLE_PX * 0.80,
          f"only {hl / A4_PRINTABLE_PX:.0%}")
    eq("long-text bill still totals correctly", sheet(page, "tFigure"), "140000.00")
    page.emulate_media(media="screen")


def test_multiline(page):
    """Enter inside a left-hand field must start a new line on the bill."""
    print("\n[J] Enter key starts a new line")
    fresh(page)
    page.fill("#bGstin", "33ABCDE1234F1Z5")

    # type with real Enter key presses, not a pasted \n
    page.click("#bName")
    page.keyboard.type("SAMPLE JEWELLERS")
    page.click("#bAddr")
    for i, line in enumerate(["12, Example Street,",
                              "Opposite Town Hall,",
                              "Coimbatore - 641001."]):
        if i:
            page.keyboard.press("Enter")
        page.keyboard.type(line)
    page.wait_for_timeout(250)

    eq("Enter kept all three address lines in the field",
       page.input_value("#bAddr"),
       "12, Example Street,\nOpposite Town Hall,\nCoimbatore - 641001.")

    rendered = page.evaluate("document.getElementById('pBAddr').textContent")
    eq("the bill shows the same three lines", rendered,
       "12, Example Street,\nOpposite Town Hall,\nCoimbatore - 641001.")

    geom = page.evaluate("""() => {
        const el = document.getElementById('pBAddr');
        const cs = getComputedStyle(el);
        let lh = parseFloat(cs.lineHeight);
        if (!isFinite(lh)) lh = parseFloat(cs.fontSize) * 1.2;
        const ta = document.getElementById('bAddr');
        return {
            lines: Math.round(el.getBoundingClientRect().height / lh),
            whiteSpace: cs.whiteSpace,
            taScroll: ta.scrollHeight - ta.clientHeight,
        };
    }""")
    check(f"bill renders it as {geom['lines']} separate lines", geom["lines"] == 3,
          f"{geom['lines']} lines")
    check("line breaks preserved via white-space", "pre" in geom["whiteSpace"],
          geom["whiteSpace"])
    check("the input box grew instead of scrolling", geom["taScroll"] <= 1,
          f"{geom['taScroll']}px hidden behind a scrollbar")

    # Enter in a single-line field must NOT add a newline
    page.click("#invNo")
    page.keyboard.press("End")
    page.keyboard.press("Enter")
    page.wait_for_timeout(100)
    check("Enter does nothing in the Invoice No box",
          "\n" not in page.input_value("#invNo"), repr(page.input_value("#invNo")))

    # multi-line product name reaches the item table
    page.click('[data-f="product"]')
    page.keyboard.press("Control+a")
    page.keyboard.type("99.50 GOLD BAR")
    page.keyboard.press("Enter")
    page.keyboard.type("WITH ASSAY CERTIFICATE")
    page.fill('[data-f="weight"]', "15.280")
    page.fill('[data-f="amount"]', "140000")
    page.wait_for_timeout(250)
    prod = page.evaluate("document.querySelector('#pItems .pre').textContent")
    eq("product name keeps its line break", prod, "99.50 GOLD BAR\nWITH ASSAY CERTIFICATE")
    eq("multi-line bill still totals correctly", sheet(page, "tFigure"), "140000.00")

    # and it still fits on one page
    page.emulate_media(media="print")
    page.wait_for_timeout(200)
    h = page.evaluate("document.querySelector('.inv').getBoundingClientRect().height")
    check(f"multi-line bill still fits one page ({h:.0f}px)", h <= A4_PRINTABLE_PX,
          f"{h:.0f}px > {A4_PRINTABLE_PX:.0f}px")
    page.emulate_media(media="screen")


def test_typography(page):
    """Font/size are customisable; headings bold, details normal; still A4."""
    print("\n[K] Font, text size and bold hierarchy")
    fresh(page)
    fill_buyer(page)
    fill_item(page, weight="15.280", amount="140000")

    w = page.evaluate("""() => {
        const g = (sel, prop) => getComputedStyle(document.querySelector(sel))[prop];
        return {
            title:   g('.hdr-title', 'fontWeight'),
            shopName:g('.seller-name', 'fontWeight'),
            shopAddr:g('.seller-line', 'fontWeight'),
            colHead: g('.ith', 'fontWeight'),
            label:   g('.lbl', 'fontWeight'),
            invNo:   g('#pInvNo', 'fontWeight'),
            buyerNm: g('.buyer-name', 'fontWeight'),
            buyerAd: g('#pBAddr', 'fontWeight'),
            product: g('.itemsbody .prod', 'fontWeight'),
        };
    }""")
    bold = lambda v: int(v) >= 600
    for k in ("title", "shopName", "colHead", "label", "buyerNm"):
        check(f"heading is bold: {k}", bold(w[k]), w[k])
    for k in ("shopAddr", "invNo", "buyerAd", "product"):
        check(f"detail is normal weight: {k}", not bold(w[k]), w[k])

    # labels and values are separate, so the value is not bolded with the label
    eq("invoice number value carries no label text", sheet(page, "pInvNo"),
       page.input_value("#invNo"))

    # TAX INVOICE must sit on the centre line of the whole bill, not centred in
    # whatever space is left beside the copies block.
    centre = page.evaluate("""() => {
        const range = document.createRange();
        range.selectNodeContents(document.querySelector('.hdr-title'));
        const t = range.getBoundingClientRect();           // the glyphs, not the box
        const bill = document.querySelector('.inv').getBoundingClientRect();
        return {
            titleMid: t.left + t.width / 2,
            billMid:  bill.left + bill.width / 2,
        };
    }""")
    off = abs(centre["titleMid"] - centre["billMid"])
    check(f"TAX INVOICE is centred on the bill (off by {off:.1f}px)", off <= 2,
          f"title centre {centre['titleMid']:.1f} vs bill centre {centre['billMid']:.1f}")

    # the copy-type selector is gone
    check("'Which copy to print' control removed",
          page.evaluate("!document.getElementById('copyType')"))

    # change the font
    page.click('.tabbtn[data-tab="set"]')
    page.wait_for_timeout(150)
    page.select_option("#sFont", "Georgia,Cambria,serif")
    page.wait_for_timeout(250)
    fam = page.evaluate("getComputedStyle(document.querySelector('.inv')).fontFamily")
    check("font family changes the bill", "Georgia" in fam, fam)

    # change the size — everything must scale together, not just the base
    before = page.evaluate("""() => ({
        base:  parseFloat(getComputedStyle(document.querySelector('.inv')).fontSize),
        title: parseFloat(getComputedStyle(document.querySelector('.hdr-title')).fontSize),
    })""")
    page.fill("#sSize", "13.5")
    page.dispatch_event("#sSize", "input")
    page.wait_for_timeout(300)
    after = page.evaluate("""() => ({
        base:  parseFloat(getComputedStyle(document.querySelector('.inv')).fontSize),
        title: parseFloat(getComputedStyle(document.querySelector('.hdr-title')).fontSize),
    })""")
    eq("base size follows the slider", round(after["base"], 1), 13.5)
    check("the heading scales with it, not just the body",
          after["title"] > before["title"] + 1,
          f"{before['title']:.1f}px -> {after['title']:.1f}px")

    # The bill must still fit one A4 page at the largest size.
    # Switch back to the Bill tab first: showTab() hides the preview pane on the
    # Settings tab, and measuring a hidden element returns 0 and passes for free.
    page.click('.tabbtn[data-tab="bill"]')
    page.wait_for_timeout(200)
    page.emulate_media(media="print")
    page.wait_for_timeout(300)
    h = page.evaluate("document.querySelector('.inv').getBoundingClientRect().height")
    check("the bill is actually visible when measured", h > 500, f"{h:.0f}px — measured a hidden element")
    check(f"still one A4 page at 13.5px ({h:.0f}px of {A4_PRINTABLE_PX:.0f})",
          h <= A4_PRINTABLE_PX, f"{h:.0f}px")
    page.emulate_media(media="screen")
    page.click('.tabbtn[data-tab="set"]')
    page.wait_for_timeout(150)

    # classic mode brings the heavy bold back
    page.select_option("#sBold", "classic")
    page.wait_for_timeout(250)
    cw = page.evaluate("""() => ({
        shopAddr: getComputedStyle(document.querySelector('.seller-line')).fontWeight,
        product:  getComputedStyle(document.querySelector('.itemsbody .prod')).fontWeight,
    })""")
    check("classic style makes the details bold again",
          bold(cw["shopAddr"]) and bold(cw["product"]), str(cw))

    # settings survive a reload
    page.reload()
    page.wait_for_timeout(400)
    kept = page.evaluate("""() => ({
        fam: getComputedStyle(document.querySelector('.inv')).fontFamily,
        size: parseFloat(getComputedStyle(document.querySelector('.inv')).fontSize),
        classic: document.querySelector('.inv').classList.contains('classic'),
    })""")
    check("font choice survives a reload", "Georgia" in kept["fam"], kept["fam"])
    eq("text size survives a reload", round(kept["size"], 1), 13.5)
    check("bold style survives a reload", kept["classic"])

    # reset
    page.click('.tabbtn[data-tab="set"]')
    page.wait_for_timeout(150)
    page.click("#btnResetStyle")
    page.wait_for_timeout(300)
    rst = page.evaluate("""() => ({
        fam: getComputedStyle(document.querySelector('.inv')).fontFamily,
        size: parseFloat(getComputedStyle(document.querySelector('.inv')).fontSize),
        classic: document.querySelector('.inv').classList.contains('classic'),
    })""")
    check("reset restores Arial", "Arial" in rst["fam"], rst["fam"])
    eq("reset restores 11.5px", round(rst["size"], 1), 11.5)
    check("reset restores the professional bold style", not rst["classic"])


def test_narrow_window(browser):
    """Form on the LEFT, bill on the RIGHT at every width — scaled, never clipped."""
    print("\n[L] Form left / bill right at every window size")
    for w in (1920, 1366, 1280, 1200, 1024, 960):
        ctx = browser.new_context(viewport={"width": w, "height": 800})
        page = ctx.new_page()
        try:
            fresh(page)
            fill_buyer(page)
            fill_item(page, weight="15.280", amount="140000")
            page.wait_for_timeout(300)
            g = page.evaluate("""() => {
                const f = document.getElementById('form').getBoundingClientRect();
                const s = document.getElementById('sheet').getBoundingClientRect();
                const tr = getComputedStyle(document.getElementById('sheet')).transform;
                return {
                    formLeft: Math.round(f.left),
                    sheetLeft: Math.round(s.left),
                    sheetRight: Math.round(s.right),
                    formRight: Math.round(f.right),
                    vw: document.documentElement.clientWidth,
                    overflow: document.documentElement.scrollWidth - window.innerWidth,
                    scale: tr === 'none' ? 1 : round2(parseFloat(tr.split('(')[1])),
                };
                function round2(x){ return Math.round(x * 100) / 100 }
            }""")
            check(f"{w}px: bill is to the RIGHT of the form",
                  g["sheetLeft"] >= g["formRight"] - 2,
                  f"sheet starts {g['sheetLeft']}, form ends {g['formRight']}")
            check(f"{w}px: form is on the left edge", g["formLeft"] < g["sheetLeft"],
                  f"form {g['formLeft']} vs sheet {g['sheetLeft']}")
            check(f"{w}px: bill not clipped (scale {g['scale']})",
                  g["sheetLeft"] >= -1 and g["sheetRight"] <= g["vw"] + 1,
                  f"sheet {g['sheetLeft']}..{g['sheetRight']} in {g['vw']}px")
            check(f"{w}px: no horizontal scrollbar", g["overflow"] <= 0,
                  f"{g['overflow']}px")
            eq(f"{w}px: totals still correct", sheet(page, "tFigure"), "140000.00")

            # the on-screen shrink must not follow the bill onto paper
            page.emulate_media(media="print")
            page.wait_for_timeout(250)
            pr = page.evaluate("""() => ({
                transform: getComputedStyle(document.getElementById('sheet')).transform,
                h: document.querySelector('.inv').getBoundingClientRect().height,
            })""")
            check(f"{w}px: printing is not scaled down", pr["transform"] == "none",
                  pr["transform"])
            check(f"{w}px: still one A4 page ({pr['h']:.0f}px)",
                  500 < pr["h"] <= A4_PRINTABLE_PX, f"{pr['h']:.0f}px")
            page.emulate_media(media="screen")
        finally:
            ctx.close()


def test_no_copy_lines(page):
    """The ORIGINAL/DUPLICATE/TRIPLICATE block is gone from the bill."""
    print("\n[N] Copy lines removed")
    fresh(page)
    fill_buyer(page)
    fill_item(page, weight="15.280", amount="140000")
    page.wait_for_timeout(250)
    text = page.inner_text(".inv")
    for phrase in ("ORIGINAL FOR RECIPIENT", "DUPLICATE FOR TRANSPORTER",
                   "TRIPLICATE FOR SUPPLIER", "ORGINAL", "RECIPENT"):
        check(f"'{phrase}' is not on the bill", phrase not in text.upper())
    check("the copies element is gone from the DOM",
          page.evaluate("!document.querySelector('.hdr-copies')"))
    check("TAX INVOICE is still there", "TAX INVOICE" in text.upper())

    # and it is still centred now that nothing sits beside it
    centre = page.evaluate("""() => {
        const r = document.createRange();
        r.selectNodeContents(document.querySelector('.hdr-title'));
        const t = r.getBoundingClientRect();
        const b = document.querySelector('.inv').getBoundingClientRect();
        return Math.abs((t.left + t.width / 2) - (b.left + b.width / 2));
    }""")
    check(f"TAX INVOICE still centred (off by {centre:.1f}px)", centre <= 2, f"{centre:.1f}px")


def test_launcher():
    """The .exe launcher logic: where it installs and what it opens."""
    print("\n[M] Windows .exe launcher")
    import importlib.util, os as _os
    spec = importlib.util.spec_from_file_location("launcher", HERE / "launcher.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)

    target = mod.app_dir()
    check("installs under LOCALAPPDATA, not a temp folder",
          "Temp" not in str(target) and str(target).endswith("RTGS Bill"), str(target))

    installed = mod.install()
    check("index.html is installed", installed.exists(), str(installed))
    for name in mod.FILES:
        check(f"{name} installed", (target / name).exists())

    # A stable path matters: the browser keys saved bills to the file:// origin,
    # so a fresh temp dir each run would be fine for data but confusing for the
    # user; a stable one also lets a new .exe replace the old files in place.
    again = mod.install()
    eq("re-running installs to the same path", str(again), str(installed))

    br = mod.find_browser()
    check("finds Edge or Chrome to open in app mode", br is not None and _os.path.exists(br), str(br))

    exe = HERE / "dist" / "RTGS Bill.exe"
    if exe.exists():
        mb = exe.stat().st_size / 1024 / 1024
        check(f"built exe exists and is a sane size ({mb:.1f} MB)", 3 < mb < 60, f"{mb:.1f} MB")


def test_pwa(browser):
    """Served over http (as Netlify will): installable, and works offline."""
    print("\n[I] Installable app + offline (served over http)")
    import functools, http.server, socketserver, threading
    handler = functools.partial(http.server.SimpleHTTPRequestHandler, directory=str(HERE))
    srv = socketserver.TCPServer(("127.0.0.1", 0), handler)
    srv.allow_reuse_address = True
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    base = f"http://127.0.0.1:{srv.server_address[1]}/"

    ctx = browser.new_context(viewport={"width": 1680, "height": 1200})
    page = ctx.new_page()
    try:
        page.goto(base + "index.html")
        page.wait_for_timeout(300)

        mf = page.evaluate("""async () => {
            const l = document.querySelector('link[rel=manifest]');
            if (!l) return null;
            const r = await fetch(l.href);
            return r.ok ? await r.json() : null;
        }""")
        check("manifest is served and valid JSON", mf is not None)
        if mf:
            check("manifest display is standalone (own window, no address bar)",
                  mf.get("display") == "standalone", str(mf.get("display")))
            check("manifest declares 192 and 512 icons",
                  {i["sizes"] for i in mf["icons"]} >= {"192x192", "512x512"})
            check("manifest has a maskable icon",
                  any("maskable" in i.get("purpose", "") for i in mf["icons"]))

        for name in ("icon-192.png", "icon-512.png", "icon-maskable-512.png"):
            ok = page.evaluate(f"fetch('{name}').then(r => r.ok)")
            check(f"{name} is reachable", ok)

        reg = page.evaluate("""async () => {
            const r = await navigator.serviceWorker.ready;
            return !!r.active;
        }""")
        check("service worker registered and active", reg)

        # now pull the network out from under it
        page.wait_for_timeout(600)
        ctx.set_offline(True)
        page.goto(base + "index.html")
        page.wait_for_timeout(400)
        check("app still loads with no internet",
              page.is_visible("#sheet") and page.is_visible("#btnPrint"))

        fill_buyer(page)
        fill_item(page, weight="15.280", amount="140000")
        eq("bill still calculates offline", sheet(page, "tFigure"), "140000.00")
        ctx.set_offline(False)
    finally:
        ctx.close()
        srv.shutdown()
        srv.server_close()


def test_sample_data(page):
    print("\n[H] Sample data and large amounts in words")
    fresh(page)
    page.click('.tabbtn[data-tab="hist"]')
    page.wait_for_timeout(150)
    page.click("#btnSample")
    page.wait_for_timeout(400)
    rows = page.eval_on_selector_all("#histList .listrow .t", "els => els.map(e => e.textContent)")
    check("sample data loads 4 bills", len(rows) == 4, str(len(rows)))
    buyers = page.eval_on_selector_all("#buyerList .listrow .t", "els => els.map(e => e.textContent)")
    check("sample data loads 3 buyers", len(buyers) == 3, str(len(buyers)))

    page.click("#histList .listrow >> text=Open")
    page.wait_for_timeout(300)
    check("a sample bill opens with its figures",
          sheet(page, "tFigure") in ("140000.00", "100000.00", "250000.00", "78000.00"),
          sheet(page, "tFigure"))

    # amount-in-words at awkward magnitudes
    for amount, want in [("250000", "Two Lakh Fifty Thousand Only"),
                         ("78000", "Seventy Eight Thousand Only"),
                         ("10000000", "One Crore Only"),
                         ("100000000", "Ten Crore Only"),
                         ("10000000000", "One Thousand Crore Only")]:
        page.fill('[data-f="amount"]', amount)
        page.wait_for_timeout(120)
        eq(f"words for {amount}", sheet(page, "tWords"), want)


# ==========================================================================
def main():
    if EXE:
        print(f"Chromium: {EXE}")
    with sync_playwright() as p:
        b = p.chromium.launch(executable_path=EXE) if EXE else p.chromium.launch()
        page = b.new_page(viewport={"width": 1680, "height": 1200})
        for t in (test_numbers, test_rate_mode, test_overflow, test_validation,
                  test_numbering_and_history, test_settings_and_backup,
                  test_print_layout, test_sample_data, test_multiline,
                  test_typography, test_narrow_window, test_no_copy_lines,
                  test_launcher, test_pwa):
            if t in (test_pwa, test_narrow_window):
                t(b)                                    # needs its own context
            elif t is test_launcher:
                t()                                     # no browser at all
            elif t is test_settings_and_backup:
                t(b.new_page(viewport={"width": 1680, "height": 1200}))
            else:
                t(page)
        b.close()

    failed = [r for r in RESULTS if not r[1]]
    print("\n" + "=" * 70)
    print(f"{len(RESULTS) - len(failed)}/{len(RESULTS)} checks passed")
    if failed:
        print("\nFAILURES:")
        for name, _, detail in failed:
            print(f"  - {name}: {detail}")
        sys.exit(1)
    print("ALL END-TO-END CHECKS PASSED")


if __name__ == "__main__":
    main()
