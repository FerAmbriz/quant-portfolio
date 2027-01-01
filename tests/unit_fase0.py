#!/usr/bin/env python3
"""Tests Fase 0 v3 (correcciones de auditoría + registro). Sintéticos,
sin red. Se ejecutan desde tests/smoke.py para que CI los corra."""
import sys
import tempfile
from pathlib import Path

import numpy as np
import pandas as pd
import yaml

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
CFG = yaml.safe_load((ROOT / "config.yaml").read_text())


def test_hmm_outlier_varianza_colapsada_no_nan():
    """Regresión auditoría §3.5: cluster casi constante (varianza colapsa)
    + outlier extremo producía probs NaN (scale=0). Ahora finitas, suman 1,
    también en filtered_probs sobre datos nuevos con outlier."""
    from src.timing import GaussianHMM
    rng = np.random.default_rng(0)
    X = np.vstack([rng.normal(0, 1e-4, (200, 2)),
                   rng.normal(3, 1, (200, 2)), [[30.0, -30.0]],
                   rng.normal(0, 0.5, (50, 2))])
    hmm = GaussianHMM(k=3, seed=1).fit(X)
    p = hmm.filtered_probs(X)
    assert np.isfinite(p).all() and np.allclose(p.sum(axis=1), 1, atol=1e-9)
    assert np.isfinite(hmm.mu).all() and np.isfinite(hmm.var).all()
    assert (hmm.var > 0).all()
    p2 = hmm.filtered_probs(np.array([[100.0, -100.0], [0.0, 0.0]]))
    assert np.isfinite(p2).all() and np.allclose(p2.sum(axis=1), 1, atol=1e-9)
    # causalidad: prefijo no cambia al extender (solo forward)
    assert np.allclose(hmm.filtered_probs(X[:300]), p[:300], atol=1e-12)
    try:
        hmm.filtered_probs(np.array([[np.nan, 0.0]]))
        raise AssertionError("debió rechazar NaN")
    except ValueError:
        pass


def test_garch_unificado_contra_recursion_manual():
    """covariance.garch_vols y montecarlo.fit_garch11 son la misma
    implementación (src/garch.py) y sigma_next usa sigma2_T filtrada."""
    from src.covariance import garch_vols
    from src.garch import filter_garch11, fit_garch11
    from src.montecarlo import fit_garch11 as fit_mc
    assert fit_mc is fit_garch11
    rng = np.random.default_rng(5)
    r = rng.normal(0, 0.01, 800)
    r[-50:] *= 3  # vol reciente alta: sigma2_T != var0 muestral
    f = fit_garch11(r)
    e = r - r.mean()
    sig2 = filter_garch11(e, f["omega"], f["alpha"], f["beta"],
                          var0=e.var())
    manual_next = np.sqrt(f["omega"] + f["alpha"] * e[-1] ** 2
                          + f["beta"] * sig2[-1])
    assert abs(f["sigma_next"] - manual_next) < 1e-15
    # la fórmula vieja (beta*var0) daría otro número: no es esa
    vieja = np.sqrt(f["omega"] + f["alpha"] * e[-1] ** 2
                    + f["beta"] * e.var())
    assert abs(f["sigma_next"] - vieja) > 1e-6
    vols = garch_vols(pd.DataFrame({"SPY": r}))
    assert abs(vols["SPY"] - f["sigma_next"] * np.sqrt(252)) < 1e-12


def test_bl_cov_posterior_consistente():
    from src.covariance import black_litterman
    tickers = ["SPY", "TLT", "GLD", "SHY"]
    rng = np.random.default_rng(4)
    A = rng.normal(size=(4, 4)) * 0.1
    cov = pd.DataFrame(A @ A.T + np.eye(4) * 0.01, index=tickers,
                       columns=tickers)
    tau = CFG["estimation"]["bl"]["tau"]
    sin = black_litterman(cov, CFG)
    assert np.allclose(sin["cov_posterior"].values,
                       (1 + tau) * cov.values)
    P, Q = np.eye(4), sin["pi"].values + 0.01
    con = black_litterman(cov, CFG, views=(P, Q))
    for res in (sin, con):
        M = res["cov_posterior"].values
        assert np.allclose(M, M.T, atol=1e-12)          # simétrica
        assert np.linalg.eigvalsh(M).min() >= -1e-12    # PSD
    # con views, M posterior de mu < tau*Sigma (views informan)
    assert np.trace(con["cov_posterior"].values) < \
        np.trace(sin["cov_posterior"].values)


