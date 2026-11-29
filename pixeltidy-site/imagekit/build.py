#!/usr/bin/env python3
"""Static site generator for the image-tools site.

Usage:
    python3 build.py                      # uses defaults below
    SITE_NAME="PixelTidy" SITE_URL="https://pixeltidy.com" \
    ADSENSE_CLIENT="ca-pub-1234567890123456" ADSENSE_SLOT="1234567890" \
    CONTACT_EMAIL="hello@pixeltidy.com" CF_BEACON_TOKEN="abc123" python3 build.py

Writes HTML, sitemap.xml, robots.txt, ads.txt and _headers into ./site
(assets in ./site/assets are authored by hand and left untouched).
"""
import datetime
import html
import json
import os
import pathlib
import time

ROOT = pathlib.Path(__file__).resolve().parent
OUT = ROOT / "site"

SITE_NAME = os.environ.get("SITE_NAME", "PixelTidy")
SITE_URL = os.environ.get("SITE_URL", "https://pixeltidy.example").rstrip("/")
ADSENSE = os.environ.get("ADSENSE_CLIENT", "").strip()      # e.g. ca-pub-1234567890123456
ADSLOT = os.environ.get("ADSENSE_SLOT", "").strip()         # display ad unit id (optional)
CF_TOKEN = os.environ.get("CF_BEACON_TOKEN", "").strip()    # Cloudflare Web Analytics token (optional)
CONTACT_EMAIL = os.environ.get("CONTACT_EMAIL", "hello@pixeltidy.example").strip()

TODAY = datetime.date.today().isoformat()
ASSET_V = str(int(time.time()))


def e(s):
    return html.escape(s, quote=True)


# --------------------------------------------------------------------------
# Format facts used by the converter pages
# --------------------------------------------------------------------------
FMT = {
    "jpg": {"label": "JPG", "mime": "image/jpeg"},
    "png": {"label": "PNG", "mime": "image/png"},
    "webp": {"label": "WebP", "mime": "image/webp"},
}

WHY_DST = {
    "jpg": "JPG is the most widely supported image format and produces small files for photographs. It is lossy and has no transparency, so any transparent areas are filled with white during conversion.",
    "png": "PNG is lossless and supports transparency, which makes it a good fit for logos, screenshots and graphics with sharp edges. The trade-off is that photos usually end up as larger files than JPG or WebP.",
    "webp": "WebP is a modern format that is often 25-35% smaller than JPG at similar visual quality, and it supports transparency. All current major browsers can display it, though some older apps and email clients cannot.",
}

NOTE_SRC = {
    "jpg": "Converting from JPG cannot bring back detail that was already lost to compression, so expect the same look as the original.",
    "png": "If your PNG has a transparent background, it is kept when converting to WebP or PNG, and filled with white when converting to JPG.",
    "webp": "WebP files are not accepted by some older software, upload forms and email clients, which is the most common reason to convert them.",
}


def convert_tool(src, dst):
    s, d = FMT[src], FMT[dst]
    slug = f"{src}-to-{dst}"
    transparency = (
        "Transparent areas are filled with white, because JPG has no transparency."
        if dst == "jpg"
        else "Transparency is preserved."
    )
    quality_answer = (
        "PNG output is lossless, so converting does not reduce quality further. Anything lost earlier stays lost."
        if dst == "png"
        else "Output uses a quality slider that defaults to 90%, which is visually very close to the original for most images. Lower it for smaller files or raise it to 100% for maximum fidelity."
    )
    return {
        "slug": slug,
        "kind": "convert",
        "target": d["mime"],
        "name": f"{s['label']} to {d['label']}",
        "card": f"Convert {s['label']} images to {d['label']}.",
        "title": f"{s['label']} to {d['label']} Converter - Free & Private",
        "desc": f"Convert {s['label']} to {d['label']} online for free. Batch convert in your browser with no upload and no sign-up.",
        "h1": f"{s['label']} to {d['label']} Converter",
        "lead": f"Convert {s['label']} images to {d['label']} in seconds. Everything runs in your browser, so your files stay on your device.",
        "how": f"convert {s['label']} to {d['label']}",
        "steps": [
            f"Drop your {s['label']} files onto the box above, or click to choose them.",
            f"Your images are converted to {d['label']} automatically." + ("" if dst == "png" else " Adjust the quality slider if you want a smaller or sharper result."),
            "Download each file, or use Download all to get a ZIP.",
        ],
        "about": [
            f"This free {s['label']} to {d['label']} converter re-encodes your images locally using your browser's built-in image engine. Nothing is uploaded, which keeps private photos private and makes conversion fast even on a slow connection.",
            WHY_DST[dst],
            NOTE_SRC[src],
        ],
        "faqs": [
            (f"Is this {s['label']} to {d['label']} converter free?", "Yes. It is free, has no watermark and needs no account."),
            ("Are my images uploaded anywhere?", "No. The conversion happens inside your browser tab. Your files are never sent to a server."),
            (f"Will converting {s['label']} to {d['label']} change the quality?", quality_answer),
            ("What happens to transparent backgrounds?", transparency),
            ("Can I convert many files at once?", "Yes, up to 50 files at a time. When two or more are ready you can download them together as a ZIP."),
        ],
    }


