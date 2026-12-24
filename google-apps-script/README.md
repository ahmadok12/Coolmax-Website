# Google Sheets tracker: visitors, inquiries, email alerts

`Code.gs` is a Google Apps Script web app. The website sends it:
- every page view → tab **Visitors** (City and Country in columns A and B, then time, page, where they came from, device, new/returning);
- every wholesale inquiry form → tab **Inquiries**, plus an email alert with a "Reply on WhatsApp" button.

Buyers still have the "Send via WhatsApp" button. It saves the inquiry to the sheet too, then opens WhatsApp.

## Set it up (about 5 minutes)
1. Open https://sheets.new and name the sheet, for example "Coolmax website".
2. Menu **Extensions → Apps Script**. Delete what is in `Code.gs`, paste this folder's `Code.gs`, and click Save.
3. Alerts go to `ALERT_EMAIL` at the top of the file (set to coolmaxaircooler@gmail.com; add more addresses with commas).
4. Pick **setup** in the function menu and click **Run**. Allow the permissions it asks for
   (if Google says "app isn't verified": Advanced → Go to project). The two tabs appear in the sheet.
5. Optional check: pick **testInquiry**, Run. A test row appears in Inquiries and you get the email.
6. **Deploy → New deployment →** gear icon **Web app**. Execute as: **Me**. Who has access: **Anyone**. Deploy.
7. Copy the **Web app URL** (ends in `/exec`). Put it in `SITE["sheets_url"]` in `tools/data_site.py`,
   run `python3 tools/build.py`, commit and push. Vercel publishes it.

To stop counting your own visits, open any page once with `?notrack=1` on each of your browsers
(for example `https://www.coolmaxaircooler.shop/?notrack=1`). `?notrack=0` turns counting back on.

## Changing the script later
After editing `Code.gs`: **Deploy → Manage deployments →** pencil → Version: **New version** → Deploy.
This keeps the same URL, so the website needs no change.

## Notes
- City and country come from the free ipwho.is lookup, done once per visit session in the visitor's browser.
  The IP address itself is not saved. If the lookup fails, the row still saves with the visitor's time zone in Region.
- Gmail accounts can send about 100 alert emails a day from Apps Script; Google Workspace accounts about 1,500.
- Crawlers and bots are skipped. A hidden "website" field catches spam bots on the form.
- The 3D viewer pages (`/3d/`) are built separately and do not load the tracker.
