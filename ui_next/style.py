"""Look of CE Coach: a colourful, calm SaaS workspace (Notion and Attio craft level). Left sidebar, pastel tags that carry state,
a vertical step line for New report, a client page with stat tiles, the draft as a white page. Lucide line icons (icons.py).
Fonts (self-hosted, static/fonts): Schibsted Grotesk for headings, Albert Sans for the interface, Literata for the draft text.
Full rules: DESIGN.md and docs/BRAND.md."""
from pathlib import Path
from urllib.parse import quote

from icons import ICONS

ICON = Path(__file__).parent / "static" / "favicon.png"

# One colour family = tint (soft fill), strong (icon / fill), dark (text on the tint). Every pair is checked for 4.5:1 or better.
HUES = {
    "brand": ("#E7EDF5", "#1F4B7A", "#163A5F"), "sky": ("#E1F0FF", "#2F80D1", "#0A5AA6"),
    "violet": ("#F0E9FD", "#8157E0", "#5233A8"), "pink": ("#FDE7F1", "#D6409F", "#A32463"),
    "teal": ("#DAF3EF", "#14A090", "#0B655E"), "green": ("#DFF4E7", "#1A7F4B", "#146C3F"),
    "rose": ("#FFE8EA", "#E5484D", "#B42318"), "lime": ("#EEF6C4", "#6F8600", "#4A5700"),
    "orange": ("#FFE9D6", "#F76B15", "#9A3B00"), "gray": ("#EEF0F4", "#8B93A3", "#4A5160"),
}
AV_HUES = ("brand", "sky", "violet", "pink", "teal")  # a client code picks one of these; they carry no state meaning


def icon(name, size=16, cls=""):
    """A Lucide line icon in the current text colour."""
    return (f'<svg class="ic{" " + cls if cls else ""}" viewBox="0 0 24 24" width="{size}" height="{size}" fill="none" '
            f'stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true" '
            f'focusable="false">{ICONS[name]}</svg>')


def _uri(name, color="black"):
    svg = (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24" fill="none" stroke="{color}" stroke-width="2" '
           f'stroke-linecap="round" stroke-linejoin="round">{ICONS[name]}</svg>')
    return f'url("data:image/svg+xml,{quote(svg)}")'


def _mask(selector, name, size=16):
    u = _uri(name)
    return (f'{selector}::before{{content:"";flex:none;width:{size}px;height:{size}px;background:currentColor;'
            f'-webkit-mask:{u} center/contain no-repeat;mask:{u} center/contain no-repeat;}}\n')


MARK = ('<svg class="mark" viewBox="0 0 32 32" width="30" height="30" aria-hidden="true"><rect width="32" height="32" rx="9" '
        'fill="#1F4B7A"/><path d="M10.5 7.5h7.2l5 5v11a1.5 1.5 0 0 1-1.5 1.5H10.5A1.5 1.5 0 0 1 9 23.5v-14.5A1.5 1.5 0 0 1 10.5 7.5z" '
        'fill="#fff"/><path d="M12.3 18.2l2.6 2.6 5-5.4" fill="none" stroke="#1F4B7A" stroke-width="2" stroke-linecap="round" '
        'stroke-linejoin="round"/></svg>')


def _generated():
    hues = "".join(f".h-{n}{{--t:{t};--s:{s};--x:{x};}}\n" for n, (t, s, x) in HUES.items())
    tiles = ""
    for i, n in enumerate(AV_HUES):
        t, _, x = HUES[n]
        bg = f'{t} {_uri("user-round", x)} center/13px 13px no-repeat'
        tiles += (f'[class*="st-key-side-c{i}"] button::before,[class*="st-key-row-c{i}"] button::before'
                  f'{{background:{bg};}}\n')
    nav = (f'[data-testid="stSidebar"] [role="radiogroup"]>div:nth-child(1) [data-testid="stRadioOption"]{{--ni:{_uri("plus")};}}\n'
           f'[data-testid="stSidebar"] [role="radiogroup"]>div:nth-child(2) [data-testid="stRadioOption"]{{--ni:{_uri("users")};}}\n')
    btn = "".join(_mask(f'.st-key-{k} button', n) for k, n in (
        ("gen", "file-plus"), ("make", "file-plus"), ("retry", "rotate-cw"), ("cancel", "circle-stop"), ("open_drafts", "file-check"), ("another", "plus"),
        ("first", "plus"), ("back", "arrow-left")))
    btn += _mask('[data-testid="stDownloadButton"] button', "download")
    return hues, tiles, nav, btn


_H, _T, _N, _B = _generated()
_CHEV = _uri("chevron-right")

