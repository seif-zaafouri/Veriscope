"""CPU retrieval with MiniLM encoders exported to ONNX."""
from collections import Counter
import numpy as np


class MiniLM:
    def __init__(self, folder, limit, cls=False):
        self.cls = cls
        import onnxruntime as ort
        ort.disable_telemetry_events()
        from tokenizers import Tokenizer

        self.tokenizer = Tokenizer.from_file(str(folder / "tokenizer.json"))
        self.tokenizer.enable_padding()
        self.tokenizer.enable_truncation(max_length=limit)
        options = ort.SessionOptions()
        options.intra_op_num_threads = 2
        self.session = ort.InferenceSession(str(folder / "model_quint8_avx2.onnx"),
                                            options, providers=["CPUExecutionProvider"])

    def forward(self, batch):
        items = self.tokenizer.encode_batch(batch)
        inputs = {key: np.array([getattr(x, attr) for x in items], dtype=np.int64)
                  for key, attr in (("input_ids", "ids"), ("attention_mask", "attention_mask"),
                                    ("token_type_ids", "type_ids"))}
        names = {item.name for item in self.session.get_inputs()}
        return self.session.run(None, {k: v for k, v in inputs.items() if k in names})[0], inputs["attention_mask"]

    def embed(self, texts):
        vectors = []
        for start in range(0, len(texts), 16):
            states, mask = self.forward(texts[start:start+16])
            # Normalizing the sum gives the same direction as the masked mean.
            pooled = states[:, 0] if getattr(self, "cls", False) else (states * mask[..., None].astype(np.float32)).sum(axis=1)
            vectors.append(pooled / np.maximum(np.linalg.norm(pooled, axis=1, keepdims=True), 1e-12))
        return np.vstack(vectors)

    def rerank(self, question, docs, ids):
        if not ids:
            return []
        logits, _ = self.forward([(question, docs[i]) for i in ids])
        return [ids[i] for i in np.argsort(-logits[:, 0], kind="stable")]


def fuse(*rankings, depth=50, offset=60):
    scores = Counter()
    for ranking in rankings:
        for rank, key in enumerate(ranking[:depth], 1):
            scores[key] += 1 / (offset + rank)
    return sorted(scores, key=lambda i: (-scores[i], i))
