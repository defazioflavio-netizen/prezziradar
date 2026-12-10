"""Crea l'immagine di anteprima dell'offerta (stile PrezziRadar) da allegare al post Telegram."""
import io
import os

import requests
from PIL import Image, ImageDraw, ImageFilter, ImageFont, ImageOps

RIS = os.path.join(os.path.dirname(os.path.dirname(__file__)), "risorse")
W, H = 1280, 960
ARANCIO = (255, 122, 0)
ARANCIO2 = (255, 170, 40)
SFONDO = (12, 13, 18)
GRIGIO = (150, 154, 165)
UA = {"User-Agent": "Mozilla/5.0"}


def _f(peso, size):
    return ImageFont.truetype(os.path.join(RIS, f"Poppins-{peso}.ttf"), size)


def euro(cent):
    return f"{cent / 100:,.2f} €".replace(",", "X").replace(".", ",").replace("X", ".")


def _a_capo(draw, testo, font, larg, righe_max):
    parole, righe, cur = testo.split(), [], ""
    for p in parole:
        prova = (cur + " " + p).strip()
        if draw.textlength(prova, font=font) <= larg:
            cur = prova
        else:
            righe.append(cur)
            cur = p
            if len(righe) == righe_max:
                break
    if len(righe) < righe_max and cur:
        righe.append(cur)
    righe = righe[:righe_max]
    if len(" ".join(righe)) < len(testo.strip()):
        ultima = righe[-1]
        while ultima and draw.textlength(ultima + "…", font=font) > larg:
            ultima = ultima[:-1]
        righe[-1] = ultima.rstrip(" ,|-") + "…"
    return righe


TEMI = {
    "gen": {"sfondo": (12, 13, 18), "alone": (120, 50, 0), "anelli": (48, 30, 18), "accento": (255, 122, 0),
            "accento2": (255, 170, 40), "logo": "logo.png", "marchio": "PrezziRadar"},
    "hp": {"sfondo": (20, 11, 46), "alone": (90, 50, 150), "anelli": (70, 52, 40), "accento": (200, 150, 50),
           "accento2": (255, 216, 119), "logo": "logo_hp.png", "marchio": "Radar Magico"},
}


def _sfondo(t):
    SFONDO = t["sfondo"]
    img = Image.new("RGB", (W, H), SFONDO)
    d = ImageDraw.Draw(img)
    # alone arancio + anelli radar a destra
    alone = Image.new("L", (W, H), 0)
    ImageDraw.Draw(alone).ellipse((640, 120, 1400, 880), fill=70)
    alone = alone.filter(ImageFilter.GaussianBlur(160))
    img.paste(Image.new("RGB", (W, H), t["alone"]), (0, 0), alone)
    cx, cy = 1000, 500
    for r in range(110, 760, 110):
        d.ellipse((cx - r, cy - r, cx + r, cy + r), outline=t["anelli"], width=2)
    return img


def _prodotto(url):
    import re
    url = re.sub(r"\._SL\d+_\.", "._SL800_.", url)
    try:
        r = requests.get(url, headers=UA, timeout=20)
        r.raise_for_status()
        return Image.open(io.BytesIO(r.content)).convert("RGBA")
    except Exception as e:
        print(f"[grafica] immagine non scaricata: {e}")
        return None


