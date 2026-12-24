/**
 * Coolmax Wholesale: website visitor log + inquiry log + email alert.
 *
 * Paste this whole file into Extensions > Apps Script of a Google Sheet,
 * fill in ALERT_EMAIL, run setup() once, then Deploy > New deployment > Web app
 * (Execute as: Me, Who has access: Anyone). Put the web app URL in
 * SITE["sheets_url"] in tools/data_site.py and rebuild the site.
 *
 * Tabs it writes:
 *   Visitors  : one row per page view. City and Country are columns A and B.
 *   Inquiries : one row per wholesale inquiry form submission (+ email alert).
 */

// Who gets the "new inquiry" email. Several addresses: separate with commas.
// Leave empty to send to the Google account that owns this script.
var ALERT_EMAIL = 'coolmaxaircooler@gmail.com';

var TIME_ZONE = 'Asia/Karachi';   // times in the sheet are Pakistan time
var SITE_NAME = 'Coolmax Wholesale';
var MAX_LEN = 2000;               // longest value kept per cell

var VISITOR_HEADERS = ['City', 'Country', 'Time (PKT)', 'Page', 'Page title', 'Came from',
  'Language', 'Device', 'New / returning', 'Region', 'Visitor ID', 'Screen'];

var INQUIRY_HEADERS = ['Time (PKT)', 'Name', 'WhatsApp / phone', 'Country', 'Brand', 'Model(s)',
  'Quantity', 'Message', 'Company', 'Email', 'City / port', 'Buyer type', 'Sent via',
  'Site language', 'Page', 'Visitor city', 'Visitor country', 'Visitor ID'];

/** Run once from the editor: creates both tabs and asks for permission to send mail. */
function setup() {
  sheet_('Visitors', VISITOR_HEADERS);
  sheet_('Inquiries', INQUIRY_HEADERS);
  MailApp.getRemainingDailyQuota(); // triggers the "send email" permission prompt
}

/** Opening the web app URL in a browser shows this, so you can check the deployment works. */
function doGet() {
  return ContentService.createTextOutput(SITE_NAME + ' tracker is running.');
}

/** The website posts JSON here: {type: "visit" | "inquiry", ...}. */
function doPost(e) {
  var d = {};
  try {
    d = JSON.parse((e && e.postData && e.postData.contents) || '{}');
  } catch (err) {
    d = (e && e.parameter) || {};
  }
  var lock = LockService.getScriptLock();
  try {
    lock.waitLock(20000);
    if (d.type === 'inquiry') logInquiry_(d);
    else if (d.type === 'visit') logVisit_(d);
    return json_({ ok: true });
  } catch (err) {
    console.error(err);
    return json_({ ok: false });
  } finally {
    lock.releaseLock();
  }
}

function logVisit_(d) {
  var v = d.visitor || {};
  append_(sheet_('Visitors', VISITOR_HEADERS), [
    v.city, v.country, now_(), d.page, d.title, d.referrer || 'Direct',
    d.lang, d.device, d.returning ? 'Returning' : 'New', v.region, d.vid, d.screen
  ]);
}

function logInquiry_(d) {
  var f = d.fields || {};
  if (f.website) return; // hidden honeypot field: only bots fill it in
  if (!clean_(f.name) && !clean_(f.phone)) return;
  var v = d.visitor || {};
  var time = now_();
  var via = d.via === 'whatsapp' ? 'Form + WhatsApp' : 'Form';
  var sh = sheet_('Inquiries', INQUIRY_HEADERS);
  append_(sh, [
    time, f.name, f.phone, f.country, f.brand, f.model, f.quantity, f.message, f.company,
    f.email, f.city, f.buyer_type, via, f.language, d.page, v.city, v.country, d.vid
  ]);
  sendAlert_(f, v, via, time, d.page);
}

