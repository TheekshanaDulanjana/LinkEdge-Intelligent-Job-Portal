"""
Download the free ICT skill sources used by build_extended_taxonomy.py.

  * GitHub Linguist  languages.yml            (MIT licence)            -> data/linguist/languages.yml
  * Stack Overflow   top 3000 tags (public Stack Exchange API, no key) -> data/stackoverflow/tags.json
        Tag data: Stack Exchange content licence CC BY-SA 4.0 (attribution required).
  * Lightcast Open Skills needs a free account / API key and cannot be downloaded without one.
    Put the CSV or JSON export in data/lightcast/ and rebuild; the loader already exists.

Run:  python scripts/fetch_free_ict_sources.py
"""
import gzip
import json
import time
import urllib.request
from datetime import date
from pathlib import Path

DATA = Path(__file__).resolve().parents[1] / "data"
UA = {"User-Agent": "SkillSync-final-year-project/1.0 (taxonomy build)", "Accept-Encoding": "gzip"}


def get(url: str) -> bytes:
    req = urllib.request.Request(url, headers=UA)
    with urllib.request.urlopen(req, timeout=60) as r:
        raw = r.read()
        return gzip.decompress(raw) if r.headers.get("Content-Encoding") == "gzip" else raw


def linguist() -> None:
    url = "https://raw.githubusercontent.com/github-linguist/linguist/main/lib/linguist/languages.yml"
    out = DATA / "linguist"
    out.mkdir(exist_ok=True)
    (out / "languages.yml").write_bytes(get(url))
    (out / "SOURCE.txt").write_text(f"{url}\nMIT licence (github-linguist/linguist). Downloaded {date.today()}.\n", encoding="utf-8")
    print("linguist ok", (out / "languages.yml").stat().st_size, "bytes")


def stackoverflow(pages: int = 25) -> None:  # API allows pages > 25 only with an app key
    out = DATA / "stackoverflow"
    out.mkdir(exist_ok=True)
    tags: list[dict] = []
    for p in range(1, pages + 1):
        url = (f"https://api.stackexchange.com/2.3/tags?page={p}&pagesize=100&order=desc&sort=popular"
               f"&site=stackoverflow")
        d = json.loads(get(url))
        tags += [{"name": t["name"], "count": t["count"]} for t in d.get("items", [])]
        if not d.get("has_more"):
            break
        time.sleep(float(d.get("backoff", 0)) + 0.4)
    (out / "tags.json").write_text(json.dumps({"tags": tags, "downloaded": str(date.today()),
                                               "licence": "CC BY-SA 4.0 (Stack Exchange); attribution required",
                                               "source": "https://api.stackexchange.com/2.3/tags"},
                                              ensure_ascii=False), encoding="utf-8")
    print("stackoverflow tags", len(tags), "least count", tags[-1]["count"] if tags else None)


if __name__ == "__main__":
    linguist()
    stackoverflow()