def crea(o, foto=None, terminata=False):
    """Ritorna i byte JPG dell'anteprima. `foto` = PIL.Image già pronta (per i test)."""
    t = TEMI.get(o.get("canale"), TEMI["gen"])
    ARANCIO, ARANCIO2, SFONDO = t["accento"], t["accento2"], t["sfondo"]
    img = _sfondo(t)
    d = ImageDraw.Draw(img)

    # carta bianca col prodotto
    cx0, cy0, cx1, cy1 = 50, 50, 610, 910
    ombra = Image.new("L", (W, H), 0)
    ImageDraw.Draw(ombra).rounded_rectangle((cx0, cy0 + 14, cx1, cy1 + 14), 44, fill=150)
    img.paste((0, 0, 0), (0, 0), ombra.filter(ImageFilter.GaussianBlur(24)))
    d.rounded_rectangle((cx0, cy0, cx1, cy1), 44, fill=(255, 255, 255))
    if foto is None and o.get("immagine"):
        foto = _prodotto(o["immagine"])
    if foto is not None:
        foto = ImageOps.contain(foto, (cx1 - cx0 - 80, cy1 - cy0 - 150), Image.LANCZOS)
        px = cx0 + (cx1 - cx0 - foto.width) // 2
        py = cy0 + 40 + (cy1 - cy0 - 150 - foto.height) // 2
        img.paste(foto, (px, py), foto)
    fa = _f("Bold", 30)
    sito = "amazon.it" if o.get("fonte") == "amazon" else "pampling.com"
    d.text(((cx0 + cx1) // 2, cy1 - 52), sito, font=fa, fill=(35, 35, 40), anchor="mm")

    x0, x1 = 660, 1230
    # etichetta in alto
    if o.get("errore"):
        etich, col = "ERRORE DI PREZZO", (230, 40, 50)
    elif o.get("minimo"):
        etich, col = "MINIMO 90 GIORNI", ARANCIO
    elif o.get("lampo"):
        etich, col = "OFFERTA LAMPO", ARANCIO
    else:
        etich, col = "OFFERTA", ARANCIO
    fe = _f("Bold", 30)
    lw = d.textlength(etich, font=fe) + 56
    d.rounded_rectangle((x0, 70, x0 + lw, 126), 28, fill=col)
    d.text((x0 + 28, 98), etich, font=fe, fill=(255, 255, 255), anchor="lm")

    # titolo breve
    ft = _f("Bold", 40)
    titolo = o.get("titolo", "").split("|")[0].strip()
    y = 160
    for riga in _a_capo(d, titolo, ft, x1 - x0, 3):
        d.text((x0, y), riga, font=ft, fill=(235, 236, 240))
        y += 56

    # sconto
    sconto = o.get("sconto")
    if sconto:
        fs = _f("Bold", 150)
        d.text((x0 - 6, 520), f"-{sconto}%", font=fs, fill=ARANCIO2, anchor="ls")

    # prezzo in riquadro bianco
    fp = _f("Bold", 104)
    prezzo = euro(o["prezzo"]) if o.get("prezzo", -1) > 0 else ""
    if prezzo:
        pw = d.textlength(prezzo, font=fp)
        d.rounded_rectangle((x0, 560, x0 + pw + 70, 710), 30, fill=(255, 255, 255))
        d.text((x0 + 35, 637), prezzo, font=fp, fill=SFONDO, anchor="lm")
    rif = o.get("prezzo_rif")
    if rif and rif > o.get("prezzo", 0):
        fr = _f("Medium", 44)
        txt = euro(rif)
        d.text((x0 + 6, 742), "invece di ", font=_f("Regular", 34), fill=GRIGIO, anchor="lt")
        lx = x0 + 6 + d.textlength("invece di ", font=_f("Regular", 34))
        d.text((lx, 734), txt, font=fr, fill=GRIGIO, anchor="lt")
        tw = d.textlength(txt, font=fr)
        d.line((lx, 763, lx + tw, 763), fill=GRIGIO, width=4)

    # voto
    if o.get("voto"):
        fv = _f("Medium", 32)
        rec = f"  ·  {o['recensioni']:,} recensioni".replace(",", ".") if o.get("recensioni") else ""
        stelle = "★" * round(o["voto"])
        fst = ImageFont.truetype(os.path.join(RIS, "DejaVuSans.ttf"), 34) if os.path.exists(os.path.join(RIS, "DejaVuSans.ttf")) else fv
        d.text((x0 + 4, 830), stelle, font=fst, fill=ARANCIO2, anchor="lm")
        sx = x0 + 4 + d.textlength(stelle, font=fst) + 14
        d.text((sx, 832), f"{str(o['voto']).replace('.', ',')}{rec}", font=fv, fill=(210, 212, 220), anchor="lm")

    # logo + marchio
    logo = Image.open(os.path.join(RIS, t["logo"])).resize((76, 76), Image.LANCZOS)
    img.paste(logo, (x1 - 76, 860), logo)
    d.text((x1 - 92, 898), t["marchio"], font=_f("Bold", 34), fill=(255, 255, 255), anchor="rm")

    if terminata:
        img = ImageOps.grayscale(img).convert("RGB")
        img = Image.blend(img, Image.new("RGB", (W, H), (0, 0, 0)), 0.45)
        s = Image.new("RGBA", (1100, 200), (0, 0, 0, 0))
        sd = ImageDraw.Draw(s)
        sd.rounded_rectangle((10, 10, 1090, 190), 30, outline=(230, 40, 50), width=12, fill=(20, 20, 20, 200))
        sd.text((550, 100), "OFFERTA TERMINATA", font=_f("Bold", 96), fill=(240, 60, 70), anchor="mm")
        s = s.rotate(8, expand=True, resample=Image.BICUBIC)
        img.paste(s, ((W - s.width) // 2, (H - s.height) // 2), s)

    out = io.BytesIO()
    img.save(out, "JPEG", quality=90)
    return out.getvalue()
