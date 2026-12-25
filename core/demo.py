"""A fixed, synthetic example. Never run an applicant's files through this module."""

from .analyzer import Report
from .chat import INSUFFICIENT
from .chunker import chunk
from .document_parser import parse
from .resume_coach import audit
from .retrieval import Index
from .schemas import (
    Answer,
    Citation,
    Fact,
    Guidance,
    Interview,
    JobProfile,
    Judgment,
    Practice,
    Question,
    Requirement,
    ResumeProfile,
    Rewrite,
)

RESUME = """Alex Morgan

Summary
Backend developer building Python services for small teams.

Skills
Python, FastAPI, PostgreSQL, Git, unittest

Experience
Built REST endpoints in Python for an inventory service.
Reviewed pull requests with Git and wrote unit tests with unittest.
Helped with API documentation.

Projects
Trail Log: built a FastAPI trip planner and designed PostgreSQL tables for route data.
Deployed the planner to Render.

Education
BSc Computer Science"""
JOB = """Junior Backend Engineer at Fieldnotes

Requirements
Build services in Python.
Design REST endpoints.
Model data in PostgreSQL.
Collaborate using Git.

Preferred
Write automated tests with pytest.
Package applications with Docker.

Responsibilities
Document API usage for consumers.

Nice to Have
Experience with AWS."""
EXAMPLES = [
    (
        "Python",
        "Programming Languages",
        "Must Have",
        "Built REST endpoints in Python for an inventory service.",
        "Matched",
        "Python is used in a service context.",
        "Describe one endpoint and its validation rules.",
    ),
    (
        "REST APIs",
        "Backend",
        "Must Have",
        "Built REST endpoints in Python for an inventory service.",
        "Matched",
        "The inventory service directly demonstrates endpoint development.",
        "Prepare an example request and response.",
    ),
    (
        "PostgreSQL",
        "Databases",
        "Must Have",
        "designed PostgreSQL tables for route data.",
        "Matched",
        "Trail Log demonstrates schema design for the requested database.",
        "Explain a relationship between two tables.",
    ),
    (
        "Git",
        "Tools",
        "Must Have",
        "Reviewed pull requests with Git",
        "Matched",
        "Pull request reviews demonstrate collaboration.",
        "Bring one example of feedback you gave.",
    ),
    (
        "pytest",
        "Tools",
        "Preferred",
        "wrote unit tests with unittest",
        "Partially Matched",
        "Unit testing transfers, but pytest fixtures are not shown.",
        "Port one unittest case to pytest.",
    ),
    (
        "Docker",
        "DevOps",
        "Preferred",
        None,
        "Not Evidenced",
        "No packaging example was found. The role prefers reproducible application builds.",
        "Containerize Trail Log locally.",
    ),
    (
        "API documentation",
        "Backend",
        "Responsibilities",
        "Helped with API documentation.",
        "Partially Matched",
        "The contribution is unclear. Consumers need usable endpoint examples.",
        "Clarify which sections you contributed to.",
    ),
    (
        "AWS",
        "Cloud",
        "Nice to Have",
        "Deployed the planner to Render.",
        "Partially Matched",
        "Deployment experience transfers, but AWS-specific work is not shown.",
        "Compare Render deployment with an AWS service.",
    ),
]
PRACTICE = [
    (
        "Fixtures and parameterization",
        "Add tests to Trail Log.",
        "Port one test, add a fixture, then parameterize.",
        "Pass five input cases locally.",
    ),
    (
        "Images, ports and environment variables",
        "Package the trip planner.",
        "Build an image, run locally, then document startup.",
        "Rebuild from a clean checkout and serve one endpoint.",
    ),
    (
        "OpenAPI and error examples",
        "Document the route endpoint.",
        "Specify parameters, responses, then errors.",
        "Have a peer complete two requests from the guide.",
    ),
    (
        "AWS deployment options",
        "Sketch a deployment for Trail Log.",
        "Map compute, storage and permissions.",
        "Explain three service choices in a two-minute walkthrough.",
    ),
]


