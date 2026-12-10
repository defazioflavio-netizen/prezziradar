"""
CONFIGURAZIONE DI PREZZIRADAR
Qui puoi cambiare tutto senza toccare il resto del codice.
Le chiavi segrete (Keepa, Telegram, Cloudflare) NON vanno qui:
si mettono nei "Secrets" di GitHub.
"""

# --- Sito -------------------------------------------------------------------
NOME_SITO = "PrezziRadar"
DOMINIO = "https://prezziradar.it"
DESCRIZIONE_SITO = ("Le migliori offerte Amazon del giorno, minimi storici ed errori di prezzo "
                    "scovati in automatico ogni ora. Tech, casa, moda, cura della persona e molto altro.")
TELEGRAM_LINK_PUBBLICO = "https://t.me/prezziradarita"   # link del canale Telegram

# --- Amazon -----------------------------------------------------------------
AMAZON_TAG = "gamin066-21"
KEEPA_DOMINIO = 8                 # 8 = amazon.it

# Filtri qualità offerte
VOTO_MINIMO = 4.0                 # stelle minime
RECENSIONI_MINIME = 100           # numero minimo di recensioni
RECENSIONI_ERRORE = 300           # recensioni minime per segnalare un "errore di prezzo"
# categorie Amazon da ignorare (libri, digitale, ricambi industriali...)
CATEGORIE_ESCLUSE = ("libri", "kindle", "cd e vinili", "film e tv", "musica digitale", "skill alexa",
                     "prime video", "app e giochi", "buoni regalo", "software", "commercio, industria",
                     "altro", "handmade")
SCONTO_MINIMO = 20                # % minima rispetto alla media degli ultimi 90 giorni
PREZZO_MIN_EURO = 5
PREZZO_MAX_EURO = 3000
SOGLIA_ERRORE_PREZZO = 60         # % di sconto oltre la quale segnaliamo "possibile errore di prezzo"
TOLLERANZA_PREZZO = 0.03          # se il prezzo sale oltre il +3% l'offerta è "terminata"

# Telegram
TELEGRAM_MAX_PER_ORA = 4          # quante offerte Amazon pubblicare al massimo ogni ora
TELEGRAM_ORA_INIZIO = 8           # non pubblica di notte
TELEGRAM_ORA_FINE = 23
PAMPLING_ORE_POST = [10, 19]      # orari (Italia) del promemoria codice Pampling

# --- Canale Harry Potter (Radar Magico) -------------------------------------
HP_CANALE = "@radarmagico"         # link pubblico del canale HP
HP_ATTIVO = True
HP_RICERCHE = ["harry potter", "hogwarts", "grifondoro", "serpeverde", "corvonero", "tassorosso"]
HP_SCONTO_MINIMO = 15
HP_RECENSIONI_MINIME = 10
HP_MAX_PER_ORA = 2
HP_ORE_PAMPLING = [18]            # promemoria FLAVIODEE sul canale HP
HP_PROMO_GENERALE = {0: 12, 3: 12, 5: 12}   # giorno settimana (0=lun) : ora -> pubblicità @prezziradarita

ORE_OFFERTA_TERMINATA = 24        # quanto resta visibile (oscurata) un'offerta finita
MAX_OFFERTE_PER_SEZIONE = 200

# --- Pampling ---------------------------------------------------------------
PAMPLING_CODICE = "FLAVIODEE"
PAMPLING_SITO = "https://www.pampling.com/"   # il guadagno arriva dal codice FLAVIODEE
PAMPLING_FRASE = "Usa il codice sconto FLAVIODEE e ricevi un paio di calzini in omaggio con ogni ordine!"
# Pagine Pampling da leggere per trovare prodotti e offerte (puoi aggiungerne)
PAMPLING_PAGINE = [
    "https://www.pampling.com/",
]

# --- Sezioni del sito -------------------------------------------------------
# chiave: (titolo, emoji, parole che identificano la categoria principale di Amazon)
SEZIONI = {
    "tech":            ("Tech & Informatica", "💻", ["elettronica", "informatica", "videogiochi", "software", "cellulari"]),
    "casa":            ("Casa & Cucina", "🏠", ["casa", "cucina", "elettrodomestici", "illuminazione"]),
    "cura-persona":    ("Cura della persona & Bellezza", "🧴", ["bellezza", "cura della persona", "salute"]),
    "abbigliamento":   ("Abbigliamento & Scarpe", "👕", ["moda", "abbigliamento", "scarpe", "gioielli", "orologi"]),
    "sport":           ("Sport & Tempo libero", "⚽", ["sport"]),
    "giochi-bambini":  ("Giochi & Bambini", "🧸", ["giochi", "giocattoli", "prima infanzia"]),
    "fai-da-te":       ("Fai da te & Giardino", "🛠️", ["fai da te", "giardino"]),
    "auto-moto":       ("Auto & Moto", "🚗", ["auto e moto", "auto", "moto"]),
    "animali":         ("Animali", "🐾", ["animali"]),
    "oggettistica":    ("Oggettistica & Regali", "🎁", ["cancelleria", "libri", "musica", "film", "strumenti",
                                                       "handmade", "regalo"]),
}
SEZIONE_DEFAULT = "oggettistica"

# --- Campagne (Black Friday, Natale, Prime Day...) --------------------------
# Le offerte trovate durante queste date finiscono anche nella pagina "Campagne in corso".
CAMPAGNE = [
    {"nome": "Black Friday & Cyber Monday", "dal": "2026-11-20", "al": "2026-12-01"},
    {"nome": "Offerte di Natale",           "dal": "2026-12-02", "al": "2026-12-24"},
    {"nome": "Saldi invernali",             "dal": "2027-01-03", "al": "2027-02-28"},
]