def test_apply_caps_infactible_lanza_y_factible_verifica():
    from src.optimize import _apply_caps
    tickers = ["SPY", "TLT", "GLD"]  # topes ETF 35% x3 = 105% factible
    w = _apply_caps(np.array([0.9, 0.05, 0.05]), tickers, CFG)
    assert abs(w.sum() - 1) < 1e-9 and (w <= 0.35 + 1e-9).all()
    # infactible: 2 activos con tope 35% no suman 1 -> error claro
    try:
        _apply_caps(np.array([0.5, 0.5]), ["SPY", "TLT"], CFG)
        raise AssertionError("debió lanzar por infactible")
    except RuntimeError as e:
        assert "infactible" in str(e)
    # adversarial: fixed_zero deja sin espacio
    try:
        _apply_caps(np.array([0.34, 0.33, 0.33]), tickers, CFG,
                    fixed_zero=np.array([True, True, False]))
        raise AssertionError("debió lanzar por fixed_zero infactible")
    except RuntimeError:
        pass


def test_psd_reporta_magnitud_recorte():
    import logging
    from src.optimize_cvxpy import _psd, psd_clip_report
    S = np.diag([1.0, -0.25, 0.5])  # no-PSD a propósito
    out, info = psd_clip_report(S)
    assert info["eigen_min"] == -0.25
    assert info["n_eigen_negativos"] == 1
    assert abs(info["masa_recortada"] - 0.25) < 1e-12
    assert np.linalg.eigvalsh(out).min() >= -1e-12
    records = []

    class H(logging.Handler):
        def emit(self, record):
            records.append(record.getMessage())
    log = logging.getLogger("src.optimize_cvxpy")
    log.addHandler(H()); log.setLevel(logging.WARNING)
    try:
        _psd(S)
    finally:
        log.handlers.clear()
    assert records and "recortó" in records[0]
    assert _psd.last_info["masa_recortada"] == 0.25


def test_mean_cvar_infactible_no_aborta_walk_forward():
    """Target imposible -> estrategia fallida registrada (NaN + motivo),
    las demás estrategias completan."""
    from src.backtest import summarize_backtest, walk_forward
    rng = np.random.default_rng(11)
    tickers = ["SPY", "TLT", "GLD", "SHY", "XLK", "EEM"]
    idx = pd.bdate_range("2018-01-01", periods=1100)
    rets = pd.DataFrame(rng.normal(0.0003, 0.01, (1100, 6)),
                        index=idx, columns=tickers)
    cfg = dict(CFG)
    cfg["optimizer"] = {**CFG["optimizer"], "cvar_target_premium": 5.0}
    bt = walk_forward(rets, tickers, cfg, 0.04,
                      strategies=["mean_cvar", "equal_weight"],
                      no_trade_tau=0.0)
    assert "mean_cvar" in bt["fallos"]
    assert bt["daily"]["mean_cvar"].isna().all()
    assert bt["daily"]["equal_weight"].notna().all()
    summ = summarize_backtest(bt, {}, 0.04)
    assert summ.loc["mean_cvar", "estado"] == "fallida"
    assert pd.isna(summ.loc["mean_cvar", "sharpe"])
    assert "motivo" not in summ.columns or \
        isinstance(summ.loc["mean_cvar", "fallo_motivo"], str)
    assert np.isfinite(summ.loc["equal_weight", "sharpe"])


def test_turnover_una_via_definicion():
    """turnover mensual = (1/2)Σ|Δw|; traded = Σ|Δw| (costo sobre traded)."""
    from src.backtest import walk_forward
    idx = pd.bdate_range("2018-01-01", periods=900)
    tickers = ["SPY", "TLT", "GLD", "SHY", "XLK"]
    rets = pd.DataFrame(np.repeat((0.001 * np.sin(np.arange(900) / 7))[:, None],
                                  5, axis=1), index=idx, columns=tickers)
    bt = walk_forward(rets, tickers, CFG, 0.0,
                      strategies=["equal_weight"], no_trade_tau=0.0)
    # primera compra: Σ|Δw|=1 (traded), turnover una vía = 0.5
    assert bt["traded"]["equal_weight"].iloc[0] == 1.0
    assert bt["turnover"]["equal_weight"][0] == 0.5


