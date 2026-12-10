# PrezziRadar: guida all'installazione

Ogni ora GitHub esegue lo script, che:
1. cerca su Amazon (tramite Keepa) le offerte con almeno 4 stelle e almeno il 20% di sconto rispetto alla media dei 90 giorni, e segnala minimi storici e possibili errori di prezzo;
2. ricontrolla le offerte già pubblicate. Quelle finite diventano grigie con la scritta "Offerta terminata!" sul sito e su Telegram, e dopo 24 ore spariscono dal sito;
3. legge le offerte Pampling e alle 10:00 e alle 19:00 pubblica il promemoria del codice FLAVIODEE;
4. rigenera il sito e lo pubblica su Cloudflare.

---

## 1. Telegram (dal telefono)
1. Apri **@BotFather**, scrivi `/newbot`, scegli il nome (es. PrezziRadar) e uno username (es. `PrezziRadarBot`). Copia il **token**.
2. Crea un **canale** pubblico, ad esempio `@prezziradar`. Nella descrizione scrivi: *"In qualità di Affiliato Amazon ricevo un guadagno dagli acquisti idonei."*
3. Aggiungi il bot al canale come **amministratore**, con il permesso di pubblicare e modificare i messaggi.
4. Scrivi a **@userinfobot** per sapere il tuo **ID numerico**. Ti serve per approvare le recensioni.
5. Apri una chat con il tuo bot e premi **Avvia**, altrimenti non potrà scriverti.

## 2. GitHub
1. Crea un nuovo repository, ad esempio `prezziradar`.
2. **Dal PC o dal Mac**: scompatta lo zip e trascina **tutto il contenuto** nella pagina "Upload files", cartelle comprese.
   > La cartella `.github` è nascosta: sul Mac premi `Cmd+Shift+.` per vederla. Se non viene caricata, crea il file a mano: *Add file → Create new file*, come nome scrivi `.github/workflows/aggiorna.yml` e incolla dentro il contenuto.
3. Vai in **Settings → Secrets and variables → Actions → New repository secret** e crea:

| Nome | Valore |
|---|---|
| `KEEPA_KEY` | la chiave API di Keepa |
| `TELEGRAM_TOKEN` | il token di BotFather |
| `TELEGRAM_CANALE` | `@prezziradar` (l'username del canale) |
| `CLOUDFLARE_API_TOKEN` | vedi punto 3 |
| `CLOUDFLARE_ACCOUNT_ID` | vedi punto 3 |

## 3. Cloudflare (gratis)
1. Registrati su cloudflare.com.
2. L'**Account ID** lo trovi in *Workers & Pages*, nella colonna di destra.
3. Il **token API** si crea così: icona profilo → *My Profile → API Tokens → Create Token*, modello **"Edit Cloudflare Workers"**, poi *Continue → Create*.
4. Su GitHub, in **Actions → Aggiorna offerte → Run workflow**, lancia il primo giro. Il progetto `prezziradar` su Cloudflare viene creato da solo.
5. **Database delle recensioni**: Cloudflare → *Storage & Databases → D1 → Create* → nome `prezziradar`. Apri la **Console** del database, incolla il contenuto di `schema.sql` ed eseguilo.
6. Apri il progetto Pages `prezziradar` → *Settings*:
   - in **Bindings** aggiungi un *D1 database*: nome variabile `DB`, database `prezziradar`;
   - in **Variables and Secrets** aggiungi `TELEGRAM_TOKEN` (il token del bot), `ADMIN_CHAT_ID` (il tuo ID numerico) e `WEBHOOK_SECRET` (una parola segreta inventata, solo lettere e numeri).
7. Rilancia **Run workflow** su GitHub, così le impostazioni vengono applicate.
8. **Dominio**: su Cloudflare scegli *Add a domain* → `prezziradar.it` → piano Free. Cloudflare ti dà 2 *nameserver*: inseriscili nel pannello Aruba, in *Gestione DNS e nameserver*. Poi nel progetto Pages vai su *Custom domains* e aggiungi `prezziradar.it` e `www.prezziradar.it`.

## 4. Attivare l'approvazione delle recensioni
Apri questo indirizzo nel browser, una sola volta, dopo aver sostituito TOKEN e SEGRETO:
```
https://api.telegram.org/botTOKEN/setWebhook?url=https://prezziradar.it/api/telegram&secret_token=SEGRETO
```
Da quel momento ogni nuova recensione ti arriva in chat con i pulsanti ✅ Pubblica e ❌ Scarta.

## 5. Google
1. Vai su **search.google.com/search-console** e aggiungi la proprietà *Dominio* `prezziradar.it`. Per la verifica Google ti chiede un record TXT: aggiungilo in Cloudflare → DNS.
2. In *Sitemap* inserisci `sitemap.xml`.

---

## Uso quotidiano
- **Campagne Pampling** (es. "3 magliette a 15 €"): modifica `campagne_pampling.json` da GitHub, anche da iPhone. Esempio:
```json
[
  {
    "titolo": "3 magliette a 15 €",
    "descrizione": "Scegli 3 magliette della selezione a 5 € l'una",
    "prezzo": "15",
    "link": "https://www.pampling.com/",
    "immagine": "",
    "sezione": "abbigliamento",
    "dal": "2026-12-01",
    "al": "2026-12-07"
  }
]
```
- **Campagne Amazon** (Black Friday, Prime Day…), filtri, soglie e orari: si cambiano tutti in `config.py`.
- **Lanciare un aggiornamento subito**: *Actions → Aggiorna offerte → Run workflow*.