TOOLS = [
    {
        "slug": "compress-image",
        "kind": "compress",
        "target": "",
        "name": "Compress Image",
        "card": "Shrink JPG, PNG and WebP files.",
        "title": "Compress Images Online - Free JPG, PNG & WebP Compressor",
        "desc": "Compress JPG, PNG and WebP images online for free. Reduce file size right in your browser with no upload, no watermark and no sign-up.",
        "h1": "Compress Images Online",
        "lead": "Shrink JPG, PNG and WebP files in seconds. Compression runs in your browser, so your images never leave your device.",
        "how": "compress an image",
        "steps": [
            "Drop one or more images onto the box above, or click to choose them.",
            "Pick a quality. For photos, 70-80% usually looks the same while cutting the size sharply. You can also switch the format or set a maximum width.",
            "Download each file, or use Download all to get a ZIP.",
        ],
        "about": [
            "Large images slow down websites, fill up storage and get rejected by upload forms and email. Compressing them reduces the file size while keeping them looking the way you want. This tool re-encodes each image in your browser with the quality you choose, so you stay in control of the trade-off between size and sharpness.",
            "Photos respond well to JPG and WebP at a lower quality setting. For screenshots, logos and graphics with sharp edges, keep the quality higher or switch the output to WebP, which handles them efficiently. If re-encoding would make a file bigger, the original is kept and marked as already optimized.",
        ],
        "faqs": [
            ("Are my images uploaded to a server?", "No. Compression runs locally in your browser using the Canvas API. Your files are never sent to us or anyone else."),
            ("What quality setting should I use?", "For photos, 70-80% is a good starting point and is usually hard to tell apart from the original. For screenshots or images with fine text, try 85-90%."),
            ("Why did my PNG not get much smaller?", "PNG is a lossless format, so lowering the quality setting does not apply to it. Set the output format to WebP or JPG to get large savings. If re-encoding a PNG would make it bigger, the original is kept."),
            ("Does it remove metadata such as GPS location?", "Yes. Re-encoding drops EXIF data, including camera details and GPS coordinates. The image is rotated to its correct orientation before export."),
            ("Are there limits?", "Up to 50 files at a time, 50 MB each, depending on your device's memory. Animated GIFs are flattened to a single frame."),
        ],
    },
    {
        "slug": "resize-image",
        "kind": "resize",
        "target": "",
        "name": "Resize Image",
        "card": "Change image dimensions by pixels or percent.",
        "title": "Resize Images Online - Change Width & Height for Free",
        "desc": "Resize images online by pixels or percentage. Batch resize JPG, PNG and WebP in your browser with no upload and no sign-up.",
        "h1": "Resize Images Online",
        "lead": "Set a new width and height, or scale by percentage. Resizing happens in your browser, so your images stay private.",
        "how": "resize an image",
        "steps": [
            "Drop your images onto the box above, or click to choose them.",
            "Enter a width, a height, or both. Leave Keep proportions ticked to avoid stretching. You can also resize by percentage.",
            "Download each resized file, or use Download all to get a ZIP.",
        ],
        "about": [
            "Resizing changes the pixel dimensions of an image. It is useful for profile pictures, thumbnails, blog images, marketplace listings and any form that asks for a specific size. Making an image smaller also reduces its file size, often by a lot.",
            "If you enter only a width or only a height, the other side is calculated to keep the original proportions. If you enter both with Keep proportions on, the image is scaled to fit inside that box. Turn it off to force exact dimensions. Enlarging an image cannot add detail that was never there, so upscaled images look softer.",
        ],
        "faqs": [
            ("Are my images uploaded?", "No. Everything is processed locally in your browser and nothing leaves your device."),
            ("How do I resize without distorting the image?", "Keep proportions ticked and set just the width or just the height. The other dimension is worked out automatically."),
            ("What is the largest size I can create?", "Output is capped at 8000 pixels on the longest side, which keeps browsers from running out of memory."),
            ("Which formats are supported?", "JPG, PNG, WebP, GIF, BMP and AVIF files can be opened. Output is saved as JPG, PNG or WebP, matching the original where possible."),
            ("Can I resize many images at once?", "Yes, up to 50 at a time. The same size settings are applied to every image."),
        ],
    },
    {
        "slug": "convert-image",
        "kind": "convert",
        "target": "",
        "name": "Convert Image",
        "card": "Convert between JPG, PNG and WebP.",
        "title": "Image Converter - JPG, PNG, WebP Online Free",
        "desc": "Convert images between JPG, PNG and WebP online for free. Batch convert in your browser with no upload and no sign-up.",
        "h1": "Image Converter",
        "lead": "Convert images to JPG, PNG or WebP. The conversion runs in your browser, so your files are never uploaded.",
        "how": "convert an image",
        "steps": [
            "Drop your images onto the box above, or click to choose them.",
            "Choose the format you want: JPG, PNG or WebP. Adjust quality for JPG and WebP.",
            "Download each file, or use Download all to get a ZIP.",
        ],
        "about": [
            "Different formats suit different jobs. JPG is the universal choice for photos. PNG keeps sharp edges and transparency. WebP is a newer format that is usually smaller than both. This converter lets you switch between them without installing anything.",
            "Converting to JPG fills any transparent areas with white because JPG cannot store transparency. Converting a lossy file such as JPG to PNG makes the file larger without improving quality, since detail already lost cannot be recovered.",
        ],
        "faqs": [
            ("Which formats can I convert between?", "You can open JPG, PNG, WebP, GIF, BMP and AVIF files and save them as JPG, PNG or WebP."),
            ("Are my images uploaded?", "No. Conversion happens locally in your browser."),
            ("Can it convert HEIC photos from an iPhone?", "Not at the moment. HEIC is not decodable by most browsers. On iPhone, set Camera formats to Most Compatible, or share the photo as JPG."),
            ("Why is my PNG bigger than the original JPG?", "PNG is lossless, so photographs saved as PNG are usually much larger. Use JPG or WebP for photos."),
            ("Is there a limit on files?", "Up to 50 files at a time, 50 MB each. Animated GIFs are converted using their first frame."),
        ],
    },
    convert_tool("png", "jpg"),
    convert_tool("jpg", "png"),
    convert_tool("webp", "jpg"),
    convert_tool("jpg", "webp"),
    convert_tool("png", "webp"),
    convert_tool("webp", "png"),
]

