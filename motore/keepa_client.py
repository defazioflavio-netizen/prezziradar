"""Client minimale per l'API di Keepa (https://keepa.com/#!discuss/t/keepa-api)."""
import json
import time
import requests

BASE = "https://api.keepa.com"

# Indici dei tipi di prezzo Keepa
AMAZON, NUOVO, LISTINO, LAMPO, VOTO, N_RECENSIONI, BUYBOX = 0, 1, 4, 8, 16, 17, 18


class Keepa:
    def __init__(self, chiave, dominio=8):
        self.chiave = chiave
        self.dominio = dominio
        self.token_rimasti = None

    def _get(self, percorso, parametri, tentativi=3):
        parametri = dict(parametri, key=self.chiave)
        for i in range(tentativi):
            r = requests.get(f"{BASE}/{percorso}", params=parametri, timeout=60)
            if r.status_code == 429:  # token finiti: aspetta la ricarica
                attesa = min(int(r.json().get("refillIn", 60000)) / 1000 + 2, 120)
                print(f"[keepa] token esauriti, attendo {attesa:.0f}s")
                time.sleep(attesa)
                continue
            r.raise_for_status()
            dati = r.json()
            self.token_rimasti = dati.get("tokensLeft", self.token_rimasti)
            return dati
        raise RuntimeError("Keepa: troppi tentativi falliti")

    def categorie_principali(self):
        """Ritorna {id: nome} delle categorie principali di amazon.it (costa 1 token)."""
        dati = self._get("category", {"domain": self.dominio, "category": 0, "parents": 0})
        return {str(k): v.get("name", "") for k, v in (dati.get("categories") or {}).items()}

    def offerte(self, selezione):
        """Endpoint 'deal': fino a 150 offerte per richiesta (5 token)."""
        dati = self._get("deal", {"selection": json.dumps(selezione, separators=(",", ":"))})
        return (dati.get("deals") or {}).get("dr") or []

    def prodotti(self, asins, stats=90):
        """Dettagli prodotti (1 token per ASIN), a blocchi di 100."""
        risultati = []
        for i in range(0, len(asins), 100):
            blocco = asins[i:i + 100]
            dati = self._get("product", {"domain": self.dominio, "asin": ",".join(blocco), "stats": stats})
            risultati.extend(dati.get("products") or [])
        return risultati


def nome_immagine_da_deal(deal):
    """Nei deal l'immagine è un array di codici carattere."""
    img = deal.get("image")
    if isinstance(img, list):
        try:
            return "".join(chr(c) for c in img)
        except (TypeError, ValueError):
            return ""
    return img or ""


def url_immagine(nome, lato=320):
    if not nome:
        return ""
    base = nome.split(",")[0]
    if "." in base:
        radice, est = base.rsplit(".", 1)
        return f"https://m.media-amazon.com/images/I/{radice}._SL{lato}_.{est}"
    return f"https://m.media-amazon.com/images/I/{base}"


def valore(arr, indice):
    try:
        v = arr[indice]
        return v if v is not None else -1
    except (IndexError, TypeError):
        return -1
