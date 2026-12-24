# Coolmax Wholesale website (English + Arabic)

Static, SEO-ready website for wholesale evaporative air coolers. No framework and no server code:
`site/` is the finished website, `tools/` is the generator that writes it.

## Edit and rebuild
1. Business details (name, domain, WhatsApp, email, address, optional form endpoint): `tools/data_site.py` → `SITE`.
   All UI text in English and Arabic is in the same file (`T`).
2. Aolan products and specs: `tools/data_aolan.py` (transcribed from the 2026 Aolan catalogue).
3. Coolmax and the demo third brand ("DuneFrost"): `PLACEHOLDER_BRANDS` in `tools/data_site.py`.
   These pages are `noindex` until real catalogues are added.
4. Rebuild: `pip install pillow` once, then `python3 tools/build.py`.
5. Product photos were cropped from the catalogue PDF with `tools/crop_aolan.py`.

## 3D cooler viewer
`site/3d/` is a hand-made interactive 3D page for the Coolmax CM-18 top-discharge cooler (three.js + `coolmax_cm18.glb`).
The build script does not touch it. The CM-18 and CM-30 axial product pages and the home page best-seller card (CM-18 Axial) link to it ("Explore in 3D"). The model has an axial fan, so the centrifugal pages do not.
The Blender model and page source live outside this repo in the "Coolmax 3D Viewer" folder; run `make_outputs.py` there
to refresh `site/3d/`.
`site/3d/mini-chiller/` (Aolan Mini Chiller, indoor + outdoor unit) was built in the cloud; its source (Blender script `mini_chiller_model.py`, `viewer.js`, `page_template.html`, `make_page.py`) is in the project files folder `mini-chiller-3d-source/` and still needs copying into the Coolmax 3D Viewer folder.

## Publish
Live on Vercel at https://www.coolmaxaircooler.shop (GoDaddy domain; the bare domain redirects to www).
`SITE["url"]` in `tools/data_site.py` must match it: canonicals, hreflang, sitemap, schema and `llms.txt` all use it.
Rebuild with `python3 tools/build.py` and commit `site/`. The old GitHub Pages copy points its canonicals at the live domain.

## Language behaviour
- `/` sends visitors to `/ar/` when the browser language is Arabic or the device time zone is in the Gulf / Arab world
  (Riyadh, Dubai, Doha, Kuwait, Muscat, Bahrain, Baghdad, Cairo...). Everyone else, including Pakistan, gets `/en/`.
- English pages do the same redirect for Middle East visitors who have not chosen a language yet.
- The English / العربية switch in the header remembers the visitor's choice, so detection never overrides it.
- Arabic pages use `dir="rtl"`, Arabic fonts (IBM Plex Sans Arabic) and Gulf search terms such as "مكيف صحراوي".

## SEO included
Per-page titles and descriptions in both languages, canonical + hreflang (en, ar, x-default), Open Graph images,
JSON-LD (Organization, WebSite, FAQPage, Product, BreadcrumbList, ItemList), `sitemap.xml` with language alternates,
`robots.txt` (search and AI crawlers allowed), `llms.txt` for AI assistants, semantic HTML, compressed WebP images with fixed dimensions and lazy loading.
Every indexable page carries the same WholesaleStore entity (`@id` …/#business). Product pages have a spec-based FAQ
(visible + FAQPage schema). The buyer's guide (`data_content.py`) uses question headings with short direct answers,
Article + FAQPage + HowTo + Speakable schema. Titles are kept to 60 characters with `fit_title()`.
Add social profile URLs to `SITE["same_as"]` when they exist (Facebook, Instagram, LinkedIn, Google Business Profile).

## Inquiry form
With `form_endpoint` empty, the form opens WhatsApp with the inquiry pre-written (works on any host).
To receive inquiries by email instead, create a free Formspree form and paste its URL into `form_endpoint`.
