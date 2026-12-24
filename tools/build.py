"""Static site generator for the Coolmax Wholesale website (English + Arabic).

Run:  python3 tools/build.py
Output goes to ./site — upload that folder to any static host (Netlify, Cloudflare Pages, cPanel...).
"""
import html
import json
import os
import re
import shutil
from datetime import date

from PIL import Image

import data_aolan
import data_coolmax
import data_purebreeze
from data_content import ABOUT, GUIDE, MORE_COUNTRIES
from data_aolan import BRAND as AOLAN, SUPPLY_AIR
from data_site import MARKETS, PLACEHOLDER_BRANDS, SITE, SPEC_LABELS, T, VALUE_AR

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "site")
IMG = "assets/img"
LANGS = ["en", "ar"]
TODAY = date.today().isoformat()
# Path prefix when the site lives in a sub-folder (e.g. GitHub Pages project sites); "" on a root domain.
BASE = __import__("urllib.parse").parse.urlparse(SITE["url"]).path.rstrip("/")

ME_TIMEZONES = [
    "Asia/Riyadh", "Asia/Dubai", "Asia/Qatar", "Asia/Kuwait", "Asia/Bahrain", "Asia/Muscat", "Asia/Baghdad",
    "Asia/Amman", "Asia/Beirut", "Asia/Damascus", "Asia/Aden", "Asia/Gaza", "Asia/Hebron", "Africa/Cairo",
    "Africa/Tripoli", "Africa/Khartoum", "Africa/Algiers", "Africa/Tunis", "Africa/Casablanca", "Africa/Nouakchott",
]

CATEGORY_IMAGE = {"chiller": "mini-chiller", "industrial": "wind-domination", "outdoor": "azl-300", "home": "azl045-zy13a", "ventilation": "extraction-fan"}
for _c in data_aolan.CATEGORIES:
    _c["image"] = CATEGORY_IMAGE[_c["slug"]]

# Brand order is the order used in menus, cards and the inquiry form. "catalogue" names the spec source.
BRANDS = []
for _mod, _cat in ((data_coolmax, "Coolmax 2026"), (data_aolan, "Aolan 2026"), (data_purebreeze, "PureBreeze")):
    _b = dict(_mod.BRAND, categories=_mod.CATEGORIES, products=_mod.PRODUCTS, catalogue=_cat)
    for _p in _mod.PRODUCTS:
        _p["brand"] = _b
    BRANDS.append(_b)
BRAND = {b["slug"]: b for b in BRANDS}
PRODUCTS = [p for b in BRANDS for p in b["products"]]

# (brand, product slug, label, airflow per unit)
CALC_OPTIONS = [
    ("coolmax", "cm-18-25-centrifugal", "Coolmax CM-18TC (industrial)", 13000),
    ("coolmax", "cm-30-50-centrifugal", "Coolmax CM-50TC (industrial)", 25000),
    ("purebreeze", "pb-bldc-cube", "PureBreeze PB-98C BLDC", 18000),
    ("aolan", "wind-supremo", "Aolan Wind Supremo", 18000),
    ("aolan", "wind-domination", "Aolan Wind Domination AZL30", 30000),
    ("aolan", "wind-superior", "Aolan Wind Superior AZL50", 50000),
    ("aolan", "azl-300", "Aolan AZL-300 (portable)", 30000),
    ("aolan", "azl-180", "Aolan AZL-180 (portable)", 18000),
]

SITEMAP = []  # (en_path, ar_path)
_size_cache = {}


# ---------------------------------------------------------------- helpers
def esc(s):
    return html.escape(str(s), quote=True)


def L(v, lang):
    return v.get(lang, v.get("en")) if isinstance(v, dict) else v


def t(key, lang, **kw):
    s = T[key][lang].replace("[[", "").replace("]]", "")
    return s.format(**kw) if kw else s


def hx(key, lang):
    """Heading text. The [[accent]] markers in the copy are dropped: every heading is set in one colour."""
    return T[key][lang].replace("[[", "").replace("]]", "")


def sec_head(eyebrow, title, lead="", tag="h2"):
    """Section heading: the title on the left, an optional lead beside it. `eyebrow` is kept for callers but not shown."""
    lead_html = f'<p class="sub">{lead}</p>' if lead else ""
    return f"""<div class="sec-head"><{tag} class="h2">{title}</{tag}>{lead_html}</div>"""


_VALUE_KEYS = sorted(VALUE_AR, key=len, reverse=True)


def tr_value(v, lang):
    v = L(v, lang)
    if lang != "ar":
        return v
    for k in _VALUE_KEYS:
        v = re.sub(r"(?<![A-Za-z])" + re.escape(k) + r"(?![A-Za-z])", VALUE_AR[k], v)
    return v.replace(", ", "، ")


def href(cur, target):
    rel = os.path.relpath(target, os.path.dirname(cur) or ".")
    return rel.replace(os.sep, "/")


def abs_url(path):
    path = path[: -len("index.html")] if path.endswith("index.html") else path
    return f"{SITE['url']}/{path}"


def fit_title(*options, limit=60):
    """First title that fits in Google's ~60-character title width; the last option is used if none fit."""
    for o in options:
        if len(o) <= limit:
            return o
    return options[-1]


def org_ld(lang):
    """The business entity (same @id on every page, so search and AI engines join it into one brand entity)."""
    return {
        "@context": "https://schema.org",
        "@type": "WholesaleStore",
        "@id": f"{SITE['url']}/#business",
        "name": L(SITE["name"], lang),
        "alternateName": [SITE["name"]["en"], SITE["name"]["ar"], "Coolmax Air Cooler"],
        "description": t("footer_about", lang),
        "url": f"{SITE['url']}/",
        "logo": f"{SITE['url']}/assets/img/brands/coolmax-logo.png",
        "image": f"{SITE['url']}/assets/img/og.jpg",
        "email": SITE["email"],
        "telephone": SITE["phone_tel"],
        "address": {"@type": "PostalAddress", **SITE["address_ld"]},
        "hasMap": SITE["map_url"],
        "areaServed": [{"@type": "Country", "name": L(n, "en")} for _, n in MARKETS] + [{"@type": "Place", "name": "Worldwide"}],
        "brand": [{"@type": "Brand", "name": b["name"]} for b in BRANDS],
        "knowsLanguage": ["en", "ar", "ur"],
        "contactPoint": {"@type": "ContactPoint", "contactType": "sales", "telephone": SITE["phone_tel"], "email": SITE["email"],
                         "areaServed": "Worldwide", "availableLanguage": ["English", "Arabic", "Urdu"]},
        **({"sameAs": SITE["same_as"]} if SITE.get("same_as") else {}),
    }


def faq_ld(pairs):
    return {
        "@context": "https://schema.org",
        "@type": "FAQPage",
        "mainEntity": [{"@type": "Question", "name": q, "acceptedAnswer": {"@type": "Answer", "text": a}} for q, a in pairs],
    }


def other(lang):
    return "ar" if lang == "en" else "en"


def swap_lang(path, lang):
    return other(lang) + path[len(lang):]


def img_info(rel):
    """(width, height, is_cutout): cut-out product photos have a transparent background."""
    if rel not in _size_cache:
        with Image.open(os.path.join(OUT, rel)) as im:
            cut = im.mode == "RGBA" and im.getchannel("A").getextrema()[0] < 255
            _size_cache[rel] = (*im.size, cut)
    return _size_cache[rel]


def img_rel(name, small=False, ext="webp"):
    """Image names are "folder/name"; bare names are Aolan images."""
    name = name if "/" in name else f"aolan/{name}"
    return f"{IMG}/{name}{'-sm' if small else ''}.{ext}"


def og_rel(name):
    return img_rel(name, ext="jpg").replace("assets/img/", "assets/img/og/", 1)


def img(cur, name, alt, small=False, eager=False, cls=""):
    rel = img_rel(name, small)
    w, h, cut = img_info(rel)
    loading = 'fetchpriority="high"' if eager else 'loading="lazy" decoding="async"'
    cls = " ".join(x for x in (cls, "cut" if cut else "") if x)
    c = f' class="{cls}"' if cls else ""
    return f'<img src="{href(cur, rel)}" alt="{esc(alt)}" width="{w}" height="{h}" {loading}{c}>'


def wa_link(text=""):
    from urllib.parse import quote

    return f"https://wa.me/{SITE['whatsapp']}" + (f"?text={quote(text)}" if text else "")


def tel_link():
    return f"tel:{SITE['phone_tel']}"


def contact_list(lang, cls="c-list"):
    """Call, email, website and shop address as icon rows (contact card)."""
    rows = [
        (ICON["phone"], t("c_call", lang), f'<a href="{tel_link()}" dir="ltr">{esc(SITE["phone_display"])}</a>'),
        (ICON["mail"], t("c_email", lang), f'<a href="mailto:{SITE["email"]}" dir="ltr">{esc(SITE["email"])}</a>'),
        (ICON["globe"], t("c_web", lang), f'<span dir="ltr">{esc(SITE["domain"])}</span>'),
        (ICON["pin"], t("c_shop", lang), f'<address>{esc(L(SITE["address"], lang))}</address>'
         f'<a class="c-map" href="{esc(SITE["map_url"])}" rel="noopener" target="_blank">{t("c_map", lang)}</a>'),
    ]
    return f'<ul class="{cls}">' + "".join(
        f'<li><span class="c-ico">{i}</span><span class="c-txt"><small>{esc(k)}</small>{v}</span></li>' for i, k, v in rows) + "</ul>"


def first_num(s):
    m = re.search(r"\d[\d,]*\.?\d*", s)
    return float(m.group().replace(",", "")) if m else None


def spec(p, key):
    for k, vals in p.get("specs", []):
        if k == key:
            return vals
    return None


def airflow_range(p):
    vals = spec(p, "airflow")
    if not vals and p.get("table"):
        vals = [r[5] for r in p["table"]["rows"]]
    nums = [first_num(v) for v in vals or [] if first_num(v)]
    if not nums:
        return ""
    lo, hi = int(min(nums)), int(max(nums))
    return f"{lo:,}" if lo == hi else f"{lo:,}–{hi:,}"


def product_path(lang, p):
    return f"{lang}/brands/{p['brand']['slug']}/{p['slug']}.html"


def brand_path(lang, b):
    return f"{lang}/brands/{b['slug']}/index.html"


def svg_logo(cur, name, alt, cls, lazy=True):
    """Brand logos kept as SVG (assets/img/brands/<name>.svg); width/height come from the viewBox."""
    rel = f"{IMG}/brands/{name}.svg"
    with open(os.path.join(OUT, rel)) as fh:
        w, h = re.search(r'viewBox="[-\d.]+ [-\d.]+ ([\d.]+) ([\d.]+)"', fh.read()).groups()
    lz = ' loading="lazy" decoding="async"' if lazy else ""
    return f'<img class="{cls}" src="{href(cur, rel)}" alt="{esc(alt)}" width="{round(float(w))}" height="{round(float(h))}"{lz}>'


def logo_img(cur, cls="logo-mark"):
    rel = "assets/img/brands/coolmax-mark.webp"
    w, h, _ = img_info(rel)
    return f'<img class="{cls}" src="{href(cur, rel)}" alt="" width="{w}" height="{h}">'


def ld(obj):
    return f'<script type="application/ld+json">{json.dumps(obj, ensure_ascii=False)}</script>'


