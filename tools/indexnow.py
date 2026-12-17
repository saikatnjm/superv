#!/usr/bin/env python3
"""Tell search engines (Bing, Yandex, Seznam, Naver; through Bing also ChatGPT search) that the site's pages changed.

    tools/indexnow.py            every page in docs/sitemap.xml
    tools/indexnow.py URL...     only these pages

Run it after the site is deployed, so the pages and the key file are live. The key is public by design: search
engines fetch docs/<key>.txt to check that this site sent the request. Only the page addresses are sent.
"""
import glob
import json
import os
import re
import sys
import urllib.request

SITE = "https://saikatnjm.github.io/superv/"
DOCS = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "docs")


def main(argv):
    keys = [os.path.basename(p)[:-4] for p in glob.glob(os.path.join(DOCS, "*.txt"))
            if re.fullmatch(r"[0-9a-f]{32}\.txt", os.path.basename(p))]
    if len(keys) != 1:
        print("Expected one key file like docs/<32 hex>.txt, found %d" % len(keys), file=sys.stderr)
        return 1
    key = keys[0]
    urls = argv or re.findall(r"<loc>([^<]+)</loc>", open(os.path.join(DOCS, "sitemap.xml")).read())
    urls = [u for u in urls if u.startswith(SITE)]
    if not urls:
        print("No pages of %s to send" % SITE, file=sys.stderr)
        return 1
    try:
        live = urllib.request.urlopen(SITE + key + ".txt", timeout=20).read().decode().strip()
    except urllib.error.URLError:
        live = None
    if live != key:
        print("The key file isn't live yet (deploy the site first)", file=sys.stderr)
        return 1
    body = json.dumps({"host": "saikatnjm.github.io", "key": key, "keyLocation": SITE + key + ".txt",
                       "urlList": urls}).encode()
    req = urllib.request.Request("https://api.indexnow.org/indexnow", data=body,
                                 headers={"Content-Type": "application/json; charset=utf-8"})
    try:
        with urllib.request.urlopen(req, timeout=30) as r:
            print("IndexNow: %d, sent %d pages" % (r.status, len(urls)))   # 200 or 202: accepted
            return 0
    except urllib.error.HTTPError as e:
        print("IndexNow refused it: %d %s" % (e.code, e.read().decode(errors="replace")[:200]), file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
