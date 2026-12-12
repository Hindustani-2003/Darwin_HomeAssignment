import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
import torch
from scratch import apply_rope
def test_position_zero_identity_and_dtype():
    x=torch.randn(2,3,4,8,dtype=torch.float16); y=apply_rope(x,torch.zeros(4,dtype=torch.long))
    assert y.shape==x.shape and y.dtype==x.dtype and torch.allclose(x,y,atol=1e-3)
def test_rotate_half_pairing_at_quarter_turn():
    x=torch.tensor([[[[1.,2.,3.,4.]]]])
    # base=1 gives every pair frequency 1; position one verifies paired halves directly.
    y=apply_rope(x,torch.tensor([1]),base=1)
    c,s=torch.cos(torch.tensor(1.)),torch.sin(torch.tensor(1.))
    expected=torch.tensor([[[[c-3*s,2*c-4*s,3*c+s,4*c+2*s]]]])
    assert torch.allclose(y,expected)
def test_batched_positions_match_single():
    x=torch.randn(2,1,3,6); pos=torch.tensor([[0,1,2],[3,4,5]])
    assert torch.allclose(apply_rope(x,pos)[0],apply_rope(x[:1],pos[0])[0])