ICON = {
    "check": '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M20 6 9 17l-5-5" fill="none" stroke="currentColor" stroke-width="2.5" stroke-linecap="round" stroke-linejoin="round"/></svg>',
    "arrow": '<svg class="flip" viewBox="0 0 24 24" aria-hidden="true"><path d="M5 12h14M13 6l6 6-6 6" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"/></svg>',
    "wa": '<svg viewBox="0 0 24 24" aria-hidden="true"><path fill="currentColor" d="M12 2a10 10 0 0 0-8.6 15.1L2 22l5-1.3A10 10 0 1 0 12 2Zm0 18.2a8.2 8.2 0 0 1-4.2-1.2l-.3-.2-3 .8.8-2.9-.2-.3A8.2 8.2 0 1 1 12 20.2Zm4.5-6.1c-.2-.1-1.5-.7-1.7-.8s-.4-.1-.6.1-.7.8-.8 1-.3.2-.5.1a6.7 6.7 0 0 1-3.3-2.9c-.2-.4.2-.4.7-1.3a.5.5 0 0 0 0-.4l-.8-1.8c-.2-.5-.4-.4-.6-.4h-.5a1 1 0 0 0-.7.3 3 3 0 0 0-.9 2.2 5.2 5.2 0 0 0 1.1 2.8 11.9 11.9 0 0 0 4.6 4c1.7.7 2.4.8 3.2.7a2.8 2.8 0 0 0 1.8-1.3 2.3 2.3 0 0 0 .2-1.3c-.1-.1-.3-.2-.5-.3Z"/></svg>',
    "ne": '<svg class="flip" viewBox="0 0 24 24" aria-hidden="true"><path d="M7 17 17 7M8 7h9v9" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"/></svg>',
    "down": '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M12 5v14M6 13l6 6 6-6" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"/></svg>',
    "phone": '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M5 4h4l2 5-2.5 1.5a11 11 0 0 0 5 5L15 13l5 2v4a2 2 0 0 1-2 2A16 16 0 0 1 3 6a2 2 0 0 1 2-2" fill="none" stroke="currentColor" stroke-width="1.6" stroke-linejoin="round"/></svg>',
    "c1": '<svg viewBox="0 0 48 48" aria-hidden="true"><path d="M26 4 10 28h13l-3 16 18-26H25l1-14Z" fill="none" stroke="currentColor" stroke-width="2" stroke-linejoin="round"/></svg>',
    "c2": '<svg viewBox="0 0 48 48" aria-hidden="true"><path d="M6 16c8-6 14 6 22 0s14-6 14-6M6 26c8-6 14 6 22 0s14-6 14-6M6 36c8-6 14 6 22 0s14-6 14-6" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round"/></svg>',
    "c3": '<svg viewBox="0 0 48 48" aria-hidden="true"><circle cx="24" cy="24" r="8" fill="none" stroke="currentColor" stroke-width="2"/><path d="M24 4v6M24 38v6M4 24h6M38 24h6M10 10l4 4M34 34l4 4M10 38l4-4M34 14l4-4" stroke="currentColor" stroke-width="2" stroke-linecap="round"/></svg>',
    "c4": '<svg viewBox="0 0 48 48" aria-hidden="true"><ellipse cx="20" cy="14" rx="12" ry="5" fill="none" stroke="currentColor" stroke-width="2"/><path d="M8 14v10c0 3 5 5 12 5s12-2 12-5V14M8 24v10c0 3 5 5 12 5 3 0 6-.5 8-1.3" fill="none" stroke="currentColor" stroke-width="2"/><circle cx="36" cy="34" r="7" fill="none" stroke="currentColor" stroke-width="2"/></svg>',
    "mail": '<svg viewBox="0 0 24 24" aria-hidden="true"><rect x="3" y="5" width="18" height="14" rx="2.5" fill="none" stroke="currentColor" stroke-width="1.6"/><path d="m4 7 8 6 8-6" fill="none" stroke="currentColor" stroke-width="1.6" stroke-linejoin="round"/></svg>',
    "pin": '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M12 21s-7-6.1-7-11.5a7 7 0 0 1 14 0C19 14.9 12 21 12 21Z" fill="none" stroke="currentColor" stroke-width="1.6" stroke-linejoin="round"/><circle cx="12" cy="9.5" r="2.5" fill="none" stroke="currentColor" stroke-width="1.6"/></svg>',
    "globe": '<svg viewBox="0 0 24 24" aria-hidden="true"><circle cx="12" cy="12" r="9" fill="none" stroke="currentColor" stroke-width="1.6"/><path d="M3 12h18M12 3c2.5 2.6 3.8 5.6 3.8 9s-1.3 6.4-3.8 9c-2.5-2.6-3.8-5.6-3.8-9S9.5 5.6 12 3Z" fill="none" stroke="currentColor" stroke-width="1.6"/></svg>',
    "factory": '<svg viewBox="0 0 48 48" aria-hidden="true"><path d="M4 42V22l11 7v-7l11 7v-7l11 7V8h7v34Z" fill="none" stroke="currentColor" stroke-width="2" stroke-linejoin="round"/><path d="M12 35h4M22 35h4M32 35h4" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round"/></svg>',
    "tune": '<svg viewBox="0 0 48 48" aria-hidden="true"><path d="M8 12h20M36 12h4M8 24h6M22 24h18M8 36h22M38 36h2" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round"/><circle cx="32" cy="12" r="4" fill="none" stroke="currentColor" stroke-width="2"/><circle cx="18" cy="24" r="4" fill="none" stroke="currentColor" stroke-width="2"/><circle cx="34" cy="36" r="4" fill="none" stroke="currentColor" stroke-width="2"/></svg>',
    "logo": '<svg viewBox="0 0 40 40" aria-hidden="true"><circle cx="20" cy="20" r="19" fill="#2f5bd3"/><g stroke="#161616" stroke-width="2.6" stroke-linecap="round" fill="none"><path d="M20 8v24M9.6 14l20.8 12M9.6 26l20.8-12"/><path d="M16.5 9.5 20 13l3.5-3.5M16.5 30.5 20 27l3.5 3.5"/></g></svg>',
}


# ---------------------------------------------------------------- layout
# Mega menu: the hero products shown under each brand (product slug, short label), and a one-line pitch per brand.
MEGA = {
    "coolmax": [("cm-18-25-axial", "CM-18 Axial"), ("cm-30-50-axial", "CM-50 Axial"), ("cm-700", "CM-700")],
    "aolan": [("mini-chiller", "Mini Chiller"), ("wind-supremo", "Wind Supremo"), ("azl-300", "AZL-300")],
    "purebreeze": [("pb-bldc-cube", "BLDC Cube"), ("pb-28000", "PB-28000"), ("pb-900-turbo", "PB-900 Turbo")],
}
BRAND_LINE = {
    "coolmax": {"en": "Everyday sellers: industrial to home", "ar": "الأكثر مبيعاً يومياً: من الصناعي إلى المنزلي"},
    "aolan": {"en": "Big industrial, solar and Mini Chiller", "ar": "صناعي كبير وطاقة شمسية وميني تشيلر"},
    "purebreeze": {"en": "New BLDC cube and home coolers", "ar": "المكعب الجديد BLDC ومكيفات منزلية"},
}


def key_stat(p):
    """The one number a buyer compares first: cooling capacity for chillers, airflow for everything else."""
    cap = spec(p, "capacity")
    return f"{cap[0]}–{cap[-1]} kW" if cap else f"{airflow_range(p)} m³/h"


def brand_chip(lang, b):
    if b.get("badge"):
        return f'<span class="chip chip-new">{t("brand_new_badge", lang)}</span>'
    return f'<span class="chip chip-ok">{t("models_count", lang, n=len(b["products"]))}</span>'


def mega_menu(cur, lang):
    cols = ""
    new_tag = f'<span class="mm-new">{t("new_short", lang)}</span>'
    for b in BRANDS:
        prods = {p["slug"]: p for p in b["products"]}
        tiles = "".join(
            f'<a class="mm-tile" href="{href(cur, product_path(lang, prods[s]))}">'
            f'<span class="mm-img">{img(cur, prods[s]["image"], "", small=True)}'
            f'{new_tag if prods[s].get("new") else ""}</span>'
            f'<b dir="ltr">{esc(label)}</b><small dir="ltr">{esc(key_stat(prods[s]))}</small></a>'
            for s, label in MEGA[b["slug"]]
        )
        bp = href(cur, brand_path(lang, b))
        cols += (
            f'<div class="mm-col"><a class="mm-brand" href="{bp}"><span class="mm-name">{svg_logo(cur, b["svg_logo"], b["name"], "mm-logo") if b.get("svg_logo") else esc(b["name"])}{brand_chip(lang, b)}</span>'
            f'<span class="mm-line">{esc(L(BRAND_LINE[b["slug"]], lang))}</span></a>'
            f'<div class="mm-tiles">{tiles}</div>'
            f'<a class="mm-all" href="{bp}">{t("mm_all", lang, n=len(b["products"]))} {ICON["arrow"]}</a></div>'
        )
    return (f'<div class="mm"><div class="mm-cols">{cols}</div>'
            f'<div class="mm-foot"><span>{t("mm_help", lang)}</span>'
            f'<a class="btn btn-wa" href="{wa_link()}" rel="noopener">{ICON["wa"]}{t("cta_whatsapp", lang)}</a></div></div>')


def category_sections(cur, lang, cats, prods):
    out = ""
    for c in cats:
        cards = "".join(product_card(cur, lang, p) for p in prods if p["category"] == c["slug"])
        out += f"""<section class="sec cat" id="{c['slug']}"><div class="wrap">
<div class="cat-head"><h2 class="h2">{esc(c[lang])}</h2><p class="sub">{esc(L(c['desc'], lang))}</p></div><div class="grid4 pgrid">{cards}</div></div></section>"""
    return out


def header(cur, lang):
    home = href(cur, f"{lang}/index.html")
    calc = href(cur, f"{lang}/cooler-sizing-calculator.html")
    contact = href(cur, f"{lang}/wholesale-inquiry.html")
    guide = href(cur, f"{lang}/evaporative-air-cooler-guide.html")
    about = href(cur, f"{lang}/about.html")
    alt = href(cur, swap_lang(cur, lang))
    o = other(lang)
    mm = mega_menu(cur, lang)
    nav = (
        f'<a href="{home}">{t("nav_home", lang)}</a>'
        f'<details class="dd"><summary>{t("nav_brands", lang)}</summary>{mm}</details>'
        f'<a href="{calc}">{t("nav_calc", lang)}</a><a href="{contact}">{t("nav_contact", lang)}</a>'
    )
    return f"""<a class="skip" href="#main">{t('skip', lang)}</a>
<header class="site-header">
  <div id="geo-banner" class="geo-banner" hidden><span lang="{o}">{t('geo_banner', lang)}</span> <a href="{alt}" lang="{o}" data-setlang="{o}">{t('geo_banner_btn', lang)}</a><button type="button" class="geo-x" aria-label="Close">×</button></div>
  <div class="wrap header-in">
    <a class="logo" href="{home}">{logo_img(cur)}<span>{esc(L(SITE['name'], lang))}</span></a>
    <nav class="main-nav" aria-label="Main">{nav}</nav>
    <a class="hdr-phone" href="{wa_link()}" rel="noopener"><span class="hdr-ico">{ICON['phone']}</span><span><small>{t('call_us', lang)}</small><b dir="ltr">{esc(SITE['phone_display'])}</b></span></a>
    <a class="lang-switch" href="{alt}" hreflang="{o}" lang="{o}" data-setlang="{o}" title="{esc(t('lang_switch_label', lang))}">{t('lang_switch', lang)}</a>
    <a class="btn btn-gold hdr-cta" href="{contact}">{t('cta_quote', lang)}</a>
    <details class="mnav"><summary aria-label="{t('menu', lang)}"><span></span><span></span><span></span></summary>
      <div class="mnav-panel">
        <p class="mnav-h">{t('nav_brands', lang)}</p>{mm}
        <div class="mnav-links"><a href="{home}">{t('nav_home', lang)}</a><a href="{calc}">{t('nav_calc', lang)}</a><a href="{guide}">{t('nav_guide', lang)}</a><a href="{about}">{t('nav_about', lang)}</a><a href="{contact}">{t('nav_contact', lang)}</a></div>
      </div>
    </details>
  </div>
</header>"""


def footer(cur, lang):
    brand_links = [(brand_path(lang, b), b["name"]) for b in BRANDS + PLACEHOLDER_BRANDS]
    brands = "".join(f'<li><a href="{href(cur, p)}">{esc(n)}</a></li>' for p, n in brand_links)
    cats = "".join(
        f'<li><a href="{href(cur, brand_path(lang, b))}#{c["slug"]}"><span class="f-brand">{esc(b["name"])}</span> {esc(c[lang])}</a></li>'
        for b in BRANDS for c in b["categories"][:2]
    )
    markets = ("، " if lang == "ar" else ", ").join([L(n, lang) for _, n in MARKETS] + [t("markets_world", lang)])
    return f"""<footer class="site-footer">
  <div class="wrap footer-grid">
    <div class="f-about"><a class="logo logo-light" href="{href(cur, f'{lang}/index.html')}">{logo_img(cur)}<span>{esc(L(SITE['name'], lang))}</span></a>
      <p>{t('footer_about', lang)}</p><p class="muted-light">{esc(markets)}</p></div>
    <div><h2>{t('nav_brands', lang)}</h2><ul>{brands}</ul></div>
    <div class="f-cats"><h2>{t('cats_title', lang)}</h2><ul>{cats}</ul></div>
    <div><h2>{t('nav_contact', lang)}</h2><ul>
      <li><a href="{tel_link()}">{t('c_call', lang)} <span dir="ltr">{esc(SITE['phone_display'])}</span></a></li>
      <li><a href="{wa_link()}" rel="noopener">WhatsApp</a></li>
      <li><a href="mailto:{SITE['email']}" dir="ltr">{esc(SITE['email'])}</a></li>
      <li><span dir="ltr">{esc(SITE['domain'])}</span></li>
      <li><a href="{esc(SITE['map_url'])}" rel="noopener" target="_blank"><address class="f-addr">{esc(L(SITE['address'], lang))}</address></a></li>
      <li><a href="{href(cur, f'{lang}/cooler-sizing-calculator.html')}">{t('nav_calc', lang)}</a></li>
      <li><a href="{href(cur, f'{lang}/evaporative-air-cooler-guide.html')}">{t('nav_guide', lang)}</a></li>
      <li><a href="{href(cur, f'{lang}/about.html')}">{t('nav_about', lang)}</a></li></ul></div>
  </div>
  <div class="wrap footer-bottom">© 2026 {esc(L(SITE['name'], lang))}. {t('footer_rights', lang)}</div>
</footer>
<a class="wa-float" href="{wa_link()}" rel="noopener" aria-label="WhatsApp">{ICON['wa']}</a>
<nav class="mbar" aria-label="{t('cta_quote', lang)}"><a class="mbar-q" href="{href(cur, f'{lang}/wholesale-inquiry.html')}">{t('cta_quote', lang)}</a><a class="mbar-wa" href="{wa_link()}" rel="noopener">{ICON['wa']}{t('cta_whatsapp', lang)}</a></nav>"""


