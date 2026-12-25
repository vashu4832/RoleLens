from .retrieval import context
from .schemas import Feedback, InterviewDraft
from .security import UserError


def questions(report):
    if report.demo:
        from .demo import interview

        return interview(report)
    draft = report.index.vectors.ai.generate(
        InterviewDraft,
        """Create 12 distinct questions calibrated to the role level. Cover every category,
        using STAR (Situation, Task, Action, Result) for behavioral questions. Ask about real
        cited projects and technologies only. If no project, ask a hypothetical project question.
        Include relevant chunk IDs in sources for each question. Give specific answer components.""",
        {
            "job": report.job.model_dump(),
            "facts": [
                f.model_dump() for f in report.resume.facts if f.kind not in ("Name", "Contact")
            ],
            "assessments": [j.model_dump() for _, j in report.rows],
        },
    )
    result = draft.interview()
    if any(s not in report.index.chunks for q in result.questions for s in q.sources):
        raise UserError("Interview sources could not be verified. Please regenerate.")
    return result


def evaluate(report, question, answer):
    if report.demo:
        words = len(answer.split())
        return Feedback(
            correctness="Demo mode cannot verify technical correctness.",
            clarity=f"Your draft contains {words} words. Lead with one clear claim.",
            completeness="Add an outcome."
            if words < 40
            else "Check whether each expected component is explicit.",
            relevance=f"Connect the example to {question.skill}.",
            structure=question.framework,
            missing_concepts="Check your draft against: " + ", ".join(question.components),
            outline=" → ".join(question.components),
        )
    return report.index.vectors.ai.generate(
        Feedback,
        """Review the practice answer as a coach. Address all rubric dimensions specifically.
        Identify mistakes or uncertainty, missing concepts, and give a better outline using
        only supplied facts. Never treat a practice answer as verified experience.""",
        {
            "question": question.model_dump(),
            "answer": answer,
            "sources": context([report.index.chunks[s] for s in question.sources]),
        },
    )
