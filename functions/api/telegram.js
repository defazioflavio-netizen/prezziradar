// Cloudflare Pages Function: /api/telegram
// Riceve i click sui pulsanti "Pubblica / Scarta" delle recensioni.
// Richiede: binding D1 "DB", variabili TELEGRAM_TOKEN, ADMIN_CHAT_ID, WEBHOOK_SECRET

export async function onRequestPost({ request, env }) {
  if (request.headers.get('X-Telegram-Bot-Api-Secret-Token') !== env.WEBHOOK_SECRET)
    return new Response('vietato', { status: 403 });
  const upd = await request.json();
  const cb = upd.callback_query;
  if (!cb || String(cb.from.id) !== String(env.ADMIN_CHAT_ID)) return new Response('ok');

  const [azione, id] = String(cb.data || '').split(':');
  const nuovo = azione === 'ok' ? 'ok' : 'scartata';
  await env.DB.prepare('UPDATE recensioni SET stato = ? WHERE id = ?').bind(nuovo, parseInt(id, 10)).run();

  const api = `https://api.telegram.org/bot${env.TELEGRAM_TOKEN}`;
  const post = (m, b) => fetch(`${api}/${m}`, { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(b) });
  await post('answerCallbackQuery', { callback_query_id: cb.id, text: nuovo === 'ok' ? 'Pubblicata!' : 'Scartata' });
  if (cb.message) {
    await post('editMessageText', {
      chat_id: cb.message.chat.id, message_id: cb.message.message_id,
      text: cb.message.text + (nuovo === 'ok' ? '\n\n✅ PUBBLICATA' : '\n\n❌ SCARTATA')
    });
  }
  return new Response('ok');
}