def page(cur, lang, title, desc, body, schema=(), noindex=False, og_image="assets/img/og.jpg", has_alt=True):
    alt_path = swap_lang(cur, lang)
    fonts = (
        "family=Gloock&family=Urbanist:wght@400;500;600;700"
        if lang == "en"
        else "family=Gloock&family=Noto+Naskh+Arabic:wght@600&family=IBM+Plex+Sans+Arabic:wght@400;500;600;700&family=Urbanist:wght@500;600;700"
    )
    en_path, ar_path = (cur, alt_path) if lang == "en" else (alt_path, cur)
    x_default = "" if cur.endswith("/index.html") and cur.count("/") == 1 else en_path
    alternates = ""
    if has_alt:
        alternates = (
            f'<link rel="alternate" hreflang="en" href="{abs_url(en_path)}">'
            f'<link rel="alternate" hreflang="ar" href="{abs_url(ar_path)}">'
            f'<link rel="alternate" hreflang="x-default" href="{abs_url(x_default)}">'
        )
    if not noindex:
        SITEMAP.append((en_path, ar_path)) if lang == "en" else None
    robots = '<meta name="robots" content="noindex, follow">' if noindex else '<meta name="robots" content="index, follow, max-image-preview:large, max-snippet:-1">'
    redirect = ""
    if lang == "en":
        # Middle East visitors (Arabic browser or Gulf/Arab time zone) with no saved choice go to the Arabic page.
        redirect = (
            "<script>(function(){try{if(localStorage.getItem('cm_lang'))return}catch(e){return}"
            f"var z={json.dumps(ME_TIMEZONES)},n=(navigator.languages||[navigator.language])[0]||'',tz='';"
            "try{tz=Intl.DateTimeFormat().resolvedOptions().timeZone}catch(e){}"
            f"if(/^ar/i.test(n)||z.indexOf(tz)>-1)location.replace({json.dumps(href(cur, alt_path))}+location.hash)}})()</script>"
        )
    if not noindex and not any(s_.get("@id") == f"{SITE['url']}/#business" for s_ in schema):
        schema = [org_ld(lang), *schema]
    schema_html = "".join(ld(s) for s in schema)
    locale = "en_US" if lang == "en" else "ar_AE"
    locale_alt = "ar_AE" if lang == "en" else "en_US"
    return f"""<!doctype html>
<html lang="{lang}" dir="{'rtl' if lang == 'ar' else 'ltr'}">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
{redirect}
<title>{esc(title)}</title>
<meta name="description" content="{esc(desc)}">
<link rel="canonical" href="{abs_url(cur)}">
{alternates}
{robots}
<meta property="og:type" content="website">
<meta property="og:site_name" content="{esc(L(SITE['name'], lang))}">
<meta property="og:title" content="{esc(title)}">
<meta property="og:description" content="{esc(desc)}">
<meta property="og:url" content="{abs_url(cur)}">
<meta property="og:image" content="{SITE['url']}/{og_image}">
<meta property="og:locale" content="{locale}">
{f'<meta property="og:locale:alternate" content="{locale_alt}">' if has_alt else ''}
<meta name="twitter:card" content="summary_large_image">
<meta name="twitter:title" content="{esc(title)}">
<meta name="twitter:description" content="{esc(desc)}">
<meta name="twitter:image" content="{SITE['url']}/{og_image}">
<meta name="theme-color" content="#0c1320">
<link rel="icon" href="{href(cur, 'assets/favicon.png')}" type="image/png">
<link rel="preconnect" href="https://fonts.googleapis.com">
<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link rel="stylesheet" href="https://fonts.googleapis.com/css2?{fonts}&display=swap">
<link rel="stylesheet" href="{href(cur, 'assets/css/site.css')}">
{schema_html}
</head>
<body data-lang="{lang}" data-wa="{SITE['whatsapp']}" data-form="{esc(SITE['form_endpoint'])}">
{header(cur, lang)}
<main id="main">
{body}
</main>
{footer(cur, lang)}
<script src="{href(cur, 'assets/js/site.js')}" defer></script>
</body>
</html>
"""


def write(path, content):
    full = os.path.join(OUT, path)
    os.makedirs(os.path.dirname(full), exist_ok=True)
    with open(full, "w", encoding="utf-8") as f:
        f.write(content)


def breadcrumbs(cur, lang, items):
    """items: list of (path or None, label)."""
    parts = []
    schema = {"@context": "https://schema.org", "@type": "BreadcrumbList", "itemListElement": []}
    for i, (p, label) in enumerate(items, 1):
        if p:
            parts.append(f'<a href="{href(cur, p)}">{esc(label)}</a>')
        else:
            parts.append(f'<span aria-current="page">{esc(label)}</span>')
        schema["itemListElement"].append(
            {"@type": "ListItem", "position": i, "name": label, **({"item": abs_url(p)} if p else {})}
        )
    return f'<nav class="crumbs" aria-label="Breadcrumb">{" <span>/</span> ".join(parts)}</nav>', schema


# ---------------------------------------------------------------- shared blocks
def product_card(cur, lang, p):
    solar = f'<span class="chip chip-sun">{t("solar_badge", lang)}</span>' if p.get("solar") else ""
    feat = f'<span class="chip">{t("featured_kicker", lang)}</span>' if p.get("featured") else ""
    if p.get("new"):
        feat = f'<span class="chip chip-new">{t("new_badge", lang)}</span>'

    af = airflow_range(p)
    return f"""<a class="pcard" href="{href(cur, product_path(lang, p))}">
  <div class="pcard-img">{img(cur, p['image'], f"{p['brand']['name']} {p['name']}", small=True)}</div>
  <div class="pcard-body">{feat}{solar}<h3>{esc(p['name'])}</h3><p>{esc(L(p['headline'], lang))}</p>
  <p class="pcard-meta"><span>{t('airflow', lang)}</span> <b dir="ltr">{af} m³/h</b></p></div>
</a>"""


def calculator(cur, lang):
    opts = "".join(f'<option value="{v}">{esc(lbl)}</option>' for v, lbl in T["calc_use_opts"][lang])
    models = json.dumps(
        [{"name": n, "airflow": a, "href": href(cur, f"{lang}/brands/{b}/{s}.html")} for b, s, n, a in CALC_OPTIONS]
    )
    contact = href(cur, f"{lang}/wholesale-inquiry.html")
    return f"""<div class="calc card" data-models='{esc(models)}' data-contact="{contact}">
  <div class="calc-in">
    <label>{t('calc_area', lang)}<input type="number" name="area" min="10" step="10" value="1000" inputmode="numeric"></label>
    <label>{t('calc_height', lang)}<input type="number" name="height" min="2" step="0.5" value="4" inputmode="decimal"></label>
    <label class="span2">{t('calc_use', lang)}<select name="ach">{opts}</select></label>
  </div>
  <div class="calc-out">
    <p class="calc-need">{t('calc_need', lang)}: <b dir="ltr" data-out="need">—</b></p>
    <table class="calc-table"><thead><tr><th>{t('calc_option', lang)}</th><th>{t('airflow', lang)}</th><th>{t('calc_qty', lang)}</th></tr></thead><tbody data-out="rows"></tbody></table>
    <a class="btn btn-primary" data-out="send" href="{contact}">{t('calc_send', lang)} {ICON['arrow']}</a>
    <p class="small muted">{t('calc_note', lang)}</p>
  </div>
  <span hidden data-units="{t('calc_units', lang)}"></span>
</div>"""


def inquiry_form(cur, lang, model="", brand=""):
    countries = "".join(f'<option value="{esc(L(n, "en"))}">{esc(L(n, lang))}</option>' for n in [n for _, n in MARKETS] + MORE_COUNTRIES)
    countries += f'<option value="Other">{t("f_other", lang)}</option>'
    types = "".join(f'<option>{esc(x)}</option>' for x in T["f_types"][lang])
    brands = f'<option value="">{t("f_any", lang)}</option>' + "".join(
        f'<option{" selected" if b["slug"] == brand else ""}>{b["name"]}</option>'
        for b in BRANDS
    )
    submit = t("f_submit", lang) if SITE["form_endpoint"] else t("f_submit_wa", lang)
    return f"""<form class="inq card" method="post" action="{esc(SITE['form_endpoint'] or '#')}" novalidate>
  <div class="grid2">
    <label>{t('f_name', lang)} *<input name="name" required autocomplete="name"></label>
    <label>{t('f_phone', lang)} *<input name="phone" type="tel" required autocomplete="tel" dir="ltr"></label>
    <label>{t('f_country', lang)} *<select name="country" required>{countries}</select></label>
    <label>{t('f_brand', lang)}<select name="brand">{brands}</select></label>
    <label>{t('f_model', lang)}<input name="model" value="{esc(model)}" dir="auto"></label>
    <label>{t('f_qty', lang)}<input name="quantity" inputmode="numeric"></label>
    <label class="span2">{t('f_msg', lang)}<textarea name="message" rows="3" placeholder="{esc(t('f_msg_ph', lang))}"></textarea></label>
  </div>
  <details class="more"><summary>{t('f_more', lang)}</summary><div class="grid2">
    <label>{t('f_company', lang)}<input name="company" autocomplete="organization"></label>
    <label>{t('f_email', lang)}<input name="email" type="email" autocomplete="email" dir="ltr"></label>
    <label>{t('f_city', lang)}<input name="city"></label>
    <label>{t('f_type', lang)}<select name="buyer_type">{types}</select></label>
  </div></details>
  <input type="hidden" name="language" value="{lang}">
  <button class="btn btn-primary btn-lg" type="submit">{ICON['wa'] if not SITE['form_endpoint'] else ''}{submit}</button>
  <p class="form-status" role="status" data-ok="{esc(t('f_ok', lang))}" data-err="{esc(t('f_err', lang))}"></p>
</form>"""


def cta_band(cur, lang, title, lead, model="", brand=""):
    from urllib.parse import urlencode

    q = urlencode({k: v for k, v in (("model", model), ("brand", brand)) if v})
    contact = href(cur, f"{lang}/wholesale-inquiry.html") + (f"?{q}" if q else "")
    wa_text = f"{t('cta_quote', lang)}: {BRAND[brand]['name'] if brand in BRAND else ''} {model}".replace("  ", " ").strip() if model else ""
    return f"""<section class="cta-band"><div class="wrap cta-in">
  <div><h2>{title if '<span' in title else esc(title)}</h2><p>{esc(lead)}</p></div>
  <div class="cta-btns"><a class="btn btn-gold" href="{contact}">{t('cta_quote', lang)}</a>
  <a class="btn btn-wa" href="{wa_link(wa_text)}" rel="noopener">{ICON['wa']}{t('cta_whatsapp', lang)}</a></div>
</div></section>"""


def supply_table(lang):
    head = "".join(f"<th>{rh}%</th>" for rh in SUPPLY_AIR["rh"])
    rows = ""
    for amb, vals in SUPPLY_AIR["rows"]:
        cells = "".join(f'<td class="{"hot" if v and amb - v >= 15 else ""}">{v if v else "—"}</td>' for v in vals)
        rows += f"<tr><th scope=\"row\">{amb}°</th>{cells}</tr>"
    return f"""<details class="supply card"><summary><b>{t('supply_q', lang)}</b> <span class="small muted">{t('supply_title', lang)}</span></summary>
<div class="tscroll"><table class="tbl tbl-center" dir="ltr"><thead><tr><th>{t('ambient', lang)} \\ {t('rh', lang)}</th>{head}</tr></thead><tbody>{rows}</tbody></table></div>
<p class="small muted">{t('supply_caption', lang)}</p></details>"""


