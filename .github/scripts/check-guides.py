"""Check the product guide links in a checkout or on GitHub Pages. Python 3.10+."""
import argparse
import os
from datetime import date
from functools import lru_cache
from html.parser import HTMLParser
from pathlib import Path
import re
import time
from urllib.parse import unquote, urljoin, urlsplit
from urllib.request import Request, urlopen

ROOT = Path(__file__).resolve().parents[2]
SITE = "https://tuxbuddy.github.io"
GUIDES = {
    "hosts": ("/deploy/guide/panel-recovery.html", "deploy", "0.4.3-rc.1", "只退镜像"),
    "clusters": ("/kubuddy/guide/quickstart.html", "kubuddy", "0.6.6", "PostgreSQL 16"),
    "ownership": ("/try/#ark", "ark", "b46690f", "18086"),
    "ai": ("/try/#ai", "ai-service", "0.3.0", "/api/v2/ai/health"),
}
ALIASES = {
    "": "", "docs/": "guide/", "guide/": "guide/",
    "changelog/": "changelog/", "v4/mcp/": "guide/mcp.html",
    "zh/install/reverse-proxy/": "guide/deploy.html#二进制与反向代理",
}
for topic in ("architecture", "contract", "deploy", "mcp", "quickstart", "sdk", "versions"):
    ALIASES[f"guide/{topic}.html"] = f"guide/{topic}.html"
for version in ("v0.6.0", "v0.6.2", "v0.6.6"):
    ALIASES[f"changelog/{version}.html"] = f"changelog/{version}.html"


def require(ok, message):
    if not ok:
        raise ValueError(message)


class Page(HTMLParser):
    def __init__(self, html):
        super().__init__()
        self.ids, self.assets, self.links = set(), set(), set()
        self.redirects, self.text, self.cards = [], [], {}
        self.current = None
        self.feed(html)
        self.close()

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        if a.get("id"):
            self.ids.add(a["id"])
        if tag == "article" and "path" in a.get("class", "").split():
            key = a["id"]
            require(key not in self.cards, f"Duplicate guide {key}")
            self.current = self.cards[key] = {"versions": [], "dates": [], "links": {}}
        if tag == "time" and self.current:
            self.current["dates"].append(date.fromisoformat(a["datetime"]))
        if tag == "a" and a.get("href"):
            self.links.add(a["href"])
            if self.current and a.get("data-guide"):
                kind = a["data-guide"]
                require(kind not in self.current["links"], f"Duplicate {kind}")
                require(a.get("data-cn") and a.get("data-en"), "Missing bilingual label")
                self.current["links"][kind] = a["href"]
        if tag == "meta" and a.get("http-equiv", "").lower() == "refresh":
            self.redirects.append(a["content"].split("url=", 1)[-1])
        if tag in ("script", "img") and a.get("src") and not a["src"].startswith("data:"):
            self.assets.add(a["src"])
        if tag == "link" and a.get("rel") in ("icon", "stylesheet"):
            self.assets.add(a["href"])

    def handle_endtag(self, tag):
        if tag == "article":
            self.current = None

    def handle_data(self, text):
        self.text.append(text)
        if self.current:
            self.current["versions"].append(text)


@lru_cache(maxsize=None)
def download(url):
    require(url.startswith((SITE + "/", "https://github.com/tuxbuddy/")), f"Unknown host {url}")
    for attempt in range(3):
        try:
            req = Request(url, headers={"User-Agent": "TuxBuddy-docs-check/1.0"})
            with urlopen(req, timeout=20) as r:
                data = r.read()
                require(r.status == 200 and data, f"Empty or failed response {url}")
                require(r.url.rstrip("/") == url.rstrip("/"), f"Unexpected redirect {url} -> {r.url}")
                print(r.status, url, flush=True)
                return data, r.headers.get_content_type()
        except OSError:
            if attempt == 2:
                raise
            time.sleep(2 ** attempt)


def read(path, published):
    local_docs = os.environ.get("KUBUDDY_DIST")
    if published or path.startswith("/deploy/") or (path.startswith("/kubuddy/") and not local_docs):
        return download(SITE + path)
    if path.startswith("/kubuddy/"):
        base = Path(local_docs).resolve()
        file = base / path.removeprefix("/kubuddy/")
    else:
        base = ROOT
        file = base / path.lstrip("/")
    if file.is_dir():
        file = file / "index.html"
    require(file.resolve().is_relative_to(base), "Invalid local path")
    return file.read_bytes(), None


def check_page(address, published, marker=None):
    url = urlsplit(address)
    body, media = read(url.path, published)
    require(media in (None, "text/html"), f"Not HTML {address}")
    p = Page(body.decode())
    require(not p.redirects and "页面不存在" not in p.text, f"Wrong destination {address}")
    require(not marker or marker in " ".join(p.text), f"Missing {marker} in {address}")
    require(not url.fragment or unquote(url.fragment) in p.ids, f"Missing anchor {address}")
    require(p.assets, f"Missing assets {address}")
    resources = set()
    for source in sorted(p.assets):
        asset = urlsplit(urljoin(SITE + url.path, source))
        require(asset.netloc == urlsplit(SITE).netloc, f"Unexpected asset {source}")
        data, kind = read(asset.path, published)
        require(data and kind != "text/html" and not data.lstrip().lower().startswith(b"<!doctype"),
                f"Missing asset or HTML fallback {source}")
        resources.add(Path(asset.path).suffix)
    if url.path.startswith(("/kubuddy/", "/deploy/")):
        require({".css", ".js"} <= resources, f"Incomplete documentation assets {address}")
    return p


def check(published):
    home = check_page("/", published, "Choose your starting point")
    require(home.cards.keys() == GUIDES.keys(), "Missing or unexpected product guide")
    for key, (target, repo, version, marker) in GUIDES.items():
        card = home.cards[key]
        require(version in " ".join(card["versions"]) and len(card["dates"]) == 1, key)
        require(card["links"].get("primary") == target, f"Wrong target for {key}")
        guide = check_page(target, published, marker)
        if key == "clusters":
            require(all(word in " ".join(guide.text) for word in ("空库", "同版", "隔离试用")),
                    "Missing cluster installation limits")
        backup = card["links"]["fallback"]
        require(re.fullmatch(rf"https://github.com/tuxbuddy/{repo}/blob/[0-9a-f]{{40}}/[\w./-]+\.md",
                             backup), f"Unpinned fallback {key}")
        html, mime = download(backup)
        require(mime == "text/html" and marker.encode() in html, f"Wrong fallback content {key}")
    for old, new in ALIASES.items():
        path = "/ku/" + old
        page = Page(read(path, published)[0].decode())
        expected = "/kubuddy/" + new
        require(page.redirects == [expected] and expected in page.links, f"Broken alias {path}")
        if new != "changelog/v0.6.0.html":
            check_page(expected, published, "KuBuddy")
    historical = Page(read("/kubuddy/changelog/v0.6.0.html", published)[0].decode())
    link = "https://github.com/tuxbuddy/kubuddy/blob/8e9d6dd634a52a4506ec128196c40bb24d1f0778/src/changelog/v0.6.0.md"
    require(not historical.redirects and link in historical.links and b"v0.6.0" in download(link)[0], "Missing historical notes")
    check_page("/deploy/user-guide/first-diagnosis.html", published, "第一次诊断")
    print(f"Checked {len(GUIDES)} guides with fallbacks and {len(ALIASES)} legacy URLs")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--published", action="store_true", help="Read the organization site from Pages")
    check(parser.parse_args().published)