LEGAL = ["privacy", "terms", "about", "contact"]


# --------------------------------------------------------------------------
# Building blocks
# --------------------------------------------------------------------------
def ad():
    """Display ad unit. Without an ad-unit id the site relies on AdSense Auto ads."""
    if not (ADSENSE and ADSLOT):
        return ""
    return (
        '<div class="ad" aria-label="Advertisement">'
        f'<ins class="adsbygoogle" style="display:block" data-ad-client="{e(ADSENSE)}" '
        f'data-ad-slot="{e(ADSLOT)}" data-ad-format="auto" data-full-width-responsive="true"></ins>'
        "<script>(adsbygoogle=window.adsbygoogle||[]).push({});</script></div>"
    )


FAVICON = (
    "data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 32 32'%3E"
    "%3Crect width='32' height='32' rx='7' fill='%232563eb'/%3E"
    "%3Cpath d='M7 23l6-7 4 4 3-3 5 6z' fill='white'/%3E%3Ccircle cx='21' cy='11' r='2.5' fill='white'/%3E%3C/svg%3E"
)


def page(path, title, desc, main, body_attrs="", jsonld=None, scripts=""):
    """path: '' for home, otherwise slug."""
    url = f"{SITE_URL}/{path}/" if path else f"{SITE_URL}/"
    full_title = title if SITE_NAME in title else f"{title} | {SITE_NAME}"
    head_extra = ""
    if ADSENSE:
        head_extra += (
            f'<script async src="https://pagead2.googlesyndication.com/pagead/js/adsbygoogle.js?client={e(ADSENSE)}" '
            'crossorigin="anonymous"></script>\n'
        )
    if jsonld:
        payload = json.dumps(jsonld, ensure_ascii=False).replace("</", "<\\/")
        head_extra += f'<script type="application/ld+json">{payload}</script>\n'
    beacon = ""
    if CF_TOKEN:
        beacon = (
            "<script defer src=\"https://static.cloudflareinsights.com/beacon.min.js\" "
            f"data-cf-beacon='{{\"token\": \"{e(CF_TOKEN)}\"}}'></script>\n"
        )
    return f"""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{e(full_title)}</title>
<meta name="description" content="{e(desc)}">
<link rel="canonical" href="{e(url)}">
<meta property="og:type" content="website">
<meta property="og:site_name" content="{e(SITE_NAME)}">
<meta property="og:title" content="{e(full_title)}">
<meta property="og:description" content="{e(desc)}">
<meta property="og:url" content="{e(url)}">
<meta name="theme-color" content="#2563eb">
<link rel="icon" href="{FAVICON}">
<link rel="stylesheet" href="/assets/style.css?v={ASSET_V}">
{head_extra}</head>
<body{(' ' + body_attrs) if body_attrs else ''}>
<header class="site-header"><div class="wrap">
<a class="logo" href="/">{e(SITE_NAME)}</a>
<nav aria-label="Main"><a href="/compress-image/">Compress</a><a href="/resize-image/">Resize</a><a href="/convert-image/">Convert</a></nav>
</div></header>
<main class="wrap">
{main}
</main>
<footer class="site-footer"><div class="wrap">
<div>&copy; {datetime.date.today().year} {e(SITE_NAME)}. Your images are processed in your browser and never uploaded.</div>
<div><a href="/about/">About</a><a href="/privacy/">Privacy</a><a href="/terms/">Terms</a><a href="/contact/">Contact</a></div>
</div></footer>
{scripts}{beacon}</body>
</html>
"""