CSS = """
<style>
@font-face{font-family:"Albert Sans";font-style:normal;font-weight:100 900;font-display:swap;src:url("/app/static/fonts/albert-sans-latin.woff2") format("woff2");}
@font-face{font-family:"Schibsted Grotesk";font-style:normal;font-weight:400 900;font-display:swap;src:url("/app/static/fonts/schibsted-grotesk-latin.woff2") format("woff2");}
@font-face{font-family:"Literata";font-style:normal;font-weight:200 900;font-display:swap;src:url("/app/static/fonts/literata-latin.woff2") format("woff2");}
@font-face{font-family:"Literata";font-style:italic;font-weight:200 900;font-display:swap;src:url("/app/static/fonts/literata-italic-latin.woff2") format("woff2");}

:root{
  --ink:#1B1F2A; --ink2:#4A5160; --ink3:#667085;
  --bg:#FFFFFF; --soft:#F6F7F9; --soft2:#EEF0F4; --line:#E7E9EE; --line2:#D5D9E1;
  --brand:#1F4B7A; --brand-x:#163A5F; --brand-t:#E7EDF5;
  --green:#1A7F4B; --green-t:#DFF4E7; --green-x:#146C3F;
  --red:#E5484D; --red-t:#FFE8EA; --red-x:#B42318;
  --lime:#6F8600; --lime-t:#EEF6C4; --lime-x:#4A5700;
  --orange:#F76B15; --orange-t:#FFE9D6; --orange-x:#9A3B00;
  --sky-t:#E1F0FF; --sky-x:#0A5AA6;
  --ease:cubic-bezier(.16,1,.3,1);
  --ui:"Albert Sans","Segoe UI",system-ui,sans-serif;
  --display:"Schibsted Grotesk","Albert Sans",system-ui,sans-serif;
  --doc:"Literata",Georgia,"Times New Roman",serif;
  --lift:0 1px 2px rgba(16,24,40,.05),0 8px 28px rgba(16,24,40,.07);
}
/*@HUES@*/
html,body,.stApp,[data-testid="stAppViewContainer"],[data-testid="stMain"]{background:var(--bg);color:var(--ink);font-family:var(--ui);
  font-variant-numeric:tabular-nums;font-size:15px;}
[data-testid="stDecoration"],#MainMenu,footer,[data-testid="stStatusWidget"],[data-testid="stHeaderActionElements"],[data-testid="stToolbarActions"],[data-testid="stMainMenu"],[data-testid="stAppDeployButton"]{display:none!important;}
/* the toolbar stays: it holds the button that opens a collapsed sidebar */
[data-testid="stExpandSidebarButton"]{position:fixed;left:12px;top:12px;z-index:1000;width:36px;height:36px;border-radius:9px;background:var(--soft);color:var(--ink2);box-shadow:0 1px 2px rgba(16,24,40,.08);transition:background-color 140ms var(--ease);}
[data-testid="stExpandSidebarButton"]:hover{background:var(--soft2);color:var(--ink);}
header[data-testid="stHeader"]{background:transparent;}
.block-container,[data-testid="stMainBlockContainer"]{max-width:940px;padding:40px 48px 120px!important;}
::selection{background:var(--brand);color:#fff;}
*{scrollbar-color:var(--line2) transparent;}
a{color:var(--brand-x);text-underline-offset:3px;}
h1,h2,h3,h4,p,label,li,span,div{letter-spacing:0;}
:where([data-testid="stMarkdownContainer"]) p{margin:0;}
.stApp [data-testid="stMarkdownContainer"] :is(p,li){font-family:var(--ui);}
.ic{flex:none;}
.spin{animation:spin 1s linear infinite;}

/* ---- sidebar ---- */
[data-testid="stSidebar"]{background:var(--soft);border-right:1px solid var(--line);width:264px!important;min-width:264px!important;}
/* the logo shares one row with the collapse button, and its mark lines up with the nav icons below it */
[data-testid="stSidebarHeader"]{position:absolute;top:0;right:0;z-index:2;width:auto;height:56px;padding:0 10px 0 0;}
[data-testid="stSidebarUserContent"]{padding:0 14px 24px;}
[data-testid="stSidebar"] [data-testid="stVerticalBlock"]{gap:2px;}
[data-testid="stSidebar"] [data-testid="stElementContainer"]{margin:0;}
.brand{display:flex;align-items:center;gap:10px;height:56px;padding:0 10px;margin:0 0 14px;font:800 19px/1 var(--display);color:var(--ink);}
.brand .mark{flex:none;}
/* Streamlit gives every markdown paragraph its own font size, which beats a bare class: these name .stApp so the sizes below hold */
.stApp p.navlabel{font:700 11.5px/16px var(--ui);letter-spacing:.04em!important;text-transform:uppercase;color:var(--ink3);padding:24px 10px 12px;}
[data-testid="stSidebar"] [data-testid="stRadio"] [role="radiogroup"]{gap:2px;flex-direction:column;}
[data-testid="stSidebar"] [data-testid="stRadioOption"]{margin:0;padding:9px 10px;border-radius:9px;cursor:pointer;width:100%;transition:background-color 140ms var(--ease);}
[data-testid="stSidebar"] [data-testid="stRadioOption"]>div>div:first-child{display:none;}
[data-testid="stSidebar"] [data-testid="stRadioOption"]>div{gap:10px;align-items:center;}
[data-testid="stSidebar"] [data-testid="stRadioOption"]>div::before{content:"";flex:none;width:18px;height:18px;background:var(--ink3);
  -webkit-mask:var(--ni) center/contain no-repeat;mask:var(--ni) center/contain no-repeat;transition:background-color 140ms var(--ease);}
/*@NAV@*/
[data-testid="stSidebar"] [data-testid="stRadioOption"] p{font:500 15px/20px var(--ui);color:var(--ink2);}
[data-testid="stSidebar"] [data-testid="stRadioOption"]:hover{background:var(--soft2);}
[data-testid="stSidebar"] [data-testid="stRadioOption"]:has(input:checked){background:var(--bg);box-shadow:0 1px 2px rgba(16,24,40,.08);}
[data-testid="stSidebar"] [data-testid="stRadioOption"]:has(input:checked)>div::before{background:var(--brand);}
[data-testid="stSidebar"] [data-testid="stRadioOption"]:has(input:checked) p{color:var(--ink);font-weight:650;}
[data-testid="stSidebar"] [data-testid="stRadioOption"]:has(input:focus-visible){box-shadow:inset 0 0 0 2px var(--brand);}
[data-testid="stSidebar"] button[data-testid="stBaseButton-tertiary"]{width:100%;min-height:36px;padding:5px 10px;border-radius:9px;justify-content:flex-start;gap:10px;color:var(--ink2);}
[data-testid="stSidebar"] button[data-testid="stBaseButton-tertiary"] p{font:500 14px/20px var(--ui);}
[data-testid="stSidebar"] button[data-testid="stBaseButton-tertiary"]:hover{background:var(--soft2);color:var(--ink);}

/* ---- page head ---- */
.title{font:800 34px/1.1 var(--display)!important;letter-spacing:-.015em!important;margin:0!important;padding:0!important;color:var(--ink);}
.stApp p.lede{font:400 16px/1.55 var(--ui);color:var(--ink2);margin:0;padding-top:10px;max-width:60ch;}
.head{margin:0 0 34px;}

/* ---- the step line: a coloured icon circle per step, joined by a line, no boxes ---- */
[class*="st-key-sec-"]{--pad:58px;position:relative;padding:0 0 38px var(--pad)!important;gap:14px!important;}
[class*="st-key-sec-"]::before{content:"";position:absolute;left:17px;top:42px;bottom:-14px;width:2px;background:var(--line);border-radius:2px;transition:background-color 300ms var(--ease);}
[class*="st-key-sec-"]:has(.sh[data-s="done"])::before{background:var(--green);}
.st-key-sec-last::before{display:none;}
/* while a run is going or done the New report page shows only that run (its panel carries "solo"); the steps stay in the page, hidden, so what was typed is kept */
[data-testid="stMain"]:has(.run.solo) [class*="st-key-sec-"]{display:none;}
.sh{display:flex;align-items:flex-start;gap:14px;margin-bottom:14px;}
.sn{position:absolute;left:calc(-1*var(--pad));top:0;width:36px;height:36px;border-radius:50%;display:grid;place-items:center;
  background:var(--t);color:var(--x);transition:background-color 260ms var(--ease),box-shadow 260ms var(--ease),color 260ms var(--ease);}
.sn .ic{width:18px;height:18px;} .sn .ic-check{display:none;}
.sh[data-s="now"] .sn{background:var(--s);color:#fff;box-shadow:0 0 0 5px var(--t);}
.sh[data-s="done"] .sn{background:var(--green);color:#fff;}
.sh[data-s="done"] .sn .ic-step{display:none;} .sh[data-s="done"] .sn .ic-check{display:block;animation:pop 380ms var(--ease);}
.sh[data-s="stop"] .sn{background:var(--orange-t);color:var(--orange-x);box-shadow:inset 0 0 0 2px var(--orange);}
.sh[data-s="fail"] .sn{background:var(--red-t);color:var(--red-x);box-shadow:inset 0 0 0 2px var(--red);}
.st h2{font:700 20px/1.25 var(--display)!important;margin:5px 0 0!important;padding:0!important;color:var(--ink);letter-spacing:-.005em;}
.st p{font-size:14px;line-height:20px;color:var(--ink2);margin:2px 0 0;}
.ss{margin-left:auto;margin-top:6px;}

/* ---- tags: pastel, one shape for every state, each with a real icon ---- */
.tag{display:inline-flex;align-items:center;gap:6px;height:24px;padding:0 10px 0 8px;border-radius:8px;font:650 12.5px/1 var(--ui);white-space:nowrap;
  background:var(--t,var(--soft2));color:var(--x,var(--ink2));}
.tag .ic{width:14px;height:14px;color:var(--s,var(--ink3));}
.tag.plain{padding-left:10px;}

/* ---- text pieces and callouts ---- */
.stApp p.meta{font-size:14px;line-height:20px;color:var(--ink3);margin:0;}
.saved{font-size:14px;line-height:20px;color:var(--ink2);margin:0 0 34px;padding-top:8px;overflow-wrap:anywhere;}
.callout{display:flex;gap:12px;align-items:flex-start;font-size:14px;line-height:21px;color:var(--ink);background:var(--t);border-radius:12px;padding:12px 16px;margin:0;}
.callout .ic{margin-top:2px;width:18px;height:18px;color:var(--s);}
.stApp p.need{display:flex;flex-wrap:wrap;gap:8px;align-items:center;font-size:14px;line-height:20px;color:var(--ink2);margin:0;}
[data-testid="stMarkdownContainer"] p.attest{display:flex;gap:10px;align-items:flex-start;font-size:13.5px;line-height:20px;color:var(--ink2);margin:14px 0 24px;max-width:64ch;}
.attest .ic{margin-top:2px;color:var(--brand);width:16px;height:16px;}
.stApp p.slotlabel{display:flex;align-items:center;gap:10px;font:650 14px/20px var(--ui);color:var(--ink);margin:0 0 8px;}

/* ---- widgets: soft, rounded, quiet ---- */
[data-testid="stWidgetLabel"] p,.stTextArea label p,.stTextInput label p{font:650 14px/20px var(--ui);color:var(--ink);}
[data-testid="stTextInputRootElement"],[data-testid="stTextAreaRootElement"]{background:var(--bg)!important;border:1px solid var(--line2)!important;
  border-radius:10px!important;box-shadow:none!important;transition:border-color 140ms var(--ease),box-shadow 140ms var(--ease);}
[data-testid="stTextInputRootElement"]:hover,[data-testid="stTextAreaRootElement"]:hover{border-color:var(--ink3)!important;}
.stTextInput input,.stTextArea textarea{font:400 15px/1.5 var(--ui)!important;color:var(--ink)!important;}
.stTextInput input::placeholder,.stTextArea textarea::placeholder{color:var(--ink3)!important;opacity:1;}
[data-testid="stTextInputRootElement"]:focus-within,[data-testid="stTextAreaRootElement"]:focus-within{border-color:var(--brand)!important;box-shadow:0 0 0 4px var(--brand-t)!important;}
[data-testid="stTextInputRootElement"]:has(input:disabled),[data-testid="stTextAreaRootElement"]:has(textarea:disabled){background:var(--soft)!important;}
input:disabled,textarea:disabled{-webkit-text-fill-color:var(--ink2)!important;opacity:1!important;}
[data-testid="stFileUploader"] section{background:var(--soft);border:1.5px dashed var(--line2);border-radius:12px;padding:12px 14px;transition:background-color 160ms var(--ease),border-color 160ms var(--ease);}
[data-testid="stFileUploader"] section:hover{background:var(--brand-t);border-color:var(--brand);}
[data-testid="stFileUploaderDropzoneInstructions"]>*{display:none;}
[data-testid="stFileUploaderDropzoneInstructions"]::after{content:"or drop files here";font-size:13px;color:var(--ink3);}
[data-testid="stFileUploaderFile"]{border-radius:8px;}
[data-testid="stFileChips"]{max-height:none!important;overflow:visible!important;}  /* show every chosen file; the box grows instead of hiding the 3rd file behind a small scroll */

/* ---- buttons: one 36px size, three weights, a Lucide icon where it helps ---- */
button[data-testid^="stBaseButton"],[data-testid="stDownloadButton"] button{min-height:36px;padding:0 14px;border-radius:8px;gap:8px;box-shadow:none;
  transition:background-color 140ms var(--ease),border-color 140ms var(--ease),color 140ms var(--ease),transform 140ms var(--ease),box-shadow 140ms var(--ease);}
/* the label is a block with its own 20px line, so it centres on the icon (as an inline line inside Streamlit's 21px wrapper it sat 3px low) */
button[data-testid^="stBaseButton"] p,[data-testid="stDownloadButton"] button p{display:block;font:550 14px/20px var(--ui);}
button[data-testid="stBaseButton-primary"]{background:var(--brand);color:#fff;border:1px solid #143555;box-shadow:inset 0 1px 0 rgba(255,255,255,.18),0 1px 2px rgba(22,58,95,.35);}
button[data-testid="stBaseButton-primary"]:hover:not(:disabled){background:var(--brand-x);border-color:#0F2A45;color:#fff;}
button[data-testid="stBaseButton-primary"]:disabled{background:var(--soft2);color:var(--ink3);border-color:var(--line);box-shadow:none;}
button[data-testid="stBaseButton-secondary"],[data-testid="stDownloadButton"] button{background:var(--bg);color:var(--ink);border:1px solid var(--line2);box-shadow:0 1px 1px rgba(16,24,40,.04);}
button[data-testid="stBaseButton-secondary"]:hover:not(:disabled),[data-testid="stDownloadButton"] button:hover{background:var(--soft);border-color:#B8BFCC;color:var(--ink);}
button[data-testid="stBaseButton-secondary"]:disabled{color:var(--ink3);background:var(--soft);border-color:var(--line);box-shadow:none;}
button[data-testid="stBaseButton-tertiary"]{min-height:34px;padding:0 8px;color:var(--ink);background:transparent;border:0;justify-content:flex-start;}
button[data-testid="stBaseButton-tertiary"]:hover{background:var(--soft2);color:var(--ink);}
button[data-testid^="stBaseButton"]:active:not(:disabled),[data-testid="stDownloadButton"] button:active{transform:translateY(1px) scale(.985);}
.st-key-cancel button{color:var(--red-x)!important;border-color:#F6C4C7!important;background:var(--bg)!important;}
.st-key-cancel button:hover:not(:disabled){background:var(--red-t)!important;border-color:var(--red)!important;}
.st-key-cancel button:disabled{opacity:.6;}
[class*="st-key-logall"]{position:absolute!important;left:-9999px;width:1px;height:1px;overflow:hidden;}
/* focus: buttons and tabs show a ring drawn inside their edge (no outer outline); text boxes keep the outer ring */
input:focus-visible,textarea:focus-visible{outline:3px solid var(--brand)!important;outline-offset:2px;}
button:focus,button:focus-visible,[role="tab"]:focus-visible{outline:none!important;}
button:focus-visible,[role="tab"]:focus-visible{box-shadow:inset 0 0 0 2px var(--brand)!important;}
button[data-testid="stBaseButton-secondary"]:focus-visible,[data-testid="stDownloadButton"] button:focus-visible{border-color:var(--brand)!important;box-shadow:inset 0 0 0 1px var(--brand)!important;}
button[data-testid="stBaseButton-primary"]:focus-visible{box-shadow:inset 0 0 0 2px #fff!important;}
.st-key-cancel button:focus-visible{border-color:var(--red-x)!important;box-shadow:inset 0 0 0 1px var(--red-x)!important;}
/*@BTN@*/

/* ---- tabs ---- */
[data-testid="stTabs"] [role="tablist"]{gap:6px;border-bottom:1px solid var(--line);margin-top:22px;}
[data-testid="stTab"]:first-of-type{padding-left:0;}  /* the first label lines up with the page edge, like the buttons below it */
[data-testid="stTab"]{position:relative;height:44px;padding:0 16px;border-radius:8px 8px 0 0;background:transparent;color:var(--ink2);cursor:pointer;transition:background-color 140ms var(--ease),color 140ms var(--ease);}
[data-testid="stTab"] p{font:650 15px/1 var(--ui);color:inherit;}
[data-testid="stTab"]:hover{background:var(--soft);color:var(--ink);}
[data-testid="stTab"][aria-selected="true"]{color:var(--brand-x);}
[data-testid="stTab"] .react-aria-SelectionIndicator{position:absolute;left:0;right:0;bottom:-1px;height:3px;background:var(--brand);border-radius:3px 3px 0 0;}
/* switching tabs: the page keeps its width (the scrollbar never appears or goes away, so nothing shifts sideways), a short tab
   never makes the page collapse under the reader, and the new tab fades in instead of popping in */
[data-testid="stMain"]{scrollbar-gutter:stable;}
[data-testid="stTabPanel"]{min-height:70vh;animation:tabin 240ms var(--ease);}
.stApp p.srchead{font:550 13px/19px var(--ui);color:var(--ink3);margin:14px 0 10px;}

/* ---- run panel: a soft card, a rounded bar that fills as drafts are written ---- */
.run{background:var(--brand-t);border-radius:16px;padding:20px 22px;display:grid;gap:14px;margin-bottom:18px;}
.run .rh .tag{background:rgba(255,255,255,.85);}
.run.done{background:var(--green-t);} .run.stop{background:var(--orange-t);} .run.fail{background:var(--red-t);}
.run .rh{font:700 20px/1.2 var(--display);display:flex;align-items:center;gap:10px;}
.run .time{margin-left:auto;font:650 14px/1 var(--ui);color:var(--ink2);}
.run .note{display:flex;gap:8px;align-items:flex-start;font-size:14px;line-height:20px;color:var(--ink2);margin:0;}
.run .note .ic{flex:none;width:16px;height:16px;margin-top:2px;}
.run.done .note .ic{color:var(--green-x);} .run.stop .note .ic{color:var(--orange-x);} .run.fail .note .ic{color:var(--red-x);}
.cause{display:flex;gap:12px;align-items:flex-start;background:rgba(255,255,255,.72);border-radius:12px;padding:13px 16px;}
.cause .ic{flex:none;width:20px;height:20px;margin-top:1px;color:var(--red);}
.cause p{margin:0;font-size:15px;line-height:22px;color:var(--ink);}
/* the buttons under a finished run sit side by side, close to the panel and clear of the next step */
.st-key-status [data-testid="stHorizontalBlock"]{gap:10px;}
.st-key-status [data-testid="stColumn"]{flex:0 0 auto!important;width:auto!important;min-width:0!important;}
.st-key-status:has([data-testid="stHorizontalBlock"]){margin-bottom:26px;}
.bar{position:relative;height:10px;border-radius:999px;background:rgba(31,75,122,.16);overflow:hidden;}
.bar i{position:absolute;inset:0 auto 0 0;border-radius:999px;background:var(--brand);transition:width 700ms var(--ease);}
.bar.live i{background:repeating-linear-gradient(135deg,var(--brand) 0 10px,#4B7BB0 10px 20px);background-size:28.3px 28.3px;animation:slide 1s linear infinite;}
.bar.stopped{background:rgba(247,107,21,.22);} .bar.stopped i{background:var(--orange);}
.phases{display:flex;gap:22px;flex-wrap:wrap;}
.phases div{display:flex;gap:8px;align-items:center;font-size:14px;line-height:20px;color:var(--ink2);}
.phases .ic{width:18px;height:18px;}
.phases .d{color:var(--green-x);} .phases .n{color:var(--ink);font-weight:650;} .phases .n .ic{color:var(--brand);}
.nowline{font-size:15px;line-height:22px;color:var(--ink);margin:0;}
.hint{font-size:14px;line-height:20px;color:var(--ink2);margin:0;}
.results{display:grid;background:rgba(255,255,255,.72);border-radius:12px;padding:2px 14px;}
.results .by{display:flex;gap:10px;align-items:center;white-space:nowrap;}
.results div{display:grid;grid-template-columns:64px 1fr auto;gap:12px;align-items:center;padding:11px 0;border-top:1px solid rgba(26,127,75,.16);font-size:14px;line-height:20px;}
.run.stop .results div{border-top-color:rgba(247,107,21,.28);}
.results div:first-child{border-top:0;}

/* ---- avatars: a colour per client code, so a client is recognised at a glance ---- */
.av{flex:none;display:inline-grid;place-items:center;width:30px;height:30px;border-radius:9px;font:800 12px/1 var(--display);letter-spacing:.02em;background:var(--t);color:var(--x);}
.av.big{width:52px;height:52px;border-radius:15px;font-size:18px;}

/* ---- client list: hairline rows, no outer box ---- */
.stApp p.lh{font:700 13px/16px var(--ui);color:var(--ink3);padding:8px 0;}
.st-key-listhead{border-bottom:1px solid var(--line);padding:0 8px;}
.st-key-listhead [data-testid="stColumn"]:first-child .lh{padding-left:9px;}
.cell{font-size:14px;line-height:20px;color:var(--ink2);}
.cell + .tag{margin-left:8px;}
[class*="st-key-row-"] [data-testid="stMarkdownContainer"],.st-key-listhead [data-testid="stMarkdownContainer"]{margin:0!important;}
[class*="st-key-row-"] button p{font:650 14px/20px var(--ui);color:var(--ink);}
.st-key-table,.st-key-rows{gap:0!important;}
[class*="st-key-row-"]{position:relative;gap:0!important;border-bottom:1px solid var(--line);padding:10px 8px;min-height:60px;justify-content:center;transition:background-color 140ms var(--ease);}
[class*="st-key-row-"]:hover{background:var(--soft);}
/* the whole row is the click target: the code button stretches over it (its ancestors must not be the positioned box) */
[class*="st-key-row-"] :is([data-testid="stHorizontalBlock"],[data-testid="stColumn"],[data-testid="stElementContainer"],[data-testid="stButton"],button){position:static;}
[class*="st-key-row-"] button::after{content:"";position:absolute;inset:0;cursor:pointer;}
[class*="st-key-row-"]:has(button:focus-visible){box-shadow:inset 0 0 0 2px var(--brand);}
[class*="st-key-row-"] button:focus-visible{box-shadow:none!important;}
.cell.dim{color:var(--ink3);}
.go{display:flex;justify-content:flex-end;color:var(--ink3);transition:color 140ms var(--ease),transform 140ms var(--ease);}
[class*="st-key-row-"]:hover .go{color:var(--ink);transform:translateX(2px);}
.st-key-pager{padding:14px 8px 0;}
.st-key-pager .meta{margin:0;}
[class*="st-key-row-c"] button,[class*="st-key-side-c"] button{gap:10px;}
[class*="st-key-side-c"] button::before,[class*="st-key-row-c"] button::before{content:"";flex:none;width:24px;height:24px;border-radius:8px;}
/*@TILES@*/

/* ---- client page: header, stat tiles, activity ---- */
.who{display:flex;align-items:center;gap:16px;}
.who h2{font:800 30px/1.1 var(--display)!important;margin:0!important;padding:0!important;letter-spacing:-.015em;}
.who p{font-size:14px;color:var(--ink3);margin:4px 0 0;}
/* the summary is one flat strip: hairlines above and below, hairline dividers, a coloured icon, the number, a label. No filled cards. */
.stats{display:grid;grid-template-columns:repeat(4,1fr);border-top:1px solid var(--line);border-bottom:1px solid var(--line);margin:0;}
.stat{display:grid;grid-template-columns:auto 1fr;column-gap:12px;row-gap:2px;align-items:center;padding:16px 20px;border-left:1px solid var(--line);}
.stat:first-child{border-left:0;padding-left:0;}
.stat .si{grid-row:span 2;display:grid;place-items:center;color:var(--s);}
.stat .si .ic{width:22px;height:22px;}
.stat b{font:800 26px/1 var(--display);color:var(--ink);}
.stat small{font:550 13px/18px var(--ui);color:var(--ink2);}
.act{display:grid;gap:2px;margin:14px 0 0;}
.act div{display:grid;grid-template-columns:32px 1fr auto;gap:12px;align-items:center;padding:8px 0;font-size:14px;line-height:20px;color:var(--ink);}
.act .ai{display:grid;place-items:center;width:30px;height:30px;border-radius:9px;background:var(--t);color:var(--s);}
.act .ai .ic{width:16px;height:16px;}
.act .at{color:var(--ink3);font-size:13px;}
.got{display:inline-flex;gap:6px;align-items:center;font-size:13px;line-height:18px;color:var(--green-x);font-weight:650;animation:settle 400ms var(--ease);}
.got .ic{width:16px;height:16px;}
/* the "Downloaded" note sits at the far end of its row: right of the top button, after the Sources button */
[class*="st-key-bulk_"]{margin-top:8px;}  /* centres the 36px button on the 52px avatar beside it */
.gotr{text-align:right;margin-top:2px;}
[class*="st-key-bar-"] [data-testid="stElementContainer"]:has(.got){margin-left:auto;}
.st-key-back button{padding-left:0;}
.empty{background:var(--soft);border-radius:18px;padding:34px 30px;display:grid;gap:8px;justify-items:start;}
.empty .ei{display:grid;place-items:center;width:46px;height:46px;border-radius:14px;background:var(--t);color:var(--s);margin-bottom:4px;}
.empty .ei .ic{width:22px;height:22px;}
.empty b{font:800 21px/1.2 var(--display);} .empty p{font-size:15px;line-height:22px;color:var(--ink2);max-width:52ch;}
/* a search with no result: no filled block, just the hairline of the list and a way out */
.empty.nomatch{background:none;border-radius:0;border-top:1px solid var(--line);padding:28px 0 20px;gap:6px;}
.empty.nomatch b{font-size:18px;overflow-wrap:anywhere;} .empty.nomatch .ei{color:var(--ink2);}
/* a code that is not valid: the message sits under the box, the box and the step turn rose */
.fielderr{display:flex;gap:8px;align-items:flex-start;font:550 13.5px/19px var(--ui);color:var(--red-x);margin:2px 0 0;max-width:64ch;}
.fielderr .ic{flex:none;width:16px;height:16px;margin-top:1.5px;color:var(--red);}
.st-key-sec-a:has(.fielderr) [data-testid="stTextInputRootElement"]{border-color:var(--red)!important;box-shadow:0 0 0 4px var(--red-t)!important;}

/* ---- the draft: a white page; sections carry a coloured icon, review reasons are a short list, blanks are fill-in chips ---- */
.paper{background:var(--bg);border-radius:18px;box-shadow:var(--lift);padding:40px 48px 28px;margin:20px 0 0;}
.paper h3{font:800 30px/1.15 var(--display)!important;margin:0 0 4px!important;padding:0!important;letter-spacing:-.015em;}
.paper .sub{font:550 14px/20px var(--ui);color:var(--ink3);margin:0 0 20px;}
.paper .callout{margin:0 0 12px;}
[data-testid="stMarkdownContainer"] ul.general>li{margin:0;}
.general{list-style:none;margin:14px 0 0;padding:0;display:grid;gap:4px;font-size:13px;line-height:19px;color:var(--ink3);}
.sec{margin:26px 0 0;padding:24px 0 0;border-top:1px solid var(--line);}
.sec .sh2{display:flex;gap:12px;align-items:center;flex-wrap:wrap;margin:0 0 12px;}
.sico{display:grid;place-items:center;width:32px;height:32px;border-radius:10px;background:var(--t);color:var(--s);}
.sico .ic{width:17px;height:17px;}
.sec h4{font:700 18px/1.3 var(--display);margin:0;color:var(--ink);letter-spacing:-.005em;}
.sec .sh2 .tag{margin-left:auto;}
.why{list-style:none;margin:0 0 14px 44px;padding:0;display:grid;gap:6px;}
.why li{display:flex;gap:10px;align-items:flex-start;font-size:14px;line-height:20px;color:var(--ink);}
.why .tag{height:20px;flex:none;min-width:62px;justify-content:center;padding:0 8px;font-size:12px;margin-top:0;}
.sec p.par{font:400 17px/1.75 var(--doc);color:var(--ink);margin:0 0 14px;max-width:70ch;position:relative;padding-left:44px;}
.pn{position:absolute;left:0;top:.45em;width:30px;height:20px;border-radius:6px;background:var(--soft2);color:var(--ink2);font:700 12px/20px var(--ui);text-align:center;}
.sec p.none{font-size:14px;color:var(--ink3);padding-left:44px;}
mark.miss{background:var(--lime-t);color:var(--lime-x);border-radius:8px;padding:2px 9px 2px 7px;font:650 13.5px/1.6 var(--ui);box-shadow:inset 0 0 0 1.5px rgba(111,134,0,.5);box-decoration-break:clone;-webkit-box-decoration-break:clone;}
mark.miss .ic{width:14px;height:14px;vertical-align:-2px;margin-right:5px;color:var(--lime);display:inline-block;}
.slot{display:flex;gap:14px;align-items:center;margin:10px 0 16px 44px;padding:14px 18px;border-radius:14px;background:var(--sky-t);border:1.5px dashed #8FC3F2;max-width:62ch;}
.slot .si{display:grid;place-items:center;flex:none;width:40px;height:40px;border-radius:12px;background:#fff;color:#2F80D1;}
.slot .si .ic{width:20px;height:20px;}
.slot b{display:block;font:700 14px/1.2 var(--ui);color:var(--sky-x);margin-bottom:3px;}
.slot span{display:block;font-size:14px;line-height:20px;color:var(--ink);}
.fig{display:block;margin:10px 0 16px 44px;max-width:62ch;border-radius:14px;overflow:hidden;background:var(--sky-t);border:1.5px solid #8FC3F2;}
.fig img{display:block;width:100%;max-height:420px;object-fit:contain;background:#fff;}
.fig .cap{display:flex;gap:10px;align-items:baseline;padding:9px 14px;font-size:13.5px;line-height:19px;color:var(--ink);overflow-wrap:anywhere;}
.fig .cap b{font:700 13.5px/19px var(--ui);color:var(--sky-x);flex:none;}

/* ---- sources: reference material, kept quieter than the review flags (grey, hairline, small) ---- */
.src{display:inline-flex;align-items:center;gap:5px;height:22px;max-width:220px;padding:0 8px 0 6px;border-radius:7px;border:1px solid var(--line);color:var(--ink3);font:550 12px/1 var(--ui);white-space:nowrap;overflow:hidden;text-overflow:ellipsis;}
.src .ic{width:13px;height:13px;flex:none;}
/* the file list: each file is a row to pick, like the sidebar choices; the picked one is raised; its preview opens at the right */
[class*="st-key-srcpick"] [role="radiogroup"]{gap:2px;flex-direction:column;}
[class*="st-key-srcpick"] [role="radiogroup"]>div{position:relative;padding:9px 12px;border-radius:9px;transition:background-color 140ms var(--ease),box-shadow 140ms var(--ease);}
[class*="st-key-srcpick"] [data-testid="stRadioOption"]{margin:0;padding:0;cursor:pointer;width:100%;}
[class*="st-key-srcpick"] [data-testid="stRadioOption"]::after{content:"";position:absolute;inset:0;border-radius:9px;}  /* the whole row picks the file, caption too */
[class*="st-key-srcpick"] [data-testid="stRadioOption"]>div>div:first-child{display:none;}
[class*="st-key-srcpick"] [data-testid="stRadioOption"] p{font:600 14px/20px var(--ui);color:var(--ink);overflow-wrap:anywhere;}
[class*="st-key-srcpick"] [data-testid="stRadioCaption"]{margin:0;padding:0;}  /* Streamlit indents it past the circle we hide */
/* narrow page (small window, or the sidebar taking its share): file list on top, scrolling by itself, the preview under it */
.st-key-srcsplit{container-type:inline-size;}
@container (max-width:700px){
  .st-key-srcsplit [data-testid="stHorizontalBlock"]:has([class*="st-key-srcpick"]){flex-direction:column;gap:14px;}
  .st-key-srcsplit [data-testid="stHorizontalBlock"]:has([class*="st-key-srcpick"])>[data-testid="stColumn"]{width:100%;flex:none;min-width:0;}
  .st-key-srcsplit [class*="st-key-srcpick"] [role="radiogroup"]{display:grid;grid-template-columns:repeat(auto-fill,minmax(200px,1fr));align-content:start;max-height:264px;overflow-y:auto;}
}
.st-key-srcsplit [data-testid="stHorizontalBlock"]:has([class*="st-key-srcpick"])>[data-testid="stColumn"]:last-child>[data-testid="stVerticalBlock"]{gap:14px;}
[class*="st-key-srcpick"] [data-testid="stCaptionContainer"] p{font:400 12.5px/18px var(--ui);color:var(--ink3);}
[class*="st-key-srcpick"] [role="radiogroup"]>div:has(input:checked) [data-testid="stCaptionContainer"] p{color:var(--ink2);}
[class*="st-key-srcpick"] [role="radiogroup"]>div:hover{background:var(--soft);}
[class*="st-key-srcpick"] [role="radiogroup"]>div:has(input:checked){background:var(--brand-t);box-shadow:inset 0 0 0 1px rgba(31,75,122,.28);}
[class*="st-key-srcpick"] [role="radiogroup"]>div:has(input:focus-visible){box-shadow:inset 0 0 0 2px var(--brand);}
.pvhint{display:flex;align-items:center;gap:12px;min-height:120px;padding:0 20px;border:1.5px dashed var(--line2);border-radius:14px;color:var(--ink3);font-size:14px;line-height:20px;}
.pv{max-height:560px;overflow:auto;padding:22px 26px;border:1px solid var(--line);border-radius:14px;background:var(--bg);font:400 15px/1.65 var(--doc);color:var(--ink);overflow-wrap:break-word;}  /* break-word keeps table words whole: a narrow table scrolls sideways instead */
.pv p{margin:0 0 10px;font-family:var(--doc);} .pv h5{font:700 16px/1.4 var(--display);margin:16px 0 6px;color:var(--ink);}
.pv table{border-collapse:collapse;width:100%;margin:8px 0 14px;font:400 13.5px/1.5 var(--ui);}
.pv td{border:1px solid var(--line);padding:6px 9px;vertical-align:top;}
.pv .more{font:550 13px/19px var(--ui);color:var(--ink3);}
/* ---- document check: a quiet note under the heading, never louder than the draft ---- */
.chk{margin:14px 0 12px;}
p.chk.ok{display:flex;align-items:center;gap:8px;font-size:14px;line-height:20px;color:var(--ink2);}
p.chk.ok .ic{color:var(--green);}
details.chk{padding:14px 18px;border:1px solid var(--line);border-radius:12px;background:var(--soft);}
details.chk summary{display:flex;align-items:center;gap:8px;cursor:pointer;list-style:none;color:var(--ink2);}
details.chk summary::-webkit-details-marker{display:none;}
details.chk summary::after{content:"";margin-left:auto;width:16px;height:16px;background:var(--ink3);transition:transform 140ms var(--ease);
  -webkit-mask:@CHEV@ center/contain no-repeat;mask:@CHEV@ center/contain no-repeat;}
details.chk[open] summary::after{transform:rotate(90deg);}
details.chk summary:focus-visible{outline:0;border-radius:6px;box-shadow:0 0 0 2px var(--bg),0 0 0 4px var(--brand);}
details.chk summary b{font:700 14px/20px var(--ui);color:var(--ink);}
details.chk summary span{font-size:13px;line-height:20px;color:var(--ink3);}
.stApp details.chk p{margin:8px 0 0;font-size:13px;line-height:19px;color:var(--ink3);}
.stApp details.chk ul{list-style:none;margin:10px 0 0;padding:0;}
.stApp details.chk li{display:flex;gap:12px;align-items:flex-start;margin:0;padding:8px 0;border-top:1px solid var(--line);font-size:14px;line-height:20px;color:var(--ink);overflow-wrap:anywhere;}
.stApp details.chk li .tag{flex:none;min-width:64px;justify-content:center;}
.stApp p.srcsub{display:flex;align-items:center;gap:8px;margin:14px 0 0;font:700 13px/16px var(--ui);color:var(--ink2);}
.srcsub span{min-width:20px;height:20px;padding:0 6px;border-radius:10px;background:var(--soft2);color:var(--ink2);font:650 12px/20px var(--ui);text-align:center;}
.srcrow{display:flex;gap:10px;align-items:flex-start;}
.srcrow .ic{flex:none;margin-top:2px;color:var(--ink3);}
.srcrow b{display:block;font:650 14px/20px var(--ui);color:var(--ink);overflow-wrap:anywhere;}
.srcrow span{display:block;font-size:13px;line-height:19px;color:var(--ink3);}
[data-testid="stMarkdownContainer"] ul.srclist{list-style:none;margin:0;padding:0;}
[data-testid="stMarkdownContainer"] ul.srclist>li{margin:0;}  /* Streamlit indents list items; these rows are not bullets */
.srclist li{display:grid;grid-template-columns:auto 1fr auto;gap:12px;align-items:start;padding:10px 0;border-top:1px solid var(--line);}
.srclist li:first-child{border-top:0;}
.srclist .kind{display:inline-flex;align-items:center;gap:5px;height:22px;padding:0 8px 0 6px;border-radius:7px;background:var(--soft2);color:var(--ink2);font:600 12px/1 var(--ui);}
.srclist .kind .ic{width:13px;height:13px;}
.srclist .rt{font-size:14px;line-height:20px;color:var(--ink);overflow-wrap:anywhere;}
.srclist .rt small{display:block;margin-top:2px;font-size:12.5px;line-height:18px;color:var(--ink3);}
.srclist .acts{display:flex;gap:12px;align-items:center;white-space:nowrap;}
[data-testid="stMarkdownContainer"] .srclist a.lnk{display:inline-flex;align-items:center;gap:5px;padding:0 4px;border-radius:6px;font:600 13px/20px var(--ui);color:var(--brand);text-decoration:none;}
[data-testid="stMarkdownContainer"] .srclist a.lnk:hover{text-decoration:underline;}
[data-testid="stMarkdownContainer"] .srclist a.lnk:focus-visible{outline:0;box-shadow:inset 0 0 0 2px var(--brand);}
[data-testid="stMarkdownContainer"] .srclist a.lnk.quiet{color:var(--ink3);font-weight:550;}
.srclist a.lnk .ic{width:14px;height:14px;}
.sec p.par .slot,.sec p.par .fig{margin-left:0;}
.slot,.fig{font-family:var(--ui);}
.st-key-scroll,.st-key-livesearch,.st-key-pointer{position:absolute;left:-9999px;width:1px;height:1px;overflow:hidden;}

/* while the mouse is in use a clicked radio shows no keyboard ring (its checked look stays); a key press brings the ring back */
html.ptr [data-testid="stSidebar"] [data-testid="stRadioOption"]:has(input:focus-visible){box-shadow:none;}
html.ptr [data-testid="stSidebar"] [data-testid="stRadioOption"]:has(input:checked){box-shadow:0 1px 2px rgba(16,24,40,.08);}
html.ptr [class*="st-key-srcpick"] [role="radiogroup"]>div:has(input:focus-visible){box-shadow:none;}
html.ptr [class*="st-key-srcpick"] [role="radiogroup"]>div:has(input:checked){box-shadow:inset 0 0 0 1px rgba(31,75,122,.28);}

/* ---- motion: state changes only, never decoration ---- */
@keyframes slide{to{background-position:28.3px 0;}}
@keyframes spin{to{transform:rotate(360deg);}}
@keyframes settle{from{opacity:0;transform:translateY(4px);}}
@keyframes tabin{from{opacity:0;transform:translateY(6px);}}
@keyframes pop{from{transform:scale(.4);opacity:0;}60%{transform:scale(1.15);}to{transform:scale(1);opacity:1;}}
@media (prefers-reduced-motion:reduce){*,*::before,*::after{animation:none!important;transition:none!important;}}

@media (max-width:900px){
  .block-container,[data-testid="stMainBlockContainer"]{padding:28px 20px 96px!important;}
  [class*="st-key-sec-"]{--pad:50px;}
  .title{font-size:28px!important;}
  .stats{grid-template-columns:repeat(2,1fr);}
  .stat:nth-child(odd){border-left:0;padding-left:0;} .stat:nth-child(n+3){border-top:1px solid var(--line);}
  .paper{padding:26px 18px 20px;} .srclist li{grid-template-columns:1fr;gap:6px;} .why,.sec p.none{margin-left:0;padding-left:0;} .sec p.par{padding-left:0;padding-top:26px;} .slot,.fig{margin-left:0;}
  .results div{grid-template-columns:56px 1fr;} .results div>:last-child{grid-column:2;}
}
/* phone width: Streamlit stacks every column, which would leave the list header as a loose pile of words. The header goes, and each
   row becomes a few wrapped cells, each with its own small label (the order is the one in COLS / the header in app.py). */
@media (max-width:640px){
  .st-key-listhead{display:none;}
  [class*="st-key-row-"] [data-testid="stHorizontalBlock"]{flex-direction:row;flex-wrap:wrap;gap:6px 22px;}
  [class*="st-key-row-"] [data-testid="stColumn"]{flex:0 0 auto;width:auto;min-width:0;}
  [class*="st-key-row-"] [data-testid="stColumn"]:first-child{flex-basis:100%;}
  [class*="st-key-row-"] [data-testid="stColumn"]>[data-testid="stVerticalBlock"]{height:auto;}  /* else the value is pushed down by the label above it */
  [class*="st-key-row-"] [data-testid="stColumn"]:nth-child(7){display:none;}
  [class*="st-key-row-"] [data-testid="stColumn"]:nth-child(n+2):nth-child(-n+5)::before{font:550 12px/16px var(--ui);color:var(--ink3);}
  [class*="st-key-row-"] [data-testid="stColumn"]:nth-child(2)::before{content:"Drafts";}
  [class*="st-key-row-"] [data-testid="stColumn"]:nth-child(3)::before{content:"To review";}
  [class*="st-key-row-"] [data-testid="stColumn"]:nth-child(4)::before{content:"Figure slots";}
  [class*="st-key-row-"] [data-testid="stColumn"]:nth-child(5)::before{content:"Created";}
}
</style>
""".replace("/*@HUES@*/", _H).replace("/*@NAV@*/", _N).replace("/*@BTN@*/", _B).replace("/*@TILES@*/", _T).replace("@CHEV@", _CHEV)