function sendAlert_(f, v, via, time, page) {
  var to = ALERT_EMAIL || Session.getEffectiveUser().getEmail();
  if (!to) return;
  var rows = [
    ['Name', f.name], ['WhatsApp / phone', f.phone], ['Country', f.country], ['Brand', f.brand],
    ['Model(s)', f.model], ['Quantity', f.quantity], ['Message', f.message], ['Company', f.company],
    ['Email', f.email], ['City / port', f.city], ['Buyer type', f.buyer_type], ['Sent via', via],
    ['Visitor location', [v.city, v.country].filter(Boolean).join(', ')], ['Page', page], ['Time (PKT)', time]
  ].filter(function (r) { return clean_(r[1]); });

  var digits = clean_(f.phone).replace(/\D/g, '');
  var wa = digits.length >= 8 ? 'https://wa.me/' + digits : '';
  var html = '<div style="font-family:Arial,sans-serif;font-size:14px;color:#111">' +
    '<h2 style="color:#1f4fd8;margin:0 0 12px">New wholesale inquiry</h2>' +
    '<table cellpadding="6" style="border-collapse:collapse">' +
    rows.map(function (r) {
      return '<tr><td style="color:#666;vertical-align:top;white-space:nowrap">' + esc_(r[0]) +
        '</td><td style="white-space:pre-wrap">' + esc_(clean_(r[1])) + '</td></tr>';
    }).join('') + '</table>' +
    (wa ? '<p><a href="' + wa + '" style="background:#25d366;color:#fff;padding:10px 16px;border-radius:8px;text-decoration:none;display:inline-block">Reply on WhatsApp</a></p>' : '') +
    '<p><a href="' + SpreadsheetApp.getActive().getUrl() + '">Open the inquiries sheet</a></p></div>';

  var mail = {
    to: to,
    name: SITE_NAME + ' website',
    subject: 'New inquiry: ' + [clean_(f.name), clean_(f.country), clean_(f.model)].filter(Boolean).join(' · '),
    htmlBody: html,
    body: rows.map(function (r) { return r[0] + ': ' + clean_(r[1]); }).join('\n') + (wa ? '\n\nWhatsApp: ' + wa : '')
  };
  if (/^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(clean_(f.email))) mail.replyTo = clean_(f.email);
  MailApp.sendEmail(mail);
}

/** Run from the editor to check the sheet and the email alert without using the website. */
function testInquiry() {
  logInquiry_({
    type: 'inquiry', via: 'form', page: '/en/wholesale-inquiry.html', vid: 'test',
    visitor: { city: 'Dubai', country: 'United Arab Emirates' },
    fields: { name: 'Test buyer', phone: '+971 50 000 0000', country: 'UAE', brand: 'Aolan',
      model: 'Mini Chiller', quantity: '200', message: 'Test inquiry, please ignore.', language: 'en' }
  });
}

// ---- helpers ----

function sheet_(name, headers) {
  var ss = SpreadsheetApp.getActive();
  var sh = ss.getSheetByName(name);
  if (!sh) {
    sh = ss.insertSheet(name);
    sh.getRange(1, 1, 1, headers.length).setValues([headers])
      .setFontWeight('bold').setBackground('#1f4fd8').setFontColor('#ffffff');
    sh.setFrozenRows(1);
  }
  return sh;
}

function append_(sh, values) {
  // A leading ' keeps "+92...", "0300..." and anything starting with = as plain text, never a formula.
  var row = values.map(function (x) { x = clean_(x); return /^([=+\-@]|0\d)/.test(x) ? "'" + x : x; });
  sh.getRange(sh.getLastRow() + 1, 1, 1, row.length).setValues([row]);
}

function clean_(x) {
  if (x === null || x === undefined) return '';
  return String(x).replace(/[\u0000-\u0008\u000b\u000c\u000e-\u001f]/g, '').trim().slice(0, MAX_LEN);
}

function now_() {
  return Utilities.formatDate(new Date(), TIME_ZONE, 'yyyy-MM-dd HH:mm:ss');
}

function esc_(s) {
  return String(s).replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;').replace(/"/g, '&quot;');
}

function json_(o) {
  return ContentService.createTextOutput(JSON.stringify(o)).setMimeType(ContentService.MimeType.JSON);
}
