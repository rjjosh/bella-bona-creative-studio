from __future__ import annotations
import csv, io, json, shutil, tempfile, uuid
from pathlib import Path
import streamlit as st
from engine import (ROOT, DEFAULT_URL, FORMATS, PERSONAS, load_briefs, customize,
    run_batch, read_csv, zip_dir, parse_performance, simulate_performance,
    rank_performance, select_winners, iterate_winners, write_csv, validate_url, clean_city)

st.set_page_config(page_title="Creative Studio · Bella&Bona",page_icon="🍋",layout="wide")
st.markdown("""<style>
.stApp{background:radial-gradient(circle at 95% 0%,#ffe3a8 0,transparent 32rem),radial-gradient(circle at 0% 35%,#dcefe0 0,transparent 30rem),#FAF8EF;color:#163E30}
.block-container{max-width:1280px;padding-top:4rem;padding-bottom:3rem}
[data-testid="stHeader"]{background:transparent}
h1,h2,h3{color:#163E30;font-family:Georgia,serif!important}
.stApp p,.stApp label{color:#163E30}
.brand{font-family:Georgia,serif;font-size:1.6rem;font-weight:bold}.brand em{color:#d84921}
.hero{padding:2rem 2.2rem;margin:.8rem 0 1.4rem;background:#fff;border:1px solid #e3e6da;border-radius:28px;box-shadow:0 22px 45px -30px rgba(22,62,48,.45)}
.hero small{background:#e3efe5;border-radius:99px;padding:.3rem .8rem;font-weight:700}
.hero h1{font-size:clamp(2.5rem,5vw,4.4rem);line-height:1.04;letter-spacing:-.04em;margin:.8rem 0}
.hero p{color:#53675d;max-width:650px;font-size:1.08rem}
.stTabs button[role="tab"]{font-weight:700;padding-left:.8rem;padding-right:.8rem}
.stTabs button[aria-selected="true"]{background:#163E30;border-radius:12px 12px 0 0}
.stTabs button[aria-selected="true"] p{color:#fff}
[data-testid="stVerticalBlockBorderWrapper"]{background:#fff;border-radius:22px;border-color:#dbe1d5;box-shadow:0 18px 36px -28px rgba(22,62,48,.5)}
[data-testid="stMetric"]{background:#eef5ed;border-radius:16px;padding:.9rem 1.1rem}
[data-testid="stImage"] img,.stApp video{border-radius:16px}
[data-testid="stBaseButton-primary"],.stDownloadButton button{background:#FFCA56!important;color:#163E30!important;border:none!important;border-radius:99px!important;font-weight:700;box-shadow:0 8px 18px -10px rgba(180,120,0,.8)}
[data-testid="stBaseButton-primary"]:hover,.stDownloadButton button:hover{filter:brightness(1.06)}
[data-testid="stBaseButton-primary"]:disabled{opacity:.45}
</style>""",unsafe_allow_html=True)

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
    progress=st.progress(0,text="Rendering your briefs…")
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

st.markdown('<div class="brand">Bella<em>&amp;</em>Bona <span style="font:400 15px system-ui;color:#52675b"> / Creative Studio</span></div>',unsafe_allow_html=True)
st.markdown('<div class="hero"><small>INDEPENDENT CASE STUDY · BUILD 3</small><h1>One brief.<br>Many ways to <em style="color:#d84921">win attention.</em></h1><p>Turn targeted campaign briefs into finished static ads, carousels and silent short videos. Review the drafts, compare their performance and generate the next iteration.</p></div>',unsafe_allow_html=True)
if st.session_state.get("last_result"): st.success(st.session_state.pop("last_result"))

