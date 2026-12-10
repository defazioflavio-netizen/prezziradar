// Cloudflare Pages Function: /api/recensioni
// GET  -> recensioni approvate + media
// POST -> nuova recensione (in attesa), notifica su Telegram con pulsanti Approva/Scarta
// Richiede: binding D1 "DB", variabili TELEGRAM_TOKEN e ADMIN_CHAT_ID

const json = (dati, stato = 200, extra = {}) =>
  new Response(JSON.stringify(dati), { status: stato, headers: { 'Content-Type': 'application/json; charset=utf-8', ...extra } });

export async function onRequestGet({ env }) {
  const { results } = await env.DB.prepare(
    "SELECT nome, voto, testo, creata FROM recensioni WHERE stato = 'ok' ORDER BY creata DESC LIMIT 100").all();
  const tot = await env.DB.prepare(
    "SELECT COUNT(*) AS n, AVG(voto) AS media FROM recensioni WHERE stato = 'ok'").first();
  return json({ totale: tot.n || 0, media: tot.media || 0, recensioni: results },
    200, { 'Cache-Control': 'public, max-age=120' });
}

async function hashIp(ip) {
  const buf = await crypto.subtle.digest('SHA-256', new TextEncoder().encode('pr-sale-' + ip));
  return [...new Uint8Array(buf)].slice(0, 8).map(b => b.toString(16).padStart(2, '0')).join('');
}

export async function onRequestPost({ request, env }) {
  let d;
  try { d = await request.json(); } catch { return json({ ok: false, errore: 'Richiesta non valida' }, 400); }
  if (d.sito_web) return json({ ok: true }); // trappola anti-bot
  const nome = String(d.nome || '').trim().slice(0, 40);
  const testo = String(d.testo || '').trim().slice(0, 600);
  const voto = parseInt(d.voto, 10);
  if (!nome || testo.length < 5 || !(voto >= 1 && voto <= 5))
    return json({ ok: false, errore: 'Compila nome, voto e recensione (almeno 5 caratteri).' }, 400);

  const ip = await hashIp(request.headers.get('CF-Connecting-IP') || '');
  const recenti = await env.DB.prepare(
    "SELECT COUNT(*) AS n FROM recensioni WHERE ip_hash = ? AND creata > datetime('now', '-1 day')").bind(ip).first();
  if (recenti.n >= 2) return json({ ok: false, errore: 'Hai già inviato una recensione oggi, grazie!' }, 429);

  const r = await env.DB.prepare(
    "INSERT INTO recensioni (nome, voto, testo, ip_hash) VALUES (?, ?, ?, ?) RETURNING id").bind(nome, voto, testo, ip).first();

  if (env.TELEGRAM_TOKEN && env.ADMIN_CHAT_ID) {
    const esc = s => s.replace(/[<>&]/g, c => ({ '<': '&lt;', '>': '&gt;', '&': '&amp;' }[c]));
    await fetch(`https://api.telegram.org/bot${env.TELEGRAM_TOKEN}/sendMessage`, {
      method: 'POST', headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({
        chat_id: env.ADMIN_CHAT_ID, parse_mode: 'HTML',
        text: `📝 <b>Nuova recensione</b>\n${'★'.repeat(voto)}${'☆'.repeat(5 - voto)} — <b>${esc(nome)}</b>\n\n${esc(testo)}`,
        reply_markup: { inline_keyboard: [[
          { text: '✅ Pubblica', callback_data: `ok:${r.id}` },
          { text: '❌ Scarta', callback_data: `no:${r.id}` }]] }
      })
    });
  }
  return json({ ok: true });
}