# ---------------------------------------------------------------- pages
def build_home(lang):
    cur = f"{lang}/index.html"
    contact = href(cur, f"{lang}/wholesale-inquiry.html")
    cm, pb = BRAND["coolmax"], BRAND["purebreeze"]
    feat = next(p for p in cm["products"] if p.get("featured"))
    newp = next(p for p in pb["products"] if p.get("new"))
    chiller = next(p for p in BRAND["aolan"]["products"] if p.get("new"))

    # 1. brands: the first decision
    cards = ""
    for b in BRANDS:
        pic = {"aolan": "wind-supremo"}.get(b["slug"], b.get("card_image"))
        blogo = svg_logo(cur, b["svg_logo"], f"{b['name']} logo", "bcard-logo") if b.get("svg_logo") else ""
        cards += f"""<a class="bcard bcard-{b['slug']}" href="{href(cur, brand_path(lang, b))}">
  <div class="bcard-img">{img(cur, pic, f"{b['name']} evaporative air coolers", small=True)}{blogo}</div>
  <div class="bcard-body">{brand_chip(lang, b)}<h3>{esc(b['name'])}</h3>
  <p>{esc(L(BRAND_LINE[b['slug']], lang))}</p><span class="link">{t('view_range', lang)} {ICON['arrow']}</span></div></a>"""

    # 2. top picks: two new launches and the best seller, two numbers each
    spots = [
        (newp, f'<span class="chip chip-new">{t("new_badge", lang)}</span>', "BLDC Cube", t("pb_lead", lang),
         [(t("airflow", lang), "15,000–18,000 m³/h"), (t("power", lang), "450–1,100 W")],
         f'<a class="spot-3d" href="{href(cur, "3d/pb-98c/index.html")}">{t("cta_3d", lang)} {ICON["arrow"]}</a>'),
        (chiller, f'<span class="chip chip-new">{t("new_badge", lang)}</span>', "Mini Chiller", t("new_lead", lang),
         [(t("capacity", lang), "25–35 kW"), ("COP", "5")],
         f'<a class="spot-3d" href="{href(cur, "3d/mini-chiller/index.html")}">{t("cta_3d", lang)} {ICON["arrow"]}</a>'),
        (feat, f'<span class="chip">{t("featured_kicker", lang)}</span>', "CM-18 Axial", t("cm_lead", lang),
         [(t("airflow", lang), "18,000–25,000 m³/h"), (t("coverage", lang), feat["area"])],
         f'<a class="spot-3d" href="{href(cur, "3d/index.html")}">{t("cta_3d", lang)} {ICON["arrow"]}</a>'),
    ]
    spot_html = ""
    for p, chip, name, lead, kv, extra in spots:
        from urllib.parse import quote
        kv_html = "".join(f'<div><span>{esc(k)}</span><b dir="auto">{esc(L(v, lang))}</b></div>' for k, v in kv)
        pp = href(cur, product_path(lang, p))
        spot_html += f"""<article class="spot">
  <a class="spot-img" href="{pp}" tabindex="-1">{img(cur, p['image'], f"{p['brand']['name']} {name}", small=True)}</a>
  <div class="spot-body">{chip}<h3>{svg_logo(cur, p['brand']['svg_logo'], p['brand']['name'], 'inline-logo') if p['brand'].get('svg_logo') else f"<small>{esc(p['brand']['name'])}</small>"} <span dir="ltr">{esc(name)}</span></h3><p>{esc(lead)}</p>
  <div class="kv kv-sm">{kv_html}</div>
  <div class="spot-btns"><a class="btn btn-primary" href="{contact}?model={quote(name)}&amp;brand={p['brand']['slug']}">{t('cta_quote', lang)}</a>
  <a class="btn btn-ghost" href="{pp}">{t('specs_short', lang)}</a></div>{extra}</div></article>"""

    # 3. shop by need
    range_cats = [("coolmax", "industrial"), ("coolmax", "mobile"), ("purebreeze", "bldc"), ("aolan", "industrial"),
                  ("aolan", "outdoor"), ("coolmax", "window"), ("purebreeze", "home")]
    svc = [(BRAND[b], next(c for c in BRAND[b]["categories"] if c["slug"] == s)) for b, s in range_cats]
    svc_items = ""
    for i, (b, c) in enumerate(svc, 1):
        svc_items += (
            f'<li><a href="{href(cur, brand_path(lang, b))}#{c["slug"]}" data-img="{href(cur, img_rel(c["image"], small=True))}" data-desc="{esc(L(c["desc"], lang))}">'
            f'<span class="svc-n">0{i}</span><span class="svc-t">{esc(c[lang])} <small dir="ltr">{esc(b["name"])}</small></span><span class="svc-a">{ICON["ne"]}</span></a></li>'
        )
    first_cat = svc[0][1]

    why_cards = "".join(
        f'<div class="icard"><span class="icard-ico">{ICON["c" + str(i)]}</span><h3>{esc(h)}</h3><p>{esc(d)}</p></div>'
        for i, (h, d) in enumerate(T["why_points"][lang], 1)
    )
    steps = "".join(f'<li><span class="step-n">{i}</span><div><h3>{esc(h)}</h3><p>{esc(d)}</p></div></li>'
                    for i, (h, d) in enumerate(T["process"][lang], 1))
    markets = "".join(f'<li><span class="flag">{code}</span>{esc(L(n, lang))}</li>' for code, n in MARKETS)
    markets += f'<li class="world"><span class="flag">{ICON["globe"]}</span>{t("markets_world", lang)}</li>'
    faq = "".join(f"<details><summary>{esc(q)}</summary><p>{esc(a)}</p></details>" for q, a in T["faq"][lang])
    direct_cards = "".join(
        f'<div class="card dcard"><span class="dcard-ico">{ICON[ico]}</span><div><h3>{esc(h)}</h3><p>{esc(d)}</p></div></div>'
        for ico, (h, d) in zip(("factory", "tune"), T["direct_points"][lang])
    )

    hero_stats = "".join(
        f'<li><b dir="ltr">{esc(v)}</b><span>{esc(k)}</span></li>'
        for v, k in [(f"{len(PRODUCTS)}+", t("hs_models", lang))] + T["hero_stats"][lang]
    )
    # hero slides: the two products launched at Canton Fair 2026, each lit on the night stage with its own cold-air loop.
    # air: (gradient start x, paths) in the art's 0..100 box; led: (left, top, width, height) % of the art and a colour class
    hero_slides, hero_dots = "", ""
    for i, (p, brand, name, art, (w, h), viewer, alt_key, air, led) in enumerate((
        (chiller, "Aolan", "Mini Chiller", "mini-chiller-lit", (2089, 1946), "3d/mini-chiller/index.html", "hero_img_alt",
         (55, ["M55 20 C44 17, 36 24, 25 20 S8 14, -2 18", "M55 24.5 C43 23, 35 29, 23 25.5 S6 21, -4 25",
               "M55 29 C44 29, 37 34, 25 31 S8 28, -2 32", "M55 33 C45 34, 38 38, 27 36 S11 34, 1 38"]),
         ("62%", "53.7%", "1.1%", "16.8%", "")),
        (newp, "PureBreeze", "BLDC Cube", "bldc-cube-lit", (1310, 1069), "3d/pb-98c/index.html", "hero_img_alt_cube",
         (30, ["M30 32 C22 29, 15 35, 7 32 S-3 28, -10 31", "M29 38 C21 37, 14 42, 5 39 S-5 36, -12 39",
               "M29 44 C21 45, 14 49, 5 47 S-5 44, -12 48", "M30 50 C22 52, 15 55, 7 54 S-3 52, -10 55"]),
         ("47.3%", "40.2%", "1.7%", "24.2%", " hc-led-amber")),
    )):
        gid = f"hc-air-g{i}"
        paths = "".join(f'<path pathLength="100" d="{d}"/>' for d in air[1])
        on = " is-on" if i == 0 else ""
        lazy = 'fetchpriority="high"' if i == 0 else 'loading="lazy" decoding="async"'
        hero_slides += f"""        <figure class="hc-slide{on}" aria-roledescription="slide" aria-label="{brand} {name}"{'' if i == 0 else ' aria-hidden="true"'}>
          <img class="hc-img" src="{href(cur, f'assets/img/hero/{art}.webp')}" srcset="{href(cur, f'assets/img/hero/{art}-sm.webp')} 900w, {href(cur, f'assets/img/hero/{art}.webp')} {w}w" sizes="(max-width: 820px) 100vw, 46vw" width="{w}" height="{h}" alt="{esc(t(alt_key, lang))}" {lazy}>
          <svg class="hc-air" viewBox="0 0 100 100" preserveAspectRatio="none" aria-hidden="true" focusable="false"><defs><linearGradient id="{gid}" gradientUnits="userSpaceOnUse" x1="{air[0]}" y1="0" x2="{air[0] - 57}" y2="0"><stop offset="0" stop-color="#e8f0ff" stop-opacity=".9"/><stop offset=".55" stop-color="#93b4ff" stop-opacity=".45"/><stop offset="1" stop-color="#93b4ff" stop-opacity="0"/></linearGradient></defs><g stroke="url(#{gid})">{paths}</g></svg>
          <span class="hc-led{led[4]}" style="left:{led[0]};top:{led[1]};width:{led[2]};height:{led[3]}" aria-hidden="true"></span>
          <figcaption class="hc-tag"><span class="hc-new">{t('new_badge', lang)}</span>
            <a href="{href(cur, product_path(lang, p))}">{svg_logo(cur, "aolan-wordmark-light", "Aolan", "hc-logo", lazy=False) if brand == "Aolan" else f"<small>{brand}</small>"} <b dir="ltr">{name}</b></a>
            <a class="hc-3d" href="{href(cur, viewer)}">{t('hero_3d', lang)} {ICON['ne']}</a></figcaption>
        </figure>
"""
        hero_dots += f'<button type="button" class="hc-dot" aria-label="{brand} {name}"{" aria-current=\"true\"" if i == 0 else ""}></button>'
    body = f"""
<section class="hero hero-cine" aria-labelledby="hero-h">
  <div class="hc-frame">
    <div class="hc-in">
      <div class="hc-copy">
        <p class="hc-kicker">{t('hero_kicker', lang)}</p>
        <h1 id="hero-h">{t('hero_h1', lang)}</h1>
        <p class="hc-lead">{t('hero_sub', lang)}</p>
        <div class="hc-cta"><a class="btn btn-primary btn-lg" href="{contact}">{t('cta_quote', lang)} {ICON['arrow']}</a>
        <a class="hc-wa" href="{wa_link()}" rel="noopener">{ICON['wa']}<span>{t('hero_wa', lang)} <b dir="ltr">{esc(SITE['phone_display'])}</b></span></a></div>
      </div>
      <div class="hc-art" data-hc-slides aria-roledescription="carousel" aria-label="{esc(t('hero_slides_label', lang))}">
{hero_slides}
        <div class="hc-dots" role="group" aria-label="{esc(t('hero_slides_label', lang))}">{hero_dots}</div>
      </div>
    </div>
    <ul class="hc-stats">{hero_stats}</ul>
  </div>
</section>

<section class="sec sec-tint direct" id="factory-direct"><div class="wrap">
  {sec_head(t('direct_title', lang), hx('direct_title', lang), t('direct_lead', lang))}
  <div class="grid2 dcards">{direct_cards}</div>
  <div class="btns"><a class="btn btn-primary" href="{contact}?message={quote(t('direct_msg', lang))}">{t('direct_cta', lang)}</a></div>
</div></section>

<section class="sec" id="brands"><div class="wrap">
  {sec_head(t('eb_brands', lang), hx('brands_title', lang), t('brands_lead', lang))}
  <div class="grid3 bcards">{cards}</div>
</div></section>

<section class="sec sec-grey"><div class="wrap">
  {sec_head(t('eb_spot', lang), hx('spot_title', lang))}
  <div class="grid3 spots">{spot_html}</div>
</div></section>

<section class="sec"><div class="wrap">
  {sec_head(t('eb_range', lang), hx('cats_title', lang))}
  <div class="svc">
    <figure class="svc-media">{img(cur, first_cat['image'], first_cat[lang], small=True)}<figcaption>{esc(L(first_cat['desc'], lang))}</figcaption></figure>
    <ol class="svc-list">{svc_items}</ol>
  </div>
</div></section>

<section class="sec sec-grey" id="why"><div class="wrap">
  {sec_head(t('eb_why', lang), hx('why_title', lang))}
  <div class="grid4 icards">{why_cards}</div>
</div></section>

<section class="sec"><div class="wrap">
  {sec_head(t('eb_process', lang), hx('process_title', lang))}
  <ol class="steps3">{steps}</ol>
  <div class="grid2 duo">
    <div class="card calc-teaser"><h3>{t('calc_title', lang)}</h3><p>{t('calc_lead', lang)}</p>
      <a class="btn btn-light" href="{href(cur, f'{lang}/cooler-sizing-calculator.html')}">{t('calc_open', lang)}</a></div>
    <div class="card"><h3>{t('markets_title', lang)}</h3><ul class="markets">{markets}</ul></div>
  </div>
</div></section>

<section class="sec sec-grey"><div class="wrap faq-one">
  {sec_head(t('eb_faq', lang), hx('faq_title', lang))}
  <div class="faq">{faq}</div>
  <p class="mt"><a class="btn btn-light" href="{href(cur, f'{lang}/evaporative-air-cooler-guide.html')}">{t('nav_guide', lang)}</a></p>
</div></section>

{cta_band(cur, lang, hx('cta_title', lang), t('cta_lead', lang))}
"""
    website = {"@context": "https://schema.org", "@type": "WebSite", "@id": f"{SITE['url']}/#website", "name": L(SITE["name"], lang),
               "url": abs_url(cur), "inLanguage": lang, "publisher": {"@id": f"{SITE['url']}/#business"}}
    title = {
        "en": "Evaporative Air Coolers Wholesale & Export | Coolmax",
        "ar": "مكيفات صحراوية بالجملة للخليج والعالم | كولماكس",
    }[lang]
    desc = {
        "en": "Wholesale industrial, portable and solar evaporative air coolers from Coolmax, Aolan and PureBreeze. Full specs, 40HQ loading and fast WhatsApp quotes for Pakistan, the Gulf and worldwide.",
        "ar": "مكيفات صحراوية صناعية ومتنقلة وشمسية بالجملة من كولماكس وأولان وبيور بريز. مواصفات كاملة وكميات التحميل وعروض أسعار سريعة عبر واتساب للخليج وباكستان وجميع أنحاء العالم.",
    }[lang]
    write(cur, page(cur, lang, title, desc, body, schema=[org_ld(lang), website, faq_ld(T["faq"][lang])]))


