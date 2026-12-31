"""Optional offline-only MiniLM arm. Requires a local model snapshot and PyTorch."""

import os

os.environ["HF_HUB_OFFLINE"] = "1"
os.environ["TOKENIZERS_PARALLELISM"] = "false"
os.environ["USE_TF"] = "0"

from .contrast import panel, run
from .news import ROOT, digest
from .readers import Reader, observe

REVISION = "c9745ed1d9f207416be6d2e6f8de32d1f16199bf"
NAME = "sentence-transformers/all-MiniLM-L6-v2"


def embed():
    import numpy as np

    texts = set()
    for day, stories, puzzle in panel():
        # Encode sentences one at a time in independent batch rows. Only texts
        # subsequently reachable through the persona's view can be retrieved.
        for w in puzzle["words"]:
            texts.update([w["clue"], w["rewrite"]])
        for story in stories:
            texts.update(
                e.text for e in Reader(observe([(story.title, story.body)])).evidence
            )
    ordered = sorted(texts, key=lambda t: (len(t), t))
    cache = ROOT / "private" / "contrast" / (digest([REVISION, ordered]) + ".npy")
    cache.parent.mkdir(parents=True, exist_ok=True)
    if cache.exists():
        mat = np.load(cache, allow_pickle=False)
    else:
        import torch
        from transformers import AutoModel, AutoTokenizer

        torch.set_num_threads(3)
        opts = dict(revision=REVISION, local_files_only=True, trust_remote_code=False)
        tok = AutoTokenizer.from_pretrained(NAME, **opts)
        model = AutoModel.from_pretrained(NAME, use_safetensors=True, **opts).eval()
        batches = []
        print(f"Embedding {len(ordered)} texts offline", flush=True)
        with torch.inference_mode():
            for i in range(0, len(ordered), 32):
                t = tok(
                    ordered[i : i + 32],
                    padding=True,
                    truncation=True,
                    max_length=256,
                    return_tensors="pt",
                )
                hidden = model(**t).last_hidden_state
                mask = t.attention_mask.unsqueeze(-1)
                pooled = (hidden * mask).sum(1) / mask.sum(1).clamp(min=1)
                batches.append(torch.nn.functional.normalize(pooled, dim=1).numpy())
        mat = np.concatenate(batches)
        np.save(cache, mat, allow_pickle=False)
    idx = {t: i for i, t in enumerate(ordered)}
    return lambda a, b: float(mat[idx[a]] @ mat[idx[b]])


if __name__ == "__main__":
    run(embed())
