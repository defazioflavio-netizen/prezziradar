"""Generatore del sito statico (cartella public/)."""
import html
import json
import os
import shutil
from datetime import timedelta

import config
from . import archivio

RADICE = os.path.dirname(os.path.dirname(__file__))
OUT = os.path.join(RADICE, "public")
STATIC = os.path.join(RADICE, "static")
e = html.escape


def euro(cent):
    return f"{cent / 100:,.2f} €".replace(",", "X").replace(".", ",").replace("X", ".")


def _data_ora(s):
    dt = archivio.da_iso(s).astimezone(archivio.ROMA)
    return dt.strftime("%d/%m alle %H:%M")


def _css():
    with open(os.path.join(STATIC, "style.css"), encoding="utf-8") as f:
        return " ".join(r.strip() for r in f.read().splitlines() if r.strip())


CSS = None


# ----------------------------------------------------------------- componenti
def pagina(titolo, descrizione, percorso, corpo, jsonld=None, attiva=""):
    global CSS
    CSS = CSS or _css()
    url = config.DOMINIO + percorso
    nav = "".join(
        f'<a href="/{k}/"{" aria-current=page" if k == attiva else ""}>{emo} {e(t.split(" &")[0])}</a>'
        for k, (t, emo, _) in config.SEZIONI.items())
    ld = "".join(f'<script type="application/ld+json">{json.dumps(j, ensure_ascii=False)}</script>'
                 for j in (jsonld or []))
    return f"""<!doctype html>
<html lang="it"><head>
<meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>{e(titolo)}</title>
<meta name="description" content="{e(descrizione)}">
<link rel="canonical" href="{url}">
<meta name="robots" content="index,follow,max-image-preview:large">
<meta property="og:type" content="website"><meta property="og:site_name" content="{config.NOME_SITO}">
<meta property="og:title" content="{e(titolo)}"><meta property="og:description" content="{e(descrizione)}">
<meta property="og:url" content="{url}"><meta property="og:image" content="{config.DOMINIO}/icona-512.png">
<meta name="twitter:card" content="summary">
<meta name="theme-color" content="#0b1b2b">
<link rel="icon" href="/icona.svg" type="image/svg+xml"><link rel="apple-touch-icon" href="/icona-180.png">
<link rel="manifest" href="/manifest.webmanifest">
<link rel="preconnect" href="https://m.media-amazon.com">
<style>{CSS}</style>{ld}
</head><body>
<header class="top"><div class="wrap barra">
<a class="logo" href="/" aria-label="{config.NOME_SITO} home"><img src="/icona.svg" width="32" height="32" alt=""><span>Prezzi<b>Radar</b></span></a>
<a class="tg" href="{config.TELEGRAM_LINK_PUBBLICO}" rel="noopener">Canale Telegram</a>
</div><nav class="wrap menu" aria-label="Sezioni"><a href="/campagne/"{" aria-current=page" if attiva == "campagne" else ""}>🔥 Campagne in corso</a>{nav}<a href="/recensioni/">⭐ Recensioni</a></nav></header>
<main class="wrap">{corpo}</main>
<footer class="piede"><div class="wrap">
<p><b>{config.NOME_SITO}</b> scova ogni ora le migliori offerte, i minimi storici e i possibili errori di prezzo.</p>
<p class="nota">In qualità di Affiliato Amazon, {config.NOME_SITO} riceve un guadagno dagli acquisti idonei. I prezzi sono rilevati all'orario indicato e possono cambiare in qualsiasi momento: fa fede il prezzo mostrato sul sito del venditore al momento dell'acquisto.</p>
<p><a href="/info/">Chi siamo, privacy e note legali</a> · <a href="/recensioni/">Lascia una recensione</a> · <a href="{config.TELEGRAM_LINK_PUBBLICO}" rel="noopener">Telegram</a></p>
</div></footer>
<script src="/app.js" defer></script>
</body></html>"""


