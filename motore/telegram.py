"""Pubblicazione sul canale Telegram."""
import html
import os
import time

import requests

import config
from .archivio import adesso_roma

TOKEN = os.environ.get("TELEGRAM_TOKEN", "")
CANALE = os.environ.get("TELEGRAM_CANALE", "")
API = f"https://api.telegram.org/bot{TOKEN}"


def attivo():
    return bool(TOKEN and CANALE)


def euro(cent):
    return f"{cent / 100:,.2f} €".replace(",", "X").replace(".", ",").replace("X", ".")


def _chiama(metodo, dati):
    for _ in range(3):
        r = requests.post(f"{API}/{metodo}", json=dati, timeout=30)
        j = r.json()
        if j.get("ok"):
            return j["result"]
        attesa = (j.get("parameters") or {}).get("retry_after")
        if attesa:
            time.sleep(attesa + 1)
            continue
        print(f"[telegram] {metodo} errore: {j.get('description')}")
        return None
    return None


def _hashtag(o):
    titolo = config.SEZIONI.get(o["sezione"], ("Offerte",))[0].split(" ")[0]
    return "#" + "".join(ch for ch in titolo if ch.isalnum())


def testo_offerta(o, terminata=False):
    t = html.escape(o["titolo"][:180])
    if terminata:
        return (f"❌ <b>OFFERTA TERMINATA!</b>\n\n<s>{t}</s>\n"
                f"<s>{euro(o['prezzo'])}</s>" if o.get("prezzo", -1) > 0 else
                f"❌ <b>OFFERTA TERMINATA!</b>\n\n<s>{t}</s>")
    righe = []
    if o.get("errore"):
        righe.append("🚨 <b>POSSIBILE ERRORE DI PREZZO</b> — corri!")
    elif o.get("lampo"):
        righe.append("⚡ <b>OFFERTA LAMPO</b>")
    else:
        righe.append("🔥 <b>OFFERTA</b>")
    righe.append(f"\n<b>{t}</b>\n")
    if o["fonte"] == "amazon":
        righe.append(f"💶 <b>{euro(o['prezzo'])}</b>  (media 90 gg {euro(o['prezzo_rif'])}, <b>-{o['sconto']}%</b>)")
        if o.get("minimo"):
            righe.append("📉 Prezzo più basso degli ultimi 90 giorni")
        if o.get("voto"):
            rec = f" ({o['recensioni']} recensioni)" if o.get("recensioni") else ""
            righe.append(f"⭐ {str(o['voto']).replace('.', ',')}/5{rec}")
        righe.append(f"\n👉 {o['link']}")
        righe.append(f"\n{_hashtag(o)} #Amazon")
        righe.append("<i>Prezzo rilevato alle " + adesso_roma().strftime("%H:%M") + ", può cambiare. Link affiliato.</i>")
    else:
        if o.get("prezzo", -1) > 0:
            righe.append(f"💶 <b>{euro(o['prezzo'])}</b>")
        if o.get("descrizione"):
            righe.append(html.escape(o["descrizione"]))
        righe.append(f"\n🧦 {html.escape(config.PAMPLING_FRASE)}")
        righe.append(f"\n👉 {o['link']}\n\n#Pampling")
    return "\n".join(righe)


def pubblica_offerta(o):
    testo = testo_offerta(o)
    if o.get("immagine"):
        r = _chiama("sendPhoto", {"chat_id": CANALE, "photo": o["immagine"], "caption": testo[:1024],
                                  "parse_mode": "HTML"})
        if r:
            o["tg"] = {"id": r["message_id"], "foto": True}
            return True
    r = _chiama("sendMessage", {"chat_id": CANALE, "text": testo, "parse_mode": "HTML",
                                "disable_web_page_preview": False})
    if r:
        o["tg"] = {"id": r["message_id"], "foto": False}
        return True
    return False


def segna_terminata(o):
    tg = o.get("tg")
    if not tg:
        return
    testo = testo_offerta(o, terminata=True)
    if tg.get("foto"):
        _chiama("editMessageCaption", {"chat_id": CANALE, "message_id": tg["id"], "caption": testo,
                                       "parse_mode": "HTML"})
    else:
        _chiama("editMessageText", {"chat_id": CANALE, "message_id": tg["id"], "text": testo,
                                    "parse_mode": "HTML", "disable_web_page_preview": True})


def promemoria_pampling(offerte_pampling):
    righe = ["🧦 <b>PROMEMORIA PAMPLING</b>\n",
             f"Su Pampling usa il codice sconto <b>{config.PAMPLING_CODICE}</b> e ricevi "
             "un paio di calzini in omaggio con ogni ordine! 🎁"]
    campagne = [o for o in offerte_pampling if o.get("dettaglio") == "Campagna"]
    prodotti = [o for o in offerte_pampling if o.get("dettaglio") != "Campagna"][:5]
    if campagne:
        righe.append("\n🔥 <b>Offerte attive ora:</b>")
        for c in campagne:
            desc = f" — {html.escape(c['descrizione'])}" if c.get("descrizione") else ""
            righe.append(f"• <b>{html.escape(c['titolo'])}</b>{desc}")
    if prodotti:
        righe.append("\n👕 <b>In evidenza:</b>")
        for p in prodotti:
            righe.append(f"• {html.escape(p['titolo'][:70])} — {euro(p['prezzo'])}")
    righe.append(f"\n👉 {config.PAMPLING_SITO}\n\n#Pampling #CodiceSconto")
    _chiama("sendMessage", {"chat_id": CANALE, "text": "\n".join(righe), "parse_mode": "HTML"})
