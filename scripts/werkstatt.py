#!/usr/bin/env python3
"""Werkstatt-Generator für florianloyns.com

Eine Liste, drei Ausgaben: Aus werkstatt/texte.json entstehen
  1. die Übersicht      werkstatt/index.html   (Berichte mit Bild, Notizen ohne)
  2. der Startseiten-Block  index.html          (nur Berichte; Platz 1 und 2 fest, Platz 3 wechselt)
  3. der Feed           feed.xml               (Berichte und Notizen)
Außerdem wird jeder veröffentlichte Text in sitemap.xml ergänzt, falls er dort fehlt.

Aufruf im Hauptordner des Repos:   python3 scripts/werkstatt.py
Geändert wird nur, was zwischen den Marken <!--gen:NAME--> und <!--/gen:NAME--> steht.
Einträge mit "entwurf": true werden überall ausgelassen.
Keine Abhängigkeiten außer Python 3.
"""
import html, json, re, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
BASIS = "https://florianloyns.com"
MONATE = ["Januar", "Februar", "März", "April", "Mai", "Juni", "Juli",
          "August", "September", "Oktober", "November", "Dezember"]


def e(text):
    return html.escape(text, quote=True)


def monat(datum):
    j, m, _ = datum.split("-")
    return f"{MONATE[int(m) - 1]} {j}"


def ersetze(text, name, neu, datei):
    muster = re.compile(r"(<!--gen:%s-->)(.*?)(<!--/gen:%s-->)" % (name, name), re.S)
    if len(muster.findall(text)) != 1:
        sys.exit(f"Marke gen:{name} fehlt oder steht mehrfach in {datei}")
    return muster.sub(lambda m: m.group(1) + neu + m.group(3), text)


def main():
    texte = json.loads((ROOT / "werkstatt/texte.json").read_text(encoding="utf-8"))
    for t in texte:
        for feld in ("art", "pfad", "thema", "titel", "vorspann", "datum", "lesezeit"):
            if feld not in t:
                sys.exit(f"Feld „{feld}“ fehlt bei {t.get('pfad', '?')}")
        if t["art"] not in ("bericht", "notiz"):
            sys.exit(f"art muss bericht oder notiz sein: {t['pfad']}")
        if not re.fullmatch(r"\d{4}-\d{2}-\d{2}", t["datum"]):
            sys.exit(f"datum muss JJJJ-MM-TT sein: {t['pfad']}")
        if t["art"] == "bericht" and "bild" not in t:
            sys.exit(f"Bericht ohne bild: {t['pfad']}")
        if not t.get("entwurf") and not (ROOT / "werkstatt" / t["pfad"] / "index.html").exists():
            sys.exit(f"Seite fehlt: werkstatt/{t['pfad']}/index.html")
    live = sorted((t for t in texte if not t.get("entwurf")), key=lambda t: t["datum"], reverse=True)
    berichte = [t for t in live if t["art"] == "bericht"]
    hat_notizen = any(t["art"] == "notiz" for t in live)

    # 1. Werkstatt-Übersicht
    zeilen = []
    for t in live:
        kicker = t["thema"]
        if hat_notizen:
            kicker = ("Werkstattbericht · " if t["art"] == "bericht" else "Notiz · ") + t["thema"]
        bild = ""
        if t["art"] == "bericht":
            bild = f'\n          <img class="thumb" src="/werkstatt/{e(t["bild"])}" alt="" width="200" height="150" loading="lazy">'
        zeilen.append(
            f'''        <li class="post-item" data-datum="{t["datum"]}">{bild}
          <p class="kicker">{e(kicker)}</p>
          <h2><a href="/werkstatt/{e(t["pfad"])}/">{e(t["titel"])}</a></h2>
          <p>{e(t["vorspann"])}</p>
          <p class="meta"><time datetime="{t["datum"][:7]}">{monat(t["datum"])}</time> · {t["lesezeit"]} Min. Lesezeit</p>
        </li>''')
    liste = '\n      <ol class="post-list" reversed>\n' + "\n".join(zeilen) + "\n      </ol>\n      "
    p = ROOT / "werkstatt/index.html"
    s = p.read_text(encoding="utf-8")
    s = ersetze(s, "kicker", "Berichte und Notizen" if hat_notizen else "Werkstattberichte", p)
    s = ersetze(s, "liste", liste, p)
    p.write_text(s, encoding="utf-8")

    # 2. Startseite: nur Berichte. Ab dem vierten Bericht bleiben die weiteren im HTML,
    #    sind aber ausgeblendet; site.js zeigt auf Platz 3 bei jedem Aufruf einen anderen.
    karten = []
    for i, t in enumerate(berichte):
        versteckt = " hidden" if i > 2 else ""
        karten.append(
            f'<li data-datum="{t["datum"]}"{versteckt}><img src="/werkstatt/{e(t["bild"])}" alt="" width="320" height="240" loading="lazy">'
            f'<h3><a href="/werkstatt/{e(t["pfad"])}/">{e(t["titel"])}</a></h3>'
            f'<p>{monat(t["datum"])} · {t["lesezeit"]} Min. Lesezeit</p></li>')
    p = ROOT / "index.html"
    s = p.read_text(encoding="utf-8")
    s = ersetze(s, "teaser", "\n        " + "\n        ".join(karten) + "\n      ", p)
    s = ersetze(s, "alle", "Alle Berichte und Notizen →" if hat_notizen else "Alle Berichte →", p)
    p.write_text(s, encoding="utf-8")

    # 3. Feed (Atom)
    eintraege = []
    for t in live:
        url = f"{BASIS}/werkstatt/{t['pfad']}/"
        art = "Werkstattbericht" if t["art"] == "bericht" else "Notiz"
        eintraege.append(f'''  <entry>
    <title>{e(t["titel"])}</title>
    <link href="{url}"/>
    <id>{url}</id>
    <updated>{t["datum"]}T08:00:00Z</updated>
    <category term="{art}"/>
    <summary>{e(t["vorspann"])}</summary>
  </entry>''')
    stand = live[0]["datum"] if live else "2026-01-01"
    feed = f'''<?xml version="1.0" encoding="utf-8"?>
<feed xmlns="http://www.w3.org/2005/Atom" xml:lang="de">
  <title>Florian Loyns – Werkstatt</title>
  <subtitle>Werkstattberichte und Notizen aus der Pflegeausbildung</subtitle>
  <link href="{BASIS}/feed.xml" rel="self" type="application/atom+xml"/>
  <link href="{BASIS}/werkstatt/"/>
  <id>{BASIS}/werkstatt/</id>
  <updated>{stand}T08:00:00Z</updated>
  <author><name>Florian Loyns</name></author>
''' + "\n".join(eintraege) + "\n</feed>\n"
    (ROOT / "feed.xml").write_text(feed, encoding="utf-8")

    # 4. Sitemap ergänzen
    p = ROOT / "sitemap.xml"
    s = p.read_text(encoding="utf-8")
    neu = 0
    for t in live:
        loc = f"{BASIS}/werkstatt/{t['pfad']}/"
        if f"<loc>{loc}</loc>" not in s:
            s = s.replace("</urlset>", f"  <url>\n    <loc>{loc}</loc>\n    <priority>0.7</priority>\n  </url>\n</urlset>")
            neu += 1
    p.write_text(s, encoding="utf-8")

    print(f"{len(live)} Texte veröffentlicht ({len(berichte)} Berichte, {len(live) - len(berichte)} Notizen), "
          f"{len(texte) - len(live)} Entwurf/Entwürfe ausgelassen, {neu} neu in der Sitemap.")


if __name__ == "__main__":
    main()
