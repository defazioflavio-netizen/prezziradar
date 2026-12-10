// PrezziRadar: filtri, copia codice, recensioni, PWA
(function () {
  // --- copia codice Pampling
  document.addEventListener('click', function (ev) {
    var b = ev.target.closest('[data-copia]');
    if (!b) return;
    var codice = b.getAttribute('data-copia');
    var fatto = function () { var t = b.textContent; b.textContent = 'Copiato ✓'; setTimeout(function () { b.textContent = t; }, 1500); };
    if (navigator.clipboard) navigator.clipboard.writeText(codice).then(fatto, fatto); else fatto();
  });

  // --- filtri
  var tipo = document.getElementById('f-tipo');
  if (tipo) {
    var dett = document.getElementById('f-dett'), ord = document.getElementById('f-ord'),
        top = document.getElementById('f-top'), conta = document.getElementById('f-n'),
        griglia = document.querySelector('.griglia'),
        carte = griglia ? Array.prototype.slice.call(griglia.children) : [];
    var aggiornaDettagli = function () {
      var visti = {}, opz = '<option value="">Tutti</option>';
      carte.forEach(function (c) {
        var d = c.dataset.dett;
        if (d && (!tipo.value || c.dataset.tipo === tipo.value) && !visti[d]) { visti[d] = 1; }
      });
      Object.keys(visti).sort().forEach(function (d) { opz += '<option>' + d.replace(/</g, '&lt;') + '</option>'; });
      dett.innerHTML = opz;
    };
    var applica = function () {
      var n = 0;
      carte.forEach(function (c) {
        var ok = (!tipo.value || c.dataset.tipo === tipo.value) && (!dett.value || c.dataset.dett === dett.value) &&
                 (!top.checked || c.dataset.top === '1');
        c.classList.toggle('nascosta', !ok);
        if (ok && !c.classList.contains('terminata')) n++;
      });
      var chiave = ord.value, ordinate = carte.slice().sort(function (a, b) {
        var fa = a.classList.contains('terminata'), fb = b.classList.contains('terminata');
        if (fa !== fb) return fa ? 1 : -1;
        if (chiave === 'sconto') return b.dataset.sconto - a.dataset.sconto;
        if (chiave === 'pa') return a.dataset.prezzo - b.dataset.prezzo;
        if (chiave === 'pd') return b.dataset.prezzo - a.dataset.prezzo;
        return a.dataset.t < b.dataset.t ? 1 : -1;
      });
      ordinate.forEach(function (c) { griglia.appendChild(c); });
      conta.textContent = n + ' offerte attive';
    };
    tipo.addEventListener('change', function () { aggiornaDettagli(); applica(); });
    [dett, ord, top].forEach(function (el) { el.addEventListener('change', applica); });
    aggiornaDettagli(); applica();
  }

  // --- recensioni
  var form = document.getElementById('form-rec');
  if (form) {
    var lista = document.getElementById('lista-rec'), media = document.getElementById('media'),
        esito = document.getElementById('esito');
    var esc = function (s) { var d = document.createElement('div'); d.textContent = s; return d.innerHTML; };
    var stelle = function (v) { return '★★★★★'.slice(0, v) + '☆☆☆☆☆'.slice(0, 5 - v); };
    fetch('/api/recensioni').then(function (r) { return r.json(); }).then(function (d) {
      if (!d.totale) { media.textContent = 'Ancora nessuna recensione: scrivi la prima!'; return; }
      media.innerHTML = '<b>' + d.media.toFixed(1).replace('.', ',') + '</b>/5 <span class="st" style="color:#f5b400">' +
        stelle(Math.round(d.media)) + '</span> · ' + d.totale + ' recensioni';
      lista.innerHTML = d.recensioni.map(function (r) {
        return '<div class="rec"><span class="st">' + stelle(r.voto) + '</span> <b>' + esc(r.nome) + '</b> <small>' +
          esc((r.creata || '').slice(0, 10).split('-').reverse().join('/')) + '</small><p>' + esc(r.testo) + '</p></div>';
      }).join('');
    }).catch(function () {});
    form.addEventListener('submit', function (ev) {
      ev.preventDefault();
      var f = new FormData(form), btn = form.querySelector('button');
      btn.disabled = true; esito.textContent = 'Invio in corso…';
      fetch('/api/recensioni', { method: 'POST', headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ voto: +f.get('voto'), nome: f.get('nome'), testo: f.get('testo'), sito_web: f.get('sito_web') }) })
        .then(function (r) { return r.json(); })
        .then(function (d) {
          esito.textContent = d.ok ? 'Grazie! La tua recensione sarà pubblicata dopo la verifica. 🙌' : (d.errore || 'Errore, riprova.');
          if (d.ok) form.reset(); else btn.disabled = false;
        })
        .catch(function () { esito.textContent = 'Errore di rete, riprova.'; btn.disabled = false; });
    });
  }

  // --- PWA (app installabile)
  if ('serviceWorker' in navigator) {
    window.addEventListener('load', function () { navigator.serviceWorker.register('/sw.js').catch(function () {}); });
  }
})();
