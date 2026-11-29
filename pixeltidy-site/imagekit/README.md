# Image tools site (PixelTidy)

Static, ad-supported image tools: compress, resize, and convert (JPG/PNG/WebP).
All processing happens in the visitor's browser, so hosting costs are close to zero.

## Layout

```
build.py        generates the HTML pages, sitemap, robots, ads.txt, _headers into site/
site/           the folder you deploy
  assets/       style.css + tools.js (hand-written, shared by every page)
```

## 1. Set your brand and domain

Edit nothing; pass environment variables and rebuild:

```bash
SITE_NAME="YourBrand" \
SITE_URL="https://yourdomain.com" \
CONTACT_EMAIL="hello@yourdomain.com" \
python3 build.py
```

Optional, after you have them:

| Variable | What it does |
|---|---|
| `ADSENSE_CLIENT` | `ca-pub-XXXXXXXXXXXXXXXX`. Adds the AdSense script to every page and writes `ads.txt` |
| `ADSENSE_SLOT` | A display ad unit id. Adds two ad units per tool page. Leave empty to rely on Auto ads |
| `CF_BEACON_TOKEN` | Cloudflare Web Analytics token (free, cookieless) |

## 2. Preview locally

```bash
python3 -m http.server 8000 -d site
# open http://localhost:8000
```

## 3. Deploy on Cloudflare Pages (free)

1. Put this folder in a GitHub repo and commit the generated `site/` folder.
2. Cloudflare dashboard > Workers & Pages > Create > Pages > Connect to Git.
3. Build command: leave empty. Build output directory: `site`.
4. Add your custom domain under the project's Custom domains tab.

Or without Git: `npx wrangler pages deploy site`.

## 4. Get approved for AdSense

- Use a real domain (not `*.pages.dev`) and wait until the site has been live and indexed for a bit.
- Replace the `.example` placeholders by building with your real `SITE_URL` and `CONTACT_EMAIL`.
- Submit `https://yourdomain.com/sitemap.xml` in Google Search Console.
- Add the site in AdSense, put the verification script in place (set `ADSENSE_CLIENT` and rebuild), then wait for review.
- If you serve visitors in the EEA/UK, enable Google's consent message (Privacy & messaging in AdSense) before showing personalized ads.
- The privacy and terms pages are generic templates, not legal advice. Review them for your situation.

## 5. Reuse for your other 9 sites

The shared pieces are `site/assets/style.css`, the page template in `build.py`, and the legal pages. For a new site, copy the folder, change `TOOLS` in `build.py` and write the new tool logic as another `kind` in `assets/tools.js` (or its own script).

## Adding more image pages cheaply

The converter pages are generated from one function. To add another pair, add a line like
`convert_tool("png", "webp")` to the `TOOLS` list in `build.py` and rebuild.
Ideas: HEIC to JPG (needs a decoder library), image to PDF, crop, rotate, add watermark, image to Base64.

## Known limits

- HEIC/HEIF files cannot be opened by most browsers, so they are not supported yet.
- WebP export depends on the browser; Chrome, Edge and Firefox work. Safari may refuse and shows a message.
- Animated GIFs are processed as a single frame.
