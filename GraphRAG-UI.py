"""Update GraphRAG-SLM locally. Put this file next to app.py and stop Streamlit first.
Apply with py -3.11 GraphRAG-UI.py
Undo with py -3.11 GraphRAG-UI.py --undo
No package installation, model downloads or network requests.
"""
import argparse
from datetime import datetime
from pathlib import Path
from tempfile import NamedTemporaryFile
import tomllib
from xml.etree import ElementTree
from zipfile import ZipFile, ZIP_DEFLATED

ROOT = Path(__file__).resolve().parent
BACKUPS = ROOT / ".ui-backups"


def write(name, data):
    path = ROOT / name
    if data is None:
        path.unlink(missing_ok=True)
        return
    path.parent.mkdir(parents=True, exist_ok=True)
    with NamedTemporaryFile(dir=path.parent, delete=False) as f:
        tmp = Path(f.name)
        f.write(data)
    try:
        tmp.replace(path)
    finally:
        tmp.unlink(missing_ok=True)


def main():
    parser = argparse.ArgumentParser(description="GraphRAG-SLM interface update")
    parser.add_argument("--undo", action="store_true", help="Restore the last UI backup")
    undo = parser.parse_args().undo
    for name in ("app.py", "config.py", "src/pipeline.py", "src/visual.py", "run.ps1"):
        if not (ROOT / name).is_file():
            raise SystemExit("Put GraphRAG-UI.py in the original GraphRAG-SLM folder next to app.py and run.ps1.")
    for name in [*FILES, ".ui-backups"]:
        if (ROOT / name).resolve() != ROOT / name:
            raise SystemExit(f"Check the linked path before updating: {name}")
    current = {n: (ROOT / n).read_bytes() if (ROOT / n).is_file() else None for n in FILES}
    target = {n: content.encode("utf-8") for n, content in FILES.items()}
    if undo:
        backups = sorted(BACKUPS.glob("ui-*.zip"))
        if not backups:
            raise SystemExit("No UI backup found.")
        with ZipFile(backups[-1]) as z:
            target = {n: z.read(n) if n in z.namelist() else None for n in FILES}
        print("Restoring", backups[-1])
    else:
        for name, content in FILES.items():
            if name.endswith(".py"):
                compile(content, name, "exec")
            elif name.endswith(".toml"):
                tomllib.loads(content)
            elif name.endswith(".svg"):
                ElementTree.fromstring(content)
    changes = [n for n in FILES if current[n] != target[n]]
    if not changes:
        print("The requested UI is already installed.")
        return
    if not undo:
        BACKUPS.mkdir(exist_ok=True)
        backup = BACKUPS / datetime.now().strftime("ui-%Y%m%d-%H%M%S-%f.zip")
        with ZipFile(backup, "x", ZIP_DEFLATED) as z:
            for name, data in current.items():
                if data is not None:
                    z.writestr(name, data)
        print("Backup saved to", backup)
    done = []
    try:
        for name in changes:
            write(name, target[name])
            done.append(name)
    except BaseException:
        for name in reversed(done):
            write(name, current[name])
        raise
    print("Previous UI restored." if undo else "GraphRAG-SLM interface updated.")
    print("Start the project with run.ps1.")


