import streamlit as st

CSS = """
<style>
:root{--forest:#133e32;--leaf:#20634d;--lime:#daf77d;--muted:#5a7066;--line:#dce5df}
[data-testid="stAppViewContainer"],[data-testid="stMain"]{background:#f5f7f5}
[data-testid="stMainBlockContainer"]{padding:3.25rem clamp(24px,4.4vw,86px) 2.5rem}
[data-testid="stSidebar"]{background:linear-gradient(165deg,#143f34,#0c3029 92%)}
@media(min-width:1000px){
[data-testid="stSidebar"]{max-width:276px}
[data-testid="stSidebarContent"]{max-width:100%}
}
.st-key-rail{margin-top:-26px}
.rl-brand{display:flex;align-items:center;gap:10px;font:800 26px/1.2 Manrope,sans-serif;letter-spacing:-1.25px;
color:white;padding:0 8px 21px;border-bottom:1px solid #ffffff21;margin-bottom:11px}
.rl-brand img{width:36px}
.rl-navlabel,.rl-kicker{font-size:10.5px;font-weight:800;letter-spacing:1.65px;text-transform:uppercase}
.rl-navlabel{color:#9cbfb1;padding:20px 13px 7px}
.rl-kicker{color:#28664e;display:flex;align-items:center;gap:10px}
.rl-kicker:before{content:'';width:21px;height:2px;background:#388063}
.st-key-rail button{justify-content:flex-start;min-height:43px;padding:0 13px;
gap:11px;color:#deebe4;border:none;background:transparent;box-shadow:none;border-radius:10px;transition:background .2s}
.st-key-rail button p{font-size:14px;font-weight:550}
.st-key-rail button>div{justify-content:flex-start;width:100%}
.st-key-rail button>div>span{justify-content:flex-start;gap:12px}
.st-key-rail button:hover{background:#ffffff10;color:#fff}
.st-key-rail [class*="st-key-selected"] button{color:#133e32;background:var(--lime)}
.st-key-rail [class*="st-key-selected"] button p{font-weight:800}
.rl-rule{border-bottom:1px solid #ffffff21;margin:26px 0 12px}
.rl-side-note{color:#c1d4ca;font-size:13px;line-height:1.65;padding:8px 12px}
.st-key-body{max-width:1090px;margin:0 auto;padding:0 0 20px}
.rl-path{font-size:14px;font-weight:550;color:#66776e;white-space:nowrap}
.rl-path span{color:#a5b2ab;margin:0 9px}
.rl-path b{font-weight:750;color:#173b31}
.st-key-tryDemo button,.st-key-uploadJob button,.st-key-pasteButton button{color:#245744;min-height:33px;padding:4px 9px;gap:6px;border-radius:9px}
.st-key-tryDemo button{background:white;border:1px solid #dce4df;padding:6px 13px}
.st-key-tryDemo button p,.st-key-uploadJob button p,.st-key-pasteButton button p{font-size:13px;font-weight:700}
.st-key-tryDemo button:hover,.st-key-jobBox button:hover{background:#eaf3eb;color:#163e33}
.rl-hero{position:relative;isolation:isolate;display:flex;align-items:center;overflow:hidden;
background:radial-gradient(ellipse at 85% 135%,#447f57,transparent 55%),linear-gradient(108deg,#103d32 0%,#16513f 65%,#164637);
padding:30px clamp(24px,3.2vw,52px);min-height:clamp(176px,14.8vw,210px);border-radius:22px;margin-bottom:4px}
.rl-hero h1,.rl-page h1{font:800 clamp(43px,4.25vw,62px)/1.08 Manrope,sans-serif;
letter-spacing:-.055em;color:white;padding:0;margin:0 0 12px}
.rl-hero h1 span{color:var(--lime)}
.rl-hero p,.rl-page p{font-size:15px;line-height:1.6;color:#d6e9df;margin:0;max-width:390px;text-wrap:pretty}
.rl-hero>div{width:51%}
.rl-hero img{position:absolute;z-index:-1;width:60%;height:100%;object-fit:cover;object-position:70% center;right:0;top:0;mask-image:linear-gradient(to right,transparent,#000 30%)}
.rl-page{padding:4px 0 10px;overflow-wrap:anywhere}
.rl-page h1{font-size:clamp(34px,3.2vw,46px);color:#12372a;margin:10px 0 6px}
.rl-page p,.rl-muted{color:var(--muted);max-width:800px}
.st-key-resumeBox,.st-key-jobBox,.st-key-scorebox,.st-key-basics,.st-key-breakdown,.st-key-strong,.st-key-gaps{
background:white;border:1px solid var(--line);border-radius:18px;padding:21px 22px;
box-shadow:0 2px 3px #143c2904,0 7px 19px #143c2904}
.rl-doc-title{display:flex;align-items:center;gap:10px;font-size:18px;letter-spacing:-.6px;font-weight:800;color:#17392e;min-height:37px;white-space:nowrap}
.rl-icon{display:inline-flex;align-items:center;justify-content:center;flex-shrink:0;
width:36px;height:36px;background:#e8f3ec;border-radius:10px}
.rl-icon img{width:20px}
.st-key-jobBox .rl-icon{background:#f0f6d7}
.st-key-uploadJob button,.st-key-pasteButton button{background:#f3f7f4}
.st-key-jobBox textarea{font-size:14px;line-height:1.7;padding:15px 16px;color:#233e31}
.st-key-jobBox textarea::placeholder{color:#74857b;opacity:1}
.st-key-jobBox [data-baseweb="textarea"]{border-radius:12px;background:#f9fbfa}
[class*="st-key-drop"] section,.st-key-resumeLoaded,.st-key-jobLoaded{min-height:196px;display:flex;flex-direction:column;
background:#f7faf7;border:1.5px dashed #a4bcac;align-items:center;justify-content:center;
gap:5px;border-radius:12px;text-align:center;padding:12px 8px;color:#30473c}
[class*="st-key-drop"] section:before{content:'Drag and drop your file here';font-size:15px;font-weight:750;letter-spacing:-.25px}
[class*="st-key-drop"] section>div{flex:0 0 auto;justify-content:center;align-items:center;width:auto;min-height:0}
[class*="st-key-drop"] section>div span{font-size:12px;color:#65746b}
[class*="st-key-drop"] section>span{order:2;margin-top:9px}
[class*="st-key-drop"] section:hover{border-color:#205c48;background:#f0f7f1}
[class*="st-key-drop"] section button{border:1px solid #c6d7cb;color:#174b39;font-weight:700;background:white;border-radius:9px;box-shadow:0 2px 4px #173f3110}
[class*="st-key-drop"] section small{font-size:12px;color:#65746b}
.st-key-resumeLoaded,.st-key-jobLoaded{border:1px solid #c9ddce;background:#f4faf4;align-items:stretch}
.st-key-resumeLoaded button,.st-key-jobLoaded button{margin:auto;color:var(--leaf)}
.rl-filename{font-weight:750;color:var(--forest);overflow-wrap:anywhere}
.st-key-action{padding:7px 3px}
.rl-privacy{font-size:13px;line-height:1.6;display:flex;gap:12px;align-items:center;color:#566b61}
.rl-privacy span{width:16px;height:14px;flex:none;border:1.8px solid #4b7360;border-radius:4px;position:relative;margin-top:5px}
.rl-privacy span:before{position:absolute;content:'';top:-9px;left:2px;width:8px;height:8px;border:1.8px solid #4b7360;border-bottom:0;border-radius:8px 8px 0 0}
.st-key-cta button,.rl-thinking{background:#17533f;color:white;min-height:52px;gap:13px;border-radius:12px;box-shadow:0 4px 9px #174c3614;border:none}
.st-key-cta button:hover{background:#103e31;color:#e7ffa2}
.st-key-cta button p{font-size:16px;font-weight:750}
.rl-thinking{display:flex;align-items:center;justify-content:center;gap:10px;font-size:15px;font-weight:700}
.rl-thinking i{width:10px;height:10px;background:var(--lime);border-radius:50%;animation:breathe 1.65s ease-in-out infinite}
@keyframes breathe{50%{transform:scale(.65);opacity:.5}}
@supports (background-clip:text){
.rl-thinking span{background:linear-gradient(110deg,#c1dace 30%,white 48%,#c1dace 64%) 150% 0 / 280% 100%;background-clip:text;color:transparent;animation:glint 2s linear infinite}}
@keyframes glint{to{background-position:-50% 0}}
@media(prefers-reduced-motion:reduce){.rl-thinking i,.rl-thinking span{animation:none}}
.rl-fine{font-size:13px;line-height:1.65;color:#506258;overflow-wrap:anywhere}
.rl-fine a{color:#205c48}
.rl-ready{display:flex;justify-content:center;align-items:center;gap:8px;color:#42624e;font-size:13px;font-weight:650}
.rl-ready:before{content:'';border-radius:50%;height:7px;width:7px;background:#568460}
.rl-label{font-size:12px;font-weight:750;letter-spacing:.7px;text-transform:uppercase;color:#63756c}
.rl-line,.rl-quote,.rl-note{font-size:15px;line-height:1.65;color:#293c31;overflow-wrap:anywhere;white-space:pre-wrap}
.rl-line{margin-bottom:6px}
.rl-note{font-size:13px;color:#566960}
.rl-quote{border-left:3px solid #86a993;padding:6px 16px;background:#edf2e9;margin:6px 0}
.rl-quote small{font-size:12px;font-weight:700;display:block;color:#205c48;margin-top:5px}
.rl-status{display:inline-block;font-size:12px;line-height:1.6;font-weight:800;padding:3px 10px;border-radius:6px}
.rl-match{background:#e3f1e6;color:#205c48}
.rl-partial{background:#fcf0d7;color:#85571a}
.rl-gap{background:#f7e5df;color:#984937}
.rl-score{display:flex;align-items:center;gap:28px;flex-wrap:wrap;padding:8px}
.rl-dial{border-radius:50%;width:174px;height:174px;display:grid;place-items:center}
.rl-dial>div{width:148px;height:148px;border-radius:50%;background:#153f33;
display:grid;place-content:center;text-align:center;font-size:13px;color:#c4decf}
.rl-dial b{font-size:43px;letter-spacing:-2px;color:white;line-height:1.25}
.rl-score h2{font:800 22px/1.3 Manrope,sans-serif;letter-spacing:-.6px;margin:0 0 12px;padding:0}
.rl-stats{display:flex;flex-wrap:wrap;gap:15px 30px}
.rl-stats strong{display:block;font-size:23px;line-height:1.35;margin-bottom:4px}
.rl-banner{background:#e7eddd;color:#294e3e;font-size:14px;padding:12px 17px;
border-radius:9px;border:1px solid #d6e0cd;line-height:1.6}

.st-key-scorebox{background:linear-gradient(115deg,#113f33,#205942);border:none}
.st-key-scorebox .rl-note{color:#ccded4;padding:3px 8px}
.rl-score h2,.rl-stats strong{color:white}
.st-key-body [data-testid="stTabs"] [role="tab"] p{font-size:14px;font-weight:700}
.st-key-body h3{letter-spacing:-.5px;font-size:21px;color:var(--forest)}
@media(max-width:1160px){.st-key-resumeBox,.st-key-jobBox{padding:16px}
.rl-doc-title{font-size:16px;gap:7px}.rl-hero p{font-size:14px}.rl-icon{width:31px;height:31px}
.st-key-uploadJob button,.st-key-pasteButton button{padding:4px 7px}}
@media(max-width:1050px){.st-key-body [data-testid="stHorizontalBlock"]:has(>.stColumn .st-key-jobBox)>.stColumn{width:100%;flex:1 1 100%}
.rl-hero>div{width:60%}.rl-hero img{width:53%}}
@media(max-width:760px){.st-key-rail{margin-top:0}
[data-testid="stMainBlockContainer"]{padding:3.4rem 16px 1.5rem}
.rl-path{font-size:13px}.rl-path span,.rl-path b{display:none}
.rl-hero{padding:23px 21px;align-items:start;min-height:182px}
.rl-hero h1{font-size:37px}.rl-hero>div{width:76%}.rl-hero p{font-size:14px}
.rl-hero img{width:73%;height:75%;top:32%;right:-7%;mask-image:linear-gradient(125deg,transparent 24%,#000 68%)}
.rl-score{justify-content:center}.rl-stats{gap:12px}.rl-stats strong{font-size:20px}
.st-key-cta,[data-testid="stLayoutWrapper"]:has(>.st-key-cta){width:100%!important;flex-basis:100%}
.rl-privacy{font-size:12px}
.st-key-action{gap:13px}.rl-doc-title{font-size:16px}}
@media(max-width:380px){.st-key-jobHeader .rl-icon{display:none}.rl-hero>div{width:90%}}
</style>"""


def styles():
    st.html(CSS)
