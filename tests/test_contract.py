import torch

from spiky.data.contract import HEADER_FEATURES, N_HEADER, FeatureKind, binary_indices, continuous_indices
from spiky.train.targets import halting_targets


def test_feature_spec_counts():
    assert N_HEADER == 19
    assert len(continuous_indices()) == 6
    assert len(binary_indices()) == 12
    assert [f.name for f in HEADER_FEATURES if f.kind is FeatureKind.CATEGORICAL] == ["dport_class"]
    assert [f.name for f in HEADER_FEATURES if f.shortcut] == ["ttl", "tcp_window"]


def test_batch_mask_and_validate(small_batch):
    small_batch.validate()
    m = small_batch.mask()
    assert m.shape == small_batch.header.shape[:2]
    assert torch.equal(m.sum(1), small_batch.length)
    p = small_batch.packet(0)
    assert p.header.shape == (small_batch.batch_size, N_HEADER)
    assert bool((p.t == 0).all())


def test_halting_targets_correct_and_stays_correct():
    # predictions over 5 steps: [wrong, right, right, wrong, right] with length 5 -> only last step is 1
    C = 3
    y = torch.tensor([1])
    pred = torch.tensor([[0, 1, 1, 2, 1]])
    logits = torch.nn.functional.one_hot(pred, C).float()
    mask = torch.ones(1, 5, dtype=torch.bool)
    tgt = halting_targets(logits, y, mask)
    assert tgt.tolist() == [[0, 0, 0, 0, 1]]
    # with length 3 the trailing steps are padding -> steps 2,3 are 1
    mask = torch.tensor([[1, 1, 1, 0, 0]], dtype=torch.bool)
    tgt = halting_targets(logits, y, mask)
    assert tgt.tolist() == [[0, 1, 1, 0, 0]]
