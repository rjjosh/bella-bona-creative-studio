from __future__ import annotations
import csv, io, json, shutil, tempfile, uuid, html
from pathlib import Path
import streamlit as st
from engine import (ROOT, DEFAULT_URL, FORMATS, PERSONAS, load_briefs, customize,
    run_batch, read_csv, zip_dir, parse_performance, simulate_performance,
    rank_performance, select_winners, iterate_winners, write_csv, validate_url, clean_city)

st.set_page_config(page_title="Creative Studio · Bella&Bona",page_icon="🍋",layout="wide")
st.markdown("""<style>
@import url('https://fonts.googleapis.com/css2?family=Fraunces:opsz,wght@9..144,600;9..144,800&family=Inter:wght@400;500;600;700;800&display=swap');
:root{color-scheme:light;--ink:#12321f;--muted:#3f5a4b;--line:#c3d2c2;--green:#14432f;--sun:#ffc94a;--paper:#fbf8ef}
.stApp{background:radial-gradient(circle at 95% 0%,#ffe2a6 0,transparent 34rem),radial-gradient(circle at 0% 40%,#d9efdd 0,transparent 32rem),var(--paper);color:var(--ink);font-family:Inter,system-ui,sans-serif}
.block-container{max-width:1280px;padding-top:4.75rem;padding-bottom:3rem}
[data-testid="stHeader"]{background:var(--paper);border-bottom:1px solid #e4e8da}
/* Streamlit's own toolbar (share, GitHub, menu) stays readable */
[data-testid="stHeader"] *{color:var(--ink)!important}
h1,h2,h3,h4{color:var(--ink)!important;font-family:Fraunces,Georgia,serif!important}
/* Text: dark ink everywhere, including in Streamlit dark mode */
[data-testid="stMarkdownContainer"],[data-testid="stMarkdownContainer"] p,[data-testid="stMarkdownContainer"] li{color:var(--ink)}
[data-testid="stCaptionContainer"],[data-testid="stCaptionContainer"] p{color:var(--muted)!important;opacity:1!important}
[data-testid="stWidgetLabel"] p,[data-testid="stRadio"] label p,[data-testid="stCheckbox"] label p{color:var(--ink)!important;font-weight:650;opacity:1!important}
/* Inputs, dropdowns, upload box */
.stApp [data-baseweb="input"],.stApp [data-baseweb="base-input"],.stApp [data-baseweb="textarea"],.stApp [data-baseweb="select"]>div,.stApp [data-testid="stSelectbox"] div:has(>input),[data-testid="stFileUploaderDropzone"]{background:#fff!important;border-color:var(--line)!important;color:var(--ink)!important}
.stApp input,.stApp textarea,[data-baseweb="select"] *,[data-testid="stSelectbox"] *,[data-testid="stFileUploaderDropzone"] *{color:var(--ink)!important;-webkit-text-fill-color:var(--ink)!important}
.stApp [data-testid="stWidgetLabel"] p{-webkit-text-fill-color:var(--ink)}
[data-baseweb="popover"] *,[data-testid="stSelectboxVirtualDropdown"],[data-testid="stSelectboxVirtualDropdown"] *{background-color:#fff;color:var(--ink)!important}
[data-baseweb="popover"] li:hover,[data-baseweb="popover"] li:hover *,[role="option"]:hover,[role="option"]:hover *{background-color:#e3efe5!important}
[data-baseweb="tag"]{background:var(--green)!important}
[data-baseweb="tag"] *{color:#fff!important;-webkit-text-fill-color:#fff!important;fill:#fff!important}
[data-testid="stCode"] pre,[data-testid="stCode"] code{background:#eef4ea!important;color:var(--ink)!important}
[data-testid="stCode"] code *{color:var(--ink)!important}
[data-testid="stAlertContainer"]{background:#fff4cf!important}
[data-testid="stAlert"] *{color:var(--ink)!important}
[data-testid="stTextInputRootElement"],[data-testid="stTextInputRootElement"] *,[data-testid="stTextAreaRootElement"],[data-testid="stTextAreaRootElement"] *,[data-testid="stMultiSelect"] div:has(>input),[data-testid="stMultiSelect"] [role="group"]{background-color:#fff!important}
[data-testid="stTextInputRootElement"],[data-testid="stTextAreaRootElement"]{border:1.5px solid var(--line)!important}
/* Buttons: secondary = white pill, primary and downloads = yellow pill */
.stApp [data-testid^="stBaseButton-secondary"],.stApp [data-testid^="stBaseLinkButton"]{background:#fff!important;border:1.5px solid var(--line)!important;border-radius:99px!important}
.stApp [data-testid^="stBaseButton"] *,.stApp [data-testid^="stBaseLinkButton"] *{color:var(--ink)!important;font-weight:700}
.stApp [data-testid="stBaseButton-primary"],.stApp .stDownloadButton button{background:var(--sun)!important;border:none!important;border-radius:99px!important;box-shadow:0 10px 20px -12px rgba(170,110,0,.9)}
.stApp button:hover:not(:disabled),.stApp [data-testid^="stBaseLinkButton"]:hover{filter:brightness(.97);transform:translateY(-1px)}
.stApp button:disabled{opacity:.5}
/* Top bar */
.brand{display:flex;align-items:center;gap:.6rem;font:800 1.55rem Fraunces,Georgia,serif;color:var(--ink);flex-wrap:wrap}
.brand em{color:#c43f19;font-style:normal}
.brand .logo{display:grid;place-items:center;width:2.6rem;height:2.6rem;border-radius:14px;background:var(--sun);font-size:1.4rem}
.brand small{font:500 .9rem Inter,system-ui;color:var(--muted)}
.toplinks{display:flex;gap:.5rem;justify-content:flex-end;flex-wrap:wrap}
.toplinks a{display:inline-flex;align-items:center;gap:.45rem;min-height:2.5rem;color:var(--ink)!important;background:#fff;border:1.5px solid var(--line);border-radius:99px;padding:.35rem .95rem;text-decoration:none!important;font-weight:700;font-size:.92rem}
.toplinks a.dark{background:var(--green);border-color:var(--green);color:#fff!important}
.toplinks a:hover{transform:translateY(-1px);box-shadow:0 8px 16px -10px rgba(18,50,31,.6)}
/* Hero */
.hero{padding:2.4rem 2.6rem;margin:1rem 0 1.4rem;background:linear-gradient(135deg,#14432f,#1f6446);border-radius:30px;box-shadow:0 26px 50px -30px rgba(18,50,31,.8)}
.hero small{background:var(--sun);color:#12321f;border-radius:99px;padding:.35rem .85rem;font-weight:800;letter-spacing:.04em}
.stApp .hero h1{color:#fff!important;font-size:clamp(2.3rem,5vw,4.2rem);line-height:1.06;letter-spacing:-.03em;margin:.9rem 0 .4rem}
.stApp .hero h1 em{color:var(--sun);font-style:normal}
.stApp .hero p{color:#eaf4ec!important;max-width:680px;font-size:1.1rem;line-height:1.65;margin:0}
/* Tabs */
.stTabs [role="tablist"]{gap:.4rem;flex-wrap:wrap}
.stTabs [role="tab"]{background:#fff;border:1.5px solid var(--line);border-radius:99px;padding:.35rem 1.1rem;height:auto}
.stTabs [role="tab"] p{color:var(--ink)!important;font-weight:700}
.stTabs [role="tab"][aria-selected="true"]{background:var(--green);border-color:var(--green)}
.stTabs [role="tab"][aria-selected="true"] p{color:#fff!important}
.stTabs [data-baseweb="tab-highlight"],.stTabs [data-baseweb="tab-border"],.stTabs .react-aria-SelectionIndicator{display:none}
/* Cards */
[data-testid="stVerticalBlockBorderWrapper"]{background:#fff;border-radius:22px;border-color:#dbe1d5;box-shadow:0 18px 36px -28px rgba(22,62,48,.5)}
[data-testid="stMetric"]{background:#eaf3e9;border-radius:16px;padding:.9rem 1.1rem}
[data-testid="stMetric"] *{color:var(--ink)!important}
[data-testid="stImage"] img,.stApp video{border-radius:16px}
.copy-preview{background:#f0f7f1;border-left:4px solid #26764e;border-radius:10px;padding:1rem 1.15rem;margin:.8rem 0;color:var(--ink);font-size:1.1rem;line-height:1.7;font-weight:600;overflow-wrap:anywhere}
@media(max-width:640px){.hero{padding:1.4rem}.toplinks{justify-content:flex-start}}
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
  "hero":"Erstelle aus gezielten Kampagnen-Briefings fertige Bildanzeigen, Karussells und kurze Videos ohne Ton. Prüfe Entwürfe, vergleiche Ergebnisse und entwickle die nächste Variante.",
  "generate":"Erstellen", "library":"Kreativbibliothek", "quality":"Qualitätsprüfung", "performance":"Performance & Optimierung",
  "create":"Kampagne erstellen", "city":"Zielstadt", "landing":"Landingpage-URL", "workflow":"Arbeitsablauf",
  "angles":"Werbeansätze", "formats":"Formate", "angle":"Werbeansatz", "persona":"Zielgruppe", "hook":"Aufhänger", "support":"Ergänzender Anzeigentext",
  "preview":"Vorschau des Kampagnen-Briefings", "count":"Anzahl der Ergebnisse", "open_calc":"Lunch-Rechner (Build 4) öffnen",
  "batch":"Gesamte Kampagne", "single":"Einzelnes Briefing", "render":"Briefings werden erstellt…"
 }
}
if "ui_language" not in st.session_state: st.session_state.ui_language = "English"

def t(key): return TRANSLATIONS[st.session_state.ui_language][key]
def tr(en,de): return de if st.session_state.ui_language=="Deutsch" else en
def fmt_name(f): return tr(f.title(),{"all":"Alle","static":"Bildanzeige","carousel":"Karussell","video":"Video"}.get(f.lower(),f.title()))

SAMPLE=ROOT/"sample_campaign"
if "run" not in st.session_state:
    st.session_state.run=str(SAMPLE)
if "workdir" not in st.session_state:
    st.session_state.workdir=tempfile.mkdtemp(prefix="bb-creative-")
if "feedback" not in st.session_state: st.session_state.feedback=None
if "feedback_origin" not in st.session_state: st.session_state.feedback_origin=""
if "reviewed" not in st.session_state:st.session_state.reviewed=set()

def current():return Path(st.session_state.run)
def get_rows(p):return read_csv(p/"manifest.csv") if (p/"manifest.csv").is_file() else []
def new_run(briefs,formats,url):
    run=Path(st.session_state.workdir)/uuid.uuid4().hex[:12]
    progress=st.progress(0,text=t("render"))
    def update(i,n,cid,status):progress.progress(i/n,text=f"{i} / {n} · {cid} · {status}")
    rows,qa=run_batch(briefs,formats,run,url,update)
    progress.empty()
    old=current()
    st.session_state.run=str(run)
    st.session_state.feedback=None;st.session_state.feedback_origin=""
    st.session_state.reviewed=set()
    if old!=SAMPLE and old!=run and Path(st.session_state.workdir) in old.parents:shutil.rmtree(old,ignore_errors=True)
    st.session_state.last_result=f"Generated {len(rows)} / {len(qa)} creatives. {len(qa)-len(rows)} blocked by quality checks."
    st.rerun()

GITHUB_URL="https://github.com/rjjosh/bella-bona-creative-studio"
GITHUB_ICON='''<svg aria-hidden="true" viewBox="0 0 24 24" width="19" height="19" fill="currentColor"><path d="M12 .5a11.5 11.5 0 0 0-3.64 22.41c.58.1.79-.25.79-.56v-2.2c-3.22.7-3.9-1.37-3.9-1.37-.52-1.33-1.28-1.68-1.28-1.68-1.05-.72.08-.7.08-.7 1.16.08 1.77 1.19 1.77 1.19 1.03 1.77 2.7 1.26 3.36.96.1-.75.4-1.26.74-1.55-2.57-.29-5.27-1.28-5.27-5.68 0-1.26.45-2.28 1.19-3.08-.12-.29-.52-1.46.11-3.04 0 0 .97-.31 3.16 1.18a10.9 10.9 0 0 1 5.75 0c2.2-1.49 3.16-1.18 3.16-1.18.63 1.58.23 2.75.11 3.04.74.8 1.19 1.82 1.19 3.08 0 4.41-2.7 5.38-5.28 5.67.42.37.79 1.08.79 2.18v3.23c0 .31.21.67.8.56A11.5 11.5 0 0 0 12 .5Z"/></svg>'''

top_left, top_lang, top_links = st.columns([4,2,4],vertical_alignment="center")
with top_left:
    st.markdown('<div class="brand"><span class="logo">🍋</span><span>Bella<em>&amp;</em>Bona<br><small>Creative Studio</small></span></div>',unsafe_allow_html=True)
with top_lang:
    st.radio("🌐 Language / Sprache",["English","Deutsch"],key="ui_language",horizontal=True,
             format_func=lambda x:{"English":"🇬🇧 EN","Deutsch":"🇩🇪 DE"}[x])
with top_links:
    st.markdown(f'''<div class="toplinks"><a class="dark" href="{GITHUB_URL}" target="_blank" rel="noopener noreferrer">{GITHUB_ICON.replace('fill="currentColor"','fill="#ffffff"')} GitHub ↗</a><a href="{DEFAULT_URL}" target="_blank" rel="noopener noreferrer">🧮 {tr("Lunch calculator","Lunch-Rechner")} ↗</a></div>''',unsafe_allow_html=True)
hero_badge=tr("INDEPENDENT CASE STUDY · BUILD 3","UNABHÄNGIGE FALLSTUDIE · BUILD 3")
hero_title=tr("One brief.<br>Many ways to <em>win attention.</em>","Ein Briefing.<br>Viele Wege, <em>aufzufallen.</em>")
st.markdown(f'<div class="hero"><small>{hero_badge}</small><h1>{hero_title}</h1><p>{t("hero")}</p></div>',unsafe_allow_html=True)
if st.session_state.get("last_result"): st.success(st.session_state.pop("last_result"))

pg=st.tabs(["✨ "+t("generate"),"🖼️ "+t("library"),"✅ "+t("quality"),"📈 "+t("performance")])
with pg[0]:
    st.subheader(t("create"))
    st.caption(tr("German ad copy for a German launch. No API key, ad account or external publishing.","Deutsche Anzeigentexte für den Start in Deutschland. Kein API-Schlüssel, Werbekonto oder externe Veröffentlichung."))
    l,r=st.columns([1,1],gap="large")
    with l:
        city=st.text_input(t("city"),"Nürnberg",max_chars=45,key="city")
        landing=st.text_input(t("landing"),DEFAULT_URL,key="landing")
        try:
            briefs=load_briefs(city);validate_url(landing);valid=True
        except ValueError as e:
            st.error(str(e));briefs=load_briefs();valid=False
        mode=st.radio(t("workflow"),["Batch campaign","Single custom brief"],horizontal=True,format_func=lambda x: t("batch") if x=="Batch campaign" else t("single"),key="mode")
        if mode=="Batch campaign":
            angles=st.multiselect(t("angles"),[b.angle for b in briefs],default=[b.angle for b in briefs],key="angles")
            selected=[b for b in briefs if b.angle in angles]
            formats=st.multiselect(t("formats"),FORMATS,default=list(FORMATS),format_func=fmt_name,key="formats")
            if selected:st.caption(" · ".join(sorted(set(b.persona for b in selected))))
        else:
            angle=st.selectbox(t("angle"),[b.angle for b in briefs],key="angle")
            base=next(b for b in briefs if b.angle==angle)
            persona=st.selectbox(t("persona"),PERSONAS,index=PERSONAS.index(base.persona),key=f"p-{base.id}")
            hook=st.text_input(t("hook"),base.hook,max_chars=115,key=f"hook-{base.id}")
            body=st.text_area(t("support"),base.sub,max_chars=180,key=f"body-{base.id}")
            selected=[customize(base,persona,hook,body)]
            formats=st.multiselect(t("formats"),FORMATS,default=["static"],key="custom_formats",format_func=fmt_name)
        disabled=not(valid and selected and formats)
        total=len(selected)*len(formats)
        pressed=st.button(tr(f"Generate {total} creative{'s' if total!=1 else ''}",f"{total} Anzeige{'n' if total!=1 else ''} erstellen"),type="primary",disabled=disabled,key="generate")
        if pressed and not disabled:
            new_run(selected,formats,landing)
    with r:
        with st.container(border=True):
            st.subheader(t("preview"))
            st.metric(t("count"),len(selected)*len(formats))
            if selected:
                first=selected[0]
                preview_path=ROOT/"assets"/"photos"/(first.visual+".webp")
                if preview_path.is_file():
                    st.image(str(preview_path),use_container_width=True)
                else:
                    st.warning(f"Preview image missing: {preview_path.name}. Check assets/photos/ in GitHub.")
                st.markdown("**"+first.hook+"**")
                st.markdown('<div class="copy-preview">'+html.escape(first.sub)+'</div>',unsafe_allow_html=True)
                st.caption(first.persona+" · "+first.angle+tr(" · Visual: AI illustration"," · Bild: KI-Illustration"))
            st.caption(tr("Each carousel contains 3 cards plus a PDF. Each MP4 contains 3 scenes over 9 seconds. All assets remain drafts.","Jedes Karussell enthält 3 Karten und ein PDF. Jedes MP4 zeigt 3 Szenen in 9 Sekunden. Alle Dateien bleiben Entwürfe."))
    st.link_button(t("open_calc"),DEFAULT_URL)

root=current()
rows=get_rows(root)
qa=read_csv(root/"qa_report.csv") if (root/"qa_report.csv").is_file() else []
with pg[1]:
    st.subheader(t("library"))
    st.caption(tr("Pre-rendered campaign","Vorbereitete Kampagne") if root==SAMPLE else tr("Your latest generation","Deine letzte Erstellung"))
    a,b,c=st.columns(3)
    a.metric(tr("Finished creatives","Fertige Anzeigen"),len(rows));b.metric(t("angles"),len({x["angle"] for x in rows}));c.metric(t("formats"),len({x["format"] for x in rows}))
    if rows:
        a,b=st.columns([2,1])
        with a:
            filt=st.selectbox(tr("Filter by format","Nach Format filtern"),["All",*FORMATS],format_func=fmt_name,key="filter")
        with b:
            st.download_button(tr("Download all creative files (ZIP)","Alle Dateien herunterladen (ZIP)"),data=zip_dir(root),file_name="BellaBona-Creative-Campaign.zip",mime="application/zip",key="all_assets")
        filtered=[r for r in rows if filt=="All" or r["format"]==filt]
        cols=st.columns(3)
        for i,row in enumerate(filtered):
            with cols[i%3]:
                with st.container(border=True):
                    st.image(str(root/row["preview"]),use_container_width=True)
                    st.caption(f'{row["creative_id"]} · {fmt_name(row["format"])}')
                    st.markdown("**"+row["hook"]+"**")
                    st.caption(row["angle"]+" · "+row["persona"])
        st.divider()
        choice=st.selectbox(tr("Inspect a finished creative","Fertige Anzeige ansehen"),[r["creative_id"] for r in rows],key="inspect")
        detail=next(r for r in rows if r["creative_id"]==choice)
        dl,dr=st.columns([1,1],gap="large")
        with dl:
            fs=[root/f for f in detail["files"].split(" | ")]
            if detail["format"]=="video":st.video(str(fs[0]))
            elif detail["format"]=="carousel":
                cs=st.columns(3)
                for col,f in zip(cs,fs):col.image(str(f))
            else:st.image(str(fs[0]),use_container_width=True)
            st.download_button(tr("Download selected ad folder","Ausgewählten Anzeigenordner herunterladen"),zip_dir(fs[0].parent),file_name=choice+".zip",mime="application/zip",key="selectdl")
        with dr:
            st.markdown("### "+detail["hook"])
            st.write(detail["ad_copy"]);st.write("**"+t("persona")+":** "+detail["persona"]);st.write("**"+t("angle")+":** "+detail["angle"])
            st.code(detail["landing_page"],language=None);st.caption(tr("UTM link is for the proposed ad destination; the app does not run ads or collect platform analytics.","Der UTM-Link ist für das geplante Anzeigenziel; die App schaltet keine Anzeigen und erfasst keine Plattformdaten."))
            st.write(tr("**Status:** Draft · human review required","**Status:** Entwurf · manuelle Prüfung erforderlich"))
            st.caption(detail["visual_origin"])
        st.download_button(tr("Download creative manifest","Anzeigenverzeichnis herunterladen"), (root/"manifest.csv").read_bytes(), "manifest.csv","text/csv")
    else:st.warning(tr("No finished outputs. See Quality checks for blocked briefs.","Keine fertigen Ergebnisse. Blockierte Briefings stehen unter Qualitätsprüfung."))

with pg[2]:
    st.subheader(tr("Quality gate","Qualitätskontrolle"))
    st.caption(tr("Automated checks before export: required brief fields, allowed angle/visual assets, suspect testimonials and claims, text fitting, file decoding and media dimensions. Rule-based checks cannot prove truth or brand approval.","Automatische Prüfungen vor dem Export: Pflichtfelder, erlaubte Motive, fragwürdige Kundenstimmen und Aussagen, Textlänge, Dateien und Maße. Regelbasierte Prüfungen belegen weder Wahrheit noch Markenfreigabe."))
    if qa:
        st.dataframe(qa,use_container_width=True,hide_index=True)
        st.download_button(tr("Download QA report","QA-Bericht herunterladen"),(root/"qa_report.csv").read_bytes(),"qa_report.csv","text/csv")
    if rows:
        choice_q=st.selectbox(tr("Human review","Manuelle Prüfung"),[r["creative_id"] for r in rows],key="q_select")
        review_row=next(r for r in rows if r["creative_id"]==choice_q)
        st.image(str(root/review_row["preview"]),width=270)
        st.checkbox(tr("Copy accurately reflects the product brief","Der Text entspricht dem Produktbriefing"),key=f"claims_{choice_q}")
        st.checkbox(tr("Imagery is clearly illustrative, not a real customer, employee or product photo","Bilder sind klar illustrativ, keine echten Kunden-, Mitarbeiter- oder Produktfotos"),key=f"images_{choice_q}")
        st.checkbox(tr("Visual appearance, CTA and placement safe areas reviewed","Optik, Call-to-Action und Sicherheitsabstände geprüft"),key=f"brand_{choice_q}")
        ready=all(st.session_state.get(f"{k}_{choice_q}") for k in ("claims","images","brand"))
        if st.button(tr("Record human review (session only)","Prüfung speichern (nur diese Sitzung)"),disabled=not ready):
            st.session_state.reviewed.add(choice_q)
        done=f"{len(st.session_state.reviewed)} / {len(rows)}"
        st.write(tr(f"{done} human reviews recorded this session. Even reviewed assets remain unsent drafts.",f"{done} Prüfungen in dieser Sitzung gespeichert. Auch geprüfte Dateien bleiben unversendete Entwürfe."))
        if st.session_state.reviewed:
            out=io.StringIO();w=csv.writer(out);w.writerow(["creative_id","human_review","publish_status"])
            for item in sorted(st.session_state.reviewed):w.writerow([item,"REVIEWED_IN_DEMO","DRAFT_ONLY"])
            st.download_button(tr("Export review checklist","Prüfliste exportieren"),out.getvalue(),"human_review.csv","text/csv")

with pg[3]:
    st.subheader(tr("Test, learn, regenerate","Testen, lernen, neu erstellen"))
    st.write(tr("Import creative-level metrics after an approved campaign, or use explicit simulated results to demonstrate the feedback loop. Rank by cost per qualified lead, falling back to cost per calculator lead when qualification is absent.","Importiere Kennzahlen je Anzeige nach einer freigegebenen Kampagne oder nutze simulierte Ergebnisse als Demo. Sortiert wird nach Kosten pro qualifiziertem Lead, sonst nach Kosten pro Rechner-Lead."))
    st.info(tr("Case-study run: no ads have been launched. Simulated metrics are fabricated fixtures, not measured campaign results.","Fallstudie: Es wurden keine Anzeigen geschaltet. Simulierte Werte sind erfunden und keine gemessenen Ergebnisse."))
    if rows:
        st.download_button(tr("Download metrics CSV template","CSV-Vorlage herunterladen"),(root/"performance_template.csv").read_bytes(),"performance_template.csv","text/csv")
        source=st.radio(tr("Results source","Datenquelle"),["Simulated test data","Upload campaign CSV"],horizontal=True,key="source",
            format_func=lambda x:tr(x,"Simulierte Testdaten" if x=="Simulated test data" else "Kampagnen-CSV hochladen"))
        if source=="Simulated test data":
            if st.button(tr("Load simulated performance","Simulierte Ergebnisse laden")):
                st.session_state.feedback=simulate_performance(rows);st.session_state.feedback_origin="SIMULATED · NOT REAL"
        else:
            upload=st.file_uploader(tr("Upload completed metrics CSV","Ausgefüllte CSV hochladen"),type=["csv"])
            if upload and st.button(tr("Validate imported performance","Importierte Daten prüfen")):
                try:
                    parsed=list(csv.DictReader(io.StringIO(upload.getvalue().decode("utf-8-sig"))))
                    parse_performance(parsed,rows)
                    st.session_state.feedback=parsed;st.session_state.feedback_origin="USER-IMPORTED · UNVERIFIED"
                except Exception as e:st.error(str(e))
        if st.session_state.feedback is not None:
            try:
                results=parse_performance(st.session_state.feedback,rows)
                ranked=rank_performance(results);winners=select_winners(ranked)
                st.markdown("**"+st.session_state.feedback_origin+"**")
                st.caption(tr("Eligibility: 1,000+ impressions, 2+ calculator leads, positive spend. Rank by CPQL, then CPL if no qualified leads; maximum one winner per angle. Directional, not statistical significance.","Voraussetzung: 1.000+ Impressionen, 2+ Rechner-Leads, Ausgaben über 0. Sortiert nach CPQL, sonst CPL; höchstens ein Gewinner je Ansatz. Nur ein Richtwert, nicht statistisch signifikant."))
                if ranked:st.dataframe(ranked,hide_index=True,use_container_width=True)
                st.markdown(tr("#### Next batch candidates","#### Kandidaten für die nächste Runde"))
                if not winners:st.warning(tr("No eligible creatives yet. Collect more data before deciding.","Noch keine geeigneten Anzeigen. Sammle erst mehr Daten."))
                else:
                    for x in winners:
                        st.write(f'{x["creative_id"]} · {x["angle"]} · '+(f'€{x["cpql_eur"]:.2f} / qualified lead' if x["cpql_eur"] is not None else f'€{x["cpl_eur"]:.2f} / calculator lead'))
                    children=iterate_winners(root,winners)
                    st.caption(tr("Next batch: use an alternate hook and supporting copy, change the layout treatment, preserve the parent creative ID, re-run the quality gate.","Nächste Runde: anderer Aufhänger und Text, neues Layout, ID der Ursprungsanzeige behalten, Qualitätsprüfung wiederholen."))
                    for child in children:st.write("→ "+child.hook)
                    if st.button(tr(f"Render {len(children)*3} winner variations",f"{len(children)*3} Gewinner-Varianten erstellen"),type="primary"):
                        new_run(children,list(FORMATS),landing)
            except ValueError as e:st.error(str(e))
    else:st.warning(tr("Generate an eligible creative batch first.","Erstelle zuerst eine passende Anzeigenserie."))

st.divider()
st.caption(tr("Independent Bella&Bona internship case study · AI-assisted creative assets · Demo only · No messages, calls, advertisements or real leads are created.","Unabhängige Bella&Bona-Praktikumsfallstudie · KI-gestützte Anzeigen · Nur Demo · Es entstehen keine Nachrichten, Anrufe, Anzeigen oder echten Leads."))