pg=st.tabs(["Generate","Creative library","Quality checks","Performance & iteration"])
with pg[0]:
    st.subheader("Create a campaign")
    st.caption("German ad copy for a German launch. No API key, ad account or external publishing.")
    l,r=st.columns([1,1],gap="large")
    with l:
        city=st.text_input("Target city","Nürnberg",max_chars=45)
        landing=st.text_input("Landing page URL",DEFAULT_URL)
        try:
            briefs=load_briefs(city);validate_url(landing);valid=True
        except ValueError as e:
            st.error(str(e));briefs=load_briefs();valid=False
        mode=st.radio("Workflow",["Batch campaign","Single custom brief"],horizontal=True)
        if mode=="Batch campaign":
            angles=st.multiselect("Angles",[b.angle for b in briefs],default=[b.angle for b in briefs])
            selected=[b for b in briefs if b.angle in angles]
            formats=st.multiselect("Formats",FORMATS,default=list(FORMATS),format_func=str.title)
            if selected:st.caption(" · ".join(sorted(set(b.persona for b in selected))))
        else:
            angle=st.selectbox("Angle",[b.angle for b in briefs])
            base=next(b for b in briefs if b.angle==angle)
            persona=st.selectbox("Persona",PERSONAS,index=PERSONAS.index(base.persona),key=f"p-{base.id}")
            hook=st.text_input("Hook",base.hook,max_chars=115,key=f"hook-{base.id}")
            body=st.text_area("Supporting copy",base.sub,max_chars=180,key=f"body-{base.id}")
            selected=[customize(base,persona,hook,body)]
            formats=st.multiselect("Formats",FORMATS,default=["static"],key="custom_formats",format_func=str.title)
        disabled=not(valid and selected and formats)
        total=len(selected)*len(formats)
        pressed=st.button(f"Generate {total} creative{'s' if total!=1 else ''}",type="primary",disabled=disabled,key="generate")
        if pressed and not disabled:
            new_run(selected,formats,landing)
    with r:
        with st.container(border=True):
            st.subheader("Campaign brief preview")
            st.metric("Output count",len(selected)*len(formats))
            if selected:
                first=selected[0]
                st.image(str(ROOT/"assets"/"photos"/(first.visual+".webp")),use_container_width=True)
                st.markdown("**"+first.hook+"**")
                st.write(first.sub)
                st.caption(first.persona+" · "+first.angle+" · Visual: AI illustration")
            st.caption("Each carousel contains 3 cards plus a PDF. Each MP4 contains 3 scenes over 9 seconds. All assets remain drafts.")
    st.link_button("Open the Build 4 lunch calculator",DEFAULT_URL)

root=current()
rows=get_rows(root)
qa=read_csv(root/"qa_report.csv") if (root/"qa_report.csv").is_file() else []
with pg[1]:
    st.subheader("Creative library")
    st.caption("Pre-rendered campaign" if root==SAMPLE else "Your latest generation")
    a,b,c=st.columns(3)
    a.metric("Finished creatives",len(rows));b.metric("Angles",len({x["angle"] for x in rows}));c.metric("Formats",len({x["format"] for x in rows}))
    if rows:
        a,b=st.columns([2,1])
        with a:
            filt=st.selectbox("Filter by format",["All",*FORMATS],format_func=str.title)
        with b:
            st.download_button("Download all creative files (ZIP)",data=zip_dir(root),file_name="BellaBona-Creative-Campaign.zip",mime="application/zip",key="all_assets")
        filtered=[r for r in rows if filt=="All" or r["format"]==filt]
        cols=st.columns(3)
        for i,row in enumerate(filtered):
            with cols[i%3]:
                with st.container(border=True):
                    st.image(str(root/row["preview"]),use_container_width=True)
                    st.caption(f'{row["creative_id"]} · {row["format"].title()}')
                    st.markdown("**"+row["hook"]+"**")
                    st.caption(row["angle"]+" · "+row["persona"])
        st.divider()
        choice=st.selectbox("Inspect a finished creative",[r["creative_id"] for r in rows])
        detail=next(r for r in rows if r["creative_id"]==choice)
        dl,dr=st.columns([1,1],gap="large")
        with dl:
            fs=[root/f for f in detail["files"].split(" | ")]
            if detail["format"]=="video":st.video(str(fs[0]))
            elif detail["format"]=="carousel":
                cs=st.columns(3)
                for col,f in zip(cs,fs):col.image(str(f))
            else:st.image(str(fs[0]),use_container_width=True)
            st.download_button("Download selected ad folder",zip_dir(fs[0].parent),file_name=choice+".zip",mime="application/zip",key="selectdl")
        with dr:
            st.markdown("### "+detail["hook"])
            st.write(detail["ad_copy"]);st.write("**Persona:** "+detail["persona"]);st.write("**Angle:** "+detail["angle"])
            st.code(detail["landing_page"],language=None);st.caption("UTM link is for the proposed ad destination; the app does not run ads or collect platform analytics.")
            st.write("**Status:** Draft · human review required")
            st.caption(detail["visual_origin"])
        st.download_button("Download creative manifest", (root/"manifest.csv").read_bytes(), "manifest.csv","text/csv")
    else:st.warning("No finished outputs. See Quality checks for blocked briefs.")

