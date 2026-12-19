/* MEGA site: mobile menu, reference bar animation, enquiry forms */
(function () {
  var btn = document.querySelector('.menu-btn'), nav = document.getElementById('mainnav');
  if (btn && nav) {
    btn.addEventListener('click', function () {
      var open = nav.classList.toggle('open');
      btn.setAttribute('aria-expanded', String(open));
    });
    nav.addEventListener('click', function (e) {
      if (e.target.closest('a')) { nav.classList.remove('open'); btn.setAttribute('aria-expanded', 'false'); }
    });
  }

  var bars = document.getElementById('refbars');
  if (bars) {
    var done = function () { bars.classList.remove('pre'); };
    if ('IntersectionObserver' in window) {
      var io = new IntersectionObserver(function (es) {
        es.forEach(function (e) { if (e.isIntersecting) { done(); io.disconnect(); } });
      }, { threshold: 0.3 });
      io.observe(bars);
      setTimeout(done, 5000);
    } else { done(); }
  }

  // Lead forms: send the enquiry straight to sales@mega.tc (FormSubmit); email app as fallback
  var msgFail = 'Nous n\'avons pas pu envoyer le formulaire. Votre messagerie va s\'ouvrir avec ces informations ; cliquez sur envoyer. Vous pouvez aussi nous écrire :';
  var msgSending = 'Envoi de votre demande…';
  var msgOk = 'Merci. Votre demande a bien été envoyée. Notre équipe vous répondra rapidement.';
  var t0 = Date.now();
  document.querySelectorAll('form.lead').forEach(function (form) {
    // spam trap: a hidden field people never see; bots fill it in
    var hp = document.createElement('input');
    hp.type = 'text'; hp.name = '_honey'; hp.tabIndex = -1; hp.autocomplete = 'off';
    hp.setAttribute('aria-hidden', 'true');
    hp.style.cssText = 'position:absolute;width:1px;height:1px;padding:0;margin:-1px;border:0;overflow:hidden;clip:rect(0 0 0 0);clip-path:inset(50%);white-space:nowrap;opacity:0';
    form.appendChild(hp);
    form.addEventListener('submit', function (e) {
      e.preventDefault();
      if (!form.checkValidity()) { form.reportValidity(); return; }
      if (hp.value || Date.now() - t0 < 2500) {  // bot: filled the trap or submitted instantly
        form.reset(); var m0 = form.querySelector('.formmsg'); if (m0) m0.innerHTML = msgOk; return;
      }
      var data = {}, lines = ['Demande depuis le site de MEGA Engineering', ''];
      form.querySelectorAll('label').forEach(function (l) {
        var f = l.querySelector('input,select,textarea');
        if (!f) return;
        var name = (l.childNodes[0] && l.childNodes[0].textContent || '').trim();
        data[f.name || name] = (f.value || '').trim();
        lines.push(name + ': ' + (f.value || '').trim());
      });
      lines.push('', 'Page: ' + location.href);
      var subject = form.getAttribute('data-subject') || 'Demande depuis le site web';
      var href = 'mailto:sales@mega.tc?subject=' + encodeURIComponent(subject) + '&body=' + encodeURIComponent(lines.join('\n'));
      var msg = form.querySelector('.formmsg'), btn = form.querySelector('button[type="submit"]');
      var say = function (h) { if (msg) msg.innerHTML = h; };
      var fallback = function () {
        say(msgFail + ' <a href="' + href + '">sales@mega.tc</a>');
        window.location.href = href;
      };
      if (!window.fetch) { fallback(); return; }
      data._subject = 'MEGA website: ' + subject; data._template = 'table'; data._captcha = 'false'; data.page = location.href;
      if (data.email) data._replyto = data.email;
      if (btn) btn.disabled = true;
      say(msgSending);
      fetch('https://formsubmit.co/ajax/sales@mega.tc', {
        method: 'POST', headers: { 'Content-Type': 'application/json', 'Accept': 'application/json' }, body: JSON.stringify(data)
      }).then(function (r) { return r.json(); }).then(function (j) {
        if (j && (j.success === true || j.success === 'true')) { form.reset(); say(msgOk); }
        else fallback();
      }).catch(fallback).then(function () { if (btn) btn.disabled = false; });
    });
  });
})();
