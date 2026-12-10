import torch

from spiky.data.contract import BYTES_PER_PACKET, N_HEADER
from spiky.models.spiking.encoder import EncoderConfig, HybridSpikeEncoder
from spiky.models.spiking.neurons import LIF, spike_fn


def test_output_layout(small_batch):
    enc = HybridSpikeEncoder()
    s = enc(small_batch.header, small_batch.raw_bytes)
    B, L = small_batch.batch_size, small_batch.seq_len
    assert s.shape == (B, L, enc.out_dim)
    assert enc.out_dim == 6 * 4 + 6 + 1 + 12 + 8 + 512 == 563
    assert set(s.unique().tolist()) <= {-1.0, 0.0, 1.0}
    g = enc.channel_groups()
    assert g["bytes"] == (51, 563)


def test_forward_equals_step(small_batch):
    enc = HybridSpikeEncoder()
    full = enc(small_batch.header, small_batch.raw_bytes)
    st = enc.init_state(small_batch.batch_size, "cpu")
    outs = []
    for t in range(small_batch.seq_len):
        p = small_batch.packet(t)
        s, st = enc.step(p.header, p.raw_bytes, st)
        outs.append(s)
    assert torch.equal(full, torch.stack(outs, 1))


def test_levels_on_first_packet_deltas_after(small_batch):
    enc = HybridSpikeEncoder()
    s = enc(small_batch.header, small_batch.raw_bytes)
    g = enc.channel_groups()
    lv, dl = slice(*g["level"]), slice(*g["delta"])
    assert s[:, 0, dl].abs().sum() == 0                 # no delta on packet 1
    assert s[:, 1:, lv].abs().sum() == 0                # no level spikes after packet 1
    assert s[:, 0, lv].abs().sum() > 0                  # but levels are there on packet 1
    assert bool((s[..., slice(*g["arrival"])] == 1).all())


def test_quiet_connection_costs_nothing():
    """Identical consecutive packets -> only the arrival spike and the static binary/byte channels."""
    enc = HybridSpikeEncoder(EncoderConfig(use_bytes=False))
    h = torch.randn(2, 1, N_HEADER).repeat(1, 5, 1)
    h[..., 18] = 1  # valid categorical bucket
    s = enc(h, torch.zeros(2, 5, BYTES_PER_PACKET, dtype=torch.uint8))
    g = enc.channel_groups()
    assert s[:, 1:, slice(*g["delta"])].abs().sum() == 0
    # a jump larger than theta in one continuous feature fires exactly one signed delta spike
    h2 = h.clone()
    h2[:, 2, 0] += 1.0
    s2 = enc(h2, torch.zeros(2, 5, BYTES_PER_PACKET, dtype=torch.uint8))
    d = s2[:, :, slice(*g["delta"])]
    assert d[:, 2].sum(-1).tolist() == [1.0, 1.0] and d[:, 3].sum(-1).tolist() == [-1.0, -1.0]


def test_bitplanes_reconstruct_bytes(small_batch):
    enc = HybridSpikeEncoder()
    s = enc(small_batch.header, small_batch.raw_bytes)
    bits = s[..., slice(*enc.channel_groups()["bytes"])].view(*s.shape[:2], BYTES_PER_PACKET, 8)
    recon = (bits * (2 ** torch.arange(8))).sum(-1)
    assert torch.equal(recon.to(torch.uint8), small_batch.raw_bytes)


def test_theta_is_learnable(small_batch):
    enc = HybridSpikeEncoder()
    s = enc(small_batch.header, small_batch.raw_bytes)
    s.abs().sum().backward()
    assert enc.theta.grad is not None and enc.theta.grad.abs().sum() > 0


def test_lif_soft_reset_and_surrogate():
    lif = LIF(v_th=1.0, beta=1.0)
    I = torch.full((1, 4, 3), 0.6)
    s = lif(I)
    assert s[0, :, 0].tolist() == [0, 1, 0, 1]     # integrate 0.6, 1.2 -> spike, 0.8, 1.4 -> spike
    x = torch.zeros(3, requires_grad=True)
    spike_fn(x).sum().backward()
    assert torch.allclose(x.grad, torch.ones(3))   # ATan surrogate peak alpha/2 = 1 at x=0
