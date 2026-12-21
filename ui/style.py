"""Look of the Phase 1 app. Direction (unslop skill by Damir Sokolovsky, CC BY 4.0):
product = documents in, 3 reviewable Career Episode drafts out. Character = calm, exact, plain-spoken.
World = a proofreader's desk: paper, ink, margin marks. One accent (ember) used only for review marks.
4px grid, graphite neutrals, hairlines, no gradients or glow, one easing curve."""

CSS = """
<style>
:root{
  --bg:#fafafa; --card:#fff; --raised:#f4f4f5; --paper:#fdfcf9;
  --line:rgba(23,23,23,.10); --ink:#171717; --ink2:#525252; --ink3:#737373;
  --accent:#b4400f; --accent-bg:rgba(180,64,15,.08); --ok:#16a34a;
  --ease:cubic-bezier(.22,1,.36,1);
  --sans:"IBM Plex Sans","Segoe UI",system-ui,-apple-system,sans-serif;
  --mono:"IBM Plex Mono",ui-monospace,Consolas,monospace;
  --serif:"Newsreader",Georgia,"Times New Roman",serif;
}
html,body,.stApp,[data-testid="stAppViewContainer"]{background:var(--bg);color:var(--ink);font-family:var(--sans);}
header[data-testid="stHeader"],#MainMenu,footer,[data-testid="stToolbar"],[data-testid="stDecoration"]{display:none!important;}
.block-container{max-width:960px;padding:48px 32px 96px!important;}
h1,h2,h3,h4,p,label,li,span,div{letter-spacing:0;}

.brand{font-size:16px;line-height:1;font-weight:600;margin:0 0 24px;}
.title{font-size:32px!important;line-height:1.15!important;font-weight:500!important;margin:24px 0 8px!important;padding:0!important;}
.paper .why.general{margin:0 0 16px;font-size:13px;line-height:20px;}
.lede{font-size:16px;line-height:24px;color:var(--ink2);margin:0 0 48px;max-width:36rem;}

.step{display:flex;gap:12px;align-items:baseline;margin:48px 0 16px;}
.step .n{font:500 12px/16px var(--mono);color:var(--ink3);}
.step h2{font-size:20px;line-height:28px;font-weight:500;margin:0;padding:0;}
.step p{font-size:14px;line-height:20px;color:var(--ink2);margin:0 0 0 auto;}
.rule{border:0;border-top:1px solid var(--line);margin:0 0 20px;}

.meta{font-size:13px;line-height:20px;color:var(--ink3);margin:4px 0 0;}
.saved{font-size:13px;line-height:20px;color:var(--ink2);margin:0 0 8px;}
.note{font-size:14px;line-height:20px;color:var(--ink2);background:var(--raised);border:1px solid var(--line);
  border-radius:10px;padding:12px 16px;margin:0 0 16px;}
.err{color:var(--accent);background:var(--accent-bg);border-color:rgba(180,64,15,.25);}
.summary{display:flex;gap:32px;margin:0 0 24px;}
.summary b{display:block;font:500 28px/1 var(--sans);font-variant-numeric:tabular-nums;}
.summary span{font-size:13px;line-height:20px;color:var(--ink3);}

/* widgets */
[data-testid="stFileUploader"] section{background:var(--card);border:1px solid var(--line);border-radius:12px;padding:12px 16px;}
[data-testid="stFileUploader"] label p,.stTextArea label p,.stTextInput label p,.stSelectbox label p,.stCheckbox p{
  font-size:14px;line-height:20px;font-weight:500;color:var(--ink);}
.stTextArea textarea,.stTextInput input,[data-baseweb="select"]>div{background:var(--card)!important;
  border:1px solid var(--line)!important;border-radius:8px!important;font-size:14px;}
button[data-testid^="stBaseButton"]{height:40px;padding:0 20px;border-radius:8px;font-size:14px;font-weight:500;
  box-shadow:none;transition:background-color 150ms var(--ease),border-color 150ms var(--ease),transform 150ms var(--ease);}
button[data-testid="stBaseButton-primary"]{background:var(--ink);color:#fff;border:1px solid var(--ink);}
button[data-testid="stBaseButton-primary"]:hover{background:#2e2e2e;border-color:#2e2e2e;color:#fff;}
button[data-testid="stBaseButton-primary"]:disabled{background:var(--raised);color:var(--ink3);border-color:var(--line);}
button[data-testid="stBaseButton-secondary"]{background:var(--card);color:var(--ink);border:1px solid var(--line);}
button[data-testid="stBaseButton-secondary"]:hover{background:var(--raised);}
button[data-testid^="stBaseButton"]:active{transform:scale(.98);}
button:focus-visible,input:focus-visible,textarea:focus-visible{outline:2px solid var(--ink)!important;outline-offset:2px;}
[data-testid="stTabs"] button[role="tab"]{font-size:14px;height:40px;}
[data-testid="stStatusWidget"],[data-testid="stExpander"]{border:1px solid var(--line);border-radius:12px;background:var(--card);}

/* client list */
.list{border:1px solid var(--line);border-radius:12px;background:var(--card);margin:0 0 24px;overflow:hidden;}
.row{display:grid;grid-template-columns:2fr 1fr 1fr 1fr 1.2fr;gap:16px;align-items:center;padding:0 16px;min-height:44px;
  border-top:1px solid var(--line);font-size:14px;line-height:20px;color:var(--ink2);font-variant-numeric:tabular-nums;}
.row:first-child{border-top:0;}
.row b{font:500 13px/20px var(--mono);color:var(--ink);}
.row.head{min-height:36px;background:var(--raised);font-size:12px;line-height:16px;color:var(--ink3);}

/* a run in progress, and the result of a run */
.run,.result{background:var(--card);border:1px solid var(--line);border-radius:12px;padding:20px 24px;margin:0 0 24px;}
.runhead{display:flex;justify-content:space-between;align-items:baseline;gap:16px;margin:0 0 16px;}
.runhead b{font-size:16px;line-height:24px;font-weight:500;}
.clock{font:400 13px/20px var(--mono);color:var(--ink3);font-variant-numeric:tabular-nums;white-space:nowrap;}
.bar{height:4px;background:var(--raised);border-radius:2px;overflow:hidden;margin:0 0 20px;}
.bar i{display:block;height:100%;background:var(--ink);border-radius:2px;}
.steps{list-style:none;margin:0 0 8px;padding:0;}
.steps li{display:flex;gap:12px;align-items:flex-start;padding:6px 0;font-size:14px;line-height:20px;color:var(--ink3);}
.steps .dot{flex:none;width:8px;height:8px;margin-top:6px;border-radius:50%;border:1px solid rgba(23,23,23,.35);}
.steps .done{color:var(--ink2);}
.steps .done .dot{background:var(--ink);border-color:var(--ink);}
.steps .now{color:var(--ink);font-weight:500;}
.steps .now .dot{border:2px solid var(--ink);}
.steps em{display:block;font-style:normal;font-weight:400;color:var(--ink3);}
.result .rows{list-style:none;margin:0 0 16px;padding:0;}
.result .rows li{display:grid;grid-template-columns:128px 1fr;gap:16px;padding:12px 0;border-top:1px solid var(--line);
  font-size:14px;line-height:20px;color:var(--ink2);}
.result .rows li:first-child{border-top:0;padding-top:0;}
.result .rows b{color:var(--ink);font-weight:500;}
.result .rows i{font-style:normal;margin-right:8px;}
.tag{display:inline-block;font:500 12px/16px var(--sans);color:var(--ink2);background:var(--raised);
  border-radius:4px;padding:4px 8px;}
.result .head{display:block;font-size:16px;line-height:24px;font-weight:500;color:var(--ink);margin:0 0 16px;}
@media (max-width:720px){.result .rows li{grid-template-columns:1fr;gap:4px}}

/* the document: a paper page with margin marks */
.paper{background:var(--paper);border:1px solid var(--line);border-radius:16px;padding:48px 40px;margin:16px 0 24px;
  box-shadow:0 8px 24px rgba(0,0,0,.06);}
.paper h3{font:500 24px/1.2 var(--serif);margin:0 0 4px;}
.paper .sub{font-size:13px;line-height:20px;color:var(--ink3);margin:0 0 24px;}
.sec{display:grid;grid-template-columns:168px 1fr;gap:24px;padding:20px 0;border-top:1px solid var(--line);}
.sec .margin{font-size:12px;line-height:16px;}
.flag{display:inline-block;font:500 12px/16px var(--sans);color:var(--accent);background:var(--accent-bg);
  border-radius:4px;padding:4px 8px;}
.why{list-style:none;margin:8px 0 0;padding:0;color:var(--ink2);}
.why li{margin:0 0 4px;}
.sec h4{font:500 12px/16px var(--sans);color:var(--ink3);text-transform:none;margin:0 0 8px;}
.sec p{font:400 15px/1.7 var(--serif);margin:0 0 12px;position:relative;}
.pn{font:400 12px/1 var(--mono);color:var(--ink3);margin-right:8px;font-variant-numeric:tabular-nums;}
.empty{font-size:14px;color:var(--ink3);}
mark.miss{background:var(--accent-bg);color:var(--accent);border-radius:4px;padding:0 4px;}
.slot{display:block;margin:12px 0;padding:12px 16px;border:1px dashed rgba(23,23,23,.35);border-radius:8px;
  font:400 14px/20px var(--sans);color:var(--ink2);background:rgba(23,23,23,.025);}
.slot b{display:block;font:500 12px/16px var(--mono);color:var(--ink);margin-bottom:4px;}
@media (max-width:720px){.sec{grid-template-columns:1fr;gap:8px}.paper{padding:24px 16px}.summary{gap:20px}}
</style>
"""
