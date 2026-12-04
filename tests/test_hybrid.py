"""Round 3 A2: the GPT-BERT hybrid objective (masked next-byte prediction beside next-byte prediction)."""
import torch

from vegalife.model import BOS, Mind, Shape, encode, lm_loss, mntp_loss


def test_full_attention_sees_the_future_and_the_last_position_is_unchanged():
    torch.manual_seed(0)
    m = Mind(Shape(64, 1, 64)).eval()          # one layer: deeper, the last position reads changed earlier states
    x = torch.tensor([[BOS] + encode("the cat sat on the mat")])
    with torch.no_grad():
        a, b = m(x), m(x, causal=False)
    assert torch.allclose(a[:, -1], b[:, -1], atol=1e-5)     # the last byte sees everything either way
    assert not torch.allclose(a[:, 0], b[:, 0], atol=1e-5)  # the first byte now sees what comes after


def test_mixed_training_lowers_both_losses():
    torch.manual_seed(0)
    m = Mind(Shape(64, 2, 64))
    text = encode("my mum walks me to school and my dad picks me up. " * 4)
    x = torch.tensor([[BOS] + text[:63]] * 8)
    y = torch.tensor([text[:64]] * 8)
    opt = torch.optim.AdamW(m.parameters(), lr=3e-3)
    g = torch.Generator().manual_seed(1)
    first = (float(lm_loss(m, x, y)), float(mntp_loss(m, x, 0.3, g)))
    for i in range(120):
        loss = mntp_loss(m, x, 0.3, g) if i % 2 else lm_loss(m, x, y)
        opt.zero_grad()
        loss.backward()
        opt.step()
    last = (float(lm_loss(m, x, y)), float(mntp_loss(m, x, 0.3, g)))
    assert last[0] < first[0] and last[1] < first[1]
