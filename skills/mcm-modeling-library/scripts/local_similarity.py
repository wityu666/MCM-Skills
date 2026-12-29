"""Optional pinned CPU question matching. No downloads, caches or custom model code."""

import hashlib
from pathlib import Path
import os

REPO = 'intfloat/multilingual-e5-small'
REVISION = '614241f622f53c4eeff9890bdc4f31cfecc418b3'
# Only the explicit, signed-off data assets. No .bin files or remote code.
FILES = {
    'model.safetensors': (470641600, '1a55775f53449dac10a2bcbc312469fac40b96d53198c407081a831f81c98477'),
    'tokenizer.json': (17082730, '0b44a9d7b51c3c62626640cda0e2c2f70fdacdc25bbbd68038369d14ebdf4c39'),
    'config.json': (655, '69137736cab8b8903a07fe8afaafdda25aac55415a12a55d1bffa9f581abf959'),
    'tokenizer_config.json': (443, 'a1d6bc8734a6f635dc158508bef000f8e2e5a759c7d92f984b2c86e5ff53425b'),
    'special_tokens_map.json': (167, 'd05497f1da52c5e09554c0cd874037a083e1dc1b9cfd48034d1c717f1afc07a7'),
}


def verify(path):
    root = Path(path).expanduser()
    if root.is_symlink() or not root.is_dir() or {p.name for p in root.iterdir()} != set(FILES):
        raise ValueError('Select a dedicated, verified five-file embedding directory')
    for name, (size, digest) in FILES.items():
        p = root / name
        if p.is_symlink() or not p.is_file() or p.stat().st_size != size:
            raise ValueError('Invalid embedding file ' + name)
        with p.open('rb') as f:
            if hashlib.file_digest(f, 'sha256').hexdigest() != digest:
                raise ValueError('Unexpected checkpoint revision ' + name)
    return root.resolve()


def similarities(examples, questions, folder):
    """Compare two questions, in either language. Do not truncate long requests."""
    root = verify(folder)
    os.environ['HF_HUB_OFFLINE'] = '1'
    os.environ['TOKENIZERS_PARALLELISM'] = 'false'
    from transformers import AutoTokenizer, BertModel
    import torch
    import torch.nn.functional as functional

    model = BertModel.from_pretrained(str(root), local_files_only=True, use_safetensors=True).eval()
    tokenizer = AutoTokenizer.from_pretrained(str(root), local_files_only=True, trust_remote_code=False)

    def encode(strings):
        vectors = []
        for j in range(0, len(strings), 16):
            batch = tokenizer(
                ['query: ' + t for t in strings[j : j + 16]],
                padding=True,
                truncation=False,
                return_tensors='pt',
            )
            if batch.input_ids.shape[1] > 512:
                raise ValueError(
                    'A question exceeds 512 tokens. Split it explicitly or omit the optional model.'
                )
            with torch.inference_mode():
                x = model(**batch).last_hidden_state
                mask = batch.attention_mask.unsqueeze(-1)
                vectors.append(functional.normalize((x * mask).sum(1) / mask.sum(1), dim=1))
        result = torch.cat(vectors, 0)
        if not torch.isfinite(result).all() or result.shape != (len(strings), 384):
            raise ValueError('Bad local embedding')
        return result

    keys = sorted(examples)
    a, b = (encode([examples[k][lang] for k in keys]) for lang in ('zh', 'en'))
    q = encode(questions)
    score = torch.maximum(q @ a.T, q @ b.T)
    return [dict(zip(keys, row, strict=True)) for row in score.tolist()]
