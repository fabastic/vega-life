"""A feature dictionary for his hidden states (round 3 B1), and a search in it for his schemas (round 11.5).

Dictionary
  A sparse autoencoder after Anthropic's *Towards Monosemanticity* (Bricken et al. 2023): hidden states x are centred
  by a learned bias, encoded to many more features than dimensions with a ReLU, and decoded back by a dictionary whose
  columns have unit norm. The loss is reconstruction error plus an L1 penalty on feature activity, so each state is
  explained by a few features, which are easier to name than neurons ("Mum", "school", "fear").

Schemas inside him
  Given his hidden states over months and his schema strengths in the same months (psyche.py), `match` ranks the
  features by how well their activity tracks each schema (Pearson r). A feature that follows "abandonment" and not
  the others is a candidate for where his network holds it; the time-ordered caveat of cortex.Probe applies (slow
  drift can correlate with anything that also drifts).

Training on a real life is the trainer's job and needs a life that has run; nothing here starts one.
"""
from __future__ import annotations

from typing import Dict, List

import torch


class SparseAutoencoder(torch.nn.Module):
    def __init__(self, d: int, n: int):
        super().__init__()
        self.b_dec = torch.nn.Parameter(torch.zeros(d))
        self.enc = torch.nn.Linear(d, n)
        self.dec = torch.nn.Parameter(torch.randn(d, n) / d ** 0.5)
        self.renorm()

    @torch.no_grad()
    def renorm(self) -> None:
        self.dec /= self.dec.norm(dim=0, keepdim=True).clamp_min(1e-8)

    def encode(self, x: torch.Tensor) -> torch.Tensor:
        return torch.relu(self.enc(x - self.b_dec))

    def forward(self, x: torch.Tensor):
        f = self.encode(x)
        return f @ self.dec.T + self.b_dec, f


def train(x: torch.Tensor, n: int, l1: float = 1e-3, steps: int = 3000, lr: float = 3e-3, batch: int = 256,
          seed: int = 0) -> SparseAutoencoder:
    """Fit a dictionary of `n` features to states x (rows). Returns the trained autoencoder."""
    g = torch.Generator().manual_seed(seed)
    torch.manual_seed(seed)
    sae = SparseAutoencoder(x.shape[1], n)
    with torch.no_grad():
        sae.b_dec.copy_(x.mean(0))
    opt = torch.optim.Adam(sae.parameters(), lr=lr)
    for _ in range(steps):
        xb = x[torch.randint(0, len(x), (min(batch, len(x)),), generator=g)]
        rec, f = sae(xb)
        loss = ((rec - xb) ** 2).sum(1).mean() + l1 * f.abs().sum(1).mean()
        opt.zero_grad()
        loss.backward()
        opt.step()
        sae.renorm()
    return sae


@torch.no_grad()
def match(sae: SparseAutoencoder, x: torch.Tensor, labels: Dict[str, List[float]], top: int = 3) -> Dict[str, list]:
    """For each label (e.g. a schema's strength per month, aligned with the rows of x), the `top` features whose
    activity correlates with it most, as (feature index, r)."""
    f = sae.encode(x)
    fz = (f - f.mean(0)) / f.std(0).clamp_min(1e-8)
    out = {}
    for name, ys in labels.items():
        y = torch.tensor(ys, dtype=f.dtype)
        yz = (y - y.mean()) / y.std().clamp_min(1e-8)
        r = (fz * yz[:, None]).mean(0) * len(y) / max(1, len(y) - 1)
        idx = torch.argsort(r, descending=True)[:top]
        out[name] = [(int(i), round(float(r[i]), 3)) for i in idx]
    return out