# Complete replacement files. Names are relative to the folder containing app.py.
FILES = {
    '.streamlit/config.toml': r'''[theme]
base = "dark"
primaryColor = "#619EE9"
backgroundColor = "#101010"
secondaryBackgroundColor = "#1B1B1B"
textColor = "#E2D6BA"
borderColor = "#414141"
font = "serif"
baseRadius = "none"
buttonRadius = "none"
[theme.sidebar]
backgroundColor = "#0B0B0B"
secondaryBackgroundColor = "#171717"
[server]
address = "127.0.0.1"
port = 8501
maxUploadSize = 20
fileWatcherType = "none"
[browser]
gatherUsageStats = false
[client]
toolbarMode = "minimal"
''',
    'assets/css/components.css': r'''.stApp :is(button, input, textarea, select, fieldset, [data-baseweb], [data-baseweb] > div,
  [data-testid="stForm"], [data-testid="stExpander"], details, summary, [data-testid="stAlertContainer"],
  [data-testid="stFileUploaderDropzone"], [data-testid="stVerticalBlockBorderWrapper"], [data-testid="stVerticalBlock"],
  [data-testid="stProgress"] div, [data-testid="stNumberInputContainer"], [data-testid="stNumberInputContainer"] > div,
  [data-testid="stCode"], [data-testid="stCodeBlock"], [data-testid="stImage"] img),
[data-baseweb="popover"] *,[role="listbox"] {border-radius:0!important;box-shadow:none!important}
.stApp :is(button,input,textarea,summary,a,[tabindex]):focus-visible,
.stApp [data-baseweb="select"]:focus-within {outline:2px solid var(--yellow)!important;outline-offset:2px}
.stApp :is(input,textarea) {color:var(--text);caret-color:var(--yellow)}
.stApp [data-baseweb="input"],.stApp [data-baseweb="textarea"],.stApp [data-baseweb="select"]>div,
.stApp [data-testid="stNumberInputContainer"],.stApp [data-testid="stFileUploaderDropzone"] {
  background:var(--secondary);border:1px solid var(--border)
}
.stApp [data-testid="stNumberInputContainer"] [data-baseweb="input"] {border:0}
.stApp [data-testid="stNumberInputContainer"] button {color:var(--blue)}
.stApp [data-baseweb="tag"] {background:var(--button);color:var(--text)}
.stApp button[kind], .stApp [data-testid="stDownloadButton"] button {
  color:var(--blue);background:var(--secondary);border:1px solid var(--border);
  min-height:38px;padding:5px 16px;transition:none
}
.stApp button[kind*="primary" i],.stApp button[aria-pressed="true"] {
  background:var(--button);color:var(--text);border-color:var(--blue);font-weight:700
}
.stApp button[kind]:hover,.stApp [data-testid="stDownloadButton"] button:hover {
  background:var(--button);border-color:var(--blue);color:var(--text)
}
.stApp button[kind]:disabled {color:var(--muted);background:var(--track);opacity:1}
.stApp [data-testid="stButtonGroup"] button {padding:6px 14px}
.stApp [data-testid="stForm"],.stApp details {background:var(--panel);border:1px solid var(--border)}
.stApp details summary {color:var(--text);background:var(--secondary)}
.stApp summary:hover {color:var(--blue)}
.stApp hr {border-color:var(--border);margin:4px 0}
.stApp [data-testid="stAlertContainer"] {background:var(--secondary);border:1px solid currentColor}
.stApp :is([data-testid="stAlertContainer"]):has([data-testid*="Error"],[data-testid*="Warning"]) {color:var(--red)}
.stApp [data-testid="stProgress"] [role="progressbar"]>div {background:var(--track)}
.stats-grid {display:grid;grid-template-columns:repeat(4,minmax(0,1fr));gap:16px}
.stat {background:var(--panel);border:1px solid var(--border);border-top:3px solid currentColor;padding:14px 19px 13px}
.stat span {color:var(--text);font-size:16px}
.stat strong {display:block;font-size:35px;color:inherit;line-height:1.1;margin-top:5px}
.stApp :is(.st-key-graphPanel,.st-key-systemPanel,.st-key-evaluationPanel,[class*="st-key-result_"],[class*="st-key-options_"]) {
  background:var(--panel);border:1px solid var(--border);padding:18px 21px
}
.stApp :is(.st-key-graphPanel,.st-key-systemPanel) {height:100%;min-height:382px}
.stApp .st-key-graphPanel [data-testid="stHorizontalBlock"] {align-items:center}
.stApp .st-key-explore button[kind],.stApp .st-key-refresh button[kind] {
  background:transparent;border:0;padding:0;min-height:26px;display:flex;margin-left:auto;color:var(--blue)
}
.stApp .st-key-explore button:hover,.stApp .st-key-refresh button:hover {text-decoration:underline}
.st-key-explore button:after {content:"→";margin-left:6px;font-size:19px}
.reading,.health-line {justify-content:space-between;gap:8px;line-height:1.4}
.reading strong {font-weight:normal;font-variant-numeric:tabular-nums}
.reading span,.health-line span:first-child {color:var(--text)}
.track {height:8px;margin:7px 0 18px;background:var(--track)}
.track div {height:100%;background:currentColor}
.health-line {margin-top:10px}
.status-footer {border-top:1px solid var(--border);padding-top:5px;margin-top:20px}
.legend {gap:8px 20px;justify-content:center;flex-wrap:wrap;font-size:14px;line-height:1.5}
.legend .dot {margin-right:6px;width:10px;height:10px;vertical-align:0}
.legend span {white-space:nowrap}
.section-label {justify-content:space-between;gap:12px}
.section-label p,.panel-copy {color:var(--muted);margin:5px 0 0}
.stApp .st-key-runEvaluation {text-align:right}
.stApp .st-key-runEvaluation button {min-height:42px;padding:6px 22px}
.summary-line {padding-top:12px;border-top:1px solid var(--border);color:var(--muted);font-size:14px;display:flex;gap:7px 20px;flex-wrap:wrap}
.summary-line strong {font-weight:normal}
.table-scroll {overflow:auto;max-width:100%;max-height:380px;border:1px solid var(--border)}
.table-scroll table {border-collapse:collapse;width:100%;font-size:15px;text-align:left}
.table-scroll :is(th,td) {padding:8px 12px;vertical-align:top;border:1px solid var(--border);line-height:1.4;min-width:70px;max-width:520px;overflow-wrap:anywhere}
.table-scroll th {position:sticky;top:0;background:var(--secondary);color:var(--yellow);white-space:nowrap}
.table-scroll tbody tr:nth-child(even) {background:var(--panel)}
.table-scroll tbody tr:hover {background:var(--secondary)}
.stApp .st-key-result_0 {border-top:3px solid var(--red)}
.stApp .st-key-result_1 {border-top:3px solid var(--blue)}
.stApp .st-key-result_2 {border-top:3px solid var(--green)}
.stApp h2.red {color:var(--red)}.stApp h2.blue {color:var(--blue)}.stApp h2.green {color:var(--green)}
.flag {padding:10px 12px;border-left:3px solid currentColor;background:var(--secondary);overflow-wrap:anywhere}
.stApp .st-key-graphPanel iframe,.stApp .st-key-explorer iframe {display:block;border:none}

.stApp [data-testid="stLayoutWrapper"]:has(> :is(.st-key-systemPanel,.st-key-graphPanel,[class*="st-key-result_"])) {flex:1}
.stApp :is(.st-key-explore,.st-key-refresh,.st-key-runEvaluation) {align-self:flex-end}
.stApp .st-key-systemPanel .track:last-of-type {margin-bottom:0}
.stApp [data-testid="stButtonGroup"] button {min-width:0}
.stApp button[kind="segmented_controlActive"] {
  background:var(--button);border-color:var(--blue);color:var(--text);font-weight:bold
}
.table-scroll th {text-align:left}
.table-scroll {scrollbar-color:var(--muted) var(--track)}
.table-scroll table {min-width:min(620px, max(100%, 520px))}
.stApp [data-testid="stMain"] {scroll-padding-top:calc(var(--bar) + 10px)}
.stApp [data-testid="stSidebarContent"] {scroll-padding-top:var(--bar)}
.stApp .st-key-explore button:after {content:"→" / ""}
''',
    'assets/css/main.css': r''':root {
  --bg:#101010; --header:#080808; --sidebar:#0B0B0B; --panel:#171717;
  --secondary:#1B1B1B; --border:#414141; --track:#333333;
  --yellow:#F2CC50; --red:#E76B64; --green:#65C779; --blue:#619EE9;
  --text:#E2D6BA; --muted:#BDB39E; --edge:#AAA9A3;
  --active:#29251A; --button:#244E80;
  --font-heading:"Times New Roman", Times, "Liberation Serif", serif;
  --font-body:"Book Antiqua", "Palatino Linotype", Palatino, "P052", "Liberation Serif", serif;
  --bar:76px;
  --gutter:clamp(22px, 2.3vw, 42px);
  color-scheme:dark;
}
.stApp, [data-testid="stMain"] {background:var(--bg);color:var(--text)}
[data-testid="stHeader"] {background:transparent;height:0;pointer-events:none}
[data-testid="stToolbar"],[data-testid="stDecoration"],[data-testid="stStatusWidget"],
[data-testid="stSidebarHeader"] {display:none}
[data-testid="stMainBlockContainer"] {max-width:1620px;padding:calc(var(--bar) + 10px) var(--gutter) 38px}
[data-testid="stMain"] [data-testid="stVerticalBlock"] {gap:16px}
[data-testid="stSidebar"] {background:var(--sidebar);border-right:1px solid var(--border)}
[data-testid="stSidebar"][aria-expanded="true"] {min-width:264px;max-width:264px;width:264px!important}
[data-testid="stSidebarContent"] {padding:0!important}
[data-testid="stSidebarUserContent"] {margin:0!important;padding:calc(var(--bar) + 29px) 0 0}
[data-testid="stSidebar"] [data-testid="stVerticalBlock"] {gap:0}
[data-testid="stSidebar"] [data-testid="stSidebarUserContent"] > div > [data-testid="stVerticalBlock"] {min-height:calc(100dvh - var(--bar) - 29px)}
[data-testid="stSidebar"] [data-testid="stElementContainer"]:has(.version) {margin-top:auto}
.masthead {
  position:fixed; z-index:1000000; inset:0 0 auto 0; height:var(--bar);
  display:flex; justify-content:space-between; align-items:center;
  padding:0 var(--gutter) 0 23px; background:var(--header);
  border-bottom:1px solid var(--yellow); pointer-events:none;
}
.brand,.service,.inline,.section-label,.legend,.health-line,.reading {display:flex;align-items:center}
.brand {gap:14px}
.brand img {width:44px;height:44px}
.brand strong {font:700 29px/1.08 var(--font-heading);color:var(--yellow)}
.brand small,.service small {display:block;color:var(--muted);font-size:14px;line-height:1.25;margin-top:3px}
.service {gap:16px;text-align:right}
.service small {margin:0;padding-left:18px;border-left:1px solid var(--border);line-height:24px;font-size:15px}
.dot {display:inline-block;border-radius:50%!important;width:9px;height:9px;background:currentColor;vertical-align:1px;margin-right:8px}
.green {color:var(--green)}.yellow {color:var(--yellow)}.red {color:var(--red)}.blue {color:var(--blue)}.muted {color:var(--muted)}
.workspace {margin:0 21px 13px;color:var(--yellow);letter-spacing:1.45px;font-size:13px;font-weight:700}
.environment {margin:24px 22px;padding-top:23px;border-top:1px solid var(--border);font-size:16px}
.environment small {display:block;color:var(--muted);font-size:14px;margin:18px 0 4px}
.environment .connection {margin-top:14px;font-size:15px}
.version {margin:12px 22px 0;padding:18px 0 22px;border-top:1px solid var(--border);font-size:14px;color:var(--muted)}
.stApp [data-testid="stSidebar"] [class*="st-key-nav_"] button {
  display:flex;justify-content:flex-start;width:100%;height:auto;min-height:49px;
  text-align:left;padding:10px 10px 10px 20px;gap:13px;font-weight:normal;
  color:var(--text);background:transparent;border:0;border-left:3px solid transparent
}
.stApp [data-testid="stSidebar"] [class*="st-key-nav_"] button p {font-size:16px;line-height:1.4}
.stApp [data-testid="stSidebar"] [class*="st-key-nav_"] button:before {
  content:"";flex:none;width:20px;height:20px;display:block;
  background:currentColor;mask:var(--icon) center/contain no-repeat
}
.stApp [data-testid="stSidebar"] [class*="st-key-nav_"] button:hover {background:var(--panel);color:var(--yellow)}
.stApp [data-testid="stSidebar"] [class*="st-key-nav_"] button[kind="primary"] {
  border-left-color:var(--yellow);background:var(--active);color:var(--yellow)
}
.stApp [data-testid="stSidebar"] [class*="st-key-nav_"] button[kind="primary"] p {font-weight:bold}

.page-head {border-bottom:1px solid var(--border);padding:0 0 16px}
.page-head p {color:var(--muted);font-size:16px;margin:5px 0 0}
''',
    'assets/css/responsive.css': r'''[data-testid="stHeader"]:has([data-testid="stExpandSidebarButton"]) {z-index:1000001}
[data-testid="stToolbar"]:has([data-testid="stExpandSidebarButton"]) {display:flex;position:fixed;top:calc(var(--bar)/2 - 19px);left:4px;width:40px;padding:0}
.stApp button[data-testid="stExpandSidebarButton"] {pointer-events:auto;padding:0;width:36px;background:var(--header);border:0}
.stApp :is([data-testid="stExpandSidebarButton"],[data-testid="stSidebarCollapseButton"]) span {color:var(--yellow)}
.stApp:has([data-testid="stExpandSidebarButton"]) .brand {margin-left:40px}
@media (max-width: 1180px) {
 :root {--gutter:19px}
 .stApp :is(.st-key-graphPanel,.st-key-systemPanel,.st-key-evaluationPanel,[class*="st-key-result_"]) {padding:15px}
 .legend {gap:5px 12px}
 .stat {padding:12px}
}
@media (max-width: 991px) {
 .brand {margin-left:37px}
 .service small {display:none}
 [data-testid="stSidebarHeader"] {display:flex;position:absolute;top:var(--bar);right:0;z-index:5;padding:5px;width:auto}
 [data-testid="stSidebarCollapseButton"] {opacity:1!important;visibility:visible!important}
 [data-testid="stSidebar"] [data-testid="stSidebarHeader"] button {padding:4px}

 [data-testid="stSidebarUserContent"] {padding-top:calc(var(--bar) + 44px)}

 .st-key-dashColumns > [data-testid="stLayoutWrapper"] > [data-testid="stHorizontalBlock"],
 .st-key-answers > [data-testid="stLayoutWrapper"] > [data-testid="stHorizontalBlock"] {flex-direction:column}
 :is(.st-key-dashColumns,.st-key-answers) > [data-testid="stLayoutWrapper"] > [data-testid="stHorizontalBlock"] > [data-testid="stColumn"] {width:100%!important;flex:1 1 auto!important}
}
@media (max-width: 760px) {
 :root {--gutter:15px;--bar:72px}
 .masthead {padding:0 14px 0 8px}
 .brand {gap:7px;margin-left:40px}
 .brand img {width:31px;height:31px}
 .brand strong {font-size:21px}
 .brand small {display:none}
 .service {font-size:13px}
 .stats-grid {grid-template-columns:repeat(2,minmax(0,1fr));gap:10px}
 .stat strong {font-size:29px}
 .stApp h1 {font-size:27px}
 .stApp h2,.stApp h3 {font-size:20px}
 .stApp :is(.st-key-runEvaluation,.st-key-explore,.st-key-refresh) {align-self:flex-start}
 .stApp .st-key-explore button[kind],.stApp .st-key-refresh button[kind] {margin:0}
 .stApp [data-testid="stButtonGroup"] {flex-wrap:wrap}
 .stApp [data-testid="stButtonGroup"] button {padding:5px 8px}
 .stApp [data-testid="stButtonGroup"] button p {font-size:14px}
 .stApp :is(.st-key-graphPanel,.st-key-systemPanel) {min-height:0}
}
@media(max-width:380px) {
 .brand img {width:24px;height:24px}
 .brand strong {font-size:18px}
 .service {max-width:70px;line-height:1.2}
}
.stApp [data-testid="stToolbar"]:has([data-testid="stExpandSidebarButton"]) {height:38px}
.stApp button[data-testid="stExpandSidebarButton"] {position:fixed;left:5px;top:calc(var(--bar)/2 - 19px)}
@media (max-width:991px) {
 .stApp [data-testid="stSidebarHeader"] {width:auto;height:auto;left:auto}
 .stApp [data-testid="stSidebarHeader"] button {height:30px;min-height:30px}
}
@media (min-width:355px) {
 .stApp :is(.st-key-graphPanel,.st-key-systemPanel) [data-testid="stHorizontalBlock"] {flex-wrap:nowrap;gap:6px}
 .stApp :is(.st-key-graphPanel,.st-key-systemPanel) [data-testid="stColumn"] {min-width:0!important;width:auto;flex:1 1 auto}
 .stApp :is(.st-key-explore,.st-key-refresh) button p {white-space:nowrap}
}
@media (min-width:761px) and (max-width:950px) {
 .stat {padding:10px 7px}
 .stats-grid {gap:9px}
 .stat span {font-size:15px}
}
@media (max-width:820px) {
 .stats-grid {grid-template-columns:repeat(2,minmax(0,1fr))}
}
@media (max-width:600px) {
 .table-scroll table {min-width:580px}
 .stApp [data-testid="stButtonGroup"] > div {flex-wrap:wrap}
}
''',
    'assets/css/typography.css': r'''body,.stApp,.stApp p,.stApp button,.stApp input,.stApp textarea,.stApp select,
.stApp label,.stApp td,.stApp th,.stApp pre,.stApp code,.stApp [data-baseweb="select"] div,
.stApp [data-testid="stText"],[role="listbox"] *, [data-baseweb="popover"] *,
[data-testid="stTooltipContent"],[role="tooltip"] {font-family:var(--font-body)!important}
.stApp h1,.stApp h2,.stApp h3,.stApp h4,.stApp h5,.stApp h6,.stat strong {
  font-family:var(--font-heading)!important;color:var(--yellow);line-height:1.14;
  font-weight:700;letter-spacing:normal;margin:0;padding:0
}
.stApp h1 {font-size:32px}
.stApp h2,.stApp h3 {font-size:22px}
.stApp h4 {font-size:19px}
.stApp p,.stApp label,.stApp button p,.stApp [data-testid="stText"] {font-size:16px;line-height:1.42}
.stApp [data-testid="stCaptionContainer"] p,.stApp [data-testid="stFileUploaderDropzoneInstructions"] small {color:var(--muted);font-size:14px}
.stApp a {color:var(--blue)}
.stApp pre,.stApp code {white-space:pre-wrap;overflow-wrap:anywhere;color:var(--text);background:var(--secondary)}
.stApp [data-testid="stText"] {overflow-wrap:anywhere;white-space:pre-wrap}
.stApp button p,.stApp button [data-testid="stMarkdownContainer"] {color:inherit}
.stApp [data-testid="stAlert"] [data-testid="stMarkdownContainer"] p {color:inherit}
.stApp [data-testid="stCaptionContainer"] {opacity:1}
.stApp [data-testid="stHeading"] h3 {margin-bottom:10px}
.stApp [data-testid="stHeading"] {scroll-margin-top:calc(var(--bar) + 10px)}
''',
    'assets/icons/comparison.svg': r'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.65" stroke-linecap="round" stroke-linejoin="round"><path d="M3 7h18l-4-4M21 17H3l4 4"/></svg>
''',
    'assets/icons/dashboard.svg': r'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.65" stroke-linecap="round" stroke-linejoin="round"><path d="M3 3h7v10H3zM14 3h7v6h-7zM14 13h7v8h-7zM3 17h7v4H3z"/></svg>
''',
    'assets/icons/documents.svg': r'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.65" stroke-linecap="round" stroke-linejoin="round"><path d="M2 18V5h7l2 2h9v4M2 19l3-8h17l-3 8z"/></svg>
''',
    'assets/icons/evaluation.svg': r'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.65" stroke-linecap="round" stroke-linejoin="round"><path d="M3 3v18h18M8 17v-5m5 5V4m5 13V8" /></svg>
''',
    'assets/icons/knowledge_graph.svg': r'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.65" stroke-linecap="round" stroke-linejoin="round"><circle cx="12" cy="4" r="2.4"/><circle cx="4.5" cy="18.5" r="2.4"/><circle cx="19.5" cy="18.5" r="2.4"/><circle cx="12" cy="12" r="2"/><path d="M12 6.5V10m-1.6 3.5L6.5 17m7.1-3.5 4 3.5M7 18.5h10"/></svg>
''',
    'assets/icons/logo.svg': r'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 48 48" width="48" height="48" fill="#F2CC50">
  <path d="M6 18 19 6 39 12 43 32 26 42 8 35ZM6 18 26 42 39 12 8 35M19 6 24 23 43 32M6 18 24 23" stroke="#F2CC50" stroke-width="1.65" fill="none"/>
  <circle cx="6" cy="18" r="3.7"/><circle cx="19" cy="6" r="3.8"/><circle cx="39" cy="12" r="4"/><circle cx="43" cy="32" r="3.4"/><circle cx="26" cy="42" r="3.8"/><circle cx="8" cy="35" r="3.4"/><circle cx="24" cy="23" r="4.4"/>
</svg>
''',
    'assets/icons/question_answering.svg': r'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.65" stroke-linecap="round" stroke-linejoin="round"><path d="M3 4h18v13H9l-6 4zM7 9h10m-10 4h7"/></svg>
''',
    'assets/icons/settings.svg': r'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.65" stroke-linecap="round" stroke-linejoin="round"><circle cx="12" cy="12" r="3.2"/><path d="M10 2h4l.6 2.5 2.2 1.1 2.4-.9 2 3.4-1.9 1.8.1 3.1 1.8 2-2 3.5-2.5-.6-2.1 1.3L14 22h-4l-.7-2.8-2.2-1.3-2.4.6-2-3.5 1.8-2V9.9L2.7 8.1l2-3.4 2.5.9 2.1-1.1Z"/></svg>
''',
    'src/visual.py': r'''"""Self-contained PyVis viewer. Bundle the installed vis assets for offline use."""

import json
import re
from functools import lru_cache
from pathlib import Path

import networkx as nx
import pyvis
from pyvis.network import Network

CSS_ROOT = Path(__file__).resolve().parents[1] / "assets" / "css"


@lru_cache(1)
def palette():
    """Share the CSS palette with the iframe and scientific charts."""
    src = (CSS_ROOT / "main.css").read_text(encoding="utf-8")
    return dict(re.findall(r"--([\w-]+)\s*:\s*([^;]+);", src))


def node_color(kind):
    return {
        "GPE": "blue",
        "LOC": "blue",
        "FAC": "blue",
        "PERSON": "yellow",
        "ORG": "green",
    }.get(kind, "red")


def view(g, center=None, radius=2, paths=None, only=False, limit=70, preview=False):
    colors = palette()
    font = colors["font-body"]
    if preview and g:
        # Preview a real neighborhood around the most connected entity.
        center = max(g, key=g.degree)
        radius = 3
        limit = 8
    hot = {(e["subject"], e["object"], e["key"]) for p in paths or [] for e in p}
    nodes = list(dict.fromkeys(x for u, v, k in sorted(hot) for x in (u, v) if x in g))
    if not only:
        if center:
            nodes.insert(0, center)
            nodes.extend(
                nx.single_source_shortest_path_length(
                    g.to_undirected(as_view=True), center, cutoff=radius
                )
            )
        else:
            nodes.extend(
                n
                for n in sorted(g, key=g.degree, reverse=True)
                if g.degree(n) or not g.number_of_edges()
            )
    sub = g.subgraph(list(dict.fromkeys(nodes))[:limit])
    net = Network(height="470px", width="100%", directed=True, cdn_resources="in_line")
    # Small DAGs read better in horizontal lanes than in a force layout.
    positions = {}
    if len(sub) <= 18 and nx.is_directed_acyclic_graph(sub):
        lane = 0
        for comp in sorted(nx.weakly_connected_components(sub), key=len, reverse=True):
            dag = sub.subgraph(comp)
            levels = {}
            # Keep edges short by aligning each source with its earliest successor.
            for n in reversed(list(nx.topological_sort(dag))):
                levels[n] = 1 + max((levels[v] for v in dag.successors(n)), default=-1)
            max_level = max(levels.values())
            for n in nx.topological_sort(dag):
                if dag.out_degree(n) == 0 and dag.in_degree(n):
                    levels[n] = min(levels[u] for u in dag.predecessors(n)) - 1
            layers = [
                sorted(
                    [n for n, k in levels.items() if k == i],
                    key=lambda n: (-dag.out_degree(n), n),
                )
                for i in range(max_level, -1, -1)
            ]
            rows = max(map(len, layers))
            for i, layer in enumerate(layers):

                def barycenter(n, dag=dag, lane=lane, rows=rows):
                    parents = [
                        positions[u]["y"] for u in dag.predecessors(n) if u in positions
                    ]
                    return (
                        sum(parents) / len(parents) if parents else (lane + rows) * 96
                    )

                layer.sort(key=barycenter)
                for j, n in enumerate(layer):
                    positions[n] = {
                        "x": (155 if preview else 205) * i,
                        "y": (104 if preview else 108)
                        * (lane + j + (rows - len(layer)) / 2),
                        "physics": False,
                    }
            lane += rows + 0.2
    for n, d in sub.nodes(data=True):
        fill = colors[node_color(d["kind"])]
        label = d["label"]
        net.add_node(
            n,
            label=label[:30] + ("…" if len(label) > 30 else ""),
            name=label,
            shape="dot",
            size=16 if n == center else 12,
            color={
                "background": fill,
                "border": fill,
                "highlight": {"background": fill, "border": colors["text"]},
                "hover": {"background": fill, "border": colors["text"]},
            },
            borderWidth=1,
            borderWidthSelected=3,
            font={
                "face": font,
                "size": 17,
                "color": colors["text"],
                "strokeWidth": 3,
                "strokeColor": colors["panel"],
            },
            kind=d["kind"],
            refs=d["chunks"],
            **positions.get(n, {}),
        )
    for i, (u, v, k, d) in enumerate(sub.edges(keys=True, data=True)):
        highlighted = (u, v, k) in hot
        if (only or i >= 160) and not highlighted:
            continue
        pred = d["predicate"]
        offset = list(sub[u][v]).index(k)
        curved = sub.number_of_edges(u, v) > 1 or sub.has_edge(v, u)
        net.add_edge(
            u,
            v,
            label=pred.replace("_", " "),
            predicate=pred,
            arrows={"to": {"enabled": True, "scaleFactor": 0.86, "type": "arrow"}},
            arrowStrikethrough=False,
            endPointOffset={"to": 3, "from": 2},
            smooth={
                "enabled": curved,
                "type": "curvedCW" if offset % 2 == 0 else "curvedCCW",
                "roundness": 0.22 + offset * 0.08,
            },
            color={
                "color": colors["yellow" if highlighted else "edge"],
                "highlight": colors["blue"],
                "hover": colors["blue"],
                "inherit": False,
                "opacity": 1,
            },
            width=2.6 if highlighted else 1.5,
            dashes=pred == "co_occurs_with",
            font={
                "face": font,
                "size": 14,
                "align": "middle",
                "color": colors["text"],
                "strokeWidth": 0,
                "background": colors["panel"],
            },
            evidence=f"{d['title']} · {d['chunk']} · sentence {d['sid']}\n{d['sentence']}",
        )
    lib = Path(pyvis.__file__).parent / "templates/lib/vis-9.1.2"

    def dump(obj):
        return json.dumps(obj).replace("<", "\\u003c")

    vars_css = ":root{" + "".join(f"--{k}:{v};" for k, v in colors.items()) + "}"
    return (
        """<!doctype html><html lang="en"><meta charset="utf-8"><style>"""
        + vars_css
        + "#map{height:"
        + ("268" if preview else "455")
        + "px}"
        + """
    *{box-sizing:border-box}
    body{margin:0;background:var(--panel);color:var(--text);font:15px/1.4 var(--font-body)}
    #map{position:relative;overflow:hidden;background:var(--panel)}
    canvas:focus-visible,button:focus-visible{outline:2px solid var(--yellow);outline-offset:-2px}
    #notes{white-space:pre-line;overflow:auto;max-height:116px;padding:10px 12px;background:var(--secondary);border-top:1px solid var(--border)}
    body.compact #notes{display:none}
    body.compact #notes.open{display:block;position:absolute;bottom:0;left:0;right:0;max-height:88px}
    .tools{display:flex;position:absolute;right:1px;top:2px;gap:3px}
    button{background:var(--secondary);color:var(--blue);border:1px solid var(--border);cursor:pointer;min-width:27px;height:26px;font:16px var(--font-body)}
    button:hover{border-color:var(--blue)}
    </style><body class="""
        + ("compact" if preview else "full")
        + """><div id="map"></div>
    <div class="tools"><button aria-label="Zoom in" onclick="zoom(1.22)">+</button><button aria-label="Zoom out" onclick="zoom(.82)">−</button><button onclick="fitGraph()">Fit</button></div>
    <div id="notes" aria-live="polite" tabindex="0">Select an entity or arrow to inspect its evidence.</div>
    <script>"""
        + (lib / "vis-network.min.js").read_text(encoding="utf8")
        + r"""</script><script>
    const nodes=new vis.DataSet("""
        + dump(net.nodes)
        + """), edges=new vis.DataSet("""
        + dump(net.edges)
        + r""");
    const root=document.getElementById('map'), notes=document.getElementById('notes');
    const network=new vis.Network(root,{nodes,edges},{
      layout:{randomSeed:42},interaction:{hover:true,keyboard:{enabled:true,bindToWindow:false}},
      physics:{enabled:nodes.get().some(x=>x.physics!==false),stabilization:{iterations:180},barnesHut:{gravitationalConstant:-6800,springLength:190}},
      edges:{smooth:false}});
    function fitGraph(){network.fit({animation:false});notes.classList.remove('open')}
    function zoom(k){network.moveTo({scale:network.getScale()*k,animation:false})}
    new ResizeObserver(fitGraph).observe(root);
    requestAnimationFrame(fitGraph);
    network.on('click',({nodes:n,edges:e})=>{
      const obj=n.length?nodes.get(n[0]):null;
      const title=obj?obj.name+' · '+obj.kind+' · '+obj.refs.join(', '):'';
      const lines=[...new Set(edges.get(e).map(x=>x.evidence))];
      notes.textContent=[title,...lines].filter(Boolean).join('\n\n') || 'Select an entity or arrow to inspect its evidence.';
      notes.classList.toggle('open',!!(n.length||e.length));notes.scrollTop=0;
    });</script></body></html>"""
    )
''',
    'app.py': r'''"""GraphRAG-SLM desktop research workspace. Keep generation in src.pipeline."""

import os

os.environ.setdefault("OMP_NUM_THREADS", "2")
os.environ.setdefault("MKL_NUM_THREADS", "2")
os.environ.setdefault("TOKENIZERS_PARALLELISM", "false")

import base64
import json
import logging
import shutil
import uuid
from dataclasses import asdict, replace
from html import escape
from pathlib import Path

import streamlit as st

ROOT = Path(__file__).resolve().parent
ASSETS = ROOT / "assets"
LOGO = (ASSETS / "icons/logo.svg").read_text(encoding="utf-8")
st.set_page_config(
    page_title="GraphRAG-SLM",
    page_icon=LOGO,
    layout="wide",
    initial_sidebar_state="auto",
)

import pandas as pd
import psutil

from config import MODES, PARQUET, RESULTS, STORAGE, Config
from src.graph import export, stats
from src.index import Index, encoder
from src.ingestion import candidates, cases, demo, load_file, nlp
from src.ollama import status
from src.pipeline import ask
from src.verify import answer_paths
from src.visual import palette, view

logger = logging.getLogger(__name__)
S = st.session_state
ACTIVE = STORAGE / "active.json"
NAV = [
    "Dashboard",
    "Document Management",
    "Question Answering",
    "Knowledge Graph",
    "System Comparison",
    "Performance Evaluation",
    "Settings",
]
ICONS = [
    "dashboard",
    "documents",
    "question_answering",
    "knowledge_graph",
    "comparison",
    "evaluation",
    "settings",
]
SYSTEM_COLORS = ["red", "blue", "green"]


def icon_url(name):
    return "data:image/svg+xml;base64," + base64.b64encode(
        (ASSETS / "icons" / (name + ".svg")).read_bytes()
    ).decode("ascii")


def style():
    css = "\n".join(
        (ASSETS / "css" / (file + ".css")).read_text(encoding="utf8")
        for file in ["main", "typography", "components", "responsive"]
    )
    for name in ICONS:
        css += f".st-key-nav_{name}" + '{--icon:url("' + icon_url(name) + '")}'
    st.html("<style>" + css + "</style>")


style()
EXAMPLES = [
    "In which country is the birthplace of Albert Einstein located?",
    "On which continent is the country containing Albert Einstein’s birthplace?",
    "Who founded the Lantern Archive?",
    "In which country is the archive founded by Mira Chen located?",
    "What is the orbital period of Neptune?",
]


@st.cache_resource
def models():
    return nlp(), encoder()


@st.cache_resource(max_entries=2)
def restore(key):
    return Index.load(STORAGE / key)


@st.cache_data(ttl=4, show_spinner=False)
def health(cfg):
    try:
        return status(replace(cfg, timeout=min(cfg.timeout, 4)))
    except (RuntimeError, TimeoutError, KeyError, TypeError, ValueError, OSError):
        return {}


def flag(message, color="red"):
    st.html(f'<div class="flag {color}" role="status">{escape(str(message))}</div>')


def activate(docs, name, cfg):
    # Index and graph construction are blocking operations with no percentage API.
    with st.spinner("Preparing the local language models…"):
        models()
    with st.spinner("Vector Index · Embedding chunks and indexing vectors…"):
        index = Index(docs, cfg)
    with st.spinner(
        "Graph Construction · Extracting relationships and linking evidence…"
    ):
        index.connect()
    key = "index-" + uuid.uuid4().hex
    index.save(STORAGE / key)
    tmp = STORAGE / (key + ".json")
    tmp.write_text(json.dumps({"key": key, "name": name}), encoding="utf8")
    tmp.replace(ACTIVE)
    for k in ["latest", "history", "comparison", "single"]:
        S.pop(k, None)
    S.notice = "Collection ready. Vector index and graph saved."
    st.rerun()


def header(title, subtitle):
    st.html(
        f'<div class="page-head"><h1>{escape(title)}</h1><p>{escape(subtitle)}</p></div>'
    )


def metrics(index):
    values = (
        [
            len({d["doc"] for d in index.docs}),
            len(index.chunks),
            len(index.graph),
            index.graph.number_of_edges(),
        ]
        if index is not None
        else [0] * 4
    )
    cards = "".join(
        f'<div class="stat {tint}"><span>{label}</span><strong>{n:,}</strong></div>'
        for n, tint, label in zip(
            values,
            ["blue", "yellow", "green", "red"],
            ["Documents", "Text Chunks", "Graph Nodes", "Graph Edges"],
        )
    )
    st.html('<div class="stats-grid">' + cards + "</div>")


def go(index):
    S.page = index


def indicator(label, ok):
    return f'<span class="{"green" if ok else "red"}"><i class="dot"></i>{label}</span>'


@st.fragment(run_every=10)
def masthead(cfg):
    ok = health(cfg).get("available", False)
    live = indicator("System Online" if ok else "System Offline", ok)
    st.html(f"""<div class="masthead" role="banner"><div class="brand"><img src="{icon_url("logo")}" alt="">
      <div><strong>GraphRAG-SLM</strong><small>Knowledge-Graph-Enhanced Small Language Model</small></div></div>
      <div class="service">{live}<small>Local Research Environment</small></div></div>""")


@st.fragment(run_every=10)
def environment(cfg):
    connected = bool(health(cfg))
    model = "Qwen2.5 — 1.5B" if cfg.model == "qwen2.5:1.5b" else escape(cfg.model)
    state = indicator(
        "Ollama Connected" if connected else "Ollama Disconnected", connected
    )
    st.html(f"""<div class="environment"><h4>Local Environment</h4><small>Language Model</small>
    <div>{model}</div><div class="connection">{state}</div></div>""")


def navigation(cfg):
    st.html('<div class="workspace">RESEARCH WORKSPACE</div>')
    for i, (label, icon) in enumerate(zip(NAV, ICONS)):
        st.button(
            label,
            key="nav_" + icon,
            type="primary" if S.page == i else "secondary",
            on_click=go,
            args=(i,),
            use_container_width=True,
        )
    environment(cfg)
    st.html('<div class="version">GraphRAG-SLM &nbsp;|&nbsp; v1.0</div>')


def legend():
    st.html(
        '<div class="legend">'
        + "".join(
            f'<span><i class="dot {color}"></i>{name}</span>'
            for name, color in [
                ("Person", "yellow"),
                ("Place", "blue"),
                ("Organization", "green"),
                ("Other", "red"),
            ]
        )
        + "</div>"
    )


def reading(label, value, color):
    if value is None:
        amount = "Not built"
        bar = ""
    else:
        amount = f"{value:.0f}%"
        bar = f'<div style="width:{value}%"></div>'
    return f'<div class="reading {color}"><span>{label}</span><strong>{amount}</strong></div><div class="track {color}">{bar}</div>'


@st.fragment(run_every=5)
def system_panel(cfg, index):
    service = health(cfg)
    connected = bool(service)
    ready = service.get("available", False)
    cpu = psutil.cpu_percent(interval=0.10)
    mem = psutil.virtual_memory().percent
    vector = (
        100 * index.faiss.ntotal / len(index.chunks) if index and index.chunks else None
    )
    graph = (
        100
        if index and index.graph is not None and len(index.graph) == len(index.entities)
        else None
    )
    bars = (
        reading("CPU Utilization", cpu, "blue")
        + reading("Memory Usage", mem, "yellow")
        + reading("Vector Index", vector, "green" if vector == 100 else "yellow")
        + reading("Graph Construction", graph, "green" if graph == 100 else "yellow")
    )
    online = indicator("Connected" if connected else "Disconnected", connected)
    model = indicator("Ready" if ready else "Unavailable", ready)
    st.html(f"""<div class="readouts">{bars}<div class="status-footer">
      <div class="health-line"><span>Ollama Service</span>{online}</div>
      <div class="health-line"><span>Model Status</span>{model}</div></div></div>""")


def experiments():
    return sorted(
        [d for d in RESULTS.glob("*") if (d / "summary.csv").is_file()], reverse=True
    )


def dashboard():
    header(
        "Research Dashboard",
        "System overview, knowledge representation and performance.",
    )
    metrics(idx)
    with st.container(key="dashColumns"):
        left, right = st.columns([3, 2])
        with left, st.container(key="graphPanel", gap="small"):
            a, b = st.columns([2, 1], vertical_alignment="center")
            a.html("<h2>Knowledge Graph</h2>")
            b.button("Explore Graph", key="explore", on_click=go, args=(3,))
            if idx and len(idx.graph):
                st.components.v1.html(
                    view(idx.graph, preview=True), height=268, scrolling=False
                )
            else:
                st.html(
                    '<div class="muted" style="min-height:268px">Build a document collection to view its entities.</div>'
                )
            legend()
        with right, st.container(key="systemPanel"):
            a, b = st.columns([2, 1], vertical_alignment="center")
            a.html("<h2>System Status</h2>")
            b.button("Refresh", key="refresh", on_click=health.clear)
            system_panel(cfg, idx)
    with st.container(key="evaluationPanel"):
        a, b = st.columns([3, 1], vertical_alignment="center")
        a.html(
            '<h2>Performance Evaluation</h2><p class="panel-copy">Compare Standalone SLM, Vector RAG and GraphRAG-SLM.</p>'
        )
        b.button(
            "Run Evaluation",
            type="primary",
            key="runEvaluation",
            on_click=go,
            args=(5,),
        )
        folders = experiments()
        if folders:
            try:
                path = folders[0]
                run = json.loads((path / "run.json").read_text(encoding="utf8"))
                results = pd.read_csv(path / "summary.csv")
                count = int(run["n"])
                sample = f"{count} question" + ("" if count == 1 else "s")
                summary = (
                    f"<span>Latest answer F1 · {escape(run['split'])} · {sample}</span>"
                )
                for i, m in enumerate(MODES):
                    row = results.loc[results["mode"] == m]
                    if "f1" in row and not row.empty and pd.notna(row.f1.iloc[0]):
                        summary += f'<span><strong class="{SYSTEM_COLORS[i]}">{m}</strong> &nbsp;{row.f1.iloc[0]:.3f}</span>'
                st.html(f'<div class="summary-line">{summary}</div>')
            except (ValueError, OSError, KeyError, TypeError):
                flag("Latest experiment summary could not be read.")
    with st.expander("Collection and system architecture"):
        st.text(
            "Active collection · " + (active.get("name", "None") if idx else "None")
        )
        st.text(
            "Demo documents · Local PDF, TXT, Markdown and JSON · HotpotQA "
            + ("validation available" if PARQUET.exists() else "requires prepare.py")
        )
        st.text(
            "Sentence chunks → MiniLM + FAISS / spaCy + NetworkX → Cosine retrieval + BFS → Qwen via Ollama → Citation and claim checks"
        )
        service = health(cfg)
        vm = psutil.virtual_memory()
        st.caption(f"RAM · {vm.used / 2**30:.1f} of {vm.total / 2**30:.1f} GiB")
        if idx:
            st.caption(f"Index {idx.vector_s:.2f} s · Graph {idx.graph_s:.2f} s")
        st.caption(
            (service.get("name") or cfg.model)
            + " · "
            + service.get("quantization", "Unavailable")
        )
        if not service:
            st.text("Start Ollama and refresh.")
        elif not service.get("available"):
            st.text("ollama pull " + cfg.model)
        a, b = st.columns(2)
        a.button("Ask a question", on_click=go, args=(2,))
        b.button("Manage documents", on_click=go, args=(1,))


def table(frame, label="Data"):
    """Serif HTML table with keyboard scrolling, escaped values and native data tools."""
    html = frame.fillna("—").to_html(index=False, escape=True, border=0, justify="left")
    st.html(
        f'<div class="table-scroll" tabindex="0" role="region" aria-label="{escape(label)}">{html}</div>'
    )


def records(frame, label):
    if frame.empty:
        st.caption("No records to display.")
        return
    table(frame.head(50), label)
    if len(frame) > 50:
        st.caption(f"Showing 50 of {len(frame):,} rows.")
    with st.expander("Search, sort or download all rows"):
        st.dataframe(frame, hide_index=True, use_container_width=True)


def details(value):
    st.html(
        "<pre>" + escape(json.dumps(value, indent=2, ensure_ascii=False)) + "</pre>"
    )


def documents():
    header(
        NAV[1],
        "Build a local vector index and a graph from a single collection. New builds replace the active collection.",
    )

    choice = st.segmented_control(
        "Input", ["Demo", "Upload", "HotpotQA"], default="Demo"
    )
    docs = []
    name = choice
    if choice == "Demo":
        docs = demo()
        name = "Connected facts · demo"
    elif choice == "Upload":
        files = st.file_uploader(
            "Select one or more files",
            type=["pdf", "txt", "md", "markdown", "json"],
            accept_multiple_files=True,
        )
        st.caption(
            "JSON accepts a title and text or sentences, as one object or an array. Scans need OCR first."
        )
        for f in files:
            docs.extend(load_file(f.name, f.getvalue()))
        name = "Local uploads"
    elif choice == "HotpotQA":
        position = st.number_input("Pilot question number", 1, 500, 1)
        with st.spinner("Loading the HotpotQA pilot question…"):
            # Resolve the lazy tokenizer class before datasets inspects the module.
            # A rapid input switch can otherwise race the first encoder import.
            from transformers import PreTrainedTokenizerBase  # noqa: F401

            row = list(cases(position, "pilot", cfg.seed))[-1]
        docs = candidates(row["context"])
        name = "HotpotQA · " + row["id"]
        st.write(row["question"])
    if docs:
        with st.expander(f"Preview · {len(docs)} records or pages"):
            entry = st.selectbox(
                "Document",
                range(len(docs)),
                format_func=lambda i: docs[i]["title"] + " · " + str(i + 1),
            )
            st.text(" ".join(docs[entry]["sentences"])[:2200])
        if st.button("Build collection", type="primary"):
            S.example = row["question"] if choice == "HotpotQA" else EXAMPLES[0]
            activate(docs, name, cfg)
    if idx:
        st.divider()
        st.subheader(active["name"])
        metrics(idx)
        records(
            pd.DataFrame(
                [
                    {k: c[k] for k in ("id", "title", "file", "page", "text")}
                    for c in idx.chunks
                ]
            ),
            "Document chunks",
        )
        st.caption(
            f"Indexing {idx.vector_s:.2f} s   ·   Graph and node embeddings {idx.graph_s:.2f} s"
        )
        if st.button("Rebuild active index"):
            activate(idx.docs, active["name"], cfg)
        confirm = st.checkbox(
            "Remove all saved collections, embedding cache and session answers"
        )
        if confirm and st.button("Confirm reset"):
            restore.clear()
            for folder in STORAGE.glob("index-*"):
                if folder.is_dir():
                    shutil.rmtree(folder)
            (STORAGE / "mini1110.sqlite").unlink(missing_ok=True)
            ACTIVE.write_text("{}")
            for key in ["history", "latest", "comparison", "example", "single"]:
                S.pop(key, None)
            st.rerun()


def escape_markdown(text):
    import re

    return re.sub(r"([\\`*_{}\[\]()<>#+.!|$~-])", r"\\\1", text)


def display(r):
    if "error" in r:
        flag(r["error"])
        return
    st.subheader("Answer", anchor=False)
    st.markdown("**" + escape_markdown(r["answer"]) + "**")
    st.write(escape_markdown(r["explanation"]))
    st.caption(
        f"{r['latency_s']:.2f} s total  ·  {r['generation_s']:.2f} s generation  ·  {r['context_tokens']} context tokens"
    )
    flag(
        r["status"] + " · heuristic",
        "green"
        if r["status"].startswith("Supported")
        else "red"
        if r["mode"] != MODES[0]
        else "muted",
    )
    for warning in r["warnings"]:
        flag(warning)
    if r["fallback"]:
        flag(
            "No complete graph path fit the evidence. Only document text was supplied."
        )
    if r["mode"] == MODES[0]:
        return
    st.html("<h4>Cited sources</h4>")
    st.text(", ".join(r["sources"]) or "None")
    st.caption(
        f"{len(set(r['sources']) & {c['id'] for c in r['chunks']})} of {len(r['sources'])} citations in supplied text · {len(r['paths'])} paths"
    )
    connected = answer_paths(r)
    if connected:
        st.html("<h4>Path matching the answer</h4>")
        st.caption(
            "Matched by entity name. Check the source sentences independently of the model citations."
        )
        for e in connected[0]:
            st.text(f"{e['chunk']} · {e['sid']}   {e['sentence']}")
    with st.expander("Original evidence · " + str(len(r["chunks"])) + " chunks"):
        for c in r["chunks"]:
            st.text(
                f"{c['id']}  ·  {c['title']}  ·  {c['file']}"
                + (f"  p. {c['page']}" if c["page"] else "")
            )
            for s in c["sentences"]:
                st.text(f"#{s['sid']}  {s['text']}")
    if r["paths"]:
        with st.expander("Retrieved paths · " + str(len(r["paths"])), expanded=True):
            for i, p in enumerate(r["paths"], 1):
                st.caption(f"Path {i}")
                for e in p:
                    st.text(
                        f"{e['subject']} → {e['predicate']} → {e['object']} [{e['chunk']} · {e['sid']}]"
                    )
    with st.expander("Verification details"):
        st.caption("A lexical check can miss contradictions and penalize paraphrases.")
        details(r["claims"])
        if r.get("query"):
            details(r["query"])


def question(compare=False):
    header(
        NAV[4] if compare else NAV[2],
        "Use the same question and generation settings across all three modes."
        if compare
        else "Inspect the answer, cited documents and externally retrieved graph paths.",
    )
    if not idx:
        flag("Load a collection in Documents for retrieval modes.")
    samples = list(dict.fromkeys([S.get("example", EXAMPLES[0])] + EXAMPLES))
    sample = st.selectbox("Example questions", samples, key=f"ex{compare}")
    q = st.text_area("Question", sample, height=90, key=f"q{compare}{sample}")
    if not compare:
        mode = st.segmented_control(
            "System", MODES, default=MODES[2], selection_mode="single"
        )
    if st.button(
        "Compare answers" if compare else "Generate answer",
        type="primary",
    ):
        if not compare and not mode:
            flag("Choose a system first.")
            return
        rows = []
        for m in MODES if compare else [mode]:
            try:
                with st.spinner("Running " + str(m) + "…"):
                    r = ask(q, m, idx, cfg)
                S.setdefault("history", []).insert(0, r)
                S.history = S.history[:30]
                if m == MODES[2]:
                    S.latest = r
            except Exception as exc:
                logger.exception("Generation failed for %s", m)
                r = {"mode": m, "error": str(exc)}
            rows.append(r)
        S["comparison" if compare else "single"] = rows
    rows = S.get("comparison" if compare else "single", [])
    if rows:
        if compare:
            st.caption(
                "Latency and token counts are measured. Support labels are automated estimates."
            )
        with st.container(key="answers"):
            columns = st.columns(len(rows))
        for col, r in zip(columns, rows):
            with col:
                i = MODES.index(r["mode"]) if r["mode"] in MODES else 0
                with st.container(key=f"result_{i}"):
                    st.html(
                        f'<h2 class="{SYSTEM_COLORS[i]}">{escape(str(r["mode"]))}</h2>'
                    )
                    if "question" in r:
                        st.text(r["question"])
                    display(r)
    if not compare and S.get("history"):
        with st.expander("Session history"):
            entry = st.selectbox(
                "Past responses",
                range(len(S.history)),
                format_func=lambda i: (
                    S.history[i]["mode"] + " · " + S.history[i]["question"]
                ),
            )
            display(S.history[entry])


def explorer():
    header(
        NAV[3],
        "Zoom, drag or select an entity. Arrows retain the original direction even when traversal runs backwards.",
    )
    if not idx or not idx.graph:
        flag("Build a collection with named entities first.")
        return
    g = idx.graph
    paths = S.get("latest", {}).get("paths", [])
    metrics(idx)
    a, b, c = st.columns([2, 1, 1])
    center = a.selectbox(
        "Find an entity",
        [None] + sorted(g),
        format_func=lambda n: g.nodes[n]["label"] if n else "Connected entities",
    )
    radius = b.slider("Neighborhood depth", 1, 3, 2)
    only = c.checkbox("Latest paths only", disabled=not paths)
    legend()
    with st.container(key="explorer"):
        st.components.v1.html(
            view(g, center, radius, paths, only), height=580, scrolling=True
        )
    st.caption("Yellow links mark the latest paths. Dashed links denote co-mentions.")
    st.caption(
        "View limited to 70 entities and 160 ordinary links. Search to include an isolated entity."
    )
    with st.expander("Graph statistics and source table"):
        details(stats(g))
        records(
            pd.DataFrame(
                [d for u, v, d in g.edges(data=True) if not center or center in [u, v]]
            ),
            "Relationship evidence",
        )
    st.download_button("Export full graph", export(g), "graph.json", "application/json")


@st.cache_data(max_entries=36, show_spinner=False)
def scientific_chart(field, title, data, k):
    """Render a new download in memory. Saved benchmark artifacts stay intact."""
    from io import BytesIO

    from matplotlib import font_manager
    from matplotlib.figure import Figure

    c = palette()
    fonts = {f.name for f in font_manager.fontManager.ttflist}

    def family(key):
        names = [n.strip(' "') for n in c[key].split(",")]
        return next((n for n in names if n in fonts), "DejaVu Serif")

    text = {"color": c["text"], "fontfamily": family("font-body"), "fontsize": 13}
    colors = {mode: c[color] for mode, color in zip(MODES, SYSTEM_COLORS)}
    fig = Figure(figsize=(8.4, 4.6), facecolor=c["panel"], layout="constrained")
    ax = fig.subplots()
    ax.set_facecolor(c["panel"])
    ax.set_axisbelow(True)
    ax.grid(axis="y", color=c["border"], linewidth=0.75)
    ax.spines[["right", "top", "left"]].set_visible(False)
    ax.spines["bottom"].set_color(c["edge"])
    ax.tick_params(colors=c["text"], length=0, pad=8)
    ax.set_title(
        title,
        loc="left",
        pad=14,
        color=c["yellow"],
        fontsize=19,
        fontfamily=family("font-heading"),
        weight="bold",
    )
    unit = "Mean score or rate (0–1)"
    if field in ("depth", "build"):
        depth = field == "depth"
        x, y = data.columns[:2]
        ax.plot(
            data[x],
            data[y],
            "o-",
            color=c["green"] if depth else c["yellow"],
            lw=2,
            ms=7,
        )
        ax.set_xticks(data[x])
        ax.set_xlabel("BFS depth (edges)" if depth else "Candidate documents", **text)
        unit = (
            f"Mean supporting-fact recall at {k}"
            if depth
            else "Mean construction time (seconds)"
        )
        for a, b in zip(data[x], data[y]):
            ax.annotate(
                f"{b:.3f}",
                (a, b),
                xytext=(0, 8),
                textcoords="offset points",
                ha="center",
                **text,
            )
        ax.margins(x=0.08)
    elif field in ("types", "python_mib"):
        if field == "types":
            series = data.set_index("type")
            unit = "Mean answer F1"
        else:
            unit = "Mean resident memory (MiB)"
            series = (
                data.set_index("mode").reindex(columns=["python_mib", "ollama_mib"]).T
            )
            series.index = ["Python", "Ollama processes"]
        modes = [m for m in MODES if m in series and series[m].notna().any()]
        w = 0.78 / max(1, len(modes))
        ax.set_xticks(range(len(series)), series.index)
        for i, mode in enumerate(modes):
            xs = [j + (i - (len(modes) - 1) / 2) * w for j in range(len(series))]
            bars = ax.bar(
                xs, series[mode], color=colors[mode], width=w * 0.92, label=mode
            )
            ax.bar_label(
                bars, fmt="%.2f" if field == "types" else "%.0f", padding=4, **text
            )
        ax.legend(
            frameon=False,
            loc="upper center",
            bbox_to_anchor=(0.5, -0.12),
            ncol=3,
            prop={"family": family("font-body"), "size": 12},
            labelcolor=c["text"],
        )
    else:
        if field == "latency_s":
            unit = "Mean response time (seconds)"
        measurements = data.set_index("mode")[field].dropna()
        bars = ax.bar(
            measurements.index,
            measurements.values,
            width=0.52,
            color=[colors[m] for m in measurements.index],
        )
        ax.bar_label(bars, fmt="%.3f", padding=5, **text)
    ax.set_ylabel(unit, **text)
    ax.set_ylim(
        0,
        max(0.001, ax.get_ylim()[1]) * 1.13
        if field in ("python_mib", "latency_s", "build")
        else 1.14,
    )
    for tick in ax.get_xticklabels() + ax.get_yticklabels():
        tick.set(**text)
    output = BytesIO()
    fig.savefig(output, format="png", dpi=185, facecolor=c["panel"])
    return output.getvalue()


def charts(folder, frame):
    from src.report import METRICS

    k = json.loads((folder / "run.json").read_text(encoding="utf8"))["settings"]["k"]
    choices = {
        key: name.replace("at K", f"at {k}")
        for key, name in METRICS.items()
        if key in frame and frame[key].notna().any()
    }
    if "python_mib" in choices:
        choices["python_mib"] = "Resident memory after response"
    for key, name in [
        ("types", "Answer F1 by question type"),
        ("depth", "Graph retrieval by maximum depth"),
        ("build", "Graph construction by document count"),
    ]:
        if (folder / (key + ".csv")).exists():
            choices[key] = name
    if not choices:
        return
    st.subheader("Benchmark charts", anchor=False)
    field = st.selectbox("Measurement", list(choices), format_func=choices.get)
    data = (
        pd.read_csv(folder / (field + ".csv"))
        if field in ("types", "depth", "build")
        else frame
    )
    image = scientific_chart(field, choices[field], data, k)
    st.image(image, width=840)
    st.download_button(
        "Download chart", image, file_name=field + ".png", mime="image/png"
    )


def question_results(folder):
    from src.report import read

    rows = read(folder, "raw.jsonl")
    if rows.empty:
        return
    st.subheader("Per-question results", anchor=False)
    questions = rows.drop_duplicates("id").set_index("id")["question"].to_dict()
    qid = st.selectbox(
        "Question", list(questions), format_func=lambda key: questions[key]
    )
    group = rows.loc[rows["id"] == qid]
    st.text("Reference answer · " + str(group.iloc[0]["truth"]))
    cols = ["mode", "answer", "em", "f1", "recall_k", "status", "latency_s", "error"]
    table(
        group[[col for col in cols if col in group]].round(3),
        "Answers and measurements",
    )
    with st.expander("Question details and source evidence"):
        details(json.loads(group.to_json(orient="records")))


def evaluation():
    from benchmark import run

    header(
        NAV[5],
        "Each HotpotQA question uses only its own distractor set. Use the pilot before opening held-out results.",
    )
    with st.form("benchmark"):
        a, b = st.columns(2)
        split = a.selectbox("Partition", ["pilot", "heldout"])
        n = b.number_input("Questions", 1, 500, 20 if split == "pilot" else 100)
        chosen = st.multiselect("Systems", MODES, default=MODES)
        st.caption(
            f"Use 20–30 for a pilot, 100 for initial evaluation or 200–500 for an extended run. K = {cfg.k} · Evidence limit = {cfg.budget} tokens. Runs can take hours."
        )
        start = st.form_submit_button("Run benchmark", type="primary")
    if start:
        if not chosen:
            flag("Choose a system.")
            return
        bar = st.progress(0.0)
        with st.spinner("Evaluating local models…"):
            completed = run(cfg, int(n), split, chosen, progress=bar.progress)
        flag(f"Benchmark saved in {completed.name}.", "green")
    folders = experiments()
    if not folders:
        flag("Completed benchmarks will appear here.", "muted")
        return
    selected = st.selectbox("Saved experiment", folders, format_func=lambda p: p.name)
    frame = pd.read_csv(selected / "summary.csv")
    if "successful" in frame and (frame["successful"] < frame["attempted"]).any():
        flag("Some responses failed. Review the per-question results and raw export.")
    st.subheader("Measured results", anchor=False)
    columns = [
        "mode",
        "attempted",
        "successful",
        "em",
        "f1",
        "recall_k",
        "grounded",
        "latency_s",
    ]
    table(
        frame[[col for col in columns if col in frame]]
        .round(3)
        .rename(
            columns={
                "mode": "System",
                "attempted": "Runs",
                "successful": "Successes",
                "em": "Exact match",
                "f1": "F1",
                "recall_k": "Recall at K",
                "grounded": "Faithfulness",
                "latency_s": "Latency (s)",
            }
        ),
        "Measured results",
    )
    with st.expander("All metrics and system comparison"):
        full = frame.set_index("mode").T.round(4).rename_axis("Metric").reset_index()
        table(full, "All measured metrics")
        st.dataframe(frame.round(3), hide_index=True, use_container_width=True)
    st.caption(
        "Dashes and blank cells indicate inapplicable or unavailable measurements. Faithfulness and unsupported claims use lexical proxies. See docs/evaluation.md."
    )
    with st.expander("Run settings and hardware"):
        details(json.loads((selected / "run.json").read_text(encoding="utf8")))
    for col, f in zip(
        st.columns(4), ["summary.csv", "summary.json", "raw.csv", "raw.jsonl"]
    ):
        col.download_button(f, (selected / f).read_bytes(), file_name=f)
    charts(selected, frame)
    question_results(selected)


def settings():
    header(
        NAV[6],
        "Changes apply to future requests. Rebuild an existing collection after changing the chunk size or overlap.",
    )
    if S.pop("saved", False):
        flag("Settings saved.", "green")
    values = asdict(cfg)

    def fields(items):
        cols = st.columns(2)
        for i, (field, label, lo, hi) in enumerate(items):
            values[field] = cols[i % 2].number_input(label, lo, hi, values[field])

    with st.form("settings"):
        with st.container(key="options_generation"):
            st.subheader("Local generation", anchor=False)
            a, b = st.columns(2)
            values["endpoint"] = a.text_input("Ollama endpoint", cfg.endpoint)
            values["model"] = b.text_input("Model tag", cfg.model)
            fields(
                [
                    ("temperature", "Temperature", 0.0, 2.0),
                    ("context", "Context window", 512, 32768),
                    ("budget", "Evidence token budget", 64, 30000),
                    ("output", "Output token limit", 32, 2048),
                    ("timeout", "Timeout (seconds)", 10, 1800),
                    ("threads", "CPU threads", 1, 32),
                ]
            )
        with st.container(key="options_retrieval"):
            st.subheader("Index and retrieval")
            fields(
                [
                    ("chunk", "Target chunk size", 25, 512),
                    ("overlap", "Overlap", 0, 256),
                    ("k", "Top K", 1, 30),
                    ("depth", "BFS depth", 1, 3),
                    ("nodes", "Visited nodes", 2, 1000),
                    ("paths", "Maximum paths", 1, 30),
                    ("threshold", "Entity similarity threshold", 0.0, 1.0),
                ]
            )
        with st.container(key="options_weights"):
            st.subheader("Ranking weights")
            st.caption("Weights are normalized by their sum.")
            fields(
                [
                    (f, f.title(), 0.0, 1.0)
                    for f in [
                        "semantic",
                        "entity",
                        "path",
                        "quality",
                        "source",
                        "length",
                    ]
                ]
            )
        save = st.form_submit_button("Save settings", type="primary")
        reset = st.form_submit_button("Restore defaults")
    if save or reset:
        (Config() if reset else Config(**values)).save()
        S.saved = True
        st.rerun()


cfg = Config.load()
S.setdefault("page", 0)
masthead(cfg)
with st.sidebar:
    navigation(cfg)
active = json.loads(ACTIVE.read_text(encoding="utf8")) if ACTIVE.exists() else {}
idx = None
ready = (STORAGE / "minilm/model.safetensors").exists() and (
    STORAGE / "qwen.json"
).exists()
if not ready:
    flag("Run python prepare.py before indexing or generating answers.")
elif not ACTIVE.exists():
    try:
        activate(demo(), "Connected facts · demo", cfg)
    except Exception as exc:
        logger.exception("Demo initialization failed")
        flag(str(exc))
elif active:
    try:
        idx = restore(active["key"])
    except Exception as exc:
        logger.exception("Collection could not be opened")
        flag(f"Index unavailable. Build a new collection in Documents. {exc}")
if idx and tuple(idx.params) != (cfg.chunk, cfg.overlap):
    flag("Chunk settings changed. Rebuild in Documents.")
if S.get("notice"):
    flag(S.pop("notice"), "green")
try:
    [
        dashboard,
        documents,
        question,
        explorer,
        lambda: question(True),
        evaluation,
        settings,
    ][S.page]()
except Exception as exc:
    logger.exception("Page failed")
    flag(str(exc))
''',
}

if __name__ == '__main__':
    main()