with pg[2]:
    st.subheader("Quality gate")
    st.caption("Automated checks before export: required brief fields, allowed angle/visual assets, suspect testimonials and claims, text fitting, file decoding and media dimensions. Rule-based checks cannot prove truth or brand approval.")
    if qa:
        st.dataframe(qa,use_container_width=True,hide_index=True)
        st.download_button("Download QA report",(root/"qa_report.csv").read_bytes(),"qa_report.csv","text/csv")
    if rows:
        choice_q=st.selectbox("Human review",[r["creative_id"] for r in rows],key="q_select")
        review_row=next(r for r in rows if r["creative_id"]==choice_q)
        st.image(str(root/review_row["preview"]),width=270)
        st.checkbox("Copy accurately reflects the product brief",key=f"claims_{choice_q}")
        st.checkbox("Imagery is clearly illustrative, not a real customer, employee or product photo",key=f"images_{choice_q}")
        st.checkbox("Visual appearance, CTA and placement safe areas reviewed",key=f"brand_{choice_q}")
        ready=all(st.session_state.get(f"{k}_{choice_q}") for k in ("claims","images","brand"))
        if st.button("Record human review (session only)",disabled=not ready):
            st.session_state.reviewed.add(choice_q)
        st.write(f"{len(st.session_state.reviewed)} / {len(rows)} human reviews recorded this session. Even reviewed assets remain unsent drafts.")
        if st.session_state.reviewed:
            out=io.StringIO();w=csv.writer(out);w.writerow(["creative_id","human_review","publish_status"])
            for item in sorted(st.session_state.reviewed):w.writerow([item,"REVIEWED_IN_DEMO","DRAFT_ONLY"])
            st.download_button("Export review checklist",out.getvalue(),"human_review.csv","text/csv")

with pg[3]:
    st.subheader("Test, learn, regenerate")
    st.write("Import creative-level metrics after an approved campaign, or use explicit simulated results to demonstrate the feedback loop. Rank by cost per qualified lead, falling back to cost per calculator lead when qualification is absent.")
    st.info("Case-study run: no ads have been launched. Simulated metrics are fabricated fixtures, not measured campaign results.")
    if rows:
        st.download_button("Download metrics CSV template",(root/"performance_template.csv").read_bytes(),"performance_template.csv","text/csv")
        source=st.radio("Results source",["Simulated test data","Upload campaign CSV"],horizontal=True)
        if source=="Simulated test data":
            if st.button("Load simulated performance"):
                st.session_state.feedback=simulate_performance(rows);st.session_state.feedback_origin="SIMULATED · NOT REAL"
        else:
            upload=st.file_uploader("Upload completed metrics CSV",type=["csv"])
            if upload and st.button("Validate imported performance"):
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
                st.caption("Eligibility: 1,000+ impressions, 2+ calculator leads, positive spend. Rank by CPQL, then CPL if no qualified leads; maximum one winner per angle. Directional, not statistical significance.")
                if ranked:st.dataframe(ranked,hide_index=True,use_container_width=True)
                st.markdown("#### Next batch candidates")
                if not winners:st.warning("No eligible creatives yet. Collect more data before deciding.")
                else:
                    for x in winners:
                        st.write(f'{x["creative_id"]} · {x["angle"]} · '+(f'€{x["cpql_eur"]:.2f} / qualified lead' if x["cpql_eur"] is not None else f'€{x["cpl_eur"]:.2f} / calculator lead'))
                    children=iterate_winners(root,winners)
                    st.caption("Next batch: use an alternate hook and supporting copy, change the layout treatment, preserve the parent creative ID, re-run the quality gate.")
                    for child in children:st.write("→ "+child.hook)
                    if st.button(f"Render {len(children)*3} winner variations",type="primary"):
                        new_run(children,list(FORMATS),landing)
            except ValueError as e:st.error(str(e))
    else:st.warning("Generate an eligible creative batch first.")

st.divider()
st.caption("Independent Bella&Bona internship case study · AI-assisted creative assets · Demo only · No messages, calls, advertisements or real leads are created.")
