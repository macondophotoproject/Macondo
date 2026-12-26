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
        # "description | caption | crop": the description is for people who cannot see the photo, the caption is shown under it
        alt, caption, crop = ([x.strip() for x in alt.split("|")] + ["", ""])[:3]
        self.rel, self.alt, self.caption, self.crop, self.url = rel, alt, caption, crop, quote(rel)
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

    def tile_img(self, sizes, eager=False):
        """Whole photo"""
        return f'<span class="pic" style="--r:{self.w / self.h:.4f}">{self.img(sizes, eager)}</span>'

    def cover_img(self, sizes, crop, eager=False):
        """Cover: every cover has the same shape. crop says which part to keep, e.g. 50% 100% for the bottom."""
        return f'<span class="cover" style="--crop:{crop or "50% 50%"}">{self.img(sizes, eager)}</span>'

    def shot(self, n, label="", link=""):
        """Thumbnail that opens photo n of the series. All thumbnails have the same shape; the opened photo is whole."""
        cap = self.caption or label
        return (f'<a class="shot" href="#{n}" data-full="photos/{self.url}" data-w="{self.w}" data-h="{self.h}"'
                f'{f' data-caption="{esc(cap)}"' if cap else ""}{f' data-link="{link}"' if link else ""}>'
                f'{self.cover_img("(max-width:760px) 45vw, 300px", self.crop, n <= 8)}'
                f'{f"<small>{esc(self.caption)}</small>" if self.caption else ""}</a>')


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
        out.append(dict(title=m["title"], year=m.get("year", ""), url=m["folder"] + ".html", text=text, photos=photos, crop=m.get("crop", ""),
                        cover=cover, draft=m.get("draft", "").lower() == "yes" or not photos))
    return out


def load_archive():
    covers, alts = {}, {}
    f = CONTENT / "archive.txt"
    for line in f.read_text(encoding="utf-8").splitlines() if f.exists() else []:
        bits = [b.strip() for b in line.split("|")]
        if line.startswith("#") or len(bits) < 2:
            continue
        if bits[1] == "cover" and len(bits) > 2:
            covers[bits[0]] = (bits[2], bits[3] if len(bits) > 3 else "")
        else:
            alts[bits[0]] = "|".join(bits[1:])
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
            cover = next((p for p in every if p.rel == f"archive/{y.name}/{covers.get(y.name, ('', ''))[0]}"), every[0])
            years.append(dict(year=y.name, url=f"archive-{y.name}.html", months=months, cover=cover, crop=covers.get(y.name, ("", ""))[1]))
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

NAV = [("Projects", "projects.html"), ("Archive", "archive.html"), ("Words", "words.html"), ("Biography", "biography.html"), ("Contact", "contact.html")]
BACK = '<svg viewBox="0 0 24 14" aria-hidden="true"><path d="M23 7H2M8 1 2 7l6 6"/></svg>'
GRID = '<svg viewBox="0 0 22 16" aria-hidden="true"><path d="M.5.5h9v6h-9zM12.5.5h9v6h-9zM.5 9.5h9v6h-9zM12.5 9.5h9v6h-9z"/></svg>'
BUILT = set()


def write(name, title, body, desc, section=None, index=True):
    section = section or name
    nav = "".join(f'<li><a href="{u}"{(" aria-current=page" if u == name else " class=here") if u == section else ""}>{t}</a></li>' for t, u in NAV)
    full = SITE if name == "index.html" else f"{title} — {SITE}"
    (ROOT / name).write_text(
        f'<!doctype html>\n<html lang="en"><head><meta charset="utf-8">'
        f'<meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover">'
        f'<title>{esc(full)}</title><meta name="description" content="{esc(desc)}">'
        f'{"" if index else "<meta name=robots content=noindex>"}'
        f'<script>document.documentElement.className="js"</script><link rel="stylesheet" href="{asset("style.css")}"></head>\n'
        f'<body><header class="site-head"><a class="logo" href="index.html"><img src="logo.png" width="118" height="48" alt="{SITE}"></a>'
        f'<button type="button" class="menu" aria-expanded="false" aria-controls="nav" aria-label="Menu"><i></i><i></i><i></i></button>'
        f'<nav id="nav" aria-label="Main"><ul>{nav}</ul></nav></header>\n<main>{body}</main>\n'
        f'<footer class="site-foot">© {SITE}</footer><script src="{asset("site.js")}"></script></body></html>\n', encoding="utf-8")
    BUILT.add(name)


def vh(t):
    return f'<h1 class="vh">{esc(t)}</h1>'


def section_title(t):
    """Shown as a title row on phones; on larger screens the menu already says where you are"""
    return f'<h1 class="section">{esc(t)}</h1>'


def count(n):
    return f"{n} photograph{'' if n == 1 else 's'}"


def more(items, i, label):
    """Link to the next item, back to the first after the last one"""
    if len(items) < 2:
        return ""
    n = items[(i + 1) % len(items)]
    return f'<p class="more"><a href="{n["url"]}">Next: {esc(label(n))}</a></p>'


SIZES = "(max-width:760px) 92vw, 400px"


def project_tile(p, eager=False):
    sub = ", ".join(x for x in (p["year"], count(len(p["photos"]))) if x)
    return f'<a class="tile" href="{p["url"]}">{p["cover"].cover_img(SIZES, p["crop"], eager)}<strong>{esc(p["title"])}</strong><small>{sub}</small></a>'


