from .security import UserError, fingerprint

DIM = 768


def normalized(values, size, dimension=DIM):
    import numpy as np

    try:
        matrix = np.asarray(values, dtype=np.float64)
        if matrix.shape != (size, dimension) or not np.isfinite(matrix).all():
            raise ValueError
        norms = np.linalg.norm(matrix, axis=1, keepdims=True)
        if not np.isfinite(norms).all() or (norms <= 1e-12).any():
            raise ValueError
        return matrix / norms
    except (TypeError, ValueError, OverflowError):
        raise UserError("Gemini returned invalid or incomplete embeddings.") from None


class Embeddings:
    def __init__(self, gemini, cache):
        self.ai, self.cache = gemini, cache

    def vectors(self, texts):
        import numpy as np

        def key(t):
            return (self.ai.config.embedding, DIM, fingerprint(t.encode()))

        pending = list(dict.fromkeys(t for t in texts if key(t) not in self.cache))
        for start in range(0, len(pending), 24):
            batch = pending[start : start + 24]
            matrix = normalized(self.ai.embed(batch, DIM), len(batch))
            for t, v in zip(batch, matrix, strict=True):
                self.cache[key(t)] = v
        result = np.stack([self.cache[key(t)] for t in texts])
        while len(self.cache) > 512:
            self.cache.pop(next(iter(self.cache)))
        return result

    def documents(self, chunks):
        return self.vectors([f"title: {c.section_name} | text: {c.original_text}" for c in chunks])

    def queries(self, questions):
        return self.vectors(["task: question answering | query: " + q for q in questions])
