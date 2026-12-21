"""One button that saves several files at once, each as its own file (no zip).

    download_all([("CE1.docx", b"...", "application/vnd..."), ...], "Download all 3 Word files", key="dl_all")

The button lives in a small iframe (same origin, downloads allowed). On click, JS builds one Blob per file and clicks
a hidden <a download> for each, 350 ms apart. build_html() is pure so it can be tested without a browser.
"""
import base64
import hashlib
import html
import json
import re

import streamlit as st

_BAD_NAME = re.compile(r"[^A-Za-z0-9._ -]")
_BAD_KEY = re.compile(r"[^A-Za-z0-9_-]")
_BAD_MIME = re.compile(r"[^A-Za-z0-9.+/-]")

_CSS = """
@font-face{font-family:'Albert Sans';src:url('/app/static/fonts/albert-sans-latin.woff2') format('woff2');font-weight:100 900;font-display:swap}
html,body{margin:0;padding:0;background:transparent;overflow:hidden}
body{display:flex;justify-content:flex-end;align-items:center;box-sizing:border-box;height:100vh;font-family:'Albert Sans',system-ui,-apple-system,'Segoe UI',sans-serif}
button{display:inline-flex;align-items:center;justify-content:center;gap:8px;box-sizing:border-box;height:36px;padding:0 14px;
border:1px solid #D5D9E1;border-radius:8px;background:#fff;color:#1B1F2A;font:550 14px/1 'Albert Sans',system-ui,sans-serif;
box-shadow:0 1px 1px rgba(16,24,40,.04);cursor:pointer;white-space:nowrap}
button:hover{background:#F6F7F9;border-color:#B8BFCC}
button:focus-visible{outline:none;border-color:#1F4B7A;box-shadow:inset 0 0 0 1px #1F4B7A}
svg{width:16px;height:16px;flex:none}
"""

_ICON_DOWNLOAD = ('<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" '
                  'stroke-linejoin="round" aria-hidden="true"><path d="M12 15V3"/>'
                  '<path d="M21 15v4a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2v-4"/><path d="m7 10 5 5 5-5"/></svg>')
_ICON_CHECK = ('<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" '
               'stroke-linejoin="round" aria-hidden="true"><path d="M20 6 9 17l-5-5"/></svg>')

_JS = """
(function () {
  var FILES = %(files)s, LABEL = %(label)s, LOG_KEY = %(log_key)s, SK = 'bulk-saved-' + %(sid)s;
  var ICON_DL = %(icon_dl)s, ICON_OK = %(icon_ok)s, SHOW_MS = 3000;
  var btn = document.getElementById('b'), ico = document.getElementById('i'), txt = document.getElementById('t');
  var busy = false;
  function store(op, key, val) {
    try { return op === 'set' ? sessionStorage.setItem(key, val) : op === 'del' ? sessionStorage.removeItem(key) : sessionStorage.getItem(key); }
    catch (e) { return null; }
  }
  function blobOf(f) {
    var bin = atob(f.d), u8 = new Uint8Array(bin.length);
    for (var k = 0; k < bin.length; k++) u8[k] = bin.charCodeAt(k);
    return new Blob([u8], {type: f.m});
  }
  function save(f, urls) {
    var url = URL.createObjectURL(blobOf(f));
    urls.push(url);
    var a = document.createElement('a');
    a.href = url; a.download = f.n; a.style.display = 'none';
    document.body.appendChild(a); a.click(); document.body.removeChild(a);
  }
  function showSaved(ms) {
    busy = true;
    ico.innerHTML = ICON_OK;
    txt.textContent = 'Saved ' + FILES.length + (FILES.length === 1 ? ' file' : ' files');
    setTimeout(function () { ico.innerHTML = ICON_DL; txt.textContent = LABEL; busy = false; }, ms);
  }
  function done(urls) {
    store('set', SK, String(Date.now()));
    store(document.activeElement === btn ? 'set' : 'del', SK + 'f', '1');
    showSaved(SHOW_MS);
    setTimeout(function () { for (var k = 0; k < urls.length; k++) URL.revokeObjectURL(urls[k]); }, 5000);
    try {
      if (LOG_KEY) {
        var hidden = window.parent.document.querySelector('.st-key-' + LOG_KEY + ' button');
        if (hidden) hidden.click();
      }
    } catch (e) {}
  }
  btn.addEventListener('click', function () {
    if (busy) return;
    busy = true;
    var urls = [], i = 0;
    (function next() {
      if (i >= FILES.length) { done(urls); return; }
      try { save(FILES[i], urls); } catch (e) {}
      i++;
      setTimeout(next, 350);
    })();
  });
  // Streamlit reloads this iframe on the rerun the log click causes: pick the "Saved" state and focus back up.
  var t = parseInt(store('get', SK) || '0', 10), left = SHOW_MS - (Date.now() - t);
  if (t && left > 0) {
    showSaved(left);
    if (store('get', SK + 'f')) btn.focus();
  }
})();
"""


def _js(value) -> str:
    """JSON that is safe inside a <script> tag and pure ASCII."""
    return json.dumps(value).replace("<", "\\u003c").replace(">", "\\u003e").replace("&", "\\u0026")


def _clean_name(name: str) -> str:
    cleaned = _BAD_NAME.sub("_", str(name)).strip(" .")
    return cleaned or "file"


def build_html(files, label, log_key=None) -> str:
    """Iframe HTML for the button. Empty list -> "". Output is pure ASCII."""
    files = list(files)
    if not files:
        return ""
    entries = [{"n": _clean_name(name), "d": base64.b64encode(data).decode("ascii"),
                "m": _BAD_MIME.sub("", str(mime or "")) or "application/octet-stream"} for name, data, mime in files]
    key = _BAD_KEY.sub("", str(log_key)) if log_key else ""
    sid = hashlib.sha1(("|".join(e["n"] for e in entries) + "|" + str(label)).encode()).hexdigest()[:10]
    script = _JS % {"files": _js(entries), "label": _js(str(label)), "log_key": _js(key or None), "sid": _js(sid),
                    "icon_dl": _js(_ICON_DOWNLOAD), "icon_ok": _js(_ICON_CHECK)}
    label_html = html.escape(str(label))
    page = ('<!DOCTYPE html><html><head><meta charset="utf-8"><style>' + _CSS + '</style></head><body>'
            '<button type="button" id="b"><span id="i" style="display:inline-flex">' + _ICON_DOWNLOAD + '</span>'
            '<span id="t" aria-live="polite">' + label_html + '</span></button><script>' + script + '</script></body></html>')
    return page.encode("ascii", "xmlcharrefreplace").decode("ascii")


def download_all(files, label, key, log_key=None):
    """Render one button; a click saves every file separately. files = [(filename, bytes, mime)]."""
    page = build_html(files, label, log_key)
    if not page:
        return
    with st.container(key=key):
        st.iframe(page, height=44)
