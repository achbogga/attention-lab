from pathlib import Path
import sys

import torch

REPO_ROOT = Path(__file__).resolve().parents[1]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from core.attention.vanilla import VanillaAttention


def test_vanilla_attention_preserves_shape() -> None:
    module = VanillaAttention(embed_dim=16)
    x = torch.randn(2, 5, 16)
    output = module(x)
    assert output.shape == x.shape


def test_vanilla_attention_is_repeatable_for_same_input() -> None:
    torch.manual_seed(7)
    module = VanillaAttention(embed_dim=8)
    x = torch.randn(2, 4, 8)
    first = module(x)
    second = module(x)
    assert torch.allclose(first, second)


def test_vanilla_attention_matches_uniform_average_when_projections_are_identity() -> None:
    module = VanillaAttention(embed_dim=4)
    with torch.no_grad():
        eye = torch.eye(4)
        zero = torch.zeros(4)
        module.q_proj.weight.zero_()
        module.q_proj.bias.zero_()
        module.k_proj.weight.zero_()
        module.k_proj.bias.zero_()
        module.v_proj.weight.copy_(eye)
        module.v_proj.bias.zero_()
        module.out_proj.weight.copy_(eye)
        module.out_proj.bias.zero_()

    x = torch.tensor([[[1.0, 2.0, 3.0, 4.0], [5.0, 6.0, 7.0, 8.0]]])
    output = module(x)
    expected = x.mean(dim=1, keepdim=True).repeat(1, x.size(1), 1)
    assert torch.allclose(output, expected, atol=1e-6)
