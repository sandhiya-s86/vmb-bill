# Installing on another laptop

There is no installer and no admin password. It is one file.

---

## Step 1 — download it on that laptop

Open this link **on the new laptop**:

**https://github.com/sandhiya-s86/vmb-bill/releases/latest/download/RTGS.Bill.exe**

It downloads `RTGS Bill.exe`, about 8 MB. Move it to the **Desktop**.

> Chrome or Edge may say *"RTGS Bill.exe is not commonly downloaded"*.
> Click the **⌄** arrow next to it → **Keep**.

---

## Step 2 — run it

Double-click it. The first time, Windows shows a blue box:

```
Windows protected your PC
Microsoft Defender SmartScreen prevented an
unrecognised app from starting.
```

Click **More info**, then **Run anyway**.

This is because the file has no paid code-signing certificate (about ₹15,000–30,000 a year).
**It only appears the first time on each laptop.**

The bill window opens. That is the whole installation.

---

## Step 3 — make it easy to open again

Right-click `RTGS Bill.exe` → **Show more options** → **Pin to Start**
(or **Send to → Desktop (create shortcut)**).

---

## What that laptop needs

| | |
|---|---|
| Windows | 10 or 11 |
| Edge or Chrome | Edge is already on every Windows 10/11 machine — nothing to install |
| Internet | only to download the file. The bill itself works completely offline |
| Admin rights | none. It writes only to your own user folder |
| Python, Office, anything else | none |

---

## IMPORTANT — your old bills do **not** come across on their own

Bills are saved inside the browser on the laptop that made them. A new laptop starts empty.

**On the OLD laptop**

1. Open the app → **Shop Settings**
2. Click **⬇ Backup everything to a file**
3. A file called `rtgs-bill-backup-YYYY-MM-DD.json` is downloaded
4. Copy it to the new laptop (pen drive, WhatsApp, Google Drive — it is a small text file,
   nothing blocks it)

**On the NEW laptop**

5. Open the app → **Shop Settings**
6. Click **⬆ Restore from backup** and choose that file
7. Say **OK** to the confirmation

All bills, buyers and settings are now on the new laptop.

> Do the backup step **before** you need it. If the old laptop dies, the bills go with it.
> Once a month is a good habit.

---

## Sending the file to someone else

| Method | Works? |
|---|---|
| The download link above | ✅ best — always the newest version |
| Pen drive / USB | ✅ |
| Google Drive, OneDrive, WeTransfer | ✅ |
| **Gmail attachment** | ❌ Gmail blocks `.exe`, even inside a ZIP |
| **WhatsApp** | ❌ blocks `.exe` |

So: send the **link**, not the file.

---

## No download at all

If you would rather not install anything, the same app runs in the browser:

**https://sandhiya-s86.github.io/vmb-bill/**

Open it, then **⋮ → Apps → Install this site as an app** to get a desktop icon.
After the first visit it works without internet too.

Note: the website and the .exe keep **separate** lists of bills. Pick one and stay with it,
or use Backup / Restore to move between them.

---

## Updating later

Download the file again and replace the old one. Saved bills are not affected — they live in
the browser, not in the `.exe`.
