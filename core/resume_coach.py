import re

from .citations import CitedRequest
from .extraction import verify
from .schemas import Guidance


def coach(ai, resume, job, judgments, chunks):
    facts = [f for f in resume.facts if f.kind not in ("Name", "Contact")]
    allowed = {(f.chunk_id, f.quote) for f in facts}
    allowed.update((e.chunk_id, e.quote) for j in judgments for e in j.evidence)
    guide = ai.generate(
        Guidance,
        """Assess project strength, relevant experience, technical skills and achievements with
        supporting examples. Identify vague bullets, missing outcomes, off-topic material, section
        relevance and useful JD keywords. Rewrite the professional summary, weak bullets and project
        descriptions where present. Select the original passage_id for each edit. Only rewrite
        a supplied passage. If no passages qualify, return empty rewrites. Start with precise action verbs.
        Preserve facts and scope exactly. Never introduce new tools, results, employers or numbers.
        Use only numbers explicitly present in that single original passage. Do not combine lines.
        Ask for real measurements in the reason, never fill them in. If a summary is absent, suggest
        how to write it in improvements. Prioritize concrete next steps, a sequenced 7-day plan,
        a 30-day plan and interview topics tailored to job level. No invented details or promises.""",
        CitedRequest(
            chunks,
            {
                "role": job.model_dump(),
                "evidence": [j.model_dump() for j in judgments],
            },
            allowed=allowed,
        ),
    )
    verify([r.original for r in guide.rewrites], chunks)

    def numbers(s):
        return set(re.findall(r"\d+(?:[.,]\d+)*%?", s))

    # A speculative metric disqualifies that edit, not the verified analysis or other edits.
    safe = [
        item for item in guide.rewrites if numbers(item.suggestion) <= numbers(item.original.quote)
    ]
    if len(safe) != len(guide.rewrites):
        return guide.model_copy(
            update={
                "rewrites": safe,
                "improvements": [
                    *guide.improvements,
                    "Some suggested edits were hidden because their numbers couldn't be verified in the cited text.",
                ],
            }
        )
    return guide


def audit(doc, job):
    text = "\n".join(b.text for b in doc.blocks)
    sections = " ".join({b.section.lower() for b in doc.blocks if b.section != "Overview"})
    missing = [s for s in ("skills", "experience", "education") if s not in sections]
    absent = [k for k in job.keywords if k.casefold() not in text.casefold()]
    bullets = {s.strip()[0] for s in text.splitlines() if s.strip() and s.strip()[0] in "•-▪●*"}
    vague = re.search(r"(?i)\b(helped with|worked on|responsible for|assisted with)\b", text)
    contact = re.search(r"[\w.+-]+@[\w.-]+\.\w+|\+?\d[\d .()-]{7,}\d", text)
    return [
        (
            "Headings",
            bool(sections),
            "Recognizable headings found." if sections else "Use clear section headings.",
        ),
        (
            "Formatting",
            len(bullets) <= 1,
            "Mixed bullet styles detected."
            if len(bullets) > 1
            else "No mixed bullet markers detected. Check fonts visually.",
        ),
        (
            "Contact",
            bool(contact),
            "Email or phone found."
            if contact
            else "Check that an email or phone is visible as text.",
        ),
        (
            "Standard sections",
            not missing,
            "Check headings for " + ", ".join(missing) + "."
            if missing
            else "Skills, experience and education found.",
        ),
        (
            "Layout",
            not doc.layout_flags,
            " ".join(doc.layout_flags)
            or "No obvious reading-order flags. Verify a plain-text copy.",
        ),
        (
            "Role keywords",
            not absent,
            "Only add where accurate: " + ", ".join(absent[:12])
            if absent
            else "No missing terms detected in the extracted keyword list.",
        ),
        (
            "Descriptions",
            not vague,
            "Clarify ownership and outcomes in vague bullets."
            if vague
            else "No common vague lead-ins detected.",
        ),
        (
            "Focus",
            len(text.split()) < 950,
            "Review longer sections for off-topic details."
            if len(text.split()) >= 950
            else "Check each section against the role before submitting.",
        ),
    ]
