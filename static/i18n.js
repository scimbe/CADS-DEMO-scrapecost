// scrapecost — DE/EN language switcher. Plain data-i18n attribute + innerHTML swap, no build step
// (matches this portfolio's static-page convention; see CADS-DEMO-govdata's static/i18n.js for the
// original pattern this borrows).
var I18N = {
de: {
  doc_title: "scrapecost — Zugangs-Demo",
  badge_html: 'Teil von <a href="https://bunsenbrenner.org" target="_blank" rel="noopener">bunsenbrenner.org</a> — Demo-Portfolio',
  pill_text: "Proof-of-Work gelöst — Pass-Token 15 Minuten gültig",
  h1: "Du bist durch das Gate",
  p1: "Das ist der eigentliche Inhalt der Demo — ganz normales HTML, genauso von einem Skript wie von einem Menschen lesbar, ab jetzt. Das ist Absicht: Das Gate, das du gerade gelöst hast, versucht nicht, einen Menschen von einem Skript zu unterscheiden. Das kann es auch nicht — nichts kann das zuverlässig, sobald eine Sitzung einen echten Browser-Handshake abschließt (siehe die Forschung unten, warum).",
  p2: "Was stattdessen passiert ist: Dein Browser hat echte CPU-Zyklen verbrannt, um eine partielle SHA-256-Kollision zu finden, bevor du hierher kamst. Ein einzelner Besuch dieser Art ist ein Rundungsfehler. Ein Skript, das die ganze Seite abgreifen will, zahlt diesen Preis auf jeder einzelnen Seite — und der Preis steigt umso schneller, je aggressiver neue Challenges angefordert werden, über denselben IP-basierten Rate-Limiter, den dieser Origin fährt. Das ist der gesamte, ehrliche Umfang: die Kosten von Massen-Scraping erhöhen, nicht das Lesen verhindern.",
  p3: 'Diese Seite trägt außerdem einen maschinenlesbaren Text-and-Data-Mining-Opt-out (<a href="/robots.txt">robots.txt</a>, die Header <code>Tdm-Reservation</code>/<code>X-Robots-Tag</code>, und <a href="/.well-known/tdmrep.json">tdmrep.json</a>) sowie eine pro Sitzung eingewobene Beweismarke direkt in dieser Seite — siehe <a href="/docs/WATERMARKING.md">wie und warum</a>.',
  reload_hint: "Seite neu laden (oder das <code>scrapecost_pass</code>-Cookie löschen), um das Gate erneut zu sehen.",
  research_link: "Warum das nicht behauptet (und nicht behaupten kann), KI vom Lesen deiner Inhalte abzuhalten",
  wait_h1: "Einen Moment",
  requesting: "Fordere eine Challenge an&hellip;",
  scope_note: 'Diese Seite führt eine echte Proof-of-Work-Prüfung im Browser durch, bevor der Inhalt unten angezeigt wird. Sie hindert kein Skript (oder eine KI) daran, diese Seite nach dem Lösen zu lesen — sie macht das nur bei automatisiertem Massen-Zugriff teuer in echter Rechenzeit. Siehe <a href="/docs/RESEARCH.md">den ehrlichen Umfang</a> dafür. Diese Seite trägt außerdem einen maschinenlesbaren <a href="/robots.txt">TDM-Opt-out</a> und eine sitzungsbasierte Inhalts-Wasserzeichnung — siehe <a href="/docs/WATERMARKING.md">den Wasserzeichen-Artikel</a>.',
  funding_lede: "<strong>Hilf mit, das Lab am Laufen zu halten.</strong> Bunsenbrenner ist frei nutzbar und läuft auf gespendeter Zeit und Serverkosten. Wenn es dir geholfen hat, etwas live zu bringen, hilft ein kleiner Beitrag, das fortzuführen.",
  funding_member: "Als Mitglied unterstützen →",
  funding_coffee: "Einen Kaffee spendieren →",
  funding_github: "GitHub — Feature-Wünsche, Code-Review, Issues →",
},
en: {
  doc_title: "scrapecost — access demo",
  badge_html: 'Part of <a href="https://bunsenbrenner.org" target="_blank" rel="noopener">bunsenbrenner.org</a> — demo portfolio',
  pill_text: "Proof-of-work solved — pass token valid for 15 minutes",
  h1: "You're through the gate",
  p1: "This is the demo's actual content — ordinary HTML, exactly as readable by a script as by a human, right now. That's deliberate: the gate you just solved doesn't try to tell a human apart from a script. It can't — nothing can, reliably, once a session completes a real browser handshake (see the research below for why).",
  p2: "What just happened instead: your browser burned real CPU cycles finding a partial SHA-256 collision before you got here. One visitor doing that once is a rounding error. A script trying to scrape this whole site pays that cost on every single page — and the cost keeps climbing the faster it requests new challenges, via the same IP-keyed rate limiter this origin runs. That's the entire, honest scope: raise the price of bulk scraping, not stop reading.",
  p3: 'This page also carries a machine-readable text-and-data-mining opt-out (<a href="/robots.txt">robots.txt</a>, <code>Tdm-Reservation</code>/<code>X-Robots-Tag</code> headers, and <a href="/.well-known/tdmrep.json">tdmrep.json</a>) and a per-session evidence marker woven into this very page — see <a href="/docs/WATERMARKING.md">how and why</a>.',
  reload_hint: "Reload this page (or clear the <code>scrapecost_pass</code> cookie) to see the gate again.",
  research_link: "Why this doesn't (and can't) claim to stop AI from reading your content",
  wait_h1: "One moment",
  requesting: "Requesting a challenge&hellip;",
  scope_note: 'This page runs a real proof-of-work check in your browser before showing the content below. It does not stop a script (or an LLM) from reading this page once solved — it makes doing that at bulk, automated scale cost real compute. See <a href="/docs/RESEARCH.md">the honest scope</a> for why. This site also carries a machine-readable <a href="/robots.txt">TDM opt-out</a> and per-session content watermarking — see <a href="/docs/WATERMARKING.md">the watermarking write-up</a>.',
  funding_lede: "<strong>Keep the lab running.</strong> Bunsenbrenner is free to use and runs on donated time and server costs. If it helped you get something live, a small contribution keeps it going.",
  funding_member: "Support as a member →",
  funding_coffee: "Buy me a coffee →",
  funding_github: "GitHub — feature requests, code review, issues →",
},
};

(function () {
  function detectLang() {
    var saved = null;
    try { saved = localStorage.getItem("scrapecost_lang"); } catch (e) {}
    if (saved === "de" || saved === "en") return saved;
    var nav = (navigator.language || "en").slice(0, 2).toLowerCase();
    return nav === "de" ? "de" : "en";
  }

  function apply(lang) {
    var dict = I18N[lang] || I18N.en;
    document.documentElement.lang = lang;
    window.I18N_CURRENT_LANG = lang;
    document.querySelectorAll("[data-i18n]").forEach(function (el) {
      var key = el.getAttribute("data-i18n");
      if (dict[key] !== undefined) el.innerHTML = dict[key];
    });
    if (dict.doc_title) document.title = dict.doc_title;
    var btn = document.getElementById("lang-toggle");
    if (btn) btn.textContent = lang === "de" ? "EN" : "DE";
    try { localStorage.setItem("scrapecost_lang", lang); } catch (e) {}
  }

  var current = detectLang();
  apply(current);

  document.addEventListener("DOMContentLoaded", function () {
    var btn = document.getElementById("lang-toggle");
    if (btn) {
      btn.addEventListener("click", function () {
        current = current === "de" ? "en" : "de";
        apply(current);
      });
    }
  });
})();
