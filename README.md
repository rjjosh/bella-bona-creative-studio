# Bella&Bona · Creative Studio

AI-assisted internship case study, Build 3. A repeatable brief-to-creative pipeline for a hypothetical Nuremberg launch, with a working local browser application and a Streamlit deployment option. It produces **drafts only**. All people, food imagery, and mock performance data are illustrative, not actual customers, employees, product photography or campaign results.

## Open the finished work first

Inside the full package, open `sample_campaign/gallery.html` in your browser. The folder contains 30 finished creatives: 10 static PNGs, 10 three-card carousel sets (also in PDF), and 10 nine-second MP4s. `manifest.csv` includes the persona, angle, hook, primary ad copy, format, destination URL and file paths for each creative. `qa_report.csv` contains automated checks.

## Run the application on your Mac (recommended, no Streamlit required)

Install Python 3.10+ first. Unzip the full package, open Terminal in the extracted folder (you can type `cd ` then drag the folder into Terminal), and run these commands **one line at a time**:

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements-local.txt
python studio.py
```

Open http://127.0.0.1:8765 if it does not open automatically. If FFmpeg is installed it uses that; otherwise imageio-ffmpeg supplies the executable. Stop the local server with Ctrl+C. This app binds only to your computer (not a public service).

- **Generate:** choose a city, campaign angles and formats (default 10 × 3), or select a single brief with a persona, custom hook, supporting copy and format. Press Generate. Watch progress.
- **Creative library:** preview the latest outputs, play a video, inspect a carousel and download the entire campaign plus manifest.
- **Quality checks:** inspect technical passes or blocked briefs. A pass never substitutes for human factual, brand and placement review.
- **Performance & iteration:** load simulated data or upload a completed metrics template. Select the highest-ranked eligible angles and generate the next batch; parent IDs link children to originals.

## Option: deploy on your own Streamlit account

Use the smaller Streamlit deployment ZIP if you only want the source (the sample campaign is not included in that small ZIP; generate it after deployment). Upload the **contents** of the extracted folder, preserving the `assets/`, `.streamlit/` and other directories. For GitHub web upload on macOS, press Command+Shift+. in Finder to see hidden folders. Do not upload .venv, runs, secrets, or real lead data.

1. Create a GitHub repository such as `bella-bona-creative-studio`.
2. Commit `app.py`, `engine.py`, `briefs.json`, `requirements.txt`, `assets/` and optional `.streamlit/config.toml`, README and tests at its root.
3. At https://share.streamlit.io, choose your new repository, branch `main`, and main file `app.py`. Deploy.
4. Open the app and click Generate 30 creatives. Expect a wait during video rendering; speed depends on host resources. Download the run promptly.
5. For a small quick demo, generate one static, then show the full sample output from the full ZIP.

No tokens, API keys, or credentials are required. The Streamlit UI was syntax-checked, but the Streamlit runtime was unavailable in the build environment; deployment was **not verified**. The media renderer and local HTTP backend were actually run and tested. If Streamlit Cloud resource limits interrupt rendering, select fewer angles or use the local app (or the CLI) instead.

## CLI (fully repeatable, another city without code changes)

```bash
python engine.py --city "Nürnberg" --out runs/nuremberg
python engine.py --city "Erlangen" --angles 01 --formats static --out runs/erlangen
```

Every run needs a fresh output directory. You can also override the landing page using `--url`. See `python engine.py --help`.

## How the system works

Brief library/custom brief → quality preflight → reusable asset library → text fitting/layout → PNG/PDF or FFmpeg H.264 MP4 → decode/geometry QA → manifest & gallery → human review → metric import → ranked winners → alternative hooks with parent IDs → repeat QA.

The ad copy is in German for Nuremberg; the application and metadata are in English. The green/cream/yellow visual treatment is a prototype consistent with the Build 4 calculator, not an official approved brand kit. The product facts (price range, optional subsidies, ~25 dishes, reusable packaging, individual ordering) are from the supplied case brief. Images are AI-generated illustrations, clearly labeled. No external ad accounts are connected. No fake quotes, customer names or performance claims were added.

**Formats:** static 1080×1350, 3 square 1080×1080 carousel cards (and 3-page PDF), vertical 1080×1920 silent H.264 MP4 (9 seconds). Review exact placement crop/safe areas and current platform requirements before an approved real campaign. The MP4 uses animated still scenes with gentle zoom and transitions; it is not filmed footage.

## Test & iterate without publishing

Start with two or three distinct hypotheses, not a simultaneous spend on all 30. For example, compare budget predictability vs no-canteen messaging for finance/facility buyers; compare carousel vs video for the same angle; and compare lead-magnet CTA vs an approved tasting-interest CTA. Keep audience, schedule and destination constant within an experiment. Reserve more budget for winners after sufficient data; stop the weakest only after collecting meaningful data.

Use the calculator landing page from Build 4 (UTM-tagged by creative ID). The current demo calculator does not persist UTM attribution; an approved campaign would add attribution or use manually matched ad/CRM metrics. This prototype accepts a manually entered/uploaded metrics CSV; it does not magically ingest Meta/LinkedIn results. Measure impressions, clicks, calculator leads, qualified leads, spend, CTR, CPL and cost per qualified lead. Eligibility in this demo: minimum 1,000 impressions, 2 calculator leads and positive spend; rank by CPQL when qualification exists and CPL otherwise. This is directional, not a statistical significance test. One winner per angle; new hooks/subcopy are curated alternate briefs, changing the visual treatment and recording parent IDs.

`feedback_demo/` contains a clearly marked simulated metrics CSV, ranked results, three winning angles, and nine **actually rendered** next-generation drafts (3 winning angles × 3 formats). No real ads were launched.

## QA and limitations

- 30/30 initial outputs rendered and technically passed. The full batch took about 101s on the test machine.
- 9/9 iterative outputs rendered and technically passed. This took about 36s.
- Rule-based filters flag suspect testimonials/quotes, guaranteed/tax claims, unsupported percentages, email strings and launch proof. The renderer verifies copy fit, output existence, PNG dimensions, MP4 dimensions and 9s decode.
- A custom brief containing "100% garantiert steuerfrei" was blocked, not exported.
- Human review still required for copy correctness, brand permission, accessibility, any named business, depiction, legal claims and platform placement. These are not approved or published ads.
- The initial 10 images were generated with AI; the renderer automatically reuses the appropriate image, rather than calling a paid image model for each run. Additional angles need a reviewed image and brief template. Generated visuals are not actual Bella&Bona meals or offices.
- The local HTTP application was exercised through its API; a real browser and Streamlit runtime were unavailable in this environment, so visual UI execution on your machine/account remains to be verified. Open gallery.html as a reliable asset preview.
- AI assisted the concept, code, copy and visual assets. The case-study candidate should run the workflow, review/adapt the briefs, and explain their own decisions. No claim is made that the candidate authored the AI-generated code unaided.

## Demo (approximately 3 minutes)

1. Show 30 sample creatives in the library; filter static/carousel/video, play an MP4 and inspect persona + hook.
2. On Generate, switch to Single custom brief. Change city and hook; generate one static. Watch a genuine new file appear.
3. Show the technical quality report. Explain the AI-image label and that human review remains required. Optionally type a guaranteed or fake claim and show it blocked.
4. Load simulated metrics on the original campaign (reload the local app or open the full package's fixture files), inspect winners, generate variants and show parent IDs. The included feedback demo proves that nine variations already rendered.
5. Open the Build 4 calculator destination. State that no ads were published, numbers were simulated, and the ad metrics import is manual.

## Files
- `engine.py`: renderer, preflight, QA, batch and performance feedback.
- `studio.py` / `web/index.html`: local web UI.
- `app.py`: Streamlit UI.
- `briefs.json`: editable ten-angle template library.
- `assets/`: AI concept artwork and openly licensed bundled fonts (OFL notices included).
- `sample_campaign/`: initial 30 creative folders, CSV manifests and browser gallery.
- `feedback_demo/`: simulated metrics and actual next-batch outputs.
- `tests/test_engine.py`: checks for content, counting, feedback, and blocking.
