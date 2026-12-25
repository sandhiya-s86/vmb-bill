"""
Regenerates every image in docs/ from the live app.

All data here is invented. No real customer details go into this repo.

Run:  PLAYWRIGHT_BROWSERS_PATH='E:\\playwright-browsers' python make_docs.py
"""
import os, pathlib
from playwright.sync_api import sync_playwright

HERE = pathlib.Path(__file__).parent.resolve()
URL = (HERE / "index.html").as_uri()
DOCS = HERE / "docs"
DOCS.mkdir(exist_ok=True)

_root = os.environ.get("PLAYWRIGHT_BROWSERS_PATH", "")
EXE = os.environ.get("CHROME_EXE") or (
    next((str(p) for p in pathlib.Path(_root).glob("chromium-*/chrome-win64/chrome.exe")), None)
    if _root else None)

BUYER = dict(name="SAMPLE JEWELLERS",
             addr="12, Example Street,\nCoimbatore - 641001.",
             gstin="33ABCDE1234F1Z5")
PDF = dict(format="A4", print_background=True,
           margin={"top": "8mm", "bottom": "8mm", "left": "8mm", "right": "8mm"})


def new(b):
    pg = b.new_page(viewport={"width": 1700, "height": 1260})
    pg.goto(URL)
    pg.evaluate("localStorage.clear()")
    pg.reload()
    return pg


def buyer(pg, b=BUYER):
    pg.fill("#bName", b["name"])
    pg.fill("#bAddr", b["addr"])
    pg.fill("#bGstin", b["gstin"])


def item(pg, product="99.50 GOLD BAR", weight="15.280", amount="140000"):
    pg.fill('[data-f="product"]', product)
    pg.fill('[data-f="hsn"]', "71081200")
    pg.fill('[data-f="weight"]', weight)
    pg.fill('[data-f="amount"]', amount)


def main():
    with sync_playwright() as p:
        b = p.chromium.launch(executable_path=EXE) if EXE else p.chromium.launch()

        # 1. main screenshot + the printed bill
        pg = new(b)
        pg.fill("#invNo", "VMB/26-27/001")
        pg.fill("#invDate", "2026-04-02")
        buyer(pg)
        item(pg)
        pg.wait_for_timeout(400)
        pg.screenshot(path=str(DOCS / "screenshot.png"))
        # the sticky toolbar overlaps an element-only capture, so hide it first
        pg.evaluate("document.getElementById('topbar').style.display='none'")
        pg.wait_for_timeout(200)
        pg.locator(".inv").screenshot(path=str(DOCS / "typography.png"))
        pg.evaluate("document.getElementById('topbar').style.display=''")
        pg.emulate_media(media="print")
        pg.pdf(path=str(DOCS / "sample-printed-bill.pdf"), **PDF)
        pg.close()

        # the .exe runs on a 1280x800 shop laptop: form left, bill right
        pg = b.new_page(viewport={"width": 1280, "height": 800})
        pg.goto(URL); pg.evaluate("localStorage.clear()"); pg.reload()
        pg.fill("#invNo", "VMB/26-27/001"); pg.fill("#invDate", "2026-04-02")
        buyer(pg); item(pg)
        pg.wait_for_timeout(400)
        pg.screenshot(path=str(DOCS / "exe-layout.png"))
        pg.close()

        # 2. long wrapping text
        pg = new(b)
        buyer(pg, dict(BUYER, name="EXAMPLE GOLD PALACE AND BULLION TRADING COMPANY",
                       addr="45/1A, Example Main Road,\nNear the Town Hall Junction,\n"
                            "Coimbatore - 641001, Tamil Nadu."))
        pg.fill("#placeSupply", "Coimbatore, Tamil Nadu (33) - delivered at the buyer premises")
        item(pg, "99.50 FINE GOLD BAR WITH ASSAY CERTIFICATE", "25.000", "250000")
        pg.wait_for_timeout(400)
        pg.screenshot(path=str(DOCS / "demo-long-text.png"))
        pg.locator(".inv").screenshot(path=str(DOCS / "receiver-block.png"))
        pg.close()

        # 3. saved bills list, from the built-in sample data
        pg = new(b)
        pg.click('.tabbtn[data-tab="hist"]')
        pg.wait_for_timeout(200)
        pg.click("#btnSample")
        pg.wait_for_timeout(500)
        pg.screenshot(path=str(DOCS / "demo-saved-bills.png"))
        pg.close()

        # 4. multi-line entry, typed with real Enter presses
        pg = new(b)
        pg.click("#bName"); pg.keyboard.type(BUYER["name"])
        pg.click("#bAddr")
        for i, line in enumerate(["12, Example Street,", "Opposite Town Hall Bus Stand,",
                                  "Coimbatore - 641001.", "Tamil Nadu."]):
            if i:
                pg.keyboard.press("Enter")
            pg.keyboard.type(line)
        pg.fill("#bGstin", BUYER["gstin"])
        pg.click('[data-f="product"]'); pg.keyboard.press("Control+a")
        pg.keyboard.type("99.50 GOLD BAR")
        pg.keyboard.press("Enter")
        pg.keyboard.type("WITH ASSAY CERTIFICATE")
        pg.fill('[data-f="hsn"]', "71081200")
        pg.fill('[data-f="weight"]', "15.280")
        pg.fill('[data-f="amount"]', "140000")
        pg.wait_for_timeout(400)
        pg.screenshot(path=str(DOCS / "demo-multiline.png"))
        pg.close()

        b.close()

    for f in sorted(DOCS.iterdir()):
        print(f"  {f.name}  {f.stat().st_size:,} bytes")


if __name__ == "__main__":
    main()