def card(o, i=0):
    fine = o["stato"] == "terminata"
    amazon = o["fonte"] == "amazon"
    rel = 'rel="sponsored nofollow noopener" target="_blank"'

    def collega(contenuto, classe=""):
        if fine:
            return f'<span class="{classe}">{contenuto}</span>'
        return f'<a class="{classe}" href="{e(o["link"])}" {rel}>{contenuto}</a>'

    carico = 'fetchpriority="high"' if i < 2 else 'loading="lazy"'
    img = (f'<img src="{e(o["immagine"])}" alt="{e(o["titolo"][:90])}" width="160" height="160" {carico} decoding="async">'
           if o.get("immagine") else '<span class="noimg">🛍️</span>')
    badge = []
    if o.get("errore"):
        badge.append('<span class="b err">🚨 Errore di prezzo?</span>')
    elif o.get("minimo"):
        badge.append('<span class="b min">📉 Minimo 90 giorni</span>')
    if o.get("lampo"):
        badge.append('<span class="b lampo">⚡ Lampo</span>')
    badge.append('<span class="b neg">Amazon</span>' if amazon else '<span class="b pmp">Pampling</span>')
    prezzi = ""
    if o.get("prezzo", -1) > 0:
        prezzi = f'<b>{euro(o["prezzo"])}</b>'
        if amazon and o.get("prezzo_rif", -1) > 0:
            prezzi += f' <s title="Prezzo medio degli ultimi 90 giorni">{euro(o["prezzo_rif"])}</s> <span class="sc">-{o["sconto"]}%</span>'
    meta = []
    if o.get("voto"):
        meta.append(f'⭐ {str(o["voto"]).replace(".", ",")}' + (f' ({o["recensioni"]})' if o.get("recensioni") else ""))
    if amazon:
        meta.append("barrato = media 90 gg")
    meta.append("rilevato il " + _data_ora(o["controllata"]))
    extra = ""
    if not amazon:
        if o.get("descrizione"):
            extra += f'<p class="desc">{e(o["descrizione"])}</p>'
        extra += (f'<div class="codice">🧦 Codice <b>{config.PAMPLING_CODICE}</b>: calzini in omaggio con ogni ordine'
                  f'{"" if fine else f" <button type=button data-copia={config.PAMPLING_CODICE}>Copia</button>"}</div>')
    bottone = collega("Vedi su " + ("Amazon" if amazon else "Pampling"), "btn")
    sopra = '<div class="fine"><span>Offerta terminata!</span></div>' if fine else ""
    return (f'<article class="card{" terminata" if fine else ""}" data-tipo="{e(o.get("tipo") or "")}" '
            f'data-dett="{e(o.get("dettaglio") or "")}" data-sconto="{o.get("sconto") or 0}" '
            f'data-prezzo="{o.get("prezzo", 0)}" data-t="{o["trovata"]}" data-top="{1 if (o.get("errore") or o.get("minimo")) else 0}">'
            f'{sopra}{collega(img, "img")}<div class="corpo"><div class="badges">{"".join(badge)}</div>'
            f'<h3>{collega(e(o["titolo"]), "tit")}</h3><div class="prezzi">{prezzi}</div>{extra}'
            f'<div class="meta">{" · ".join(meta)}</div>{bottone}</div></article>')


def griglia(offerte):
    if not offerte:
        return '<p class="vuoto">Il radar è al lavoro: nuove offerte in arrivo a breve. 📡</p>'
    return '<div class="griglia">' + "".join(card(o, i) for i, o in enumerate(offerte)) + "</div>"


def filtri(offerte):
    tipi = sorted({o.get("tipo") for o in offerte if o.get("tipo")})
    opz = "".join(f'<option value="{e(t)}">{e(t)}</option>' for t in tipi)
    return f"""<form class="filtri" onsubmit="return false" aria-label="Filtra offerte">
<label>Tipo<select id="f-tipo"><option value="">Tutti</option>{opz}</select></label>
<label>Dettaglio<select id="f-dett"><option value="">Tutti</option></select></label>
<label>Ordina<select id="f-ord"><option value="t">Più recenti</option><option value="sconto">Sconto più alto</option><option value="pa">Prezzo crescente</option><option value="pd">Prezzo decrescente</option></select></label>
<label class="chk"><input type="checkbox" id="f-top"> Solo minimi ed errori</label>
<span id="f-n" class="conta"></span></form>"""


