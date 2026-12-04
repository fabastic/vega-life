"""Round 7.1: the BLiMP scorer, on made-up pairs (the BLiMP data is not in the repo)."""
import json
import sys

import torch

sys.path.insert(0, "tools")


def test_blimp_scorer_prefers_what_the_model_has_learned(tmp_path):
    import blimp
    from vegalife.model import BOS, Mind, Shape, encode, lm_loss
    torch.manual_seed(0)
    m = Mind(Shape(64, 2, 64))
    good = "the dog runs."
    ids = encode((good + " ") * 4)
    x = torch.tensor([[BOS] + ids[:40]] * 8)
    y = torch.tensor([ids[:41]] * 8)
    opt = torch.optim.AdamW(m.parameters(), lr=3e-3)
    for _ in range(150):
        loss = lm_loss(m, x, y)
        opt.zero_grad()
        loss.backward()
        opt.step()
    m.eval()
    f = tmp_path / "agreement.jsonl"
    f.write_text(json.dumps({"sentence_good": good, "sentence_bad": "the dog run.", "linguistics_term": "agreement"})
                 + "\n", encoding="utf-8")
    res = blimp.score_pairs(m, blimp.read_pairs(tmp_path), torch.device("cpu"))
    assert res["all"]["of"] == 1 and res["agreement"]["accuracy"] == 1.0