def cards(tools):
    return '<div class="cards">' + "".join(
        f'<a class="card" href="/{t["slug"]}/"><b>{e(t["name"])}</b><span>{e(t["card"])}</span></a>' for t in tools
    ) + "</div>"


def tool_page(t):
    steps = "".join(f"<li>{e(s)}</li>" for s in t["steps"])
    about = "".join(f"<p>{e(p)}</p>" for p in t["about"])
    faqs = "".join(f"<details><summary>{e(q)}</summary><p>{e(a)}</p></details>" for q, a in t["faqs"])
    related = [x for x in TOOLS if x["slug"] != t["slug"]]
    # keep the main three first, then the rest
    related = related[:6]
    main = f"""<h1>{e(t['h1'])}</h1>
<p class="lead">{e(t['lead'])}</p>
<div id="tool"><noscript>This tool needs JavaScript. Please enable it in your browser.</noscript></div>
{ad()}
<section class="prose">
<h2>How to {e(t['how'])}</h2>
<ol>{steps}</ol>
{about}
<h2>Frequently asked questions</h2>
{faqs}
</section>
{ad()}
<h2>More image tools</h2>
{cards(related)}"""
    jsonld = [
        {
            "@context": "https://schema.org",
            "@type": "WebApplication",
            "name": t["h1"],
            "url": f"{SITE_URL}/{t['slug']}/",
            "applicationCategory": "MultimediaApplication",
            "operatingSystem": "Any",
            "offers": {"@type": "Offer", "price": "0", "priceCurrency": "USD"},
        },
        {
            "@context": "https://schema.org",
            "@type": "FAQPage",
            "mainEntity": [
                {"@type": "Question", "name": q, "acceptedAnswer": {"@type": "Answer", "text": a}}
                for q, a in t["faqs"]
            ],
        },
    ]
    attrs = f'data-tool="{t["kind"]}"' + (f' data-target="{t["target"]}"' if t["target"] else "")
    scripts = f'<script src="/assets/tools.js?v={ASSET_V}" defer></script>\n'
    return page(t["slug"], t["title"], t["desc"], main, attrs, jsonld, scripts)