def build_aolan_brand(lang):
    cur = f"{lang}/brands/aolan/index.html"
    CATEGORIES, PRODUCTS = BRAND["aolan"]["categories"], BRAND["aolan"]["products"]
    crumbs, crumb_ld = breadcrumbs(cur, lang, [(f"{lang}/index.html", t("nav_home", lang)), (None, "Aolan")])
    facts = "".join(f'<div><b dir="ltr">{f["n"]}</b><span>{esc(f[lang])}</span></div>' for f in AOLAN["facts"])
    body = f"""
<section class="page-hero"><div class="wrap">
  {crumbs}
  <div class="brand-hero">
    <div>{svg_logo(cur, "aolan-logo", "Aolan Evaporative Cooling Systems", "brand-logo brand-logo-solid", lazy=False)}<p class="kicker">{esc(L(AOLAN['origin'], lang))}{', since 1998' if lang == 'en' else '، منذ 1998'}</p>
    <h1>{'Aolan evaporative air coolers' if lang == 'en' else 'مكيفات أولان الصحراوية (Aolan)'}</h1>
    <p class="lead">{esc(L(BRAND_LINE['aolan'], lang))}</p>
    <nav class="pills">{''.join(f'<a href="#{c["slug"]}">{esc(c[lang])}</a>' for c in CATEGORIES)}</nav></div>
    <div class="hero-media">{img(cur, 'cover', 'Aolan evaporative air cooler range', eager=True)}</div>
  </div>
  <div class="stats stats-inline">{facts}</div>
</div></section>
{category_sections(cur, lang, CATEGORIES, PRODUCTS)}
<section class="sec sec-tint"><div class="wrap two">
  <div><h2 class="h2">{t('brand_about', lang, brand='Aolan')}</h2><p>{esc(AOLAN['about'][lang][0])}</p>
  <p><b>{t('accessories', lang)}:</b> {t('accessories_lead', lang)}</p></div>
  <div>{img(cur, 'factory', 'Aolan Yixu Industry Park factory, Fuzhou', small=True, cls='rounded')}</div>
</div></section>
<section class="sec"><div class="wrap">
  <h2 class="h2">{t('projects', lang)}</h2>
  <div class="grid2 gallery">{img(cur, 'projects-1', 'Aolan evaporative cooler project cases', small=True, cls='rounded')}{img(cur, 'projects-2', 'Aolan roof-top and wall installation cases', small=True, cls='rounded')}</div>
</div></section>
{cta_band(cur, lang, t('product_cta_title', lang, name='Aolan'), t('product_cta_lead', lang), brand='aolan')}
"""
    item_list = {
        "@context": "https://schema.org",
        "@type": "ItemList",
        "itemListElement": [
            {"@type": "ListItem", "position": i, "url": abs_url(product_path(lang, p)), "name": f"Aolan {p['name']}"}
            for i, p in enumerate(PRODUCTS, 1)
        ],
    }
    title = {
        "en": "Aolan Air Coolers: Industrial, Portable & Solar | Wholesale",
        "ar": "مكيفات أولان الصحراوية: صناعية ومتنقلة وشمسية | بالجملة",
    }[lang]
    desc = {
        "en": f"All {len(PRODUCTS)} Aolan cooler families with full specifications: Wind Supremo, Wind Marshal, DC brushless, solar DC and home coolers. Wholesale to the Gulf, Pakistan and worldwide.",
        "ar": f"جميع فئات مكيفات أولان ({len(PRODUCTS)}) بالمواصفات الكاملة: Wind Supremo وWind Marshal ومحرك DC والمكيفات الشمسية والمنزلية. بالجملة إلى الخليج وباكستان.",
    }[lang]
    write(cur, page(cur, lang, title, desc, body, schema=[crumb_ld, item_list]))


def build_brand(lang, b):
    """Brand page for brands with catalogue data and their own logo (Coolmax, PureBreeze)."""
    cur = brand_path(lang, b)
    cats, prods = b["categories"], b["products"]
    crumbs, crumb_ld = breadcrumbs(cur, lang, [(f"{lang}/index.html", t("nav_home", lang)), (None, b["name"])])
    facts = "".join(f'<div><b dir="ltr">{esc(f["n"])}</b><span>{esc(f[lang])}</span></div>' for f in b["facts"])
    badge = f'<span class="chip chip-new">{esc(L(b["badge"], lang))}</span>' if b.get("badge") else ""
    logo_rel = img_rel(b["logo"], ext="webp")
    lw, lh, _ = img_info(logo_rel)
    logo = f'<img class="brand-logo" src="{href(cur, logo_rel)}" alt="{esc(b["name"])}" width="{lw}" height="{lh}">'
    note = f'<p class="small muted">{esc(L(b["note"], lang))}</p>' if b.get("note") else ""
    body = f"""
<section class="page-hero"><div class="wrap">
  {crumbs}
  <div class="brand-hero">
    <div>{logo}{badge}
    <h1>{esc(L(b['title'], lang))}</h1>
    <p class="lead">{esc(L(BRAND_LINE[b['slug']], lang))}</p>
    <nav class="pills">{''.join(f'<a href="#{c["slug"]}">{esc(c[lang])}</a>' for c in cats)}</nav></div>
    <div class="hero-media">{img(cur, b['hero_image'], f"{b['name']} evaporative air cooler range", eager=True)}</div>
  </div>
  <div class="stats stats-inline">{facts}</div>
</div></section>
{category_sections(cur, lang, cats, prods)}
<section class="sec sec-tint"><div class="wrap two">
  <div><h2 class="h2">{t('brand_about', lang, brand=b['name'])}</h2><p>{esc(b['about'][lang][0])}</p>{note}</div>
  <div>{img(cur, b['about_image'], f"{b['name']} air cooler", small=True, cls='rounded')}</div>
</div></section>
{cta_band(cur, lang, t('product_cta_title', lang, name=b['name']), t('product_cta_lead', lang), brand=b['slug'])}
"""
    item_list = {
        "@context": "https://schema.org",
        "@type": "ItemList",
        "itemListElement": [
            {"@type": "ListItem", "position": i, "url": abs_url(product_path(lang, p)), "name": f"{b['name']} {p['name']}"}
            for i, p in enumerate(prods, 1)
        ],
    }
    title = fit_title(f"{L(b['title'], lang)} | {'Wholesale & Export' if lang == 'en' else 'بالجملة والتصدير'}",
                      f"{L(b['title'], lang)} | {'Wholesale' if lang == 'en' else 'بالجملة'}")
    desc = L(b["tagline"], lang) + (". " if lang == "en" else "، ") + (
        f"{len(prods)} series with full specifications, wholesale to Pakistan, the Gulf and worldwide." if lang == "en"
        else f"{len(prods)} سلسلة بالمواصفات الكاملة، بالجملة إلى الخليج وباكستان والعالم.")
    write(cur, page(cur, lang, title, desc, body, schema=[crumb_ld, item_list], og_image=og_rel(b["hero_image"])))


def specs_table(lang, p):
    if p.get("table"):
        tb = p["table"]
        head = "".join(f"<th>{esc(SPEC_LABELS[c][lang])}</th>" for c in tb["cols"])
        rows = "".join(
            "<tr>" + "".join(f'<{"th scope=row" if i == 0 else "td"}>{esc(tr_value(v, lang))}</{"th" if i == 0 else "td"}>' for i, v in enumerate(r)) + "</tr>"
            for r in tb["rows"]
        )
        # Phones and tablets get one card per model instead of a 13-column table that scrolls sideways.
        tk = [c for c in ("airflow", "pressure", "inputw") if c in tb["cols"]]
        cards = ""
        for r in tb["rows"]:
            d = dict(zip(tb["cols"], r))
            tiles = "".join(
                f'<div class="stile">{num_html(d[c], (re.search(r"\((.*?)\)", SPEC_LABELS[c]["en"]) or [None, ""])[1])}'
                f'<small>{esc(re.sub(r"\s*\(.*?\)", "", SPEC_LABELS[c][lang]))}</small></div>' for c in tk)
            lst = "".join(f'<dt>{esc(SPEC_LABELS[c][lang])}</dt><dd><bdi>{esc(tr_value(d[c], lang))}</bdi></dd>'
                          for c in tb["cols"][1:] if c not in tk)
            cards += (f'<article class="scard"><header><h3 class="mname" dir="ltr">{esc(r[0])}</h3></header>'
                      f'<div class="stiles">{tiles}</div><dl class="slist">{lst}</dl></article>')
        return (f'<div class="spec-desk"><div class="tscroll"><table class="tbl tbl-center tbl-wide"><thead><tr>{head}</tr></thead><tbody>{rows}</tbody></table></div></div>'
                f'<div class="spec-phone"><div class="scards scards-many">{cards}</div></div>')
    return spec_block(lang, p)


# Headline tiles: the numbers a buyer compares first. The first three keys a product has (with short values) are used.
TILE_KEYS = ("capacity", "airflow", "area", "qty40hq", "qty40", "qtyskd")
TILE_UNIT = {"capacity": "kW", "airflow": "m³/h"}


def tile_label(key, lang):
    if key in ("qty40hq", "qty40", "qtyskd"):
        return t("per_40hq", lang)
    return re.sub(r"\s*\(.*?\)", "", SPEC_LABELS[key][lang])


def tile_keys(p):
    keys = []
    for key in TILE_KEYS:
        vals = spec(p, key)
        if not vals or any(len(str(v)) > 16 for v in vals):
            continue
        if key.startswith("qty") and any(k.startswith("qty") for k in keys):
            continue
        keys.append(key)
    return keys[:3]


def num_html(v, unit=""):
    m = re.match(r"^(.*?\d)\s*(m²|kW|W|mm|\(SKD\))$", v)
    if m and not unit:
        v, unit = m.group(1), m.group(2)
    u = f' <span class="u">{esc(unit)}</span>' if unit else ""
    n = esc(v).replace("–", "–<wbr>").replace(" / ", " /<wbr> ")
    return f'<span class="num" dir="ltr"><span class="n">{n}</span>{u}</span>'


