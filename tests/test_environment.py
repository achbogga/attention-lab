from einops import rearrange
import torch


def test_einops_rearrange_smoke() -> None:
    tensor = torch.arange(24).reshape(2, 3, 4)
    rearranged = rearrange(tensor, "b n d -> b d n")
    assert rearranged.shape == (2, 4, 3)


def test_torch_matmul_smoke() -> None:
    left = torch.tensor([[1.0, 2.0], [3.0, 4.0]])
    right = torch.tensor([[5.0, 6.0], [7.0, 8.0]])
    result = left @ right
    expected = torch.tensor([[19.0, 22.0], [43.0, 50.0]])
    assert torch.equal(result, expected)
