"""Pubblicazione sul canale Telegram."""
import html
import json
import os
import time

import requests

import config
from . import grafica
from .archivio import adesso_roma

TOKEN = os.environ.get("TELEGRAM_TOKEN", "")
CANALE = os.environ.get("TELEGRAM_CANALE", "")
API = f"https://api.telegram.org/bot{TOKEN}"


def attivo():
    return bool(TOKEN and CANALE)


def euro(cent):
    return f"{cent / 100:,.2f} €".replace(",", "X").replace(".", ",").replace("X", ".")


def _chiama(metodo, dati, file=None):
    for _ in range(3):
        try:
            if file:
                campi = {k: (json.dumps(v) if isinstance(v, (dict, list)) else v) for k, v in dati.items()}
                r = requests.post(f"{API}/{metodo}", data=campi, files=file, timeout=60)
            else:
                r = requests.post(f"{API}/{metodo}", json=dati, timeout=30)
            j = r.json()
        except Exception as e:
            print(f"[telegram] {metodo} eccezione: {e}")
            time.sleep(3)
            continue
        if j.get("ok"):
            return j["result"]
        attesa = (j.get("parameters") or {}).get("retry_after")
        if attesa:
            time.sleep(attesa + 1)
            continue
        print(f"[telegram] {metodo} errore: {j.get('description')}")
        return None
    return None


def _chat(o):
    return config.HP_CANALE if o.get("canale") == "hp" else CANALE


def _bottone(o):
    testo = "🛒 Acquista ora su Amazon" if o["fonte"] == "amazon" else "👕 Vai su Pampling"
    return {"inline_keyboard": [[{"text": testo, "url": o["link"]}]]}


def _hashtag(o):
    if o.get("canale") == "hp":
        return "#HarryPotter"
    titolo = config.SEZIONI.get(o["sezione"], ("Offerte",))[0].split(" ")[0]
    return "#" + "".join(ch for ch in titolo if ch.isalnum())


def testo_offerta(o, terminata=False):
    t = html.escape(o["titolo"][:180])
    if terminata:
        prezzo = f"\n<s>{euro(o['prezzo'])}</s>" if o.get("prezzo", -1) > 0 else ""
        return f"❌ <b>OFFERTA TERMINATA!</b>\n\n<s>{t}</s>{prezzo}"
    righe = []
    if o.get("errore"):
        righe.append("🚨 <b>POSSIBILE ERRORE DI PREZZO</b> — corri!")
    elif o.get("minimo"):
        righe.append("📉 <b>MINIMO DEGLI ULTIMI 90 GIORNI</b>")
    elif o.get("lampo"):
        righe.append("⚡ <b>OFFERTA LAMPO</b>")
    else:
        righe.append("🔥 <b>OFFERTA</b>")
    righe.append(f"\n<b>{t}</b>\n")
    link = html.escape(o["link"], quote=True)
    if o["fonte"] == "amazon":
        rif = f" invece di <s>{euro(o['prezzo_rif'])}</s>" if o.get("prezzo_rif", 0) > o["prezzo"] else ""
        righe.append(f"💶 <b>{euro(o['prezzo'])}</b>{rif}  <b>(-{o['sconto']}%)</b>")
        if o.get("voto"):
            rec = f" ({o['recensioni']:,} recensioni)".replace(",", ".") if o.get("recensioni") else ""
            righe.append(f"⭐ {str(o['voto']).replace('.', ',')}/5{rec}")
        righe.append(f'\n🛒 <a href="{link}"><b>Acquista ora su Amazon</b></a>')
        righe.append(f"\n{_hashtag(o)} #Amazon")
        righe.append("<i>Prezzo rilevato alle " + adesso_roma().strftime("%H:%M") + ", può cambiare. Link affiliato.</i>")
    else:
        if o.get("prezzo", -1) > 0:
            righe.append(f"💶 <b>{euro(o['prezzo'])}</b>")
        if o.get("descrizione"):
            righe.append(html.escape(o["descrizione"]))
        righe.append(f"\n🧦 {html.escape(config.PAMPLING_FRASE)}")
        righe.append(f'\n👕 <a href="{link}"><b>Vai su Pampling</b></a>\n\n#Pampling')
    return "\n".join(righe)


