"""Giro completo: cerca offerte, controlla quelle vecchie, pubblica su Telegram, rigenera il sito.
Viene lanciato ogni ora da GitHub Actions (.github/workflows/aggiorna.yml)."""
import math
import os
import sys

import config
from . import amazon, archivio, pampling, sito, telegram
from .keepa_client import Keepa


def main():
    azione = os.environ.get("AZIONE", "")
    if azione == "foto":
        base = os.environ.get("CARD_IDS", "").strip()
        with open(base + ".txt", encoding="utf-8") as f:
            testo = f.read().strip()
        with open(base + ".jpg", "rb") as f:
            foto = f.read()
        r = telegram._chiama("sendPhoto", {"chat_id": config.HP_CANALE, "caption": testo[:1024], "parse_mode": "HTML",
                                           "reply_markup": {"inline_keyboard": [[{"text": "👕 Vai su Pampling",
                                                                                  "url": config.PAMPLING_SITO}]]}},
                             file={"photo": ("promo.jpg", foto, "image/jpeg")})
        print("[main] foto promo pubblicata" if r else "[main] foto promo NON pubblicata")
        return
    if azione == "promo_hp":
        telegram.promo_canale_generale(config.HP_CANALE)
        print("[main] promo PrezziRadar pubblicata su", config.HP_CANALE)
        return
    stato = archivio.carica()
    if azione == "card":
        from . import grafica
        os.makedirs("storie", exist_ok=True)
        for i in filter(None, os.environ.get("CARD_IDS", "").split(",")):
            o = stato["offerte"].get(i.strip())
            if o:
                with open(f"storie/{i.strip()}.jpg", "wb") as f:
                    f.write(grafica.crea(o, terminata=o["stato"] == "terminata"))
                print("[main] card creata", i)
        return
    ora_roma = archivio.adesso_roma()
    in_orario = config.TELEGRAM_ORA_INIZIO <= ora_roma.hour < config.TELEGRAM_ORA_FINE
    tg = telegram.attivo()
    if not tg:
        print("[main] Telegram non configurato: salto la pubblicazione")

    # 1) Amazon via Keepa
    chiave = os.environ.get("KEEPA_KEY", "")
    if chiave:
        keepa = Keepa(chiave, config.KEEPA_DOMINIO)
        for o in amazon.verifica_attive(keepa, stato):
            if tg:
                telegram.segna_terminata(o)
        nuovi = amazon.cerca_nuove(keepa, stato)
        aggiunte = amazon.arricchisci_e_salva(keepa, stato, nuovi)
        print(f"[keepa] token rimasti: {keepa.token_rimasti}")
        if tg and in_orario:
            # prima gli errori di prezzo e i minimi, poi lo sconto più alto
            # punteggio: sconto pesato sulla popolarità (n. recensioni)
            aggiunte.sort(key=lambda o: (o["errore"], o["sconto"] * math.log10(10 + (o.get("recensioni") or 0))
                                         + (15 if o["minimo"] else 0)), reverse=True)
            for o in aggiunte[:config.TELEGRAM_MAX_PER_ORA]:
                telegram.pubblica_offerta(o)
        # Canale Harry Potter
        if config.HP_ATTIVO and config.HP_CANALE:
            nuovi_hp = amazon.cerca_nuove(keepa, stato, canale="hp")
            aggiunte_hp = amazon.arricchisci_e_salva(keepa, stato, nuovi_hp, canale="hp")
            if tg and in_orario:
                # pubblica le migliori offerte HP attive non ancora uscite sul canale
                coda = [o for o in stato["offerte"].values()
                        if o.get("canale") == "hp" and o["stato"] == "attiva" and not o.get("tg")
                        and not o.get("scartata")]
                coda.sort(key=lambda o: o["sconto"] * math.log10(10 + (o.get("recensioni") or 0)), reverse=True)
                for o in coda[:config.HP_MAX_PER_ORA]:
                    if not telegram.pubblica_offerta(o):
                        break
    else:
        print("[main] KEEPA_KEY mancante: salto Amazon")

    # 2) Pampling
    nuove_p, terminate_p = pampling.aggiorna(stato)
    if tg:
        for o in terminate_p:
            telegram.segna_terminata(o)
        if in_orario:
            for o in [o for o in nuove_p if o.get("dettaglio") == "Campagna"]:
                telegram.pubblica_offerta(o)
        slot = ora_roma.strftime("%Y-%m-%d-") + str(ora_roma.hour)
        if ora_roma.hour in config.PAMPLING_ORE_POST and slot not in stato["post_pampling"]:
            attive_p = [o for o in stato["offerte"].values() if o["fonte"] == "pampling" and o["stato"] == "attiva"]
            telegram.promemoria_pampling(attive_p)
            stato["post_pampling"].append(slot)

    # 2b) Post fissi del canale HP (promemoria Pampling e pubblicità del canale generale)
    if tg and config.HP_ATTIVO and config.HP_CANALE:
        slot_hp = "hp-" + ora_roma.strftime("%Y-%m-%d-") + str(ora_roma.hour)
        if slot_hp not in stato["post_pampling"]:
            if ora_roma.hour in config.HP_ORE_PAMPLING:
                telegram.promemoria_pampling([], chat=config.HP_CANALE)
                stato["post_pampling"].append(slot_hp)
            elif config.HP_PROMO_GENERALE.get(ora_roma.weekday()) == ora_roma.hour:
                telegram.promo_canale_generale(config.HP_CANALE)
                stato["post_pampling"].append(slot_hp)

    # 3) Pulizia, sito, salvataggio
    archivio.pulisci(stato, config.ORE_OFFERTA_TERMINATA)
    if os.environ.get("GENERA_SITO") == "1":   # il sito lo attiveremo più avanti
        sito.genera(stato)
    archivio.salva(stato)
    return 0


if __name__ == "__main__":
    sys.exit(main())
