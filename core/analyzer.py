import json
from collections import Counter
from dataclasses import dataclass

from pydantic import ValidationError

from .chunker import chunk
from .citations import CitationError, CitedRequest
from .extraction import job_profile, resume_profile, verify
from .gemini_client import Gemini, StructuredOutputError
from .resume_coach import audit, coach
from .retrieval import Index
from .schemas import Guidance, JobProfile, Judgment, Judgments, ResumeProfile
from .scoring import ordered, score
from .security import UserError


@dataclass
class Report:
    resume: ResumeProfile
    job: JobProfile
    rows: list
    index: Index
    guide: Guidance
    checks: list
    demo: bool = False

    @property
    def score(self):
        return score(self.rows)

    @property
    def title(self):
        return " · ".join(filter(None, [self.job.title or "Target role", self.job.company]))

    def source(self, ref):
        return self.index.chunks[ref.chunk_id].source


class AssessmentRequest(CitedRequest):
    """Keep independently valid rows so a single bad result can be requested again."""

    def response_schema(self, schema):
        spec = super().response_schema(schema)
        count = len(self.payload["context"]["requirements"])
        spec["properties"]["results"].update(minItems=count, maxItems=count)
        return spec

    def parse(self, schema, raw):
        batch = json.loads(raw)
        if (
            not isinstance(batch, dict)
            or set(batch) != {"results"}
            or not isinstance(batch["results"], list)
        ):
            raise ValueError("Invalid assessment batch")
        rows = [r for r in batch["results"] if isinstance(r, dict) and type(r.get("index")) is int]
        expected = {r["index"] for r in self.payload["context"]["requirements"]}
        counts = Counter(r["index"] for r in rows)
        valid = []
        for row in rows:
            if row["index"] not in expected or counts[row["index"]] != 1:
                continue
            try:
                valid.append(super().parse(Judgment, json.dumps(row)))
            except (ValidationError, CitationError):
                # Never repair evidence, status or a missing plan by guessing.
                continue
        if not valid:
            raise ValueError("No valid assessments")
        return schema(results=valid)


def assess(ai, job, index, progress):
    reqs = job.requirements
    evidence = index.search(
        [f"Does the candidate demonstrate {r.skill}? {r.source.quote}" for r in reqs], "Resume"
    )
    progress("Analyze · Verifying requirement evidence")

    def classify(ids):
        selected = {c.chunk_id: c for i in ids for c in evidence[i]}
        response = ai.generate(
            Judgments,
            """Evaluate each indexed requirement exactly once using only its allowed resume chunks.
            Use its original index. Cite only passage IDs whose parent chunk_id is allowed for
            that exact index. The JD is not candidate evidence. A match needs direct proof or
            well-supported equivalence. Partial requires specific incomplete or transferable evidence.
            Mere relatedness is not proof. For Matched and Partially Matched include at least one
            supporting passage and quality Direct, Transferable or Limited. For Not Evidenced use
            quality "None" and evidence []. Explain why this requirement matters and the evidence
            limits. Never imply lack of ability. Provide a next action for each and a practical
            practice object with learn, project, sequence and milestone for BOTH Partially Matched
            and Not Evidenced. Only Matched may have null practice. Keep each field concise.""",
            AssessmentRequest(
                selected.values(),
                {
                    "role": job.title,
                    "level": job.level,
                    "requirements": [
                        {
                            "index": i,
                            "requirement": reqs[i].model_dump(),
                            "allowed": [c.chunk_id for c in evidence[i]],
                        }
                        for i in ids
                    ],
                },
            ),
        )
        return response.results

    results = {}

    def collect(ids, remaining):
        try:
            rows = classify(ids)
        except StructuredOutputError:
            rows = []
        counts = Counter(row.index for row in rows)
        for judgment in rows:
            i = judgment.index
            if i not in ids or counts[i] != 1:
                continue
            try:
                verify(judgment.evidence, evidence[i])
            except CitationError:
                if not remaining:
                    raise
                continue
            results[i] = judgment
        missing = [i for i in ids if i not in results]
        if not missing:
            return
        if not remaining:
            raise UserError(
                "Gemini omitted or returned invalid evidence for a requirement after rechecking. "
                "Keep this tab open and try analyzing again."
            )
        label = "assessment" if len(missing) == 1 else "assessments"
        progress(f"Analyze · Rechecking {len(missing)} incomplete {label}")
        # Isolate small repairs. For a truncated batch, bound both request size and count.
        size = 1 if len(missing) <= 3 else (len(missing) + 1) // 2
        for start in range(0, len(missing), size):
            collect(missing[start : start + size], remaining - 1)

    for start in range(0, len(reqs), 10):
        collect(range(start, min(start + 10, len(reqs))), 2)
    return ordered(reqs, results.values())


def analyze(resume_doc, job_doc, config, consent, cache, progress):
    ai = Gemini(config, consent, cache.setdefault("routing", {}))
    ai.on_switch = progress
    resume_chunks, job_chunks = chunk(resume_doc), chunk(job_doc)

    def profile(key, extract, chunks):
        profiles = cache.setdefault("profiles", {})
        signature = (config.generation_models, chunks)
        if key not in profiles or profiles[key][0] != signature:
            profiles[key] = (signature, extract(ai, chunks))
        return profiles[key][1]

    progress("Understand · Mapping the target role")
    job = profile("job", job_profile, job_chunks)
    progress("Understand · Identifying resume facts")
    resume = profile("resume", resume_profile, resume_chunks)
    progress("Retrieve · Finding evidence for each requirement")
    index = Index(resume_chunks + job_chunks, ai, cache.setdefault("vectors", {}))
    # A slow coaching request can fail after classification has already succeeded.
    # Keep one verified checkpoint only, never reuse a lexical result as semantic.
    signature = (config.generation_models, config.embedding, resume_chunks, job_chunks, job)
    checkpoint = cache.get("assessed")
    if checkpoint and not index.warning and checkpoint[0] == signature:
        progress("Analyze · Reusing verified requirement evidence")
        rows = checkpoint[1]
    else:
        cache.pop("assessed", None)
        rows = assess(ai, job, index, progress)
        if not index.warning:
            cache["assessed"] = (signature, rows)
    progress("Improve · Building your coaching and interview plan")
    guide = coach(ai, resume, job, [j for _, j in rows], resume_chunks)
    # Follow-up calls must not write to a previous Streamlit run's progress widget.
    ai.on_switch = None
    cache.pop("assessed", None)
    return Report(resume, job, rows, index, guide, audit(resume_doc, job))
