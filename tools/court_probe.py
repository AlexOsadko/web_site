#!/usr/bin/env python3
"""Пробник адрес «Список справ, призначених до розгляду».

Для кожної адреси з PROBE_URLS (через пробіл) повторює сценарій бота
(GET сторінки → POST /new.php) і друкує лише технічні відомості: коди
відповідей, кінцеву адресу після переадресацій, кількість записів.
Даних справ і сторін у лог не виводить.
"""
import http.cookiejar
import json
import os
import re
import urllib.error
import urllib.parse
import urllib.request

UA = ("Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
      "(KHTML, like Gecko) Chrome/124.0.0.0 Safari/537.36")


def _err(e):
    if isinstance(e, urllib.error.HTTPError):
        srv = e.headers.get("Server", "")
        body = ""
        try:
            body = e.read(300).decode("utf-8", "replace")
        except Exception:
            pass
        body = re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", body)).strip()[:120]
        return f"HTTP {e.code} · Server: {srv} · {body!r}"
    return f"{type(e).__name__}: {str(e)[:120]}"


def probe(url):
    print(f"== {url}")
    parts = urllib.parse.urlsplit(url)
    m = re.search(r"/sud(\d{4})", url)
    crt = m.group(1) if m else ""
    jar = http.cookiejar.CookieJar()
    op = urllib.request.build_opener(urllib.request.HTTPCookieProcessor(jar))
    try:
        r = op.open(urllib.request.Request(url, headers={
            "User-Agent": UA, "Accept": "text/html,*/*;q=0.8",
            "Accept-Language": "uk,en;q=0.8"}), timeout=20)
        html = r.read().decode("utf-8", "replace")
        final = r.geturl()
        print(f"  GET: {r.status} · кінцева адреса: {final} · cookie: {len(jar)} · "
              f"new.php у сторінці: {'new.php' in html} · байтів: {len(html)}")
        for ep in sorted(set(re.findall(r"[\"'](/?[a-z_0-9]+\.php)[\"']", html)))[:8]:
            print(f"  згадано в сторінці: {ep}")
    except Exception as e:
        print("  GET: " + _err(e))
        final = url
    fp = urllib.parse.urlsplit(final)
    origins = []
    for o in (f"{fp.scheme}://{fp.netloc}", f"{parts.scheme}://{parts.netloc}"):
        if o not in origins:
            origins.append(o)
    for origin in origins:
        try:
            body = urllib.parse.urlencode({"q_court_id": crt}).encode()
            r = op.open(urllib.request.Request(origin + "/new.php", data=body, headers={
                "User-Agent": UA, "Accept": "application/json, */*; q=0.01",
                "Content-Type": "application/x-www-form-urlencoded; charset=UTF-8",
                "X-Requested-With": "XMLHttpRequest", "Origin": origin,
                "Referer": final}), timeout=30)
            raw = r.read()
            text = raw.decode("utf-8", "replace").strip()
            n = "?"
            if text[:1] in "[{":
                d = json.loads(text)
                d = d if isinstance(d, list) else d.get("data", [])
                n = len(d)
                keys = sorted(d[0].keys()) if d and isinstance(d[0], dict) else []
                print(f"  POST {origin}/new.php: {r.status} · записів: {n} · поля: {keys}")
            else:
                print(f"  POST {origin}/new.php: {r.status} · не JSON, байтів: {len(raw)}")
        except Exception as e:
            print(f"  POST {origin}/new.php: " + _err(e))


if __name__ == "__main__":
    import sys
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    import court_watch_bot as bot
    for u in os.environ.get("PROBE_URLS", "").split():
        if os.environ.get("PROBE_RAW", "") == "1":
            probe(u)
        try:
            print(f"бот · {u} · записів: {len(bot.fetch_court(u))}")
        except Exception as e:
            print(f"бот · {u} · ПОМИЛКА: {_err(e)}")
