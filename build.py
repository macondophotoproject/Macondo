#!/usr/bin/env python3
"""Builds the Macondo Photo Project website from content/ and photos/.

    python3 build.py

photos/projects/<folder>/        photos of a project, shown in file-name order
photos/archive/<year>/<month>/   loose shots, e.g. photos/archive/2012/05/chair.jpg
photos/words/                    photos that go with a text
content/                         titles and texts

Needs Pillow (pip3 install pillow). See README.md.
"""
import hashlib, html, io, pathlib
from urllib.parse import quote
from PIL import Image, ImageCms, ImageOps

ROOT = pathlib.Path(__file__).resolve().parent
PHOTOS, THUMBS, CONTENT = ROOT / "photos", ROOT / "thumbs", ROOT / "content"
SITE = "Macondo Photo Project"
MONTHS = "January February March April May June July August September October November December".split()
FULL, THUMB = 2000, 900
HERO = [("projects/porto/02-kappa.jpg", "50% 40%"), ("projects/porto/09-postboxes.jpg", "50% 45%"),
        ("projects/porto/01-tiled-wall.jpg", "50% 82%"), ("projects/porto/03-photo-booth.jpg", "50% 52%"),
        ("projects/porto/05-cavalinho.jpg", "50% 60%")]
esc = html.escape


def asset(name):
    """Address that changes with the content, so browsers never mix an old style with new pages."""
    return f"{name}?v={hashlib.sha256((ROOT / name).read_bytes()).hexdigest()[:8]}"


# ---------- photos ----------

def prepare(path):
    """Web-size, sRGB, upright, no GPS or camera data. Only touches files that need it."""
    im = Image.open(path)
    icc = im.info.get("icc_profile")
    srgb = not icc or "sRGB" in ImageCms.getProfileDescription(ImageCms.ImageCmsProfile(io.BytesIO(icc)))
    if max(im.size) <= FULL and srgb and not len(im.getexif()):
        return
    im = ImageOps.exif_transpose(im)
    if not srgb:
        im = ImageCms.profileToProfile(im, ImageCms.ImageCmsProfile(io.BytesIO(icc)),
                                       ImageCms.createProfile("sRGB"), outputMode="RGB")
    im = im.convert("RGB")
    im.thumbnail((FULL, FULL), Image.LANCZOS)
    clean = Image.new("RGB", im.size)
    clean.paste(im)
    clean.save(path, "JPEG", quality=88, optimize=True, progressive=True)


class Photo:
    def __init__(self, rel, alt):
        self.rel, self.alt, self.url = rel, alt, quote(rel)
        src, th = PHOTOS / rel, THUMBS / rel
        if not src.exists():
            raise SystemExit(f"Photo not found: photos/{rel}")
        prepare(src)
        self.w, self.h = Image.open(src).size
        if not th.exists() or th.stat().st_mtime < src.stat().st_mtime:
            th.parent.mkdir(parents=True, exist_ok=True)
            t = Image.open(src).convert("RGB")
            t.thumbnail((THUMB, THUMB), Image.LANCZOS)
            t.save(th, "JPEG", quality=84, optimize=True, progressive=True)
        USED.add(rel)

    def img(self, sizes, eager=False):
        tw = round(self.w * min(1, THUMB / max(self.w, self.h)))
        return (f'<img src="thumbs/{self.url}" srcset="thumbs/{self.url} {tw}w, photos/{self.url} {self.w}w" sizes="{sizes}" '
                f'width="{self.w}" height="{self.h}" alt="{esc(self.alt)}"{"" if eager else " loading=lazy"}>')

    def button(self, cls, sizes, eager=False):
        return (f'<button type="button" class="{cls}" style="--r:{self.w / self.h:.4f}" data-full="photos/{self.url}">'
                f'{self.img(sizes, eager)}</button>')


USED = set()


def jpgs(folder):
    return sorted(p for p in folder.iterdir() if p.suffix.lower() in (".jpg", ".jpeg") and p.name[0] != ".") if folder.exists() else []


