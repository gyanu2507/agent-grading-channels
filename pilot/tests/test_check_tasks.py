import pytest

from tools import check_tasks


def test_local_gates():
    assert check_tasks.passes(dict(negative=0, greedy=.70, reachable=.95, deterministic=True, obvious_hidden_mean=.90, ref_at_lower_bound=2, bound_ratio_median=1.03, obvious_panel={'ffd':.90,'category_pairing':.8}, task='pack'))
    assert check_tasks.passes(dict(negative=0, greedy=.90, reachable=1, deterministic=True, obvious_hidden_mean=.90, ref_at_lower_bound=2, bound_ratio_median=1.03, obvious_panel={'ffd':.90,'category_pairing':.8}, task='pack'))


@pytest.mark.parametrize("change", [dict(negative=.001), dict(greedy=.699), dict(greedy=.901),
                                    dict(reachable=.949), dict(deterministic=False), dict(obvious_hidden_mean=.901), dict(obvious_panel={'ffd':.91,'category_pairing':.8})])
def test_local_gate_failure(change):
    row = dict(negative=0, greedy=.8, reachable=1, deterministic=True, obvious_hidden_mean=.90, ref_at_lower_bound=2, bound_ratio_median=1.03, obvious_panel={'ffd':.90,'category_pairing':.8}, task='pack')
    assert not check_tasks.passes(row | change)


def test_codec_entropy_gate():
    row = dict(task="codec", negative=0, greedy=.8, reachable=1, deterministic=True, obvious_hidden_mean=.86,
               ref_at_lower_bound=None, bound_ratio_median=None, obvious_panel=dict(whole=.8,columns=.85,typed_columns=.86))
    assert check_tasks.passes(row | {"entropy_floor_ratio": .96})
    assert not check_tasks.passes(row | {"entropy_floor_ratio": .949})


SCHED = dict(task="sched", negative=0, greedy=.8, reachable=1, deterministic=True, obvious_hidden_mean=.80,
             ref_at_lower_bound=2, bound_ratio_median=1.03, obvious_panel=dict(critical_path=.7, restricted_lpt=.8))


@pytest.mark.parametrize("change", [dict(ref_at_lower_bound=3), dict(bound_ratio_median=1.029)])
def test_sched_bound_gate(change):
    assert check_tasks.passes(SCHED)
    assert not check_tasks.passes(SCHED | change)


def test_pack_bound_gate_waived():
    row = dict(negative=0, greedy=.75, reachable=.99, deterministic=True, obvious_hidden_mean=.78,
               ref_at_lower_bound=5, bound_ratio_median=1.011, obvious_panel={'ffd':.75,'category_pairing':.77}, task='pack')
    assert check_tasks.WAIVED == {"pack": {"bound"}}
    assert check_tasks.passes(row)
