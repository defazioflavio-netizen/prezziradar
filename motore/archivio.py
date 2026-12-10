"""Archivio delle offerte: dati/stato.json (viene salvato su GitHub a ogni giro)."""
import json
import os
from datetime import datetime, timedelta, timezone
from zoneinfo import ZoneInfo

ROMA = ZoneInfo("Europe/Rome")
FILE = os.path.join(os.path.dirname(os.path.dirname(__file__)), "dati", "stato.json")


def adesso():
    return datetime.now(timezone.utc)


def adesso_roma():
    return datetime.now(ROMA)


def iso(dt):
    return dt.astimezone(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def da_iso(s):
    return datetime.strptime(s, "%Y-%m-%dT%H:%M:%SZ").replace(tzinfo=timezone.utc)


def carica():
    if os.path.exists(FILE):
        with open(FILE, encoding="utf-8") as f:
            stato = json.load(f)
    else:
        stato = {}
    stato.setdefault("offerte", {})          # id -> offerta
    stato.setdefault("visti", {})            # asin -> ultima volta controllato (scartati)
    stato.setdefault("categorie_root", {})   # id -> nome
    stato.setdefault("post_pampling", [])    # slot già pubblicati "AAAA-MM-GG-HH"
    return stato


def salva(stato):
    os.makedirs(os.path.dirname(FILE), exist_ok=True)
    tmp = FILE + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(stato, f, ensure_ascii=False, indent=1, sort_keys=True)
    os.replace(tmp, FILE)


def termina(offerta):
    if offerta.get("stato") != "terminata":
        offerta["stato"] = "terminata"
        offerta["terminata_il"] = iso(adesso())
        return True
    return False


def pulisci(stato, ore_terminata):
    """Elimina offerte terminate da più di N ore e i 'visti' vecchi."""
    limite = adesso() - timedelta(hours=ore_terminata)
    for k in list(stato["offerte"]):
        o = stato["offerte"][k]
        if o.get("stato") == "terminata" and da_iso(o["terminata_il"]) < limite:
            del stato["offerte"][k]
    limite_visti = adesso() - timedelta(hours=12)
    stato["visti"] = {a: t for a, t in stato["visti"].items() if da_iso(t) > limite_visti}
    stato["post_pampling"] = stato["post_pampling"][-20:]