def home():
    main = f"""<h1>Free Online Image Tools</h1>
<p class="lead">Compress, resize and convert images right in your browser. No uploads, no sign-up and no watermarks.</p>
<div id="tools">{cards(TOOLS)}</div>
{ad()}
<section class="prose">
<h2>Private by design</h2>
<p>Most online image tools upload your files to a server. {e(SITE_NAME)} does the work inside your browser instead, using the same image engine your browser uses to display pictures. Your photos never leave your device, and tools keep working quickly even on a slow connection.</p>
<h2>Which image format should I use?</h2>
<div class="table-wrap"><table>
<thead><tr><th>Format</th><th>Best for</th><th>Transparency</th><th>Compression</th></tr></thead>
<tbody>
<tr><td>JPG</td><td>Photographs, widely shared images</td><td>No</td><td>Lossy</td></tr>
<tr><td>PNG</td><td>Logos, screenshots, graphics with sharp edges</td><td>Yes</td><td>Lossless</td></tr>
<tr><td>WebP</td><td>Websites that want small files</td><td>Yes</td><td>Lossy or lossless</td></tr>
</tbody></table></div>
<p>As a rule of thumb, use JPG or WebP for photos, PNG for graphics that need crisp edges or transparency, and WebP when you want the smallest file and know the destination supports it.</p>
<h2>Tips for smaller images</h2>
<ul>
<li>Resize first. A 4000-pixel photo shown at 800 pixels wide wastes most of its bytes.</li>
<li>Then compress. A quality of 70-80% is rarely noticeable on photos.</li>
<li>Pick the right format. Photos as PNG are large; screenshots as heavily compressed JPG look blurry around text.</li>
</ul>
</section>"""
    jsonld = {
        "@context": "https://schema.org",
        "@type": "WebSite",
        "name": SITE_NAME,
        "url": f"{SITE_URL}/",
    }
    return page("", "Free Online Image Tools - Compress, Resize & Convert", "Free image tools that run in your browser: compress, resize and convert JPG, PNG and WebP with no upload and no sign-up.", main, "", jsonld)


# --------------------------------------------------------------------------
# Legal / info pages
# --------------------------------------------------------------------------
def privacy():
    analytics = (
        "<p>We use Cloudflare Web Analytics to count visits in aggregate. It does not use cookies and does not track individual visitors across sites.</p>"
        if CF_TOKEN
        else "<p>We may use privacy-friendly, aggregate analytics to understand which pages are used.</p>"
    )
    main = f"""<h1>Privacy Policy</h1>
<p class="lead">Last updated: {TODAY}</p>
<div class="prose">
<h2>Your images stay on your device</h2>
<p>The tools on {e(SITE_NAME)} process images locally in your web browser using JavaScript. The images you select are not uploaded to our servers, and we cannot see them.</p>
<h2>Information we collect</h2>
<p>Like most websites, our hosting provider may keep standard server logs such as IP address, browser type, pages requested and timestamps. These are used to operate and secure the site.</p>
{analytics}
<h2>Advertising</h2>
<p>We show ads to support the site. Third-party vendors, including Google, use cookies to serve ads based on a user's previous visits to this and other websites. Google's use of advertising cookies enables it and its partners to serve ads to you based on your visit to this site and other sites on the internet.</p>
<p>You can opt out of personalized advertising by visiting <a href="https://adssettings.google.com" rel="noopener">Google Ads Settings</a> or <a href="https://www.aboutads.info" rel="noopener">www.aboutads.info</a>. Where required by law, such as in the European Economic Area and the United Kingdom, we ask for your consent before using cookies for personalized ads.</p>
<h2>Cookies</h2>
<p>The tools themselves do not need cookies. Cookies may be set by advertising partners as described above. You can block or delete cookies in your browser settings.</p>
<h2>Children</h2>
<p>This site is not directed at children under 13 and we do not knowingly collect personal information from them.</p>
<h2>Changes</h2>
<p>We may update this policy from time to time. The date at the top shows when it was last changed.</p>
<h2>Contact</h2>
<p>Questions about this policy? Email <a href="mailto:{e(CONTACT_EMAIL)}">{e(CONTACT_EMAIL)}</a>.</p>
</div>"""
    return page("privacy", "Privacy Policy", f"How {SITE_NAME} handles your data: images are processed in your browser and never uploaded.", main)


def terms():
    main = f"""<h1>Terms of Use</h1>
<p class="lead">Last updated: {TODAY}</p>
<div class="prose">
<h2>Using the service</h2>
<p>By using {e(SITE_NAME)} you agree to these terms. The tools are provided free of charge for personal and commercial use.</p>
<h2>Your content</h2>
<p>You are responsible for the images you process and for having the right to use them. Because processing happens in your browser, we do not receive, store or review your files.</p>
<h2>Acceptable use</h2>
<p>Do not use the site to break the law, to infringe others' rights, or to interfere with the operation of the service.</p>
<h2>No warranty</h2>
<p>The service is provided "as is" without warranties of any kind. Always keep a copy of your original files, since converted or compressed output may differ from the original. We do not guarantee that the service will be uninterrupted or error-free.</p>
<h2>Limitation of liability</h2>
<p>To the extent permitted by law, we are not liable for any loss or damage arising from your use of the site.</p>
<h2>Changes</h2>
<p>We may change these terms or the service at any time. Continued use after a change means you accept the updated terms.</p>
<h2>Contact</h2>
<p>Email <a href="mailto:{e(CONTACT_EMAIL)}">{e(CONTACT_EMAIL)}</a> with any questions.</p>
</div>"""
    return page("terms", "Terms of Use", f"Terms of use for {SITE_NAME}.", main)