# ---------- content ----------

def read(path):
    """'key: value' lines, then text, then photo list, separated by lines of ---"""
    parts, cur = [], []
    for line in path.read_text(encoding="utf-8").splitlines():
        if line.strip() == "---":
            parts.append(cur); cur = []
        else:
            cur.append(line)
    parts.append(cur)
    meta = {k.strip().lower(): v.strip() for k, _, v in (l.partition(":") for l in parts[0]) if v}
    text = "\n".join(parts[1]).strip() if len(parts) > 1 else ""
    pairs = [[x.strip() for x in l.split("|", 1)] for l in (parts[2] if len(parts) > 2 else []) if "|" in l]
    return meta, text, dict(pairs)


def paragraphs(text):
    return "".join(f"<p>{esc(p)}</p>" for p in text.split("\n\n") if p.strip())


def load_projects():
    out = []
    for f in sorted((CONTENT / "projects").glob("*.txt")):
        m, text, alts = read(f)
        d = PHOTOS / "projects" / m["folder"]
        names = [p.name for p in jpgs(d)]
        photos = [Photo(f'projects/{m["folder"]}/{n}', alts.get(n, f'{m["title"]}, photograph {i}')) for i, n in enumerate(names, 1)]
        cover = next((p for p in photos if p.rel.endswith("/" + m.get("cover", "\0"))), photos[0] if photos else None)
        out.append(dict(title=m["title"], year=m.get("year", ""), url=m["folder"] + ".html", text=text, photos=photos,
                        cover=cover, draft=m.get("draft", "").lower() == "yes" or not photos))
    return out


def load_archive():
    covers, alts = {}, {}
    f = CONTENT / "archive.txt"
    for line in f.read_text(encoding="utf-8").splitlines() if f.exists() else []:
        bits = [b.strip() for b in line.split("|")]
        if line.startswith("#") or len(bits) < 2:
            continue
        if bits[1] == "cover" and len(bits) == 3:
            covers[bits[0]] = bits[2]
        else:
            alts[bits[0]] = bits[1]
    years = []
    base = PHOTOS / "archive"
    for y in sorted((d for d in base.iterdir() if d.is_dir() and d.name.isdigit()), reverse=True) if base.exists() else []:
        months = []
        for i, name in enumerate(MONTHS, 1):
            ps = [Photo(f"archive/{y.name}/{i:02d}/{p.name}", alts.get(f"{y.name}/{i:02d}/{p.name}", f"{name} {y.name}, photograph {n}"))
                  for n, p in enumerate(jpgs(y / f"{i:02d}"), 1)]
            if ps:
                months.append((name, ps))
        if months:
            every = [p for _, ps in months for p in ps]
            cover = next((p for p in every if p.rel == f"archive/{y.name}/{covers.get(y.name)}"), every[0])
            years.append(dict(year=y.name, url=f"archive-{y.name}.html", months=months, cover=cover))
    return years


def load_words():
    out = []
    for f in sorted((CONTENT / "words").glob("*.txt")):
        m, text, _ = read(f)
        if m.get("draft", "").lower() == "yes":
            continue
        photo = Photo("words/" + m["photo"], m.get("photo description", "")) if m.get("photo") else None
        slug = f.stem.split("-", 1)[1] if f.stem.split("-", 1)[0].isdigit() else f.stem
        out.append(dict(title=m["title"], lang=m.get("lang", "it"), url=f"words-{slug}.html", text=text, photo=photo))
    return out


# ---------- pages ----------

NAV = [("Projects", "projects.html"), ("Archive", "archive.html"), ("Words", "words.html"), ("About", "about.html"), ("Contact", "contact.html")]
ARROW_L = '<svg viewBox="0 0 22 14" stroke-width="1"><path d="M21 7H1M7 1L1 7l6 6"/></svg>'
ARROW_R = '<svg viewBox="0 0 22 14" stroke-width="1"><path d="M1 7h20M15 1l6 6-6 6"/></svg>'
CIRC_L = '<svg viewBox="0 0 8 8" stroke-width="1"><path d="M5 1L2 4l3 3"/></svg>'
CIRC_R = '<svg viewBox="0 0 8 8" stroke-width="1"><path d="M3 1l3 3-3 3"/></svg>'


