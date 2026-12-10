"""Offerte Pampling: lettura automatica del sito + campagne inserite a mano
nel file campagne_pampling.json (modificabile da GitHub anche da iPhone)."""
import hashlib
import html
import json
import os
import re
from urllib.parse import urljoin

import requests

import config
from . import archivio

RADICE = os.path.dirname(os.path.dirname(__file__))
FILE_CAMPAGNE = os.path.join(RADICE, "campagne_pampling.json")
UA = {"User-Agent": "Mozilla/5.0 (compatible; PrezziRadarBot/1.0; +https://prezziradar.it)"}


def _id(testo):
    return "pmp-" + hashlib.md5(testo.encode()).hexdigest()[:10]


def _sottotipo(nome):
    n = nome.lower()
    for parole, tipo in ((("camiseta", "maglietta", "t-shirt", "camiset"), "T-shirt"),
                         (("sudadera", "felpa", "hoodie"), "Felpe"),
                         (("calcetin", "calzini", "calze"), "Calzini"),
                         (("zapatilla", "sneaker", "scarpe"), "Scarpe"),
                         (("taza", "tazza"), "Tazze"),
                         (("mochila", "zaino", "bolsa", "borsa"), "Zaini e borse")):
        if any(p in n for p in parole):
            return tipo
    return "Altro"


def _prezzo_cent(v):
    try:
        return int(round(float(str(v).replace(",", ".")) * 100))
    except (TypeError, ValueError):
        return -1


def _prodotti_jsonld(pagina, url_pagina):
    """Estrae i prodotti dai dati strutturati JSON-LD della pagina (standard schema.org)."""
    trovati = []
    for blocco in re.findall(r'<script[^>]+application/ld\+json[^>]*>(.*?)</script>', pagina, re.S | re.I):
        try:
            dati = json.loads(blocco.strip())
        except ValueError:
            continue
        coda = dati if isinstance(dati, list) else [dati]
        while coda:
            el = coda.pop()
            if isinstance(el, list):
                coda.extend(el)
                continue
            if not isinstance(el, dict):
                continue
            coda.extend(v for k, v in el.items() if isinstance(v, (dict, list)) and k != "offers")
            if el.get("@type") in ("Product", ["Product"]):
                off = el.get("offers") or {}
                if isinstance(off, list):
                    off = off[0] if off else {}
                img = el.get("image")
                if isinstance(img, list):
                    img = img[0] if img else ""
                if isinstance(img, dict):
                    img = img.get("url", "")
                prezzo = _prezzo_cent(off.get("price") or off.get("lowPrice"))
                nome = html.unescape(el.get("name") or "").strip()
                if nome and prezzo > 0:
                    trovati.append({
                        "titolo": nome, "prezzo": prezzo,
                        "link": urljoin(url_pagina, el.get("url") or off.get("url") or url_pagina),
                        "immagine": urljoin(url_pagina, img or ""),
                        "disponibile": "OutOfStock" not in str(off.get("availability", "")),
                    })
    return trovati


def leggi_sito():
    prodotti, errori = [], 0
    for url in config.PAMPLING_PAGINE:
        try:
            r = requests.get(url, headers=UA, timeout=30)
            r.raise_for_status()
            prodotti.extend(_prodotti_jsonld(r.text, url))
        except Exception as e:
            errori += 1
            print(f"[pampling] impossibile leggere {url}: {e}")
    if errori == len(config.PAMPLING_PAGINE):
        return None  # sito irraggiungibile: non tocchiamo le offerte esistenti
    print(f"[pampling] prodotti trovati sul sito: {len(prodotti)}")
    return [p for p in prodotti if p["disponibile"]]


def campagne_manuali():
    if not os.path.exists(FILE_CAMPAGNE):
        return []
    with open(FILE_CAMPAGNE, encoding="utf-8") as f:
        try:
            return json.load(f)
        except ValueError as e:
            print(f"[pampling] campagne_pampling.json non valido: {e}")
            return []


def aggiorna(stato):
    """Aggiorna in archivio le offerte Pampling. Ritorna (nuove, terminate)."""
    ora = archivio.adesso()
    oggi = archivio.adesso_roma().strftime("%Y-%m-%d")
    trovate = {}

    for c in campagne_manuali():
        if not c.get("titolo"):
            continue
        if not (c.get("dal", "0000") <= oggi <= c.get("al", "9999")):
            continue
        oid = _id("campagna:" + c["titolo"])
        trovate[oid] = {
            "id": oid, "fonte": "pampling", "titolo": c["titolo"],
            "descrizione": c.get("descrizione", ""), "immagine": c.get("immagine", ""),
            "prezzo": _prezzo_cent(c.get("prezzo")) if c.get("prezzo") else -1, "prezzo_rif": -1,
            "sconto": None, "sezione": c.get("sezione", "abbigliamento"),
            "tipo": "Pampling", "dettaglio": "Campagna", "campagne": ["Pampling: " + c["titolo"]],
            "link": c.get("link") or config.PAMPLING_SITO, "scade": c.get("al"),
        }

    dal_sito = leggi_sito()
    for p in dal_sito or []:
        oid = _id(p["link"] + p["titolo"])
        tipo = _sottotipo(p["titolo"])
        trovate[oid] = {
            "id": oid, "fonte": "pampling", "titolo": p["titolo"], "immagine": p["immagine"],
            "prezzo": p["prezzo"], "prezzo_rif": -1, "sconto": None,
            "sezione": "oggettistica" if tipo in ("Tazze", "Zaini e borse", "Altro") else "abbigliamento",
            "tipo": "Pampling", "dettaglio": tipo, "campagne": [], "link": p["link"],
        }

    nuove, terminate = [], []
    for oid, o in trovate.items():
        esistente = stato["offerte"].get(oid)
        if esistente and esistente["stato"] == "attiva":
            esistente.update({k: v for k, v in o.items() if k not in ("trovata",)})
            esistente["controllata"] = archivio.iso(ora)
            continue
        o.update({"stato": "attiva", "trovata": archivio.iso(ora), "controllata": archivio.iso(ora),
                  "voto": None, "recensioni": None, "minimo": False, "errore": False, "lampo": False})
        stato["offerte"][oid] = o
        nuove.append(o)
    for o in stato["offerte"].values():
        if o["fonte"] == "pampling" and o["stato"] == "attiva" and o["id"] not in trovate:
            if dal_sito is None and o.get("dettaglio") != "Campagna":
                continue
            if archivio.termina(o):
                terminate.append(o)
    return nuove, terminate