def about():
    main = f"""<h1>About {e(SITE_NAME)}</h1>
<div class="prose">
<p>{e(SITE_NAME)} is a small collection of free image tools: compress, resize and convert JPG, PNG and WebP files without installing anything or creating an account.</p>
<h2>How it works</h2>
<p>Instead of uploading your pictures to a server, the tools run inside your browser. Your device decodes the image, redraws it at the size you choose and saves it in the format you pick. That keeps your files private and avoids waiting for uploads and downloads.</p>
<h2>How it is funded</h2>
<p>The site is free to use and supported by advertising. We try to keep ads out of the way so the tools stay quick and easy to use.</p>
<h2>Get in touch</h2>
<p>Found a bug or want a tool added? Email <a href="mailto:{e(CONTACT_EMAIL)}">{e(CONTACT_EMAIL)}</a>.</p>
</div>"""
    return page("about", f"About {SITE_NAME}", f"About {SITE_NAME}: free, private image tools that run in your browser.", main)


def contact():
    main = f"""<h1>Contact</h1>
<div class="prose">
<p>For feedback, bug reports, feature requests or business enquiries, email us at <a href="mailto:{e(CONTACT_EMAIL)}">{e(CONTACT_EMAIL)}</a>.</p>
<p>We read every message, but cannot recover or see files you processed with the tools, because they never leave your browser.</p>
</div>"""
    return page("contact", "Contact", f"Contact {SITE_NAME}.", main)


def not_found():
    main = f"""<h1>Page not found</h1>
<p class="lead">That page does not exist. Try one of the tools below.</p>
{cards(TOOLS[:3])}"""
    return page("404-page", "Page not found", "Page not found.", main).replace(
        f'<link rel="canonical" href="{SITE_URL}/404-page/">', ""
    ).replace("<head>", '<head>\n<meta name="robots" content="noindex">', 1)


# --------------------------------------------------------------------------
# Write everything
# --------------------------------------------------------------------------
def write(rel, content):
    p = OUT / rel
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(content, encoding="utf-8")


def main():
    write("index.html", home())
    for t in TOOLS:
        write(f"{t['slug']}/index.html", tool_page(t))
    write("privacy/index.html", privacy())
    write("terms/index.html", terms())
    write("about/index.html", about())
    write("contact/index.html", contact())
    write("404.html", not_found())

    urls = [""] + [t["slug"] for t in TOOLS] + LEGAL
    sm = ['<?xml version="1.0" encoding="UTF-8"?>', '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">']
    for u in urls:
        loc = f"{SITE_URL}/{u}/" if u else f"{SITE_URL}/"
        sm.append(f"<url><loc>{e(loc)}</loc><lastmod>{TODAY}</lastmod></url>")
    sm.append("</urlset>")
    write("sitemap.xml", "\n".join(sm) + "\n")
    write("robots.txt", f"User-agent: *\nAllow: /\n\nSitemap: {SITE_URL}/sitemap.xml\n")

    if ADSENSE:
        pub = ADSENSE.replace("ca-pub-", "pub-")
        write("ads.txt", f"google.com, {pub}, DIRECT, f08c47fec0942fa0\n")
    else:
        write("ads.txt", "# Add your AdSense line here after approval, e.g.:\n# google.com, pub-0000000000000000, DIRECT, f08c47fec0942fa0\n")

    write(
        "_headers",
        "/*\n  X-Content-Type-Options: nosniff\n  Referrer-Policy: strict-origin-when-cross-origin\n  X-Frame-Options: SAMEORIGIN\n\n"
        "/assets/*\n  Cache-Control: public, max-age=31536000, immutable\n",
    )
    print(f"Built {len(TOOLS)} tool pages + home + {len(LEGAL)} info pages into {OUT}")
    print(f"SITE_URL={SITE_URL}  ads={'on' if ADSENSE else 'off'}  analytics={'on' if CF_TOKEN else 'off'}")


if __name__ == "__main__":
    main()
