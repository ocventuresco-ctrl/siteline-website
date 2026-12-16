#!/usr/bin/env python3
"""Build a Siteline client site from clients/<slug>/site.json.

  python3 build.py <slug> --preview   -> siteline-website/p/<slug>/  (noindex, preview banner)
  python3 build.py <slug> --live      -> live/<slug>/                 (ready for Cloudflare Pages)
"""
import json, re, shutil, sys, datetime, pathlib
from jinja2 import Environment, FileSystemLoader, select_autoescape

ROOT = pathlib.Path(__file__).parent
DEFAULTS = {
    "colors": {"brand": "#0E6BA8", "accent": "#F5B301", "ink": "#0F1B2D", "bg": "#FFFFFF", "soft": "#F3F6F9"},
    "fonts": {"display": "Bricolage Grotesque", "body": "Inter"},
    "eyebrow": "", "services_intro": "", "services_title": "What we do",
    "why_title": "Local, reliable, and easy to work with", "points": [], "reviews": [], "gallery": [],
    "gallery_title": "Recent work", "faq": [], "hours": [], "logo": "", "hero_image": "", "about_image": "",
    "hero_alt": "", "about_alt": "", "email": "", "address": "", "area": "", "storefront": False,
    "rating": "", "review_count": "", "years": "", "badge_text": "years serving the area",
    "cta": "Get a free quote", "cta_short": "Free quote", "contact_title": "Get in touch",
    "cta_title": "Ready when you are", "cta_text": "Tell us what you need and we'll get back to you fast.",
    "form_placeholder": "Tell us a little about the job", "form_services": True,
}

def build(slug, mode):
    src = ROOT / "clients" / slug
    c = {**DEFAULTS, **json.loads((src / "site.json").read_text())}
    c["colors"] = {**DEFAULTS["colors"], **c.get("colors", {})}
    c["fonts"] = {**DEFAULTS["fonts"], **c.get("fonts", {})}
    c.setdefault("short_name", c["name"])
    c["phone_raw"] = "+1" + re.sub(r"\D", "", c["phone"])[-10:]
    c["year"] = datetime.date.today().year
    c["preview"] = mode == "preview"
    c.setdefault("form_email", c.get("email") or "hello@madebysiteline.com")
    if mode == "preview":
        out = ROOT.parent / "p" / slug
        c["url"] = f"https://madebysiteline.com/p/{slug}/"
        c["form_email"] = "hello@madebysiteline.com"  # previews never email the client
    else:
        out = ROOT / "live" / slug
        c["url"] = c.get("domain_url", f"https://{slug}.pages.dev/")
    schema = {"@context": "https://schema.org", "@type": c.get("schema_type", "LocalBusiness"),
              "name": c["name"], "telephone": c["phone_raw"], "url": c["url"]}
    if c.get("address"): schema["address"] = c["address"]
    if c.get("area"): schema["areaServed"] = c["area"]
    if c.get("rating") and c.get("review_count"):
        schema["aggregateRating"] = {"@type": "AggregateRating", "ratingValue": str(c["rating"]), "reviewCount": str(c["review_count"])}
    c["schema"] = json.dumps(schema)
    env = Environment(loader=FileSystemLoader(ROOT), autoescape=select_autoescape(["html"]))
    html = env.get_template("template.html").render(**c)
    if out.exists(): shutil.rmtree(out)
    out.mkdir(parents=True)
    (out / "index.html").write_text(html)
    if (src / "img").exists(): shutil.copytree(src / "img", out / "img")
    if mode == "live":
        (out / "robots.txt").write_text(f"User-agent: *\nAllow: /\nSitemap: {c['url']}sitemap.xml\n")
        (out / "sitemap.xml").write_text(f'<?xml version="1.0" encoding="UTF-8"?><urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9"><url><loc>{c["url"]}</loc></url></urlset>')
    print("built", out)

if __name__ == "__main__":
    build(sys.argv[1], "live" if "--live" in sys.argv else "preview")
