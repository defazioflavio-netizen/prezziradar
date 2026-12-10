"""Ricerca e controllo delle offerte Amazon tramite Keepa."""
from datetime import timedelta

import config
from . import archivio
from .keepa_client import (AMAZON, LAMPO, VOTO, N_RECENSIONI, nome_immagine_da_deal,
                           url_immagine, valore)

TIPO_PREZZO = AMAZON  # solo offerte vendute e spedite da Amazon = più affidabili


def link_affiliato(asin):
    return f"https://www.amazon.it/dp/{asin}?tag={config.AMAZON_TAG}"


def sezione_da_nome_categoria(nome):
    n = (nome or "").lower()
    for chiave, (_, _, parole) in config.SEZIONI.items():
        if any(p in n for p in parole):
            return chiave
    return config.SEZIONE_DEFAULT


def campagne_attive(oggi):
    d = oggi.strftime("%Y-%m-%d")
    return [c["nome"] for c in config.CAMPAGNE if c["dal"] <= d <= c["al"]]


def _root_per_sezione(keepa, stato):
    if not stato["categorie_root"]:
        try:
            stato["categorie_root"] = keepa.categorie_principali()
        except Exception as e:  # non blocca tutto
            print(f"[amazon] categorie non disponibili: {e}")
    gruppi = {}
    for cid, nome in stato["categorie_root"].items():
        if any(x in nome.lower() for x in config.CATEGORIE_ESCLUSE):
            continue
        gruppi.setdefault(sezione_da_nome_categoria(nome), []).append(int(cid))
    return gruppi


def _selezione(categorie=None, pagina=0, titolo=None, sconto_min=None):
    sel = {
        "page": pagina,
        "domainId": config.KEEPA_DOMINIO,
        "priceTypes": [TIPO_PREZZO],
        "dateRange": 3,                      # confronto con la media 90 giorni
        "deltaPercentRange": [sconto_min or config.SCONTO_MINIMO, 100],
        "currentRange": [config.PREZZO_MIN_EURO * 100, config.PREZZO_MAX_EURO * 100],
        "minRating": int(config.VOTO_MINIMO * 10),
        "hasReviews": True,
        "isFilterEnabled": True,
        "isRangeEnabled": True,
        "filterErotic": True,
        "singleVariation": True,
        "sortType": 3,                       # ordina per popolarità (classifica vendite)
    }
    if categorie:
        sel["includeCategories"] = categorie[:50]
    if titolo:
        sel["titleSearch"] = titolo
    return sel


def _media90(deal):
    try:
        return deal["avg"][3][TIPO_PREZZO]
    except (KeyError, IndexError, TypeError):
        return -1


PREFISSO = {"gen": "amz-", "hp": "hpa-"}


def cerca_nuove(keepa, stato, canale="gen"):
    """Interroga Keepa e ritorna la lista di nuove offerte valide per il canale indicato."""
    candidati = {}
    hp = canale == "hp"
    if hp:
        richieste = [(None, None, t) for t in config.HP_RICERCHE]
        sconto_min, rec_min = config.HP_SCONTO_MINIMO, config.HP_RECENSIONI_MINIME
    else:
        gruppi = _root_per_sezione(keepa, stato)
        richieste = [(s, ids, None) for s, ids in gruppi.items()] or [(None, None, None)]
        sconto_min, rec_min = config.SCONTO_MINIMO, config.RECENSIONI_MINIME
    for sezione, ids, titolo in richieste:
        try:
            deals = keepa.offerte(_selezione(ids, titolo=titolo, sconto_min=sconto_min))
        except Exception as e:
            print(f"[amazon] errore deal {sezione}: {e}")
            continue
        for d in deals:
            asin = d.get("asin")
            if not asin or asin in candidati:
                continue
            attuale = valore(d.get("current"), TIPO_PREZZO)
            media = _media90(d)
            voto = valore(d.get("current"), VOTO)
            n_rec = valore(d.get("current"), N_RECENSIONI)
            if attuale <= 0 or media <= 0 or attuale >= media:
                continue
            sconto = round((media - attuale) / media * 100)
            if sconto < sconto_min:
                continue
            if voto >= 0 and voto < config.VOTO_MINIMO * 10:
                continue
            if 0 <= n_rec < rec_min:
                continue
            candidati[asin] = {
                "asin": asin, "titolo": d.get("title") or "", "prezzo": attuale, "media90": media,
                "sconto": sconto, "voto": voto / 10 if voto > 0 else None,
                "recensioni": n_rec if n_rec > 0 else None,
                "immagine": url_immagine(nome_immagine_da_deal(d)),
                "lampo": valore(d.get("current"), LAMPO) > 0,
            }
    # scarta quelli già in archivio attivi o controllati di recente
    nuovi = []
    for asin, c in candidati.items():
        esistente = stato["offerte"].get(PREFISSO[canale] + asin)
        if esistente and esistente.get("stato") == "attiva":
            continue
        if (("hp:" if hp else "") + asin) in stato["visti"]:
            continue
        nuovi.append(c)
    nuovi.sort(key=lambda c: c["sconto"], reverse=True)
    return nuovi[:120]


