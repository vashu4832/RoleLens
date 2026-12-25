from collections import Counter

WEIGHTS = {"Must Have": 5, "Preferred": 3, "Responsibilities": 2, "Nice to Have": 1}
COVERAGE = {"Matched": 1.0, "Partially Matched": 0.5, "Not Evidenced": 0.0}
DISCLAIMER = (
    "This score measures how strongly the submitted resume demonstrates the "
    "requirements in the supplied job description. It is not an ATS score, "
    "hiring probability or assessment of the candidate's actual ability."
)


def ordered(requirements, results):
    if not requirements or sorted(r.index for r in results) != list(range(len(requirements))):
        raise ValueError("Expected exactly one assessment per requirement")
    return list(zip(requirements, sorted(results, key=lambda j: j.index), strict=True))


def score(rows):
    total = sum(WEIGHTS[r.importance] for r, _ in rows)
    if not total:
        raise ValueError("No requirements")
    earned = sum(WEIGHTS[r.importance] * COVERAGE[j.status] for r, j in rows)
    return 100 * earned / total


def counts(rows):
    return Counter(j.status for _, j in rows)


def gaps(rows):
    return sorted(
        ((r, j) for r, j in rows if j.status != "Matched"),
        key=lambda pair: (-WEIGHTS[pair[0].importance], COVERAGE[pair[1].status]),
    )