def test_mc_vol_alineada_y_ic():
    """Bootstrap/FHS comparten mu Y vol del modelo; IC95 de MC presentes
    y coherentes (p5 dentro de su IC, ancho ~ 1/sqrt(n))."""
    from src.montecarlo import simulate
    rng = np.random.default_rng(3)
    idx = pd.bdate_range("2020-01-01", periods=756)
    # historia con vol ~25% anual; modelo dice 10%: si no se alineara,
    # bootstrap p5 sería mucho más negativo que normal
    port = pd.Series(rng.normal(0.0005, 0.25 / np.sqrt(252), 756), index=idx)
    spy = pd.Series(rng.normal(0.0004, 0.18 / np.sqrt(252), 756), index=idx)
    cfg = dict(CFG, mc_paths=20000)
    mc = simulate(port, spy, 0.08, 0.10, cfg, spy_mu_ann=0.08)
    m12 = mc[mc.horizonte == "12_meses"].set_index("metodo")
    assert (m12.vol_portafolio_anual_objetivo == 0.10).all()
    assert m12.loc["block_bootstrap", "base_vol"].startswith("modelo")
    assert m12.loc["fhs_garch", "base_vol"].startswith("modelo")
    # p5 bootstrap alineado cerca del normal (misma vol), no el histórico
    assert abs(m12.loc["block_bootstrap", "p5"]
               - m12.loc["normal", "p5"]) < 0.04
    for _, r in m12.iterrows():
        assert r.p5_ic95_lo <= r.p5 <= r.p5_ic95_hi
        assert r.p50_ic95_lo <= r.p50 <= r.p50_ic95_hi
        assert r.prob_perdida_ic95_lo <= r.prob_perdida <= \
            r.prob_perdida_ic95_hi
        assert 0 < r.prob_perdida_se < 0.01
    assert mc.attrs["escala_bootstrap_vol"] < 0.6  # 10/25 aprox
    # sin alinear (flag off) la etiqueta lo dice
    cfg2 = dict(CFG, mc_paths=4000,
                validation={**CFG["validation"], "mc_align_vol_model": False})
    mc2 = simulate(port, spy, 0.08, 0.10, cfg2, spy_mu_ann=0.08)
    b = mc2[(mc2.metodo == "block_bootstrap")].iloc[0]
    assert "historica" in b.base_vol


def test_registry_append_dedupe_y_dsr():
    from src.backtest import dsr_table
    from src.registry import (append_entries, count_trials, load_registry,
                              make_entry, registry_summary,
                              trial_sharpe_var_daily)
    with tempfile.TemporaryDirectory() as td:
        path = Path(td) / "reg.jsonl"
        desc = {"universo": "combined", "estrategia": "perfil_moderado",
                "variante": "mu=anchor8", "no_trade_tau": 0.05}
        e1 = make_entry(fecha="2026-12-31", fuente="historical",
                        origen="test", estrategia="perfil_moderado",
                        universo="combined", ventana="rolling",
                        descriptor=desc, metricas={"sharpe": 0.75},
                        semilla=1)
        # misma config, otro corte/origen: entrada nueva, NO ensayo nuevo
        e2 = make_entry(fecha="2027-01-07", fuente="live", origen="run_weekly",
                        estrategia="perfil_moderado", universo="combined",
                        ventana="rolling", descriptor=desc,
                        metricas={"sharpe": 0.76}, semilla=1)
        e3 = make_entry(fecha="2026-12-31", fuente="historical",
                        origen="test", estrategia="equal_weight",
                        universo="combined", ventana="rolling",
                        descriptor={**desc, "estrategia": "equal_weight"},
                        metricas={"sharpe": 0.98}, semilla=1,
                        estado="discarded")
        r = append_entries([e1, e2, e3], path)
        assert r == {"agregadas": 3, "omitidas_ya_existian": 0, "total": 3}
        r2 = append_entries([e1, e2, e3], path)  # idempotente
        assert r2["agregadas"] == 0 and r2["total"] == 3
        entries = load_registry(path)
        assert count_trials(entries) == 2
        assert abs(trial_sharpe_var_daily(entries)
                   - np.var([0.75, 0.98], ddof=1) / 252) < 1e-15
        assert registry_summary(entries)["n_ensayos"] == 2
        # DSR lee el registro (path por config) y reporta legacy
        cfg = dict(CFG)
        cfg["validation"] = {**CFG["validation"],
                             "registry_path": str(path)}
        rng = np.random.default_rng(2)
        idx = pd.bdate_range("2016-01-01", periods=1500)
        daily = {"equal_weight": pd.Series(
            rng.normal(0.0005, 0.009, 1500), index=idx)}
        tab = dsr_table(daily, 0.04, cfg)
        assert tab.loc["equal_weight", "n_trials"] == 2
        assert tab.loc["equal_weight", "n_trials_legacy"] == 35
        assert tab.loc["equal_weight", "dsr_fuente"] == "registro"
        # sin registro: fallback etiquetado
        cfg["validation"] = {**CFG["validation"],
                             "registry_path": str(Path(td) / "no.jsonl")}
        tab2 = dsr_table(daily, 0.04, cfg)
        assert tab2.loc["equal_weight", "dsr_fuente"].startswith("fallback")
        assert tab2.loc["equal_weight", "n_trials"] == 35


def test_registry_real_backfill():
    """El registro versionado existe y el conteo supera el legacy N=35."""
    from src.registry import count_trials, load_registry
    entries = load_registry(ROOT / "reports/experiment_registry.jsonl")
    assert len(entries) >= 287
    assert count_trials(entries) > 100
    origenes = {e["origen"] for e in entries}
    assert {"ablacion_v2", "sleeves_ventanas_semanal", "pr_b_capm"} <= origenes
    assert all(e["estado"] in ("success", "failed", "discarded")
               for e in entries)


if __name__ == "__main__":
    for name, fn in sorted(dict(globals()).items()):
        if name.startswith("test_"):
            fn()
            print(f"  unit_fase0 {name} OK")
    print("UNIT FASE0 OK")