def tiles_html(lang, p, keys, i):
    return '<div class="stiles">' + "".join(
        f'<div class="stile">{num_html(tr_value(spec(p, k)[i], lang), TILE_UNIT.get(k, ""))}<small>{esc(tile_label(k, lang))}</small></div>'
        for k in keys) + "</div>"


def model_head(lang, m, tag="div"):
    codes = [x for x in m if isinstance(x, str)]
    sub = " · ".join(L(x, lang) for x in m if isinstance(x, dict))
    also = f'<span class="malso" dir="ltr">{esc(" / ".join(codes[1:]))}</span>' if len(codes) > 1 else ""
    return (f'<{tag} class="mname" dir="ltr">{esc(codes[0])}</{tag}>{also}'
            + (f'<span class="msub">{esc(sub)}</span>' if sub else ""))


def spec_cards(lang, p, keys, rest, shared, n):
    models = p["models"]
    own = [(k, v) for k, v in rest if (k, v) not in shared]
    out = ""
    if shared:
        items = "".join(f'<div><dt>{esc(SPEC_LABELS[k][lang])}</dt><dd><bdi>{esc(tr_value(v[0], lang))}</bdi></dd></div>' for k, v in shared)
        out += f'<div class="sshared"><p class="sshared-h">{t("all_models", lang) if n > 2 else t("both_models", lang)}</p><dl>{items}</dl></div>'
    cards = ""
    for i, m in enumerate(models):
        codes = [x for x in m if isinstance(x, str)]
        rows = "".join(f'<dt>{esc(SPEC_LABELS[k][lang])}</dt><dd><bdi>{esc(tr_value(v[i], lang))}</bdi></dd>' for k, v in own)
        from urllib.parse import quote
        link = f'../../wholesale-inquiry.html?model={quote(codes[0])}&amp;brand={p["brand"]["slug"]}'
        cards += (f'<article class="scard"><header>{model_head(lang, m, "h3")}</header>'
                  + (tiles_html(lang, p, keys, i) if keys else "")
                  + (f'<dl class="slist">{rows}</dl>' if rows else "")
                  + f'<a class="btn btn-ghost" href="{link}">{t("price_for", lang)} <span dir="ltr">{esc(codes[0])}</span></a></article>')
    return out + f'<div class="scards scards-{n}">{cards}</div>'


def spec_block(lang, p):
    """Product spec block. 1-3 models: one glass card per model with headline tiles, shared specs listed once above.
    4+ models: one table, each model column headed by its tiles; values shared by all models are repeated in grey."""
    models = p["models"]
    n = len(models)
    keys = tile_keys(p)
    rest = [(k, v) for k, v in p["specs"] if k not in keys]
    shared = [(k, v) for k, v in rest if n > 1 and len(set(map(str, v))) == 1]
    if n <= 3:
        return spec_cards(lang, p, keys, rest, shared, n)
    head = "".join(f'<th scope="col">{model_head(lang, m, "span")}{tiles_html(lang, p, keys, i) if keys else ""}</th>' for i, m in enumerate(models))
    rows = ""
    for key, vals in rest:
        same = (key, vals) in shared
        cells = "".join(f'<td><bdi>{esc(tr_value(v, lang))}</bdi></td>' for v in vals)
        rows += f'<tr{" class=same" if same else ""}><th scope="row">{esc(SPEC_LABELS[key][lang])}</th>{cells}</tr>'
    note = f'<p class="same-note"><i></i>{t("same_note", lang)}</p>' if shared else ""
    # Phones get the cards instead: a 4-6 column table would have to scroll sideways.
    return (f'<div class="spec-desk"><div class="tscroll"><table class="tbl spec spec-x"><thead><tr><th scope="col"><span class="sr">{t("model_col", lang)}</span></th>{head}</tr></thead>'
            f'<tbody>{rows}</tbody></table></div>{note}</div>'
            f'<div class="spec-phone">{spec_cards(lang, p, keys, rest, shared, n)}</div>')


# Products that link to an interactive 3D cooler under site/3d/ (hand-made pages the build leaves alone).
VIEWER_3D = {
    ("coolmax", "cm-18-25-axial"): "3d/index.html",
    ("coolmax", "cm-30-50-axial"): "3d/index.html",
    ("purebreeze", "pb-bldc-cube"): "3d/pb-98c/index.html",
    ("aolan", "mini-chiller"): "3d/mini-chiller/index.html",
}


def product_faq(lang, p, af, cap, kv, q, models_list):
    """Question-and-answer block built from the product's own specs (visible on the page and as FAQPage schema)."""
    name = f"{p['brand']['name']} {p['name']}"
    pairs = []
    if af:
        models = t("pfaq_models", lang, m=models_list) if "," in models_list and len(models_list) < 80 else ""
        pairs.append((t("pfaq_airflow_q", lang, name=name), t("pfaq_airflow_a", lang, name=name, af=af, models=models)))
    if cap:
        pairs.append((t("pfaq_cap_q", lang, name=name), t("pfaq_cap_a", lang, name=name, cap=f"{cap[0]}–{cap[-1]}", cop=spec(p, "cop")[0])))
    if p.get("area"):
        pairs.append((t("pfaq_area_q", lang, name=name), t("pfaq_area_a", lang, name=name, area=p["area"])))
    volt = spec(p, "voltage")
    if volt:
        v = (" or " if lang == "en" else " أو ").join(dict.fromkeys(tr_value(x, lang) for x in volt))
        pairs.append((t("pfaq_volt_q", lang, name=name), t("pfaq_volt_a", lang, name=name, v=v)))
    if q:
        qv = q[0] if len(set(q)) == 1 else f"{min(q, key=first_num)}–{max(q, key=first_num)}"
        pairs.append((t("pfaq_load_q", lang, name=name), t("pfaq_load_a", lang, name=name, q=qv)))
    pairs.append((t("pfaq_buy_q", lang, name=name), t("pfaq_buy_a", lang, name=name, phone=SITE["phone_display"])))
    items = "".join(f"<details><summary>{esc(a)}</summary><p>{esc(b)}</p></details>" for a, b in pairs)
    html_ = f"""<section class="sec sec-grey"><div class="wrap faq-one">
  <h2 class="h2">{esc(t('pfaq_title', lang, name=name))}</h2>
  <div class="faq">{items}</div>
</div></section>"""
    return html_, pairs


def build_product(lang, p):
    cur = product_path(lang, p)
    b = p["brand"]
    bn = b["name"]
    cat = next(c for c in b["categories"] if c["slug"] == p["category"])
    crumbs, crumb_ld = breadcrumbs(cur, lang, [
        (f"{lang}/index.html", t("nav_home", lang)),
        (brand_path(lang, b), bn),
        (None, p["name"]),
    ])
    gallery = [p["image"]] + p.get("gallery", [])
    thumbs = ""
    if len(gallery) > 1:
        thumbs = '<div class="thumbs">' + "".join(
            f'<button type="button" data-src="{href(cur, img_rel(g))}" aria-label="{i + 1}">{img(cur, g, "", small=True)}</button>'
            for i, g in enumerate(gallery)
        ) + "</div>"
    af = airflow_range(p)
    kv = [(t("airflow", lang), f"{af} m³/h")]
    cap = spec(p, "capacity")
    if cap:
        kv.insert(0, (t("capacity", lang), f"{cap[0]}–{cap[-1]} kW"))
        kv.append(("COP", spec(p, "cop")[0]))
    pw = spec(p, "power")
    if pw:
        kv.append((t("power", lang), pw[0] if pw[0] == pw[-1] else f"{pw[0]} – {pw[-1]}"))
    if p.get("area"):
        kv.append((t("coverage", lang), p["area"]))
    q = spec(p, "qty40") or spec(p, "qty40hq")
    if q:
        kv.append((t("loading", lang), q[0] if len(set(q)) == 1 else f"{min(q, key=first_num)}–{max(q, key=first_num)}"))
    kv_html = "".join(f'<div><span>{esc(k)}</span><b dir="auto">{esc(tr_value(v, lang))}</b></div>' for k, v in kv)
    models_list = ", ".join(dict.fromkeys(x for m in p.get("models", []) for x in m if isinstance(x, str))) or ", ".join(r[0] for r in p["table"]["rows"])
    bullets = ""
    if p.get("bullets"):
        bullets = "<ul class=\"ticks\">" + "".join(f"<li>{ICON['check']}{esc(b)}</li>" for b in p["bullets"][lang]) + "</ul>"
    note = f'<p class="small muted">{esc(L(p["note"], lang))}</p>' if p.get("note") else ""
    extra = ""
    if p.get("principle"):
        extra += f"""<section class="sec sec-tint"><div class="wrap two">
  <div><h2 class="h2">{t('how_it_works', lang)}</h2><p>{esc(L(p['principle'], lang))}</p></div>
  <div>{img(cur, 'mini-chiller-principle', 'Mini chiller working principle: indoor unit and evaporative outdoor unit', small=True, cls='rounded white-bg')}</div>
</div></section>"""
    def compare_html(cmp_):
        """Desktop table plus phone cards; the last column (the Mini Chiller) is highlighted."""
        cols_ = cmp_["cols"][lang]
        last = len(cols_) - 1
        head = "".join(f"<th>{esc(c)}</th>" for c in cols_)
        rows = "".join("<tr>" + "".join(f'<{"th scope=row" if i == 0 else "td"}{" class=hl" if i == last else ""}>{esc(v)}</{"th" if i == 0 else "td"}>' for i, v in enumerate(r)) + "</tr>" for r in cmp_["rows"][lang])
        # Phones: one card per topic, the options listed under it.
        cards = f'<div class="cmp-phone{" two-up" if last == 2 else ""}">' + "".join(
            f'<div class="cmp-card"><h3>{esc(r[0])}</h3><dl>' + "".join(
                f'<div{" class=hl" if k == len(r) - 1 else ""}><dt>{esc(cols_[k])}</dt><dd><bdi>{esc(r[k])}</bdi></dd></div>' for k in range(1, len(r)))
            + '</dl></div>' for r in cmp_["rows"][lang]) + '</div>'
        cls = " compare-2" if last == 2 else ""
        return f'<div class="tscroll cmp-desk"><table class="tbl compare{cls}"><thead><tr>{head}</tr></thead><tbody>{rows}</tbody></table></div>{cards}'

    if p.get("vs_floor_ac"):
        extra += f"""<section class="sec"><div class="wrap"><h2 class="h2">{t('vs_floor_title', lang)}</h2>
<p class="lead-sm">{t('vs_floor_lead', lang)}</p>
<div class="vs-pics">
  <figure>{img(cur, 'floor-standing-ac', t('vs_floor_pic_ac', lang), small=True)}<figcaption>{t('vs_floor_pic_ac', lang)}</figcaption></figure>
  <span class="vs-badge" aria-hidden="true">VS</span>
  <figure class="hl">{img(cur, 'mini-chiller', t('vs_floor_pic_mc', lang), small=True)}<figcaption>{t('vs_floor_pic_mc', lang)}</figcaption></figure>
</div>
{compare_html(p['vs_floor_ac'])}
<p class="small muted cmp-note">{t('vs_floor_note', lang)}</p></div></section>"""
    if p.get("comparison"):
        extra += f"""<section class="sec{' pt0' if p.get('vs_floor_ac') else ''}"><div class="wrap"><h2 class="h2">{t('compare_title', lang)}</h2>
{compare_html(p['comparison'])}
<h2 class="h2 mt">{t('projects_short', lang)}</h2>{img(cur, 'mini-chiller-cases', 'Aolan Mini Chiller installations in factories and warehouses', small=True, cls='rounded')}</div></section>"""
    related = [r for r in b["products"] if r["category"] == p["category"] and r is not p][:4]
    rel_html = "".join(product_card(cur, lang, r) for r in related)
    contact = href(cur, f"{lang}/wholesale-inquiry.html")
    from urllib.parse import quote

    wa_text = f"{t('cta_quote', lang)}: {bn} {p['name']}"
    solar = f'<span class="chip chip-sun">{t("solar_badge", lang)}</span>' if p.get("solar") else ""
    h1 = f"{bn} {p['name']}"
    if p.get("new"):
        solar = f'<span class="chip chip-new">{t("new_kicker", lang)}</span> ' + solar
    pd_logo = ""
    if b.get("svg_logo"):
        pd_logo = f'<a class="pd-logo" href="{href(cur, brand_path(lang, b))}">{svg_logo(cur, b["svg_logo"], bn, "", lazy=False)}</a>'
    viewer_btn = ""
    viewer = VIEWER_3D.get((b["slug"], p["slug"]))
    if viewer:
        viewer_btn = f'\n    <a class="btn btn-ghost btn-lg btn-3d" href="{href(cur, viewer)}">{t("cta_3d", lang)}</a>'
    pfaq_html, pfaq_pairs = product_faq(lang, p, af, cap, kv, q, models_list)
    body = f"""
<section class="page-hero slim"><div class="wrap">{crumbs}</div></section>
<section class="sec pt0"><div class="wrap product">
  <div class="pgallery"><div class="pmain">{img(cur, p['image'], f"{bn} {p['name']} {L(p['headline'], 'en')}", eager=True)}</div>{thumbs}</div>
  <div class="pinfo">
    {pd_logo}<p class="kicker"><a href="{href(cur, brand_path(lang, b))}#{cat['slug']}">{esc(cat[lang])}</a></p>
    <h1><span dir="ltr">{esc(h1)}</span></h1>
    <p class="subtitle">{solar}{esc(L(p['headline'], lang))}</p>
    <div class="kv">{kv_html}</div>
    <div class="btns"><a class="btn btn-primary btn-lg" href="{contact}?model={quote(p['name'])}&amp;brand={b['slug']}">{t('cta_quote', lang)}</a>
    <a class="btn btn-wa btn-lg" href="{wa_link(wa_text)}" rel="noopener">{ICON['wa']}{t('cta_whatsapp', lang)}</a>{viewer_btn}</div>
    <p class="psum">{esc(L(p['summary'], lang))}</p>
  </div>
</div></section>
<section class="sec pt0"><div class="wrap">
  <h2 class="h2">{t('specs', lang)}</h2>
  {specs_table(lang, p)}
  <p class="small muted"><b>{t('model_col', lang)}:</b> <span dir="ltr">{esc(models_list)}</span></p>
  {note}
  {f'<h2 class="h2 mt">{t("features", lang)}</h2>' if p.get("new") else ""}{bullets}
  <p class="apps"><b>{t('applications', lang)}:</b> {esc(L(p['apps'], lang))}</p>
  <p class="small muted">{t('spec_source', lang, brand=b['catalogue']) if not p.get('source') else esc(L(p['source'], lang)) + '. ' + t('spec_source', lang, brand=b['catalogue']).split('. ', 1)[1]}</p>
</div></section>
{extra}
{pfaq_html}
{f'<section class="sec sec-tint"><div class="wrap"><h2 class="h2">{t("related", lang)}</h2><div class="grid4 pgrid prow">{rel_html}</div></div></section>' if rel_html else ''}
{cta_band(cur, lang, t('product_cta_title', lang, name=p['name']), t('product_cta_lead', lang), model=p['name'], brand=b['slug'])}
"""
    props = []
    for key in ("capacity", "airflow", "power", "voltage", "motor", "noise", "pressure", "water", "qty40", "qty40hq"):
        vals = spec(p, key)
        if vals:
            props.append({"@type": "PropertyValue", "name": SPEC_LABELS[key]["en"], "value": " | ".join(dict.fromkeys(vals))})
    product_ld = {
        "@context": "https://schema.org",
        "@type": "Product",
        "@id": abs_url(cur) + "#product",
        "name": f"{bn} {p['name']}",
        "description": L(p["summary"], lang),
        "image": [f"{SITE['url']}/{img_rel(g)}" for g in gallery],
        "url": abs_url(cur),
        "brand": {"@type": "Brand", "name": bn},
        **({"manufacturer": {"@type": "Organization", "name": b["legal"]}} if b.get("legal") else {}),
        "category": cat["en"],
        "model": models_list,
        "additionalProperty": props,
    }
    word = "Air Cooler" if lang == "en" else "مكيف صحراوي"
    if cap:
        word = "Mini Chiller" if lang == "en" else "ميني تشيلر"
    wh = "Wholesale" if lang == "en" else "بالجملة"
    full = f"{bn} {p['name']}"
    named = full if word.lower() in full.lower() else (f"{full} {word}" if lang == "en" else f"{word} {full}")
    title = fit_title(
        f"{full}: {L(p['headline'], lang)} | {wh}",
        f"{named}{', ' if lang == 'en' else '، '}{af} m³/h | {wh}" if af and not cap else f"{named} | {wh}",
        f"{named} | {wh}",
        f"{full} | {wh}",
        full,
    )
    desc = L(p["summary"], lang)
    desc = desc if len(desc) < 158 else desc[:155].rsplit(" ", 1)[0] + "…"
    write(cur, page(cur, lang, title, desc, body, schema=[product_ld, crumb_ld, *([faq_ld(pfaq_pairs)] if pfaq_pairs else [])], og_image=og_rel(p["image"])))