def pubblica_offerta(o):
    testo = testo_offerta(o)
    try:
        foto = grafica.crea(o)
    except Exception as e:
        print(f"[grafica] errore: {e}")
        foto = None
    if foto:
        r = _chiama("sendPhoto", {"chat_id": _chat(o), "caption": testo[:1024], "parse_mode": "HTML",
                                  "reply_markup": _bottone(o)}, file={"photo": ("offerta.jpg", foto, "image/jpeg")})
        if r:
            o["tg"] = {"id": r["message_id"], "foto": True, "grafica": True}
            return True
    r = _chiama("sendMessage", {"chat_id": _chat(o), "text": testo, "parse_mode": "HTML",
                                "reply_markup": _bottone(o), "disable_web_page_preview": True})
    if r:
        o["tg"] = {"id": r["message_id"], "foto": False}
        return True
    return False


def segna_terminata(o):
    tg = o.get("tg")
    if not tg:
        return
    testo = testo_offerta(o, terminata=True)
    vuoto = {"inline_keyboard": []}
    if tg.get("grafica"):
        try:
            foto = grafica.crea(o, terminata=True)
            media = {"type": "photo", "media": "attach://foto", "caption": testo, "parse_mode": "HTML"}
            if _chiama("editMessageMedia", {"chat_id": _chat(o), "message_id": tg["id"], "media": media,
                                            "reply_markup": vuoto},
                       file={"foto": ("terminata.jpg", foto, "image/jpeg")}):
                return
        except Exception as e:
            print(f"[grafica] terminata errore: {e}")
    if tg.get("foto"):
        _chiama("editMessageCaption", {"chat_id": _chat(o), "message_id": tg["id"], "caption": testo,
                                       "parse_mode": "HTML", "reply_markup": vuoto})
    else:
        _chiama("editMessageText", {"chat_id": _chat(o), "message_id": tg["id"], "text": testo,
                                    "parse_mode": "HTML", "disable_web_page_preview": True, "reply_markup": vuoto})


def promo_canale_generale(chat):
    testo = ("📡 <b>Non solo magia: offerte su tutto!</b>\n\n"
             "Ti piace Radar Magico? Allora non perderti <b>PrezziRadar</b>, il nostro canale con le migliori "
             "offerte Amazon su <b>tecnologia, casa, moda, giochi</b> e tanto altro 🛍️\n\n"
             "📉 Minimi storici ed errori di prezzo\n"
             "⏰ Prezzi controllati ogni ora\n"
             "🎄 Perfetto per i regali di Natale\n\n"
             f'👉 <a href="{config.TELEGRAM_LINK_PUBBLICO}"><b>Unisciti a PrezziRadar</b></a>')
    return _chiama("sendMessage", {"chat_id": chat, "text": testo, "parse_mode": "HTML",
                                   "disable_web_page_preview": True,
                                   "reply_markup": {"inline_keyboard": [[{"text": "📡 Iscriviti a PrezziRadar",
                                                                          "url": config.TELEGRAM_LINK_PUBBLICO}]]}})


def promemoria_pampling(offerte_pampling, chat=None):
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
    righe.append(f'\n👕 <a href="{html.escape(config.PAMPLING_SITO, quote=True)}"><b>Vai su Pampling</b></a>\n\n#Pampling #CodiceSconto')
    _chiama("sendMessage", {"chat_id": chat or CANALE, "text": "\n".join(righe), "parse_mode": "HTML",
                            "disable_web_page_preview": True,
                            "reply_markup": {"inline_keyboard": [[{"text": "👕 Vai su Pampling",
                                                                   "url": config.PAMPLING_SITO}]]}})