def year_tile(y):
    months = " ".join(f'<a href="{y["url"]}#{m.lower()}">{m}</a>' for m, _ in y["months"])
    return (f'<div class="tile"><a href="{y["url"]}">{y["cover"].cover_img(SIZES, y["crop"])}<strong>{y["year"]}</strong></a>'
            f'<small class="month-links">{months}</small></div>')


def word_tile(w):
    first = w["text"].split("\n\n")[0]
    return f'<a class="tile verse" href="{w["url"]}" lang="{w["lang"]}"><strong>{esc(w["title"])}</strong><span>{esc(first)}</span></a>'


def tiles(items):
    return f'<div class="tiles">{"".join(items)}</div>'


def series(title, start, groups, back, intro=""):
    """Photos one at a time, or all together. start: 'single' or 'grid'. groups: [(month or None, [Photo])]. back: (name, url)"""
    n, total, grid = 0, sum(len(ps) for _, ps in groups), ""
    for name, ps in groups:
        shots = ""
        for p in ps:
            n += 1
            shots += p.shot(n, f"{name} {title}" if name else "")
        grid += (f'<section class="month" id="{name.lower()}"><h2>{name}</h2><div class="rows">{shots}</div></section>' if name
                 else f'<div class="rows">{shots}</div>')
    return (f'<a class="section back" href="{back[1]}">{back[0]}{BACK}</a>'
            f'<div class="series grid" data-start="{start}">{vh(title)}{viewer()}'
            f'<div class="bar"><strong>{esc(title)}</strong><span class="count" aria-live="polite">{count(total)}</span>'
            f'<button type="button" class="toggle" aria-label="Show all photographs" hidden>{GRID}</button></div>'
            f'<div class="all">{intro}{grid}</div></div>')


def viewer():
    return ('<div class="one"><div class="stage"><img alt=""><button type="button" class="prev" aria-label="Previous photograph"></button>'
            '<button type="button" class="next" aria-label="Next photograph"></button></div><p class="caption"></p></div>')


def home(projects, years):
    """A selection, one large photograph at a time; the title below leads to its project, or to the photo in its archive year"""
    owner = {p.rel: (x["title"], x["url"], p) for x in projects for p in x["photos"]}
    for y in years:
        for n, p in enumerate((p for _, ps in y["months"] for p in ps), 1):
            owner[p.rel] = (y["year"], f'{y["url"]}#{n}', p)
    lines = [l.strip() for l in (CONTENT / "home.txt").read_text(encoding="utf-8").splitlines() if l.strip() and l[0] != "#"]
    missing = [l for l in lines if l not in owner]
    if missing:
        raise SystemExit(f"content/home.txt: not in a public project or in the archive: {', '.join(missing)}")
    shots = "".join(owner[l][2].shot(n, owner[l][0], owner[l][1]) for n, l in enumerate(lines, 1))
    return (f'<div class="series home grid" data-start="single">{vh(SITE)}{viewer()}'
            f'<div class="bar"><span class="count" aria-live="polite"></span><a class="from"></a></div>'
            f'<div class="all"><div class="rows">{shots}</div></div></div>')


def build():
    projects, years, words = load_projects(), load_archive(), load_words()
    public = [p for p in projects if not p["draft"]]

    write("index.html", SITE, home(public, years), "Documentary and street photography by Macondo Photo Project.")

    write("projects.html", "Projects", section_title("Projects") + tiles([project_tile(p, True) for p in public]), "Finished photographic series.")
    for p in projects:
        intro = f'<div class="note">{paragraphs(p["text"])}</div>' if p["text"] else ""
        if p["photos"]:
            body = series(p["title"], "single", [(None, p["photos"])], ("Projects", "projects.html"), intro)
        else:
            body = f'<h1 class="plain">{esc(p["title"])}</h1>{intro}'
        if p in public:
            body += more(public, public.index(p), lambda x: x["title"])
        write(p["url"], p["title"], body, f'{p["title"]}, a photographic series by {SITE}.', "projects.html", not p["draft"])

    write("archive.html", "Archive", section_title("Archive") + (f'<div class="archive">{tiles([year_tile(y) for y in years])}</div>' if years else '<p class="empty">Photographs to come.</p>'), "Single photographs, year by year.")
    for i, y in enumerate(years):
        write(y["url"], y["year"], series(y["year"], "grid", y["months"], ("Archive", "archive.html")) + more(years, i, lambda x: x["year"]),
              f'Photographs from {y["year"]}.', "archive.html")

    write("words.html", "Words", section_title("Words") + tiles([word_tile(w) for w in words]), "Poems and texts.")
    for i, w in enumerate(words):
        stanzas = "".join(f"<p>{esc(s)}</p>" for s in w["text"].split("\n\n"))
        pic = w["photo"].tile_img("(max-width:760px) 92vw, 520px", True) if w["photo"] else ""
        write(w["url"], w["title"], f'<a class="section back" href="words.html">Words{BACK}</a><article class="poem">{pic}<div class="text" lang="{w["lang"]}"><h1>{esc(w["title"])}</h1>{stanzas}</div></article>'
              + more(words, i, lambda x: x["title"]), w["title"], "words.html")

    for slug in ("biography", "contact"):
        write(f"{slug}.html", slug.title(), f'<h1 class="plain rule">{slug.title()}</h1>' + (CONTENT / f"{slug}.html").read_text(encoding="utf-8"), f"{slug.title()} — {SITE}.")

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