def build_placeholder_brand(lang, b):
    cur = f"{lang}/brands/{b['slug']}/index.html"
    crumbs, _ = breadcrumbs(cur, lang, [(f"{lang}/index.html", t("nav_home", lang)), (None, b["name"])])
    secs = ""
    for slug in b["sections"]:
        c = next(c for b2 in BRANDS for c in b2["categories"] if c["slug"] == slug)
        cards = "".join(
            f'<div class="pcard pcard-ph"><div class="pcard-img bcard-ph"><span>{esc(b["name"])}</span></div><div class="pcard-body"><h3>{esc(b["name"])}: {esc(c[lang])}</h3><p>{t("soon_card", lang)}</p></div></div>'
            for _ in range(3)
        )
        secs += f'<section class="sec" id="{slug}"><div class="wrap"><h2 class="h2">{esc(c[lang])}</h2><div class="grid3 pgrid">{cards}</div></div></section>'
    demo = f'<p class="demo-note">{t("demo_note", lang)}</p>' if b.get("demo") else ""
    badge = f'<span class="chip chip-new">{esc(L(b["badge"], lang))}</span>' if b.get("badge") else f'<span class="chip">{t("soon", lang)}</span>'
    btn = t("register", lang) if b.get("badge") else t("soon_cta", lang)
    wa_text = f"{btn}: {b['name']}"
    body = f"""
<section class="page-hero"><div class="wrap">{crumbs}
  <div class="brand-hero ph-hero"><div>{badge}<h1>{esc(L(b['tagline'], lang))}</h1><p class="lead">{esc(L(b['intro'], lang))}</p>
  <div class="btns"><a class="btn btn-wa btn-lg" href="{wa_link(wa_text)}" rel="noopener">{ICON['wa']}{esc(btn)}</a>
  <a class="btn btn-ghost btn-lg" href="{href(cur, f'{lang}/wholesale-inquiry.html')}?brand={b['slug']}">{t('cta_quote', lang)}</a></div>{demo}</div>
  <div class="bcard-ph big"><span>{esc(b['name'])}</span></div></div>
</div></section>
{secs}
{cta_band(cur, lang, t('product_cta_title', lang, name=b['name']), t('product_cta_lead', lang), brand=b['slug'])}
"""
    title = f"{b['name']} {'evaporative air coolers wholesale' if lang == 'en' else 'مكيفات صحراوية بالجملة'} | {L(SITE['name'], lang)}"
    write(cur, page(cur, lang, title, L(b["intro"], lang)[:155], body, noindex=True))


def build_calc_page(lang):
    cur = f"{lang}/cooler-sizing-calculator.html"
    crumbs, crumb_ld = breadcrumbs(cur, lang, [(f"{lang}/index.html", t("nav_home", lang)), (None, t("nav_calc", lang))])
    body = f"""
<section class="page-hero"><div class="wrap">{crumbs}<h1>{hx('calc_title', lang)}</h1><p class="lead">{t('calc_lead', lang)}</p></div></section>
<section class="sec pt0"><div class="wrap calc-wrap">{calculator(cur, lang)}{supply_table(lang)}</div></section>
{cta_band(cur, lang, hx('cta_title', lang), t('cta_lead', lang))}
"""
    title = {
        "en": "Air Cooler Sizing Calculator: How Many Units Do You Need?",
        "ar": "حاسبة المكيفات الصحراوية: كم مكيفاً تحتاج لمساحتك؟",
    }[lang]
    desc = {
        "en": "Calculate how many industrial evaporative air coolers a factory, warehouse, hall or shop needs from floor area, ceiling height and air changes per hour.",
        "ar": "احسب عدد المكيفات الصحراوية الصناعية التي يحتاجها المصنع أو المستودع أو القاعة أو المحل حسب المساحة وارتفاع السقف ومعدل تغيير الهواء.",
    }[lang]
    write(cur, page(cur, lang, title, desc, body, schema=[crumb_ld]))


def build_contact(lang):
    cur = f"{lang}/wholesale-inquiry.html"
    crumbs, crumb_ld = breadcrumbs(cur, lang, [(f"{lang}/index.html", t("nav_home", lang)), (None, t("nav_contact", lang))])
    body = f"""
<section class="page-hero"><div class="wrap">{crumbs}<h1>{hx('contact_title', lang)}</h1><p class="lead">{t('contact_lead', lang)}</p></div></section>
<section class="sec pt0"><div class="wrap contact-grid">
  {inquiry_form(cur, lang)}
  <aside class="card contact-card"><h2>{t('f_direct', lang)}</h2>
    <a class="btn btn-wa btn-lg wide" href="{wa_link()}" rel="noopener">{ICON['wa']}<span dir="ltr">{esc(SITE['phone_display'])}</span></a>
    {contact_list(lang)}
    <ul class="ticks">{''.join(f"<li>{ICON['check']}{esc(x)}</li>" for x in T['hero_points'][lang])}</ul></aside>
</div></section>
"""
    title = {"en": "Wholesale Inquiry: Evaporative Air Cooler Price List", "ar": "طلب عرض سعر: أسعار المكيفات الصحراوية بالجملة"}[lang]
    desc = {
        "en": "Request wholesale prices, availability and container loading for industrial and portable evaporative air coolers. Fast replies on WhatsApp.",
        "ar": "اطلب أسعار الجملة والتوفر وكميات التحميل للمكيفات الصحراوية الصناعية والمتنقلة. رد سريع عبر واتساب.",
    }[lang]
    write(cur, page(cur, lang, title, desc, body, schema=[crumb_ld]))


def build_about(lang):
    cur = f"{lang}/about.html"
    crumbs, crumb_ld = breadcrumbs(cur, lang, [(f"{lang}/index.html", t("nav_home", lang)), (None, t("nav_about", lang))])
    facts = "".join(f'<div><b dir="ltr">{esc(f["n"])}</b><span>{esc(f[lang])}</span></div>' for f in ABOUT["facts"])
    secs = "".join(
        f'<h2 class="h2 mt">{esc(h)}</h2>' + "".join(f"<p>{esc(x)}</p>" for x in paras)
        for h, paras in ABOUT["sections"][lang]
    )
    brands = "".join(f'<li><a href="{href(cur, brand_path(lang, b))}">{esc(b["name"])}</a></li>' for b in BRANDS)
    body = f"""
<section class="page-hero"><div class="wrap">{crumbs}<h1>{hx2(ABOUT['h1'][lang])}</h1><p class="lead">{esc(ABOUT['lead'][lang])}</p>
  <div class="stats stats-inline">{facts}</div></div></section>
<section class="sec pt0"><div class="wrap contact-grid">
  <div class="prose">{secs}<ul class="ticks">{brands}</ul></div>
  <aside class="card contact-card"><h2>{ABOUT['nap_title'][lang]}</h2>
    <p><b>{esc(L(SITE['name'], lang))}</b></p>
    {contact_list(lang)}
    <a class="btn btn-wa btn-lg wide" href="{wa_link()}" rel="noopener">{ICON['wa']}<span dir="ltr">{esc(SITE['phone_display'])}</span></a></aside>
</div></section>
{cta_band(cur, lang, hx('cta_title', lang), t('cta_lead', lang))}
"""
    about_ld = {"@context": "https://schema.org", "@type": "AboutPage", "name": ABOUT["title"][lang], "url": abs_url(cur),
                "inLanguage": lang, "about": {"@id": f"{SITE['url']}/#business"}, "dateModified": TODAY}
    write(cur, page(cur, lang, ABOUT["title"][lang], ABOUT["desc"][lang], body, schema=[about_ld, crumb_ld]))


def hx2(s):
    """Heading from a [[...]] string in data_content.py; markers dropped, as in hx()."""
    return esc(s.replace("[[", "").replace("]]", ""))