def arricchisci_e_salva(keepa, stato, nuovi, canale="gen"):
    """Scarica categoria e minimo storico dei nuovi candidati e li salva in archivio."""
    if not nuovi:
        return []
    per_asin = {c["asin"]: c for c in nuovi}
    try:
        prodotti = keepa.prodotti(list(per_asin))
    except Exception as e:
        print(f"[amazon] errore dettagli prodotti: {e}")
        return []
    ora = archivio.adesso()
    campagne = campagne_attive(archivio.adesso_roma())
    aggiunte = []
    for p in prodotti:
        asin = p.get("asin")
        c = per_asin.get(asin)
        if not c:
            continue
        stato["visti"][("hp:" if canale == "hp" else "") + asin] = archivio.iso(ora)
        albero = [n.get("name", "") for n in (p.get("categoryTree") or [])]
        stats = p.get("stats") or {}
        minimo90 = -1
        try:
            minimo90 = (stats.get("min") or [])[TIPO_PREZZO][1]
        except (IndexError, TypeError):
            pass
        immagine = c["immagine"]
        if p.get("imagesCSV"):
            immagine = url_immagine(p["imagesCSV"])
        minimo = minimo90 > 0 and c["prezzo"] <= minimo90
        offerta = {
            "id": PREFISSO[canale] + asin, "fonte": "amazon", "asin": asin, "canale": canale,
            "titolo": (p.get("title") or c["titolo"]).strip(),
            "immagine": immagine, "prezzo": c["prezzo"], "prezzo_rif": c["media90"],
            "sconto": c["sconto"], "voto": c["voto"], "recensioni": c["recensioni"],
            "sezione": sezione_da_nome_categoria(albero[0] if albero else ""),
            "tipo": albero[1] if len(albero) > 1 else "Altro",
            "dettaglio": albero[-1] if len(albero) > 2 else "",
            "minimo": minimo, "errore": (c["sconto"] >= config.SOGLIA_ERRORE_PREZZO and minimo
                        and (c.get("recensioni") or 0) >= config.RECENSIONI_ERRORE),
            "lampo": c["lampo"], "campagne": campagne,
            "link": link_affiliato(asin), "stato": "attiva",
            "trovata": archivio.iso(ora), "controllata": archivio.iso(ora),
        }
        if not offerta["titolo"]:
            continue
        if canale == "hp":
            tl = offerta["titolo"].lower()
            if not any(k in tl for k in config.HP_RICERCHE) or any(
                    x in offerta["titolo"] for x in ("(ES)", "(DE)", "(FR)", "(UK)", "Edición", "Ausgabe")):
                continue
        stato["offerte"][offerta["id"]] = offerta
        aggiunte.append(offerta)
    print(f"[amazon] nuove offerte salvate: {len(aggiunte)}")
    return aggiunte


def verifica_attive(keepa, stato, budget_token=600):
    """Ricontrolla i prezzi delle offerte attive. Ritorna la lista di quelle terminate."""
    ora = archivio.adesso()
    attive = [o for o in stato["offerte"].values()
              if o["fonte"] == "amazon" and o["stato"] == "attiva"
              and archivio.da_iso(o["controllata"]) < ora - timedelta(minutes=50)]
    attive.sort(key=lambda o: o["controllata"])
    attive = attive[:budget_token]
    if not attive:
        return []
    try:
        prodotti = keepa.prodotti([o["asin"] for o in attive], stats=1)
    except Exception as e:
        print(f"[amazon] errore verifica: {e}")
        return []
    terminate = []
    per_asin = {p.get("asin"): p for p in prodotti}
    for o in attive:
        p = per_asin.get(o["asin"])
        if not p:
            continue
        o["controllata"] = archivio.iso(ora)
        attuale = valore((p.get("stats") or {}).get("current"), TIPO_PREZZO)
        if attuale <= 0 or attuale > o["prezzo"] * (1 + config.TOLLERANZA_PREZZO):
            if archivio.termina(o):
                terminate.append(o)
        elif attuale < o["prezzo"]:
            o["prezzo"] = attuale
            if o.get("prezzo_rif", 0) > 0:
                o["sconto"] = round((o["prezzo_rif"] - attuale) / o["prezzo_rif"] * 100)
    print(f"[amazon] verificate {len(attive)}, terminate {len(terminate)}")
    return terminate