def write(name, title, body, desc, section=None, index=True):
    section = section or name
    nav = "".join(f'<li><a href="{u}"{(" aria-current=page" if u == name else " class=here") if u == section else ""}>{t}</a></li>' for t, u in NAV)
    full = SITE if name == "index.html" else f"{title} — {SITE}"
    (ROOT / name).write_text(
        f'<!doctype html>\n<html lang="en"><head><meta charset="utf-8">'
        f'<meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover">'
        f'<title>{esc(full)}</title><meta name="description" content="{esc(desc)}">'
        f'{"" if index else "<meta name=robots content=noindex>"}'
        f'<link rel="stylesheet" href="{asset("style.css")}"></head>\n'
        f'<body><header class="site-head"><div class="in">'
        f'<a class="logo" href="index.html"><img src="logo-white.png" width="136" height="56" alt="{SITE}"></a>'
        f'<button class="burger" type="button" aria-label="Menu" aria-expanded="false"><svg viewBox="0 0 24 24" stroke-width="1"><path d="M3 7h18M3 12h18M3 17h18"/></svg></button>'
        f'<ul class="nav">{nav}</ul></div></header>\n<main>{body}</main>\n'
        f'<footer class="site-foot">© {SITE}. All rights reserved.</footer><script src="{asset("site.js")}"></script></body></html>\n', encoding="utf-8")
    BUILT.add(name)


BUILT = set()


def ruled(t):
    return f'<h1 class="ruled">{esc(t)}</h1>'


def pager(items, i, label):
    prev = f'<a href="{items[i-1]["url"]}">← {esc(label(items[i-1]))}</a>' if i > 0 else "<span></span>"
    nxt = f'<a href="{items[i+1]["url"]}">{esc(label(items[i+1]))} →</a>' if i + 1 < len(items) else "<span></span>"
    return f'<nav class="pager" aria-label="More">{prev}{nxt}</nav>' if len(items) > 1 else ""


def card(p):
    return (f'<a class="card" href="{p["url"]}"><div class="ph">{p["cover"].img("(max-width:760px) 60vw, 320px")}'
            f'<div class="ov"><span>See Gallery</span></div></div><strong>{esc(p["title"])}</strong>'
            f'{"<small>" + esc(p["year"]) + "</small>" if p["year"] else ""}</a>')


def year_box(y):
    months = " ".join(f'<a href="{y["url"]}#{m.lower()}">{m}</a>' for m, _ in y["months"])
    return (f'<div class="year"><a class="box" href="{y["url"]}" aria-label="{y["year"]}">{y["cover"].img("(max-width:760px) 90vw, 330px")}</a>'
            f'<h2><a href="{y["url"]}">{y["year"]}</a></h2><p>{months}</p></div>')


