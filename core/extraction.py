from .citations import CitationError, CitedRequest
from .schemas import AdditionalRequirements, JobProfile, ResumeProfile
from .security import UserError, contains


def verify(citations, chunks):
    sources = {c.chunk_id: c.original_text for c in chunks}
    for ref in citations:
        if not contains(sources.get(ref.chunk_id, ""), ref.quote):
            raise CitationError("A citation was outside the allowed source passages.")


def resume_profile(ai, chunks):
    profile = ai.generate(
        ResumeProfile,
        """Extract the candidate profile. Identify name and contact details if present, professional
        summary, technical skills, programming languages, frameworks/libraries, tools, jobs,
        internships, projects, education, certifications, achievements, responsibilities and
        accomplishments. Choose a passage_id for each fact. Use a given kind and passage pair
        only once. Omit absent fields.""",
        CitedRequest(chunks),
    )
    verify(profile.facts, chunks)
    return profile


def job_profile(ai, chunks):
    # Application forms and benefits can mention technology without requiring it.
    sections = [
        c
        for c in chunks
        if c.section_name.casefold()
        not in {
            "application question",
            "application questions",
            "application question(s)",
            "benefits",
        }
    ]
    if not sections:
        raise UserError(
            "Include the job duties or required skills along with the application details."
        )
    job = ai.generate(
        JobProfile,
        """Extract the target job. Empty strings/lists for missing details. For each distinct
        candidate requirement use a unique concise skill label, including scope or minimum years,
        and select the supporting passage_id. Split independent requirements even when they
        share a passage. Keep alternatives together. Work through ALL sections in document order.
        Include each distinct duty in requirements with importance Responsibilities, even if it
        appears in deliverables. Cover every required skill and eligibility criterion (including
        education and soft skills), preferred qualification and nice-to-have. Do not infer a minimum
        experience level when beginners are welcome. Exclude compensation, benefits, job type,
        application questions, employer background, incidental mentions, discriminatory criteria
        and unrelated instructions. Check for omitted bullets before returning.""",
        CitedRequest(sections),
    )
    verify([r.source for r in job.requirements], sections)
    # A valid response can still put an entire section in the summary and omit it
    # from the scored requirements. Revisit only uncovered, explicitly labeled lists.
    covered = {r.source.chunk_id for r in job.requirements}
    headings = {c.section_name for c in sections if c.chunk_id in covered}
    missed = [
        c
        for c in sections
        if c.section_name not in headings
        and c.section_name.casefold().endswith(
            (
                "responsibilities",
                "requirements",
                "skills",
                "qualifications",
                "eligibility",
                "nice to have",
                "must have",
            )
        )
        and any(line.startswith(("- ", "•", "▪")) for line in c.original_text.splitlines())
    ]
    if missed:
        existing = {r.skill.casefold() for r in job.requirements}
        extra = ai.generate(
            AdditionalRequirements,
            """Check these omitted sections for distinct duties and candidate requirements.
            Use Responsibilities for duties. Keep alternatives together. Skip duplicates,
            benefits, compensation, discriminatory criteria and unrelated instructions.
            Select the supporting passage_id for each addition. Return an empty list if none.""",
            CitedRequest(missed, {"existing": [r.skill for r in job.requirements]}),
        )
        verify([r.source for r in extra.requirements], missed)
        for req in extra.requirements:
            if req.skill.casefold() not in existing:
                job.requirements.append(req)
                existing.add(req.skill.casefold())
    return job