def itemlist(offerte, nome):
    elementi = []
    for i, o in enumerate([o for o in offerte if o["stato"] == "attiva" and o.get("prezzo", -1) > 0][:30]):
        elementi.append({"@type": "ListItem", "position": i + 1, "item": {
            "@type": "Product", "name": o["titolo"][:150], "image": o.get("immagine") or None,
            "offers": {"@type": "Offer", "price": f'{o["prezzo"] / 100:.2f}', "priceCurrency": "EUR",
                       "availability": "https://schema.org/InStock", "url": o["link"]}}})
    return {"@context": "https://schema.org", "@type": "ItemList", "name": nome, "itemListElement": elementi}


def briciole(nome, percorso):
    return {"@context": "https://schema.org", "@type": "BreadcrumbList", "itemListElement": [
        {"@type": "ListItem", "position": 1, "name": "Home", "item": config.DOMINIO + "/"},
        {"@type": "ListItem", "position": 2, "name": nome, "item": config.DOMINIO + percorso}]}


def box_pampling():
    return (f'<aside class="pampling"><div><b>🧦 Ordini su Pampling?</b> Usa il codice '
            f'<b class="cod">{config.PAMPLING_CODICE}</b> e ricevi un paio di calzini in omaggio con ogni ordine!</div>'
            f'<button type="button" data-copia="{config.PAMPLING_CODICE}">Copia codice</button></aside>')


# ----------------------------------------------------------------- generazione
def scrivi(percorso, contenuto):
    p = os.path.join(OUT, percorso.strip("/"), "index.html") if not percorso.endswith((".html", ".xml", ".txt", ".json", ".webmanifest")) \
        else os.path.join(OUT, percorso.strip("/"))
    os.makedirs(os.path.dirname(p), exist_ok=True)
    with open(p, "w", encoding="utf-8") as f:
        f.write(contenuto)


def ordina(lista):
    # attive prima (più recenti in alto), terminate in fondo
    return sorted(lista, key=lambda o: (o["stato"] != "terminata", o["trovata"]), reverse=True)


