"""Unit tests for the pure signature-matching logic (no DB / network)."""

from __future__ import annotations

from types import SimpleNamespace

from app.scoring import DEFAULT_WEIGHTS, normalize_band, rank_models, score_model
from app.schemas import Estimate, RemoteIdObservation, SignatureRequest


def _model(**kw):
    base = dict(
        model_name="X", aliases=[], description="", visual_identifiers="", airframe="multirotor",
        control_freq_bands=[], video_freq_bands=[], weight_g=None, mtow_g=None,
        length_mm=None, width_mm=None, diagonal_mm=None,
        remote_id_supported=None, remote_id_standard=None,
    )
    base.update(kw)
    return SimpleNamespace(**base)


def test_normalize_band_variants():
    assert normalize_band("2.4 GHz") == "2.4GHz"
    assert normalize_band("2.4ghz") == "2.4GHz"
    assert normalize_band("Ku band") == "Ku-band"
    assert normalize_band("C-band") == "C-band"
    # unknown token is returned stripped, not dropped
    assert normalize_band(" weird ") == "weird"


def test_freq_recall_full_and_partial():
    m = _model(control_freq_bands=["2.4GHz", "5.8GHz"])
    q = SignatureRequest(freq_bands=["2.4 GHz", "5.8GHz"])
    assert score_model(q, m).components["freq"] == 1.0

    q2 = SignatureRequest(freq_bands=["2.4GHz", "900MHz"])
    assert score_model(q2, m).components["freq"] == 0.5


def test_missing_signal_is_none_and_not_penalised():
    # Only weight observed; model has matching weight -> total should be ~1.0,
    # untouched components are None and excluded from the weighted mean.
    m = _model(weight_g=1000)
    q = SignatureRequest(weight_estimate=Estimate(value=1000))
    res = score_model(q, m)
    assert res.components["freq"] is None
    assert res.components["visual"] is None
    assert res.total == 1.0


def test_weight_triangular_falls_off():
    m = _model(weight_g=1000)
    near = score_model(SignatureRequest(weight_estimate=Estimate(value=1000, tolerance=200)), m)
    far = score_model(SignatureRequest(weight_estimate=Estimate(value=1300, tolerance=200)), m)
    assert near.components["weight"] == 1.0
    assert far.components["weight"] == 0.0


def test_remote_id_mismatch_zero():
    m = _model(remote_id_supported=False)
    q = SignatureRequest(remote_id_fields=RemoteIdObservation(present=True))
    assert score_model(q, m).components["remote_id"] == 0.0

    m2 = _model(remote_id_supported=True)
    assert score_model(q, m2).components["remote_id"] == 1.0


def test_remote_id_unknown_model_is_none():
    m = _model(remote_id_supported=None)
    q = SignatureRequest(remote_id_fields=RemoteIdObservation(present=True))
    assert score_model(q, m).components["remote_id"] is None


def test_visual_attribute_overlap():
    m = _model(visual_identifiers="Foldable gray quadcopter with a forward gimbal camera")
    q = SignatureRequest(visual_attributes=["foldable", "quadcopter", "fixed wing"])
    # 2 of 3 attributes present
    assert abs(score_model(q, m).components["visual"] - 2 / 3) < 1e-9


def test_ranking_orders_best_first():
    consumer = _model(model_name="mini", control_freq_bands=["2.4GHz", "5.8GHz"], weight_g=250,
                      length_mm=150, remote_id_supported=True, visual_identifiers="foldable quadcopter")
    mil = _model(model_name="reaper", control_freq_bands=["Ku-band"], mtow_g=4_000_000,
                 width_mm=20000, remote_id_supported=False, visual_identifiers="fixed wing turboprop")
    q = SignatureRequest(
        freq_bands=["2.4GHz", "5.8GHz"], weight_estimate=Estimate(value=250, tolerance=80),
        size_estimate=Estimate(value=150, tolerance=80),
        remote_id_fields=RemoteIdObservation(present=True),
        visual_attributes=["foldable", "quadcopter"],
    )
    ranked = rank_models(q, [mil, consumer])
    assert ranked[0][0].model_name == "mini"
    assert ranked[0][1].total > ranked[1][1].total


def test_weights_sum_to_one():
    assert abs(sum(DEFAULT_WEIGHTS.values()) - 1.0) < 1e-9
