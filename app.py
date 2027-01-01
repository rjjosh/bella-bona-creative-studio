from __future__ import annotations
import csv, io, json, shutil, tempfile, uuid, html
from pathlib import Path
import streamlit as st
from engine import (ROOT, DEFAULT_URL, FORMATS, PERSONAS, load_briefs, customize,
    run_batch, read_csv, zip_dir, parse_performance, simulate_performance,
    rank_performance, select_winners, iterate_winners, write_csv, validate_url, clean_city)

st.set_page_config(page_title="Creative Studio · Bella&Bona",page_icon="🍋",layout="wide")
st.markdown("""<style>
.stApp{background:radial-gradient(circle at 95% 0%,#ffe3a8 0,transparent 32rem),radial-gradient(circle at 0% 35%,#dcefe0 0,transparent 30rem),#FAF8EF;color:#163E30}
.block-container{max-width:1280px;padding-top:2rem;padding-bottom:3rem}
[data-testid="stHeader"]{background:rgba(250,248,239,.95)}
h1,h2,h3{color:#163E30!important;font-family:Georgia,serif!important}
/* Restrict text overrides to readable surfaces; avoid recolouring button/tab text. */
[data-testid="stMain"] .stMarkdown p,[data-testid="stMain"] .stCaptionContainer p{color:#24483c}
[data-testid="stWidgetLabel"] p,[data-testid="stMain"] label p{color:#173e30!important;font-weight:650}
[data-testid="stTextArea"] textarea,[data-testid="stTextInput"] input{background:#fff!important;color:#163E30!important;-webkit-text-fill-color:#163E30!important;font-size:1.04rem!important;line-height:1.6!important;font-weight:550!important;border:1.5px solid #a7b9aa!important}
[data-testid="stTextArea"] textarea::placeholder,[data-testid="stTextInput"] input::placeholder{color:#697e70!important;opacity:1}
[data-testid="stTextArea"] textarea:focus,[data-testid="stTextInput"] input:focus{border-color:#16704d!important;box-shadow:0 0 0 2px #c4e6d1!important}
.brand{font-family:Georgia,serif;font-size:1.6rem;font-weight:bold}.brand em{color:#d84921}
.hero{padding:2rem 2.2rem;margin:.8rem 0 1.4rem;background:#fff;border:1px solid #e3e6da;border-radius:28px;box-shadow:0 22px 45px -30px rgba(22,62,48,.45)}
.hero small{background:#e3efe5;border-radius:99px;padding:.3rem .8rem;font-weight:700;color:#163E30}
.hero h1{font-size:clamp(2.5rem,5vw,4.4rem);line-height:1.04;letter-spacing:-.04em;margin:.8rem 0}
.hero p{color:#425d4e!important;max-width:650px;font-size:1.08rem;line-height:1.65}
.stTabs button[role="tab"]{font-weight:700;padding-left:.8rem;padding-right:.8rem}
.stTabs button[role="tab"] p{color:#173e30!important}
.stTabs button[aria-selected="true"]{background:#163E30;border-radius:12px 12px 0 0}
.stTabs button[aria-selected="true"] p{color:#fff!important}
[data-testid="stVerticalBlockBorderWrapper"]{background:#fff;border-radius:22px;border-color:#dbe1d5;box-shadow:0 18px 36px -28px rgba(22,62,48,.5)}
[data-testid="stMetric"]{background:#eef5ed;border-radius:16px;padding:.9rem 1.1rem}
[data-testid="stImage"] img,.stApp video{border-radius:16px}
[data-testid="stBaseButton-primary"],.stDownloadButton button{background:#FFCA56!important;color:#163E30!important;border:none!important;border-radius:99px!important;font-weight:700;box-shadow:0 8px 18px -10px rgba(180,120,0,.8)}
[data-testid="stBaseButton-primary"]:hover,.stDownloadButton button:hover{filter:brightness(1.06)}
[data-testid="stBaseButton-primary"]:disabled{opacity:.45}
.copy-preview{background:#f0f7f1;border-left:4px solid #26764e;border-radius:10px;padding:1rem 1.15rem;margin:.8rem 0;color:#163E30!important;font-size:1.1rem;line-height:1.7;font-weight:600;overflow-wrap:anywhere}
.toplink a{display:inline-flex;align-items:center;gap:.45rem;color:#163E30!important;background:white;border:1px solid #b9cbbd;border-radius:99px;padding:.45rem .8rem;text-decoration:none!important;font-weight:750}
.toplink a:hover{background:#e7f2e9}
@media(max-width:640px){.hero{padding:1.3rem}.block-container{padding-top:1rem}.hero h1{font-size:2.4rem}}
</style>""",unsafe_allow_html=True)

TRANSLATIONS = {
 "English": {
  "hero":"Turn targeted campaign briefs into finished static ads, carousels and silent short videos. Review the drafts, compare their performance and generate the next iteration.",
  "generate":"Generate", "library":"Creative library", "quality":"Quality checks", "performance":"Performance & iteration",
  "create":"Create a campaign", "city":"Target city", "landing":"Landing page URL", "workflow":"Workflow",
  "angles":"Angles", "formats":"Formats", "angle":"Angle", "persona":"Persona", "hook":"Hook", "support":"Supporting copy",
  "preview":"Campaign brief preview", "count":"Output count", "open_calc":"Open the Build 4 lunch calculator",
  "batch":"Batch campaign", "single":"Single custom brief", "render":"Rendering your briefs…"
 },
 "Deutsch": {