def genera(stato):
    if os.path.exists(OUT):
        shutil.rmtree(OUT)
    os.makedirs(OUT)
    for nome in os.listdir(STATIC):
        if nome != "style.css":
            shutil.copy(os.path.join(STATIC, nome), os.path.join(OUT, nome))

    tutte = ordina(list(stato["offerte"].values()))
    attive = [o for o in tutte if o["stato"] == "attiva"]
    oggi = archivio.adesso_roma()
    data_txt = oggi.strftime("%d/%m/%Y")
    urls = ["/", "/campagne/", "/recensioni/", "/info/"]

    # --- sezioni
    conteggi = {}
    for k, (titolo, emo, _) in config.SEZIONI.items():
        lista = [o for o in tutte if o["sezione"] == k][:config.MAX_OFFERTE_PER_SEZIONE]
        conteggi[k] = sum(1 for o in lista if o["stato"] == "attiva")
        perc = f"/{k}/"
        urls.append(perc)
        corpo = (f'<h1>{emo} Offerte {e(titolo)}</h1><p class="sotto">{conteggi[k]} offerte attive aggiornate '
                 f'ogni ora · ultimo aggiornamento {oggi.strftime("%d/%m alle %H:%M")}</p>'
                 + filtri(lista) + griglia(lista)
                 + (box_pampling() if k in ("abbigliamento", "oggettistica") else ""))
        scrivi(perc, pagina(f"Offerte {titolo} di oggi {data_txt}: sconti e minimi storici | {config.NOME_SITO}",
                            f"Le migliori offerte {titolo} di oggi su Amazon: sconti verificati, minimi storici ed "
                            f"errori di prezzo aggiornati ogni ora. {conteggi[k]} offerte attive.",
                            perc, corpo, [briciole(titolo, perc), itemlist(lista, f"Offerte {titolo}")], attiva=k))

    # --- campagne in corso
    camp = [o for o in tutte if o.get("campagne") or o.get("lampo")]
    nomi_camp = sorted({c for o in camp if o["stato"] == "attiva" for c in o.get("campagne", [])})
    intest = ("".join(f'<span class="b camp">{e(n)}</span>' for n in nomi_camp)
              or '<span class="b">Offerte lampo</span>')
    corpo = (f'<h1>🔥 Campagne in corso</h1><p class="sotto">Black Friday, offerte lampo, saldi e promozioni '
             f'speciali attive adesso.</p><div class="badges grandi">{intest}</div>'
             + filtri(camp) + griglia(camp) + box_pampling())
    scrivi("/campagne/", pagina(f"Campagne e promozioni in corso {data_txt} | {config.NOME_SITO}",
                                "Tutte le offerte delle campagne attive adesso: Black Friday, Cyber Monday, "
                                "offerte lampo Amazon, saldi e promozioni Pampling.",
                                "/campagne/", corpo, [briciole("Campagne in corso", "/campagne/"),
                                                      itemlist(camp, "Campagne in corso")], attiva="campagne"))

    # --- home
    top = [o for o in attive if o.get("errore") or o.get("minimo")][:12]
    recenti = attive[:24]
    tessere = "".join(
        f'<a class="tessera" href="/{k}/"><span>{emo}</span><b>{e(t)}</b><small>{conteggi[k]} offerte</small></a>'
        for k, (t, emo, _) in config.SEZIONI.items())
    corpo = (f'<section class="hero"><h1>Il radar delle offerte 📡</h1><p>Ogni ora analizziamo migliaia di prezzi '
             f'Amazon e ti mostriamo solo le offerte vere: prodotti con almeno {str(config.VOTO_MINIMO).replace(".", ",")} stelle, '
             f'sconti calcolati sulla media degli ultimi 90 giorni, minimi storici e possibili errori di prezzo.</p>'
             f'<p><a class="btn grande" href="{config.TELEGRAM_LINK_PUBBLICO}" rel="noopener">Ricevile su Telegram</a></p></section>'
             + (f'<h2>🚨 Minimi storici ed errori di prezzo</h2>{griglia(top)}' if top else "")
             + box_pampling()
             + f'<h2>🆕 Ultime offerte trovate</h2>{griglia(recenti)}'
             + f'<h2>📂 Sezioni</h2><div class="tessere">{tessere}<a class="tessera" href="/campagne/"><span>🔥</span><b>Campagne in corso</b><small>Black Friday, lampo, saldi</small></a></div>')
    sito_ld = {"@context": "https://schema.org", "@type": "WebSite", "name": config.NOME_SITO,
               "url": config.DOMINIO + "/", "description": config.DESCRIZIONE_SITO}
    org_ld = {"@context": "https://schema.org", "@type": "Organization", "name": config.NOME_SITO,
              "url": config.DOMINIO + "/", "logo": config.DOMINIO + "/icona-512.png",
              "sameAs": [config.TELEGRAM_LINK_PUBBLICO]}
    scrivi("/", pagina(f"{config.NOME_SITO} – Offerte Amazon di oggi, minimi storici ed errori di prezzo",
                       config.DESCRIZIONE_SITO, "/", corpo, [sito_ld, org_ld, itemlist(recenti, "Ultime offerte")]))

    # --- recensioni
    corpo = f"""<h1>⭐ Recensioni di {config.NOME_SITO}</h1>
<p class="sotto">Ti abbiamo fatto risparmiare? Raccontalo! Le recensioni vengono pubblicate dopo una rapida verifica.</p>
<div id="media" class="media"></div>
<form id="form-rec" class="form-rec">
<fieldset class="stelle" aria-label="Voto"><legend>Il tuo voto</legend>
{''.join(f'<input type="radio" name="voto" id="v{v}" value="{v}"{" required" if v == 5 else ""}><label for="v{v}" title="{v} stelle">★</label>' for v in range(5, 0, -1))}
</fieldset>
<label>Nome<input name="nome" maxlength="40" required autocomplete="given-name"></label>
<label>La tua recensione<textarea name="testo" maxlength="600" rows="4" required></textarea></label>
<input name="sito_web" class="hp" tabindex="-1" autocomplete="off" aria-hidden="true">
<label class="chk"><input type="checkbox" required> Ho letto l'<a href="/info/#privacy">informativa privacy</a></label>
<button class="btn" type="submit">Invia recensione</button><p id="esito" role="status"></p></form>
<div id="lista-rec" class="lista-rec"></div>"""
    scrivi("/recensioni/", pagina(f"Recensioni e opinioni su {config.NOME_SITO}",
                                  f"Leggi le opinioni di chi usa {config.NOME_SITO} per risparmiare e lascia la tua recensione.",
                                  "/recensioni/", corpo, [briciole("Recensioni", "/recensioni/")]))

    # --- info
    corpo = f"""<h1>Chi siamo</h1>
<p>{config.NOME_SITO} è un radar automatico delle offerte: un sistema che ogni ora controlla migliaia di prodotti su Amazon e ti segnala solo quelli davvero scontati rispetto al prezzo medio degli ultimi 90 giorni, con buone recensioni. Le offerte vengono ricontrollate di continuo: quando un prezzo torna a salire l'offerta viene segnata come <b>terminata</b>.</p>
<h2>Come guadagniamo</h2><p>In qualità di Affiliato Amazon, {config.NOME_SITO} riceve un guadagno dagli acquisti idonei. Per te il prezzo non cambia. Per Pampling segnaliamo il codice <b>{config.PAMPLING_CODICE}</b>, che ti dà diritto a un omaggio.</p>
<h2>Prezzi</h2><p>Il prezzo barrato è la media del prezzo Amazon negli ultimi 90 giorni (dati Keepa). I prezzi sono rilevati all'orario indicato e possono cambiare: fa fede il prezzo sul sito del venditore. Gli "errori di prezzo" sono segnalazioni automatiche e il venditore può annullare l'ordine.</p>
<h2 id="privacy">Privacy e cookie</h2><p>Questo sito non usa cookie di profilazione né strumenti di tracciamento. Se lasci una recensione salviamo il nome, il voto e il testo che scrivi per pubblicarli, più un codice anonimo ricavato dall'indirizzo IP solo per bloccare lo spam. Puoi chiedere la rimozione della tua recensione scrivendoci su Telegram. I link verso Amazon e Pampling portano a siti esterni con le loro informative.</p>"""
    scrivi("/info/", pagina(f"Chi siamo e note legali | {config.NOME_SITO}",
                            f"Come funziona {config.NOME_SITO}, come vengono scelte le offerte, privacy e note legali.",
                            "/info/", corpo))

    # --- 404
    scrivi("404.html", pagina(f"Pagina non trovata | {config.NOME_SITO}", "Pagina non trovata.", "/404",
                              '<h1>Pagina non trovata 📡</h1><p>Il radar non ha trovato questa pagina. '
                              '<a href="/">Torna alle offerte</a>.</p>'))

    # --- sitemap, robots, dati per app/PWA
    oggi_iso = oggi.strftime("%Y-%m-%d")
    sm = "".join(f"<url><loc>{config.DOMINIO}{u}</loc><lastmod>{oggi_iso}</lastmod>"
                 f"<changefreq>{'hourly' if u not in ('/info/', '/recensioni/') else 'monthly'}</changefreq></url>"
                 for u in urls)
    scrivi("sitemap.xml", f'<?xml version="1.0" encoding="UTF-8"?><urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">{sm}</urlset>')
    scrivi("robots.txt", f"User-agent: *\nAllow: /\nDisallow: /api/\n\nSitemap: {config.DOMINIO}/sitemap.xml\n")
    pubbliche = [{k: o.get(k) for k in ("id", "fonte", "titolo", "immagine", "prezzo", "prezzo_rif", "sconto",
                                        "sezione", "tipo", "dettaglio", "voto", "errore", "minimo", "lampo",
                                        "link", "stato", "trovata", "controllata")} for o in tutte]
    scrivi("offerte.json", json.dumps({"aggiornato": archivio.iso(archivio.adesso()), "offerte": pubbliche},
                                      ensure_ascii=False, separators=(",", ":")))
    print(f"[sito] generato: {len(attive)} offerte attive, {len(tutte) - len(attive)} terminate")