def build_guide(lang):
    cur = f"{lang}/evaporative-air-cooler-guide.html"
    crumbs, crumb_ld = breadcrumbs(cur, lang, [(f"{lang}/index.html", t("nav_home", lang)), (None, t("nav_guide", lang))])
    qa = GUIDE["qa"][lang]
    toc = "".join(f'<li><a href="#{i}">{esc(q)}</a></li>' for i, q, *_ in qa)
    calc = href(cur, f"{lang}/cooler-sizing-calculator.html")
    secs = ""
    for i, q, a, more, items in qa:
        extra = "".join(f"<p>{esc(x)}</p>" for x in more)
        if items:
            tag = "ol" if i in ("order", "how-it-works") else "ul"
            extra += f'<{tag} class="ticks">' + "".join(f"<li>{ICON['check']}{esc(x)}</li>" for x in items) + f"</{tag}>"
        if i == "climate":
            extra += supply_table(lang).replace('<details class="supply card">', '<details class="supply card" open>')
        if i == "how-many":
            extra += f'<p><a class="btn btn-light" href="{calc}">{t("calc_open", lang)}</a></p>'
        secs += f'<section class="g-qa" id="{i}"><h2 class="h2 mt">{esc(q)}</h2><p class="g-answer"><b>{esc(a)}</b></p>{extra}</section>'
    body = f"""
<section class="page-hero"><div class="wrap">{crumbs}<h1>{hx2(GUIDE['h1'][lang])}</h1><p class="lead">{esc(GUIDE['lead'][lang])}</p>
  <p class="small">{GUIDE['updated'][lang]}: <time datetime="{TODAY}">{TODAY}</time> · {esc(L(SITE['name'], lang))}</p></div></section>
<section class="sec pt0"><div class="wrap prose">
  <nav class="card g-toc" aria-label="{t('nav_guide', lang)}"><ol>{toc}</ol></nav>
  {secs}
</div></section>
{cta_band(cur, lang, hx('cta_title', lang), t('cta_lead', lang))}
"""
    article = {
        "@context": "https://schema.org", "@type": "Article", "headline": GUIDE["title"][lang], "description": GUIDE["desc"][lang],
        "inLanguage": lang, "url": abs_url(cur), "mainEntityOfPage": abs_url(cur), "image": f"{SITE['url']}/assets/img/og.jpg",
        "datePublished": "2026-12-24", "dateModified": TODAY,
        "author": {"@id": f"{SITE['url']}/#business"}, "publisher": {"@id": f"{SITE['url']}/#business"},
        "speakable": {"@type": "SpeakableSpecification", "cssSelector": [".g-answer"]},
    }
    howto = next(((q, items) for i, q, a, m, items in qa if i == "order"), None)
    howto_ld = {"@context": "https://schema.org", "@type": "HowTo", "name": howto[0],
                "step": [{"@type": "HowToStep", "position": n, "text": x} for n, x in enumerate(howto[1], 1)]}
    write(cur, page(cur, lang, GUIDE["title"][lang], GUIDE["desc"][lang], body,
                    schema=[article, faq_ld([(q, a) for _, q, a, *_ in qa]), howto_ld, crumb_ld]))


def build_root():
    redirect = f"""<script>(function(){{var l='en';try{{var s=localStorage.getItem('cm_lang');if(s){{l=s}}else{{
var z={json.dumps(ME_TIMEZONES)},n=(navigator.languages||[navigator.language])[0]||'',tz='';
try{{tz=Intl.DateTimeFormat().resolvedOptions().timeZone}}catch(e){{}}if(/^ar/i.test(n)||z.indexOf(tz)>-1)l='ar'}}}}catch(e){{}}
location.replace(l+'/index.html')}})()</script>"""
    html_ = f"""<!doctype html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>{SITE['name']['en']} · {SITE['name']['ar']}</title>
<meta name="description" content="Wholesale evaporative air coolers for Pakistan and the Middle East. مكيفات صحراوية بالجملة.">
<link rel="canonical" href="{SITE['url']}/">
<link rel="alternate" hreflang="en" href="{SITE['url']}/en/"><link rel="alternate" hreflang="ar" href="{SITE['url']}/ar/">
<link rel="alternate" hreflang="x-default" href="{SITE['url']}/">
<link rel="icon" href="assets/favicon.png" type="image/png">
{redirect}
<style>body{{font-family:system-ui,sans-serif;display:grid;place-items:center;min-height:100vh;margin:0;background:#0b3a6e;color:#fff}}
a{{color:#0b3a6e;background:#fff;padding:.8rem 1.4rem;border-radius:.6rem;margin:.4rem;text-decoration:none;font-weight:700;display:inline-block}}</style>
</head><body><div style="text-align:center"><p>{SITE['name']['en']}</p>
<a href="en/index.html" onclick="try{{localStorage.setItem('cm_lang','en')}}catch(e){{}}">English</a>
<a href="ar/index.html" lang="ar" onclick="try{{localStorage.setItem('cm_lang','ar')}}catch(e){{}}">العربية</a></div></body></html>
"""
    write("index.html", html_)


def build_404():
    cur = "en/404.html"
    body = f"""<section class="page-hero nf"><div class="wrap center"><h1>{t('nf_title', 'en')}<br><span lang="ar">{t('nf_title', 'ar')}</span></h1>
<p class="lead">{t('nf_lead', 'en')}</p><p class="lead" lang="ar" dir="rtl">{t('nf_lead', 'ar')}</p>
<div class="btns center"><a class="btn btn-primary" href="{BASE}/en/index.html">English</a><a class="btn btn-ghost" href="{BASE}/ar/index.html">العربية</a></div></div></section>"""
    out = page(cur, "en", "404 · " + t("nf_title", "en"), t("nf_lead", "en"), body, noindex=True, has_alt=False)
    # 404 is served from any URL, so make asset links root-absolute.
    out = re.sub(r'(href|src)="\.\./assets/', r'\1="' + BASE + '/assets/', out)
    out = re.sub(r'href="(?!https?:|/|#|mailto:)([^"]+)"', r'href="' + BASE + r'/en/\1"', out).replace(f"{BASE}/en/../ar/404.html", f"{BASE}/ar/index.html")
    out = re.sub(r"<script>\(function\(\)\{try\{if\(localStorage.*?</script>", "", out, flags=re.S)
    write("404.html", out)


def build_sitemap():
    urls = ""
    for en, ar in SITEMAP:
        for loc in (en, ar):
            urls += (
                f"<url><loc>{abs_url(loc)}</loc><lastmod>{TODAY}</lastmod>"
                f'<xhtml:link rel="alternate" hreflang="en" href="{abs_url(en)}"/>'
                f'<xhtml:link rel="alternate" hreflang="ar" href="{abs_url(ar)}"/>'
                f'<xhtml:link rel="alternate" hreflang="x-default" href="{abs_url(en)}"/></url>\n'
            )
    # 3D viewer pages are built outside this script and are English only.
    for d in sorted(os.listdir(os.path.join(OUT, "3d"))) if os.path.isdir(os.path.join(OUT, "3d")) else []:
        if os.path.isfile(os.path.join(OUT, "3d", d, "index.html")):
            urls += f"<url><loc>{SITE['url']}/3d/{d}/</loc><lastmod>{TODAY}</lastmod></url>\n"
    if os.path.isfile(os.path.join(OUT, "3d", "index.html")):
        urls += f"<url><loc>{SITE['url']}/3d/</loc><lastmod>{TODAY}</lastmod></url>\n"
    write("sitemap.xml", '<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9" '
          'xmlns:xhtml="http://www.w3.org/1999/xhtml">\n' + urls + "</urlset>\n")
    # Search engines and AI answer engines (ChatGPT, Perplexity, Claude, Gemini) are all welcome to crawl.
    bots = ["Googlebot", "Bingbot", "GPTBot", "OAI-SearchBot", "ChatGPT-User", "PerplexityBot", "ClaudeBot", "Claude-SearchBot",
            "Google-Extended", "Applebot", "Applebot-Extended"]
    write("robots.txt", "".join(f"User-agent: {b}\nAllow: /\n\n" for b in bots)
          + f"User-agent: *\nAllow: /\n\nSitemap: {SITE['url']}/sitemap.xml\n")


def build_llms():
    """llms.txt: a plain-text map of the site for AI assistants (https://llmstxt.org)."""
    u = SITE["url"]
    lines = [
        f"# {SITE['name']['en']}",
        "",
        "> Wholesale supplier of evaporative air coolers (desert coolers) based in Okara, Pakistan. Brands: Coolmax, Aolan and "
        "PureBreeze. Industrial, portable, home and solar coolers from 1,000 to 80,000 m³/h, plus the Aolan Mini Chiller. "
        "Ships full or mixed 40HQ containers to Pakistan, Saudi Arabia, the UAE, Qatar, Kuwait, Oman, Bahrain and worldwide. "
        "Site in English and Arabic.",
        "",
        f"- Phone / WhatsApp: {SITE['phone_display']}",
        f"- Email: {SITE['email']}",
        f"- Address: {SITE['address']['en']}",
        "- Price replies within one business day, in English, Arabic or Urdu.",
        "",
        "## Key pages",
        f"- [Home]({u}/en/): brands, best sellers, FAQ",
        f"- [Buyer's guide]({u}/en/evaporative-air-cooler-guide.html): what an evaporative cooler is, power use, climate, sizing, 40HQ loading, voltage, ordering",
        f"- [Sizing calculator]({u}/en/cooler-sizing-calculator.html): how many coolers a space needs",
        f"- [About us]({u}/en/about.html): who we are, brands, where we deliver",
        f"- [Wholesale inquiry]({u}/en/wholesale-inquiry.html): request a price",
        f"- Arabic versions: replace /en/ with /ar/ ({u}/ar/)",
        "",
    ]
    for b in BRANDS:
        lines.append(f"## {b['name']} ({abs_url(brand_path('en', b))})")
        for p in b["products"]:
            af = airflow_range(p)
            lines.append(f"- [{b['name']} {p['name']}]({abs_url(product_path('en', p))}): {L(p['headline'], 'en')}" + (f", {af} m³/h" if af and af not in L(p['headline'], 'en') else ""))
        lines.append("")
    write("llms.txt", "\n".join(lines))


def build_images():
    base = os.path.join(OUT, IMG)
    for folder in ("aolan", "coolmax", "purebreeze"):
        src = os.path.join(base, folder)
        for f in os.listdir(src):
            if f.endswith(".webp") and not f.endswith("-sm.webp"):
                sm = os.path.join(src, f[:-5] + "-sm.webp")
                if not os.path.exists(sm):
                    with Image.open(os.path.join(src, f)) as im:
                        im.thumbnail((720, 720))
                        im.save(sm, "WEBP", quality=78, method=6)
    for name in [p["image"] for p in PRODUCTS] + [b["hero_image"] for b in BRANDS if b.get("hero_image")]:
        dst = os.path.join(OUT, og_rel(name))
        if not os.path.exists(dst):
            os.makedirs(os.path.dirname(dst), exist_ok=True)
            with Image.open(os.path.join(OUT, img_rel(name))) as im:
                canvas = Image.new("RGB", (1200, 630), "white")
                im = im.convert("RGBA")
                im.thumbnail((1100, 580))
                canvas.paste(im, ((1200 - im.width) // 2, (630 - im.height) // 2), im)
                canvas.save(dst, "JPEG", quality=82)
    main_og = os.path.join(OUT, "assets/img/og.jpg")
    if not os.path.exists(main_og):
        with Image.open(os.path.join(base, "aolan", "cover.webp")) as im:
            im.convert("RGB").resize((1200, 630)).save(main_og, "JPEG", quality=82)
    fav = os.path.join(OUT, "assets/favicon.png")
    if not os.path.exists(fav):
        with Image.open(os.path.join(base, "brands", "coolmax-mark.png")) as im:
            im = im.convert("RGBA")
            side = max(im.size)
            sq = Image.new("RGBA", (side, side), (0, 0, 0, 0))
            sq.paste(im, ((side - im.width) // 2, (side - im.height) // 2))
            sq.resize((64, 64), Image.LANCZOS).save(fav)


def main():
    for d in LANGS:
        shutil.rmtree(os.path.join(OUT, d), ignore_errors=True)
    build_images()
    for lang in LANGS:
        build_home(lang)
        build_aolan_brand(lang)
        for b in BRANDS:
            if b["slug"] != "aolan":
                build_brand(lang, b)
        for p in PRODUCTS:
            build_product(lang, p)
        for b in PLACEHOLDER_BRANDS:
            build_placeholder_brand(lang, b)
        build_calc_page(lang)
        build_contact(lang)
        build_about(lang)
        build_guide(lang)
    build_root()
    build_404()
    build_sitemap()
    build_llms()
    n = sum(len(fs) for _, _, fs in os.walk(OUT) if True)
    print(f"Built {len(SITEMAP) * 2} indexable pages, {n} files in {OUT}")


if __name__ == "__main__":
    main()