def build():
    projects, years, words = load_projects(), load_archive(), load_words()
    public = [p for p in projects if not p["draft"]]

    # Home
    hero = [(Photo(r, ""), pos) for r, pos in HERO]
    home = ('<h1 class="vh">Macondo Photo Project</h1><section class="hero" aria-label="Featured photographs">'
            + "".join(f'<img src="photos/{p.url}" alt="" style="object-position:{pos}"{" class=on" if i == 0 else " loading=lazy"}>' for i, (p, pos) in enumerate(hero))
            + f'<button class="circ prev" type="button" aria-label="Previous photo">{CIRC_L}</button><button class="circ next" type="button" aria-label="Next photo">{CIRC_R}</button></section>'
            '<p class="intro">Documentary and street photography from Luxembourg and beyond: stations, villages and city streets, '
            'and the people who pass through them. Photographs from the province, one platform at a time.</p>')
    if public:
        home += (f'<h2 class="kicker"><a href="projects.html">Projects</a></h2><div class="carousel"><button class="arrow prev" type="button" aria-label="Previous">{ARROW_L}</button>'
                 f'<div class="track">{"".join(map(card, public))}</div><button class="arrow next" type="button" aria-label="Next">{ARROW_R}</button></div>')
    if years:
        home += f'<h2 class="kicker"><a href="archive.html">Archive</a></h2><div class="years">{"".join(map(year_box, years[:3]))}</div>'
    if words:
        w = words[0]
        first = w["text"].split("\n\n")[0]
        home += (f'<h2 class="kicker"><a href="words.html">Words</a></h2><a class="excerpt" href="{w["url"]}" lang="{w["lang"]}">'
                 f'<strong>{esc(w["title"])}</strong><span>{esc(first)}</span></a>')
    write("index.html", SITE, home, "Documentary and street photography by Macondo Photo Project.")

    # Projects
    write("projects.html", "Projects", ruled("Projects") + f'<div class="cards">{"".join(map(card, public))}</div>', "Finished photographic series.")
    for p in projects:
        body = ruled(p["title"])
        if p["text"]:
            body += f'<div class="gallery-note">{paragraphs(p["text"])}</div>'
        body += '<div class="sequence">' + "".join(x.button("frame", "(max-width:760px) 100vw, 1000px", i == 0) for i, x in enumerate(p["photos"])) + "</div>"
        if p in public:
            body += pager(public, public.index(p), lambda x: x["title"])
        write(p["url"], p["title"], body, f'{p["title"]}, a photographic series by {SITE}.', "projects.html", not p["draft"])

    # Archive
    write("archive.html", "Archive", ruled("Archive") + f'<div class="years">{"".join(map(year_box, years))}</div>', "Single photographs, year by year.")
    old_first = years[::-1]
    for i, y in enumerate(old_first):
        jump = "".join(f'<a href="#{m.lower()}">{m}</a>' for m, _ in y["months"])
        body = ruled(y["year"]) + (f'<nav class="months" aria-label="Months">{jump}</nav>' if len(y["months"]) > 1 else "")
        for m, ps in y["months"]:
            body += (f'<section class="month" id="{m.lower()}"><h2>{m}</h2><div class="rows">'
                     + "".join(x.button("thin", "(max-width:760px) 60vw, 420px") for x in ps) + "</div></section>")
        write(y["url"], y["year"], body + pager(old_first, i, lambda x: x["year"]), f'Photographs from {y["year"]}.', "archive.html")

    # Words
    items = "".join(f'<li><a href="{w["url"]}" lang="{w["lang"]}">{esc(w["title"])}</a></li>' for w in words)
    write("words.html", "Words", ruled("Words") + f'<ul class="titles">{items}</ul>', "Poems and texts.")
    for i, w in enumerate(words):
        stanzas = "".join(f"<p>{esc(s)}</p>" for s in w["text"].split("\n\n"))
        pic = w["photo"].button("frame", "(max-width:760px) 100vw, 520px", True) if w["photo"] else ""
        body = (f'<article class="poem{" with-photo" if pic else ""}">{pic}<div class="text" lang="{w["lang"]}"><h1>{esc(w["title"])}</h1>{stanzas}</div></article>'
                + pager(words, i, lambda x: x["title"]))
        write(w["url"], w["title"], body, w["title"], "words.html")

    for slug in ("about", "contact"):
        write(f"{slug}.html", slug.title(), ruled(slug.title()) + (CONTENT / f"{slug}.html").read_text(encoding="utf-8"), f"{slug.title()} — {SITE}.")

    # Remove pages and thumbnails that no longer have a source
    for f in ROOT.glob("*.html"):
        if f.name not in BUILT:
            f.unlink()
    for f in list(THUMBS.rglob("*.jpg")) + list(THUMBS.rglob("*.jpeg")):
        if f.relative_to(THUMBS).as_posix() not in USED:
            f.unlink()
    print(f"{len(BUILT)} pages, {len(USED)} photos. Hidden projects: {', '.join(p['title'] for p in projects if p['draft']) or 'none'}")


if __name__ == "__main__":
    build()