def example():
    doc = parse("sample.txt", RESUME.encode())
    resume = chunk(doc)
    job = chunk(parse("role.txt", JOB.encode(), "Job description"))
    index = Index(resume + job)

    def cite(text, chunks=resume):
        return Citation(
            chunk_id=next(c.chunk_id for c in chunks if text in c.original_text), quote=text
        )

    facts = [
        Fact(kind=k, chunk_id=c.chunk_id, quote=c.original_text)
        for k, c in zip(
            ["Name", "Summary", "Skill", "Experience", "Project", "Education"], resume, strict=True
        )
    ]
    lines = [s for c in job[1:] for s in c.original_text.splitlines() if s]
    rows = []
    for i, (skill, category, importance, quote, status, reason, action) in enumerate(EXAMPLES):
        req = Requirement(
            skill=skill, category=category, importance=importance, source=cite(lines[i], job)
        )
        practice = None
        if i >= 4:
            learn, project, sequence, milestone = PRACTICE[i - 4]
            practice = Practice(
                learn=learn, project=project, sequence=sequence, milestone=milestone
            )
        rows.append(
            (
                req,
                Judgment(
                    index=i,
                    status=status,
                    explanation=reason,
                    evidence=[cite(quote)] if quote else [],
                    confidence="Medium" if i in (6, 7) else "High",
                    quality=(
                        "Direct"
                        if i < 4
                        else ["Transferable", "None", "Limited", "Transferable"][i - 4]
                    ),
                    next_action=action,
                    practice=practice,
                ),
            )
        )
    profile = JobProfile(
        title="Junior Backend Engineer",
        company="Fieldnotes",
        level="Junior",
        minimum_experience="",
        education=[],
        languages=["Python"],
        technologies=["REST", "PostgreSQL"],
        tools=["Git", "Docker", "pytest"],
        soft_skills=[],
        domain=[],
        certifications=[],
        keywords=["Python", "REST", "PostgreSQL", "Git", "Docker", "pytest", "AWS"],
        deliverables=["API documentation"],
        requirements=[r for r, _ in rows],
    )
    edits = [
        (
            "Summary",
            resume[1].original_text,
            "Python backend developer building services for small teams.",
            "Lead with the role’s primary language.",
        ),
        (
            "Experience",
            "Helped with API documentation.",
            "Contributed to API documentation.",
            "Use a direct verb. Which endpoint did you document? Add a real count only if available.",
        ),
        (
            "Project",
            resume[4].original_text.splitlines()[0],
            "Built Trail Log, a FastAPI trip planner, and designed its PostgreSQL tables for route data.",
            "Connect implementation to the data model.",
        ),
    ]
    guide = Guidance(
        strengths=[
            "Trail Log connects a FastAPI application to a PostgreSQL data model.",
            "The inventory service demonstrates practical REST development.",
        ],
        improvements=[
            "Specify your documentation responsibilities.",
            "Add a verified outcome to the inventory bullet if available.",
        ],
        rewrites=[
            Rewrite(focus=f, original=cite(o), suggestion=s, reason=r) for f, o, s, r in edits
        ],
        seven_days=[
            "Days 1–2 · Review the Trail Log data model.",
            "Days 3–5 · Port tests to pytest and build a Docker image.",
            "Days 6–7 · Document startup and rehearse a demo.",
        ],
        thirty_days=[
            "Week 1 · Build a reproducible local demo.",
            "Week 2 · Cover error cases and add API examples.",
            "Week 3 · Compare hosting and permissions.",
            "Week 4 · Run a mock interview and revise only verified claims.",
        ],
        interview=[
            "Explain a REST error contract.",
            "Walk through the trip planner schema.",
            "Compare unittest setup with pytest fixtures.",
        ],
    )
    return Report(
        ResumeProfile(facts=facts), profile, rows, index, guide, audit(doc, profile), True
    )


def interview(report):
    prompts = [
        (
            0,
            "Technical",
            "How would you validate an inventory item in Python?",
            "Input types, Invalid data, Tests",
        ),
        (
            1,
            "Conceptual",
            "What makes a REST operation idempotent?",
            "Definition, Example, Retry behavior",
        ),
        (
            2,
            "Project-based",
            "How did you model route data in Trail Log?",
            "Entities, Keys, Design trade-off",
        ),
        (
            3,
            "Behavioral",
            "Describe a pull request review where you gave feedback.",
            "Context, Feedback, Outcome",
        ),
        (
            4,
            "Technical",
            "How would you replace unittest setup with pytest fixtures?",
            "Scope, Setup, Cleanup",
        ),
        (
            5,
            "Scenario-based",
            "How would you package the planner for a teammate?",
            "Dependencies, Image, Smoke test",
        ),
        (
            6,
            "Experience-based",
            "What did you contribute to API documentation?",
            "Audience, Personal contribution, Example",
        ),
        (
            7,
            "Scenario-based",
            "How would you compare Render with an AWS deployment?",
            "Workload, Permissions, Cost",
        ),
        (
            0,
            "HR",
            "Why does this junior backend role interest you?",
            "Motivation, Example, Learning goal",
        ),
        (
            1,
            "Technical",
            "How should an inventory API report invalid input?",
            "Status code, Payload, Security",
        ),
        (2, "Conceptual", "When would an index slow writes?", "Read path, Write cost, Measurement"),
        (
            4,
            "Behavioral",
            "Tell me about a time a test changed your approach.",
            "Issue, Decision, Outcome",
        ),
    ]
    result = []
    for i, (n, category, q, parts) in enumerate(prompts):
        r, j = report.rows[n]
        result.append(
            Question(
                question=q,
                category=category,
                difficulty="Intermediate" if i % 2 else "Easy",
                skill=r.skill,
                reason="The role asks you to " + r.source.quote[0].lower() + r.source.quote[1:]
                if n != 7
                else "AWS is a desirable skill.",
                components=parts.split(", "),
                framework="STAR · Situation, Task, Action, Result"
                if category == "Behavioral"
                else "State the approach, give an example, explain the trade-off.",
                sources=[r.source.chunk_id] + [c.chunk_id for c in j.evidence],
            )
        )
    return Interview(questions=result)


def demo_answer(report, question, hits):
    q = question.casefold()
    for r, j in report.rows:
        if r.skill.lower().split()[0] in q or (
            r.skill == "Docker" and any(t in q for t in ["miss", "gap", "first"])
        ):
            return Answer(
                answer=f"{r.skill} · {j.explanation} {j.next_action}",
                evidence=[r.source, *j.evidence],
            )
    if any(
        t in q
        for t in (
            "project",
            "skill",
            "match",
            "backend",
            "prepare",
            "summary",
            "interview",
            "trail",
        )
    ):
        c = next(c for c in hits if c.section_name == "Projects" or "Python" in c.original_text)
        return Answer(
            answer="Start with this example and explain your contribution to the backend design.",
            evidence=[Citation(chunk_id=c.chunk_id, quote=c.original_text)],
        )
    return Answer(answer=INSUFFICIENT, evidence=[])
