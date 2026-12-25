from base64 import b64encode


def artwork(svg):
    # Only for the static brand assets defined here. Keep user input out of HTML.
    encoded = b64encode(svg.encode()).decode("ascii")
    return f'<img alt="" src="data:image/svg+xml;base64,{encoded}">'


LOGO = artwork("""<svg xmlns="http://www.w3.org/2000/svg" width="42" height="42" viewBox="0 0 44 44" fill="none">
<path d="M2 22Q22 -7 42 22Q22 51 2 22Z" stroke="#D7F36B" stroke-width="3"/>
<circle cx="22" cy="22" r="10" stroke="#D7F36B" stroke-width="3"/>
<circle cx="22" cy="22" r="4" fill="#D7F36B"/></svg>""")
BRAND = f'<div class="rl-brand">{LOGO}RoleLens</div>'


def landscape():
    """Draw a contour map across three ridges, rising to a single waypoint."""
    curves = []
    for i in range(34):
        curves.append(
            f'<path d="M0 {142 + 4 * i} C110 {215 + 3 * i} 138 {35 + 5 * i} 312 {112 + 4 * i} S488 {36 + 7 * i} 620 {14 + 4 * i}"/>'
        )
    for i in range(34):
        curves.append(
            f'<path d="M0 {185 + 4 * i} C224 {255 + 4 * i} 304 {54 + 5 * i} 438 {62 + 3 * i} S540 {158 + 2 * i} 620 {80 + 4 * i}"/>'
        )
    for i in range(27):
        curves.append(
            f'<path d="M140 {235 + i * 4} C300 {121 + 4 * i} 375 {241 + 2 * i} 620 {76 + 4 * i}"/>'
        )
    return artwork(
        """<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 620 220" fill="none">
    <defs>
    <linearGradient id="ink"><stop stop-color="#7cdeab" stop-opacity="0"/>
    <stop offset=".42" stop-color="#86eeb2" stop-opacity=".36"/>
    <stop offset=".7" stop-color="#e1ff87" stop-opacity=".8"/>
    <stop offset="1" stop-color="#84d8ae" stop-opacity=".4"/></linearGradient>
    <radialGradient id="glow"><stop stop-color="#e0ff7f" stop-opacity=".45"/>
    <stop offset="1" stop-color="#ceff7b" stop-opacity="0"/></radialGradient>
    <pattern id="dots" width="19" height="19" patternUnits="userSpaceOnUse">
    <circle cx="4" cy="4" r="1" fill="#c5eecc" opacity=".28"/></pattern>
    </defs><path fill="url(#dots)" d="M95 0h525v220H95z"/>
    <g stroke="url(#ink)" stroke-width=".85">"""
        + "".join(curves)
        + """</g>
    <path d="M59 172C171 221 208 65 295 112S399 127 438 62" stroke="#f4ffe3"
     stroke-width="2" stroke-dasharray="2 7" stroke-linecap="round"/>
    <circle cx="295" cy="112" r="5" fill="#173e32" stroke="#e9ffbf" stroke-width="2"/>
    <circle cx="438" cy="62" r="62" fill="url(#glow)"/>
    <circle cx="438" cy="62" r="28" stroke="#e7ff98" stroke-opacity=".5"/>
    <circle cx="438" cy="62" r="17" fill="#d7f36b"/>
    <path d="M431 62l5 5 10-11" stroke="#143b31" stroke-width="3" stroke-linejoin="round" stroke-linecap="round"/>
    </svg>"""
    )


HERO = f"""<div class="rl-hero">
{landscape()}
<div><h1>Find your <span>fit.</span></h1>
<p>See where your resume matches the role and what to improve before you apply.</p></div></div>"""

PROCESSING = """<div class="rl-thinking" role="status" aria-live="polite">
<i aria-hidden="true"></i><span>Analyzing your fit…</span></div>"""


def doc_title(job):
    path = (
        '<rect x="3" y="7" width="18" height="14" rx="2"/><path d="M8 7V4h8v3M3 12q9 4 18 0M12 13v3"/>'
        if job
        else '<path d="M5 3h10l4 4v14H5zM14 3v5h5M9 12h6M9 16h5"/>'
    )
    label = "Job description" if job else "Your resume"
    icon = artwork(
        f'<svg xmlns="http://www.w3.org/2000/svg" width="23" height="23" viewBox="0 0 24 24" fill="none" stroke="#205c48" stroke-linejoin="round" stroke-linecap="round" stroke-width="1.7">{path}</svg>'
    )
    return f'<div class="rl-doc-title"><span class="rl-icon">{icon}</span>{label}</div>'
