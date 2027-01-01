#!/usr/bin/env python3
"""Tests unitarios v2 (sintéticos, sin datos ni red).

Fase 1: universos, cobertura/alineación, topes consolidados sector/clase,
posición mínima. Fase 2: priors por clase, Black-Litterman, compresión
tanh, denoising Marchenko-Pastur, EWMA/GARCH híbrido, PCA. Fase 3:
cvxpy/robusto/mean-CVaR/NCO. Fase 4: régimen HMM. Fase 5: DSR, bootstrap
estacionario, no-trade, Kupiec/Christoffersen, EVT-GPD, factores, FHS,
IC de ranking.
Se ejecutan desde tests/smoke.py para que CI los corra en cada PR.
"""
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import yaml

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
CFG = yaml.safe_load((ROOT / "config.yaml").read_text())


def _cov_sintetica(tickers, seed=0, vol=0.20):
    rng = np.random.default_rng(seed)
    n = len(tickers)
    A = rng.normal(size=(n, n))
    S = A @ A.T / n * vol ** 2 + np.eye(n) * 0.01
    return pd.DataFrame(S, index=tickers, columns=tickers)


# --- Fase 1: universos y alineación --------------------------------------

def test_universos_config():
    from src.data import universe_tickers
    combined = universe_tickers(CFG, "combined")
    clean = universe_tickers(CFG, "etf_clean")
    assert len(combined) == 46 and len(clean) == 18
    assert clean == ["SPY", "IWM", "EFA", "EEM", "SHY", "IEF", "TLT", "TIP",
                     "LQD", "HYG", "GLD", "DBC", "VNQ", "XLK", "XLF", "XLE",
                     "XLV", "XLU"]
    # sin acciones individuales en etf_clean; alias legado = combined
    assert not (set(clean) & set(CFG["stocks"]))
    assert combined == CFG["etfs"] + CFG["stocks"]
    assert CFG["weekly_universes"] == ["combined", "etf_clean"]
    try:
        universe_tickers(CFG, "no_existe")
    except ValueError:
        pass
    else:
        raise AssertionError("universo desconocido no lanzó ValueError")


def test_alineacion_cobertura():
    from src.data import alignment_summary
    idx = pd.bdate_range("2020-01-01", periods=10)
    prices = pd.DataFrame({
        "A": np.arange(10.0) + 100,
        "B": [np.nan] * 3 + list(np.arange(7.0) + 50),   # entra tarde
        "C": [100.0] * 9 + [np.nan],                      # hueco al final
    }, index=idx)
    a = alignment_summary(prices)
    assert a["n_tickers"] == 3 and a["n_rows_panel"] == 10
    assert a["n_rows_complete"] == 6                      # días 3..8
    assert a["common_start"] == str(idx[3].date())
    assert a["common_end"] == str(idx[8].date())
    assert a["per_ticker"]["B"]["coverage_in_span"] == 1.0
    assert a["per_ticker"]["A"]["rows"] == 10


def test_recorte_cola_incompleta():
    """Regresión 2026-12-31: TIP descargado después traía un día extra y
    el panel quedaba con una fila casi vacía que vaciaba el universo."""
    from src.data import trim_incomplete_tail
    idx = pd.bdate_range("2026-12-28", periods=4)
    prices = pd.DataFrame({"SPY": [1.0, 2.0, 3.0, None],
                           "TIP": [1.0, 2.0, 3.0, 4.0]}, index=idx)
    out = trim_incomplete_tail(prices)
    assert len(out) == 3 and out.index[-1] == idx[2]


def test_topes_consolidados_sector_y_clase():
    """XLK + acciones tech comparten tope sectorial 40% (en v1 podían
    sumar 75%); la clase equity no pasa de 95% aunque mu la favorezca."""
    from src.optimize import cap_groups, utility
    tickers = ["XLK", "AAPL", "MSFT", "NVDA", "SPY", "TLT", "GLD", "SHY"]
    cov = _cov_sintetica(tickers, seed=1)
    # mu altísima en tecnología y equity en general
    mu = pd.Series([0.30, 0.30, 0.30, 0.30, 0.25, 0.0, 0.0, 0.0],
                   index=tickers)
    w = utility(mu, cov, tickers, CFG, lam=3.0)
    assert abs(w.sum() - 1) < 1e-8 and (w >= -1e-12).all()
    for name, idx, cap in cap_groups(tickers, CFG):
        assert w[idx].sum() <= cap + 1e-6, f"{name} viola tope {cap}"
    tech = [tickers.index(t) for t in ["XLK", "AAPL", "MSFT", "NVDA"]]
    assert w[tech].sum() <= 0.40 + 1e-6
    equity = [i for i, t in enumerate(tickers) if t not in ("TLT", "GLD", "SHY")]
    assert w[equity].sum() <= 0.95 + 1e-6


def test_min_weight_poda():
    from src.optimize import apply_min_weight
    tickers = ["SPY", "TLT", "GLD", "SHY", "IEF"]
    w = np.array([0.60, 0.30, 0.005, 0.09, 0.005])  # dos posiciones <1%
    out = apply_min_weight(w, tickers, CFG)
    assert abs(out.sum() - 1) < 1e-10
    assert ((out == 0) | (out >= CFG["constraints"]["min_weight"] - 1e-9)).all()
    assert out[2] == 0 and out[4] == 0


def test_min_weight_no_aplasta_supervivientes():
    """Regresión ablación fase 1 (HRP etf_clean 2016-05): masa concentrada
    en SHY y resto <1% podado; la redistribución debe caber bajo topes."""
    from src.data import universe_tickers
    from src.optimize import apply_min_weight, cap_groups
    tickers = universe_tickers(CFG, "etf_clean")
    w = np.full(len(tickers), 0.005)
    w[tickers.index("SHY")] = 0.80
    w[tickers.index("TIP")] = 0.07
    w[tickers.index("XLF")] = 0.01
    out = apply_min_weight(w / w.sum(), tickers, CFG)
    assert abs(out.sum() - 1) < 1e-10
    for name, idx, cap in cap_groups(tickers, CFG):
        assert out[idx].sum() <= cap + 1e-6, f"{name} viola tope"


def test_hrp_respeta_topes_consolidados():
    from src.data import universe_tickers
    from src.optimize import cap_groups, hrp
    tickers = universe_tickers(CFG, "etf_clean")
    cov = _cov_sintetica(tickers, seed=2)
    mu = pd.Series(np.zeros(len(tickers)), index=tickers)
    w = hrp(mu, cov, tickers, CFG)
    assert abs(w.sum() - 1) < 1e-8
    for name, idx, cap in cap_groups(tickers, CFG):
        assert w[idx].sum() <= cap + 1e-6, f"HRP viola {name}"
    # fase 3: HRP exento de min_weight (polvo permitido, topes no)
    assert CFG["constraints"]["hrp_min_weight_exempt"] is True


# --- Fase 2: priors, BL, tanh, MP, híbridos, PCA --------------------------

def _retornos_sinteticos(tickers, n=756, seed=3):
    rng = np.random.default_rng(seed)
    factor = rng.normal(0.0004, 0.01, (n, 1))
    X = factor + rng.normal(0, 0.008, (n, len(tickers)))
    return pd.DataFrame(X, columns=tickers,
                        index=pd.bdate_range("2020-01-01", periods=n))


def test_priors_por_clase():
    from src.covariance import class_priors
    prior = class_priors(["SPY", "SHY", "TLT", "GLD", "DBC", "TIP", "AAPL"],
                         CFG, rf=0.04)
    assert abs(prior["SPY"] - 0.09) < 1e-12       # rf+5pp equity
    assert abs(prior["AAPL"] - 0.09) < 1e-12
    assert abs(prior["SHY"] - 0.05) < 1e-12       # rf+1pp bonds
    assert abs(prior["TIP"] - 0.05) < 1e-12
    assert abs(prior["TLT"] - 0.055) < 1e-12      # rf+1.5pp long
    assert abs(prior["GLD"] - 0.045) < 1e-12      # rf+0.5pp oro/commod
    assert abs(prior["DBC"] - 0.045) < 1e-12


def test_tanh_monotona_y_acotada():
    from src.covariance import soft_compress
    mu = pd.Series([-0.50, -0.02, 0.05, 0.16, 0.80])
    out = soft_compress(mu, center=0.08, scale=0.08)
    assert out.is_monotonic_increasing and out.nunique() == len(mu)
    assert out.between(0.0, 0.16).all()           # centro ± escala
    assert abs(out.iloc[2] - (0.08 + 0.08 * np.tanh(-0.03 / 0.08))) < 1e-12
    # sin apilar en el borde como el clip: valores distintos, salidas distintas
    assert out.iloc[-1] < 0.16 and out.iloc[0] > 0.0


def test_bl_sin_views_es_pi():
    from src.covariance import black_litterman, reference_weights
    tickers = ["SPY", "TLT", "GLD", "SHY", "XLK"]
    cov = _cov_sintetica(tickers, seed=4)
    res = black_litterman(cov, CFG)
    delta = CFG["estimation"]["bl"]["delta"]
    pi_esperado = delta * cov.values @ np.full(len(tickers), 1 / len(tickers))
    assert np.allclose(res["mu"].values, pi_esperado)
    assert np.allclose(res["mu"].values, res["pi"].values)
    # referencias alternativas suman 1
    for ref in ("class", "risk_parity"):
        cfg2 = {**CFG, "estimation": {**CFG["estimation"],
                "bl": {**CFG["estimation"]["bl"], "reference": ref}}}
        w = reference_weights(tickers, cov, cfg2)
        assert abs(w.sum() - 1) < 1e-8 and (w >= -1e-12).all(), ref


def test_bl_con_views_mueve_hacia_q():
    from src.covariance import black_litterman
    tickers = ["SPY", "TLT", "GLD", "SHY"]
    cov = _cov_sintetica(tickers, seed=5)
    pi = black_litterman(cov, CFG)["pi"]
    P = np.eye(len(tickers))
    Q = pi.values + np.array([0.10, 0.0, 0.0, 0.0])  # view alcista SPY
    mu = black_litterman(cov, CFG, views=(P, Q))["mu"]
    assert pi["SPY"] < mu["SPY"] < Q[0]  # entre prior y view


def test_mp_traza_y_psd():
    from src.covariance import mp_denoise_corr, mp_denoised_cov
    tickers = [f"T{i}" for i in range(20)]
    rets = _retornos_sinteticos(tickers, n=500, seed=6)
    corr = rets.corr()
    den = mp_denoise_corr(corr, len(rets))
    assert abs(np.trace(den.values) - len(tickers)) < 1e-8  # traza = N
    assert np.linalg.eigvalsh(den.values).min() >= -1e-10    # PSD
    assert np.allclose(np.diag(den.values), 1.0)
    cov = mp_denoised_cov(rets)
    assert np.linalg.eigvalsh(cov.values).min() >= -1e-10
    # vols preservadas en la diagonal
    assert np.allclose(np.sqrt(np.diag(cov.values)),
                       rets.std().values * np.sqrt(252), rtol=1e-10)


def test_hibridos_ewma_garch_psd():
    from src.covariance import estimate_cov
    tickers = ["SPY", "TLT", "GLD", "SHY", "XLK", "EEM"]
    rets = _retornos_sinteticos(tickers, n=756, seed=7)
    for method in ("ewma_denoised", "garch_denoised", "mp_denoised",
                   "ledoit_wolf"):
        cov = estimate_cov(rets, CFG, method=method)
        assert np.linalg.eigvalsh(cov.values).min() >= -1e-10, method
        assert np.isfinite(cov.values).all(), method


def test_pca_descomposicion():
    from src.covariance import pca_factor_decomposition
    tickers = [f"T{i}" for i in range(10)]
    cov = _cov_sintetica(tickers, seed=8)
    d = pca_factor_decomposition(cov, k=3)
    assert d["B"].shape == (10, 3) and d["sigma_f"].shape == (3, 3)
    assert (d["D_diag"] >= 0).all()
    assert d["recon_diag_max_err"] < 1e-10
    assert 0 < d["var_explained_cum"][2] <= 1.0


def test_estimate_mu_metodos():
    from src.covariance import estimate_cov, estimate_mu, expected_returns
    tickers = ["SPY", "IWM", "TLT", "SHY", "GLD", "XLK"]
    rets = _retornos_sinteticos(tickers, seed=9)
    # anchor8 reproduce v1 exactamente
    assert np.allclose(estimate_mu(rets, CFG, 0.04, method="anchor8"),
                       expected_returns(rets))
    cov = estimate_cov(rets, CFG, method="mp_denoised")
    for method in ("class_priors", "black_litterman"):
        mu = estimate_mu(rets, CFG, 0.04, cov=cov, method=method)
        assert np.isfinite(mu.values).all() and len(mu) == len(tickers)

# --- Fase 3: motor cvxpy --------------------------------------------------

def _verifica_pesos(w, tickers):
    from src.optimize import cap_groups
    assert abs(w.sum() - 1) < 1e-8 and (w >= -1e-12).all()
    assert ((w == 0) | (w >= 0.01 - 1e-9)).all(), "polvo <min_weight"
    for name, idx, cap in cap_groups(tickers, CFG):
        assert w[idx].sum() <= cap + 1e-6, f"viola {name}"


def test_cvxpy_utilidad_restricciones_sin_polvo():
    from src.optimize_cvxpy import utility_cvxpy
    tickers = ["XLK", "AAPL", "MSFT", "NVDA", "SPY", "TLT", "GLD", "SHY"]
    cov = _cov_sintetica(tickers, seed=11)
    mu = pd.Series([0.30, 0.30, 0.30, 0.30, 0.25, 0.0, 0.0, 0.0],
                   index=tickers)
    w = utility_cvxpy(mu, cov, tickers, CFG, lam=3.0)
    _verifica_pesos(w, tickers)
    tech = [tickers.index(t) for t in ["XLK", "AAPL", "MSFT", "NVDA"]]
    assert w[tech].sum() <= 0.40 + 1e-6


def test_cvxpy_turnover_reduce_rotacion():
    from src.optimize_cvxpy import utility_cvxpy
    tickers = ["SPY", "TLT", "GLD", "SHY", "XLK", "EEM", "IEF", "VNQ"]
    cov = _cov_sintetica(tickers, seed=12)
    mu = pd.Series(np.linspace(0.03, 0.12, len(tickers)), index=tickers)
    wp = np.array([0.5, 0.5] + [0.0] * 6)
    l1 = []
    for g in (0.0, 0.005, 0.05, 0.5):
        w = utility_cvxpy(mu, cov, tickers, CFG, 8.0, w_prev=wp,
                          gamma_turnover=g)
        _verifica_pesos(w, tickers)
        l1.append(np.abs(w - wp).sum())
    assert l1[0] > l1[1] > l1[2] >= l1[3], l1  # más gamma, menos rotación


def test_cvxpy_robusto_y_sigma_mu():
    from src.optimize_cvxpy import robust_cvxpy, sigma_mu
    tickers = ["SPY", "TLT", "GLD", "SHY", "XLK", "EEM"]
    cov = _cov_sintetica(tickers, seed=13)
    mu = pd.Series(np.linspace(0.04, 0.11, len(tickers)), index=tickers)
    Smu = sigma_mu(cov, CFG, n_obs=756)
    esperado = cov.values * (1 - 0.7) ** 2 / 3.0
    assert np.allclose(Smu, esperado, atol=1e-10)
    assert np.linalg.eigvalsh(Smu).min() >= -1e-12
    for kappa in (0.0, 1.0, 3.0):
        w = robust_cvxpy(mu, cov, tickers, CFG, 8.0, kappa=kappa, n_obs=756)
        _verifica_pesos(w, tickers)


def test_cvxpy_mean_cvar_objetivo_y_cola():
    from src.optimize_cvxpy import mean_cvar_cvxpy
    tickers = ["SPY", "TLT", "GLD", "SHY", "XLK", "EEM"]
    cov = _cov_sintetica(tickers, seed=14)
    mu = pd.Series([0.10, 0.05, 0.06, 0.045, 0.11, 0.09], index=tickers)
    rets = _retornos_sinteticos(tickers, n=756, seed=15)
    w = mean_cvar_cvxpy(mu, cov, tickers, CFG, rf=0.04, returns=rets)
    _verifica_pesos(w, tickers)
    assert w @ mu.values >= 0.04 + CFG["optimizer"]["cvar_target_premium"] - 1e-8
    # CVaR95 de la solución <= CVaR95 de 1/N (mismos escenarios)
    def cvar95(w_):
        perd = -(rets.values @ w_)
        var = np.quantile(perd, 0.95)
        return perd[perd >= var].mean()
    assert cvar95(w) <= cvar95(np.full(len(tickers), 1 / len(tickers))) + 1e-9


def test_cvxpy_nco_suma_y_topes():
    from src.optimize_cvxpy import correlation_clusters, nco_cvxpy
    from src.data import universe_tickers
    tickers = universe_tickers(CFG, "etf_clean")
    cov = _cov_sintetica(tickers, seed=16)
    mu = pd.Series(np.zeros(len(tickers)), index=tickers)
    clusters = correlation_clusters(cov, 4)
    assert sorted(i for c in clusters for i in c) == list(range(len(tickers)))
    w = nco_cvxpy(mu, cov, tickers, CFG)
    _verifica_pesos(w, tickers)


def test_cvxpy_entropia_opcional():
    from src.optimize_cvxpy import utility_cvxpy
    tickers = ["SPY", "TLT", "GLD", "SHY"]
    cov = _cov_sintetica(tickers, seed=17)
    mu = pd.Series([0.12, 0.04, 0.05, 0.04], index=tickers)
    w0 = utility_cvxpy(mu, cov, tickers, CFG, 8.0, gamma_entropy=0.0)
    w1 = utility_cvxpy(mu, cov, tickers, CFG, 8.0, gamma_entropy=0.05)
    _verifica_pesos(w0, tickers); _verifica_pesos(w1, tickers)
    ent = lambda w: -np.sum(np.where(w > 0, w * np.log(np.maximum(w, 1e-16)), 0))
    assert ent(w1) >= ent(w0) - 1e-9


# --- Fase 4: régimen HMM, absorción, Sigma_k, vol targeting ---------------

def _panel_regimen_sintetico(n=1500, seed=21):
    rng = np.random.default_rng(seed)
    idx = pd.bdate_range("2018-01-01", periods=n)
    vol = np.where((np.arange(n) // 250) % 2 == 0, 0.008, 0.025)
    spy = 100 * np.exp(np.cumsum(rng.normal(0.0004, 1, n) * vol))
    prices = pd.DataFrame({
        "SPY": spy,
        "HYG": 80 * np.exp(np.cumsum(rng.normal(0.0002, 0.004, n))),
        "IEF": 100 * np.exp(np.cumsum(rng.normal(0.0001, 0.003, n))),
        "SHY": 85 * np.exp(np.cumsum(rng.normal(0.0001, 0.001, n))),
        "TLT": 120 * np.exp(np.cumsum(rng.normal(0.0, 0.008, n))),
        "GLD": 150 * np.exp(np.cumsum(rng.normal(0.0003, 0.009, n))),
    }, index=idx)
    ctx = pd.DataFrame({
        "^VIX": 15 + 800 * vol + rng.normal(0, 1, n),
        "^TNX": 4.0 + rng.normal(0, 0.1, n).cumsum() * 0.1,
        "^IRX": 3.0 + rng.normal(0, 0.05, n).cumsum() * 0.1,
    }, index=idx)
    return prices, ctx


def test_absorcion_sin_lookahead_y_rango():
    from src.regime import absorption_ratio_at
    prices, _ctx = _panel_regimen_sintetico()
    rets = prices.pct_change().dropna()
    fechas = rets.resample("ME").last().index[12:24]
    full = absorption_ratio_at(rets, fechas, window=252, k_frac=0.34)
    trunc = absorption_ratio_at(rets.loc[:fechas[5]], fechas[:6],
                                window=252, k_frac=0.34)
    assert full.between(0, 1).all()
    assert np.allclose(full.iloc[:6], trunc), "absorción usa futuro"


def test_features_regimen_y_fallback():
    from src.regime import regime_features
    prices, ctx = _panel_regimen_sintetico()
    feats, dropped = regime_features(prices, ctx, CFG)
    for col in ("logvix", "vol21", "credito_hyg_ief_mom63",
                "pendiente_tnx_irx", "absorcion"):
        assert col in feats.columns, (col, dropped)
    assert np.isfinite(feats.values).all()
    # fallback: sin HYG/IEF ni TNX/IRX se omiten y se documenta
    feats2, dropped2 = regime_features(
        prices.drop(columns=["HYG", "IEF"]), ctx[["^VIX"]], CFG)
    assert "credito_hyg_ief_mom63" not in feats2.columns
    assert any("credito" in d for d in dropped2)
    assert any("pendiente" in d for d in dropped2)


def test_probs_filtradas_truncamiento():
    """p filtrada en t0 idéntica corriendo hasta t1>t0 (sin suavizado)."""
    from src.regime import filtered_regime_probs, regime_features
    prices, ctx = _panel_regimen_sintetico(n=2000)
    feats, _ = regime_features(prices, ctx, CFG)
    probs_full, _ = filtered_regime_probs(feats, CFG)
    corte = probs_full.index[len(probs_full) // 2]
    probs_trunc, _ = filtered_regime_probs(feats.loc[:corte], CFG)
    comun = probs_trunc.index
    assert len(comun) > 12
    assert np.allclose(probs_full.loc[comun].values, probs_trunc.values,
                       atol=1e-10), "probs filtradas cambian con el futuro"
    assert np.allclose(probs_full.sum(axis=1), 1, atol=1e-8)


def test_regime_covariance_psd_y_mezcla():
    from src.covariance import estimate_cov
    from src.regime import regime_covariance
    tickers = ["SPY", "TLT", "GLD", "SHY"]
    rets = _retornos_sinteticos(tickers, n=756, seed=22)
    base = estimate_cov(rets, CFG)
    probs = pd.DataFrame(
        {"p_calma": [0.8, 0.1], "p_transicion": [0.15, 0.2],
         "p_estres": [0.05, 0.7]},
        index=[rets.index[100], rets.index[500]])
    for p_now in (np.array([1.0, 0, 0]), np.array([0, 0, 1.0]),
                  np.array([0.33, 0.33, 0.34])):
        S = regime_covariance(rets, probs, p_now, base, CFG)
        assert np.linalg.eigvalsh(S.values).min() >= -1e-10
        assert np.allclose(S.values, S.values.T)
    # con shrink=1 la Sigma de régimen es exactamente la base
    cfg2 = {**CFG, "regime": {**CFG["regime"], "sigma_shrink": 1.0}}
    S = regime_covariance(rets, probs, np.array([0.0, 0, 1.0]), base, cfg2)
    assert np.allclose(S.values, base.values)


def test_vol_targeting():
    from src.regime import vol_target_weights
    tickers = ["SPY", "SHY", "TLT"]
    cov = pd.DataFrame(np.diag([0.04, 0.0004, 0.01]),
                       index=tickers, columns=tickers)
    w = np.array([0.8, 0.1, 0.1])  # sigma_p ~16% > target 10%
    out, s = vol_target_weights(w, cov, tickers, CFG)
    sigma = np.sqrt(w @ cov.values @ w)
    assert abs(s - 0.10 / sigma) < 1e-12 and s < 1
    assert abs(out.sum() - 1) < 1e-12
    assert abs(out[1] - (s * 0.1 + 1 - s)) < 1e-12  # resto a SHY
    # si sigma_p <= target no se toca
    w2 = np.array([0.2, 0.7, 0.1])
    out2, s2 = vol_target_weights(w2, cov, tickers, CFG)
    assert s2 == 1.0 and np.allclose(out2, w2)


# --- Fase 5: validación, riesgo EVT/factores, FHS, IC ranking ------------

def test_dsr_decrece_con_ensayos():
    from src.backtest import deflated_sharpe_ratio
    rng = np.random.default_rng(31)
    idx = pd.bdate_range("2016-01-01", periods=2500)
    exceso = pd.Series(rng.normal(0.00035, 0.008, 2500), index=idx)
    var_trials = 0.00012  # varianza Sharpe diario entre ensayos
    d1 = deflated_sharpe_ratio(exceso, 1, trial_sharpe_var=var_trials)
    d35 = deflated_sharpe_ratio(exceso, 35, trial_sharpe_var=var_trials)
    d500 = deflated_sharpe_ratio(exceso, 500, trial_sharpe_var=var_trials)
    assert d1["sr0_anual"] == 0.0
    assert d1["dsr"] > d35["dsr"] > d500["dsr"]
    assert d35["sr0_anual"] > 0 and 0 <= d35["dsr"] <= 1
    # skew/kurtosis reportados; serie con cola izquierda penaliza vs normal
    cola = exceso.copy(); cola.iloc[::250] -= 0.05
    assert deflated_sharpe_ratio(cola, 35, trial_sharpe_var=var_trials)["skew"] < 0


def test_bootstrap_estacionario_indices_y_ci():
    from src.backtest import sharpe_diff_ci_stationary, stationary_bootstrap_indices
    rng = np.random.default_rng(32)
    idx = stationary_bootstrap_indices(500, 21, 50, rng)
    assert idx.shape == (50, 500) and idx.min() >= 0 and idx.max() < 500
    # continuaciones: la mayoria de pasos avanza +1 (wrap) con bloque medio 21
    pasos = (idx[:, 1:] - idx[:, :-1]) % 500
    assert (pasos == 1).mean() > 0.85
    fechas = pd.bdate_range("2018-01-01", periods=1000)
    base = pd.Series(rng.normal(0.0004, 0.01, 1000), index=fechas)
    mejor = base + 0.001  # Sharpe claramente mayor
    ci = sharpe_diff_ci_stationary(
        {"equal_weight": base, "cand": mejor}, 0.04, CFG)
    assert ci.loc["cand", "ic95_lo_stat"] > 0
    assert ci.loc["cand", "p_valor_stat"] < 0.05
    assert ci.loc["equal_weight", "p_valor_stat"] == 1.0


def test_no_trade_reduce_operaciones():
    from src.backtest import walk_forward
    tickers = ["SPY", "TLT", "GLD", "SHY", "XLK", "EEM"]
    rets = _retornos_sinteticos(tickers, n=1500, seed=33)
    strats = ["perfil_moderado", "equal_weight"]
    bt0 = walk_forward(rets, tickers, CFG, 0.04, strategies=strats,
                       no_trade_tau=0.0)
    bt5 = walk_forward(rets, tickers, CFG, 0.04, strategies=strats,
                       no_trade_tau=0.05)
    for s in strats:
        assert sum(bt5["opero"][s]) <= sum(bt0["opero"][s])
        assert np.mean(bt5["turnover"][s]) <= np.mean(bt0["turnover"][s]) + 1e-12
    # tau enorme: solo opera el primer rebalanceo
    bt_big = walk_forward(rets, tickers, CFG, 0.04,
                          strategies=["equal_weight"], no_trade_tau=0.99)
    assert sum(bt_big["opero"]["equal_weight"]) == 1
    # bruto >= neto en acumulado (costos >= 0) y traded registrado
    assert (1 + bt0["daily_gross"]["perfil_moderado"]).prod() >= \
        (1 + bt0["daily"]["perfil_moderado"]).prod() - 1e-12
    assert bt0["traded"]["perfil_moderado"].sum() > 0


def test_breakeven_vs_ew():
    from src.backtest import breakeven_cost_bps
    rng = np.random.default_rng(34)
    idx = pd.bdate_range("2018-01-01", periods=1500)
    base = pd.Series(rng.normal(0.0005, 0.009, 1500), index=idx)
    # estrategia identica en bruto pero rota mucho mas: breakeven ~0 bps
    reb = idx[::21]
    tr_base = pd.Series(0.05, index=reb)
    tr_alto = pd.Series(0.50, index=reb)
    r = breakeven_cost_bps(base, tr_alto, base, tr_base, 0.04, CFG)
    assert abs(r["breakeven_bps_vs_ew"]) < 5
    # estrategia peor en bruto y con mas rotacion: breakeven negativo
    peor = base - 0.0002
    r2 = breakeven_cost_bps(peor, tr_alto, base, tr_base, 0.04, CFG)
    assert r2["breakeven_bps_vs_ew"] < 0


def test_kupiec_christoffersen_conocidos():
    from src.risk import christoffersen_independence, kupiec_pof
    # tasa exacta esperada: LR ~ 0, p ~ 1
    k = kupiec_pof(1000, 50, 0.05)
    assert k["lr"] < 1e-9 and k["p_valor"] > 0.99
    # demasiadas excepciones: rechaza
    k2 = kupiec_pof(1000, 100, 0.05)
    assert k2["p_valor"] < 0.001
    # excepciones agrupadas vs repartidas (misma tasa): independencia cae
    agrupadas = np.zeros(1000, dtype=int); agrupadas[100:150] = 1
    repartidas = np.zeros(1000, dtype=int); repartidas[::20] = 1
    ca = christoffersen_independence(agrupadas)
    cr = christoffersen_independence(repartidas)
    assert ca["p_independencia"] < 0.001
    assert cr["lr_independencia"] < ca["lr_independencia"]
    assert ca["p_exc_tras_exc"] > 0.9


def test_var_backtest_causal_y_forma():
    from src.risk import var_backtest
    rng = np.random.default_rng(35)
    idx = pd.bdate_range("2015-01-01", periods=2000)
    port = pd.Series(rng.normal(0.0004, 0.01, 2000), index=idx)
    df = var_backtest(port, CFG)
    assert set(df.metodo) == {"historico", "parametrico_normal"}
    assert set(df.nivel) == {0.95, 0.99}
    assert (df.n_pronosticos == 2000 - CFG["validation"]["var_backtest_window"]).all()
    assert df.tasa_excepciones.between(0, 0.2).all()
    # truncar el futuro no cambia excepciones pasadas (causalidad)
    df_trunc = var_backtest(port.iloc[:1500], CFG)
    fila = df[(df.metodo == "historico") & (df.nivel == 0.95)].iloc[0]
    fila_t = df_trunc[(df_trunc.metodo == "historico")
                      & (df_trunc.nivel == 0.95)].iloc[0]
    assert fila_t.excepciones <= fila.excepciones


def test_evt_gpd_recupera_cola():
    from scipy import stats as _st
    from src.risk import evt_pot_gpd
    rng = np.random.default_rng(36)
    # perdidas: cuerpo normal + cola GPD conocida sobre u=2% (xi=0.25)
    cuerpo = np.abs(rng.normal(0.002, 0.006, 20000))
    cola = 0.02 + _st.genpareto.rvs(0.25, scale=0.008, size=1200,
                                     random_state=36)
    perdidas = np.concatenate([cuerpo[cuerpo <= 0.02], cola])
    rng.shuffle(perdidas)
    port = pd.Series(-perdidas)
    out = evt_pot_gpd(port, CFG)
    assert out["n_excedencias"] > 100
    assert abs(out["xi_forma"] - 0.25) < 0.15
    assert out["cvar99_evt_1d"] >= out["var99_evt_1d"] > out["umbral_perdida"]
    assert out["var99_hist_1d"] > 0


def test_atribucion_factores_shares_suman_r2():
    from src.risk import factor_attribution
    rng = np.random.default_rng(37)
    idx = pd.bdate_range("2018-01-01", periods=1500)
    f1 = rng.normal(0.0004, 0.01, 1500)
    f2 = rng.normal(0.0001, 0.004, 1500) - 0.3 * f1  # cobertura parcial
    factores = pd.DataFrame({"mercado_equity": f1, "duracion_bonos": f2},
                            index=idx)
    port = pd.Series(0.0001 + 0.8 * f1 + 0.5 * f2
                     + rng.normal(0, 0.002, 1500), index=idx)
    out = factor_attribution(port, factores)
    shares = [v["share_varianza"] for k, v in out["factores"].items()
              if k != "idiosincratico_residuo"]
    assert abs(sum(shares) - out["r2"]) < 1e-9
    assert abs(sum(shares) + out["factores"]["idiosincratico_residuo"]
               ["share_varianza"] - 1) < 1e-9
    assert abs(out["factores"]["mercado_equity"]["beta"] - 0.8) < 0.05
    assert out["r2"] > 0.9


def test_fhs_recenter_y_vol_dinamica():
    from src.montecarlo import fhs_daily_paths, fit_garch11
    rng = np.random.default_rng(38)
    idx = pd.bdate_range("2018-01-01", periods=1500)
    # serie con clustering de volatilidad
    vol = np.where((np.arange(1500) // 200) % 2 == 0, 0.006, 0.02)
    port = pd.Series(rng.normal(0.001, 1, 1500) * vol, index=idx)  # media alta
    spy = pd.Series(rng.normal(0.0008, 1, 1500) * vol * 1.2, index=idx)
    mu_d = np.array([0.08 / 252, 0.09 / 252])
    draws, info = fhs_daily_paths(port, spy, mu_d, CFG,
                                  np.random.default_rng(1), 4000, 252)
    assert draws.shape == (4000, 252, 2)
    # recentrado al mu del modelo, no a la media historica (~0.1%/dia)
    assert abs(draws[:, :, 0].mean() - mu_d[0]) < 0.0002
    assert abs(draws[:, :, 1].mean() - mu_d[1]) < 0.0002
    f = fit_garch11(port.values)
    assert f["alpha"] >= 0 and f["beta"] >= 0 and f["sigma_next"] > 0
    assert info["fhs_metodo"] == "garch"


def test_ranking_ic_perfecto_y_causal():
    from src.ranking import ranking_ic, spearman_ic
    assert spearman_ic([1, 2, 3, 4, 5, 6], [0.01, 0.02, 0.03, 0.04, 0.05, 0.06]) == 1.0
    assert spearman_ic([1, 2, 3, 4, 5, 6], [0.06, 0.05, 0.04, 0.03, 0.02, 0.01]) == -1.0
    tickers = ["SPY", "TLT", "GLD", "SHY", "XLK", "EEM", "XLE", "XLU"]
    rets = _retornos_sinteticos(tickers, n=1800, seed=39)
    df, resumen = ranking_ic(rets, tickers, CFG, 0.04)
    assert resumen["n_meses"] == len(df) > 24
    assert df.ic_spearman.between(-1, 1).all()
    assert np.isfinite(resumen["icir_anualizado"])
    # causalidad: extender el futuro no cambia IC pasados
    df2, _ = ranking_ic(rets.iloc[:1500], tickers, CFG, 0.04)
    comun = df2.fecha
    assert np.allclose(df[df.fecha.isin(comun)].ic_spearman.values,
                       df2.ic_spearman.values)


def test_topes_grupo_universo_completo_excluido():
    """Sleeve solo_acciones: todo equity, tope clase 95% inaplicable;
    min_varianza no debe explotar en _apply_caps (regresion fase 6)."""
    from src.optimize import cap_groups, min_variance
    tickers = CFG["stocks"][:8]
    grupos = cap_groups(tickers, CFG)
    assert all(len(idx) < len(tickers) for _n, idx, _c in grupos)
    assert not any(n == "clase:equity" for n, _i, _c in grupos)
    cov = _cov_sintetica(tickers, seed=41)
    mu = pd.Series(np.full(len(tickers), 0.08), index=tickers)
    w = min_variance(mu, cov, tickers, CFG)
    assert abs(w.sum() - 1) < 1e-8 and (w >= -1e-9).all()


def test_fetch_ticker_origen_fresh_cache_fallback():
    """Fase 6: df.attrs['source'] distingue fresh/cache/fallback y el
    fallback no reescribe el cache (timestamp = antiguedad real)."""
    import json as _json
    import tempfile

    import src.data as data_mod

    payload = {"chart": {"result": [{
        "timestamp": [1704067200, 1704153600],
        "indicators": {
            "quote": [{"open": [1, 2], "high": [1, 2], "low": [1, 2],
                       "close": [100.0, 101.0], "volume": [1, 1]}],
            "adjclose": [{"adjclose": [100.0, 101.0]}],
        }}]}}
    raw_orig, fetch_orig = data_mod.RAW, data_mod._fetch_one
    sleep_orig = data_mod.time.sleep
    data_mod.time.sleep = lambda s: None  # sin backoff real en el test
    try:
        with tempfile.TemporaryDirectory() as td:
            data_mod.RAW = Path(td)
            data_mod._fetch_one = lambda t, s: payload
            df = data_mod.fetch_ticker("SPY", "2024-01-01",
                                       max_age_hours=0)
            assert df.attrs["source"] == "yahoo_fresh"
            df = data_mod.fetch_ticker("SPY", "2024-01-01",
                                       max_age_hours=20)
            assert df.attrs["source"] == "cache"

            def _falla(t, s):
                raise RuntimeError("rate limit")
            data_mod._fetch_one = _falla
            cache = Path(td) / "SPY.json"
            mtime = cache.stat().st_mtime
            sleep_orig(0.02)
            df = data_mod.fetch_ticker("SPY", "2024-01-01",
                                       max_age_hours=0)
            assert df.attrs["source"] == "cache_fallback"
            assert cache.stat().st_mtime == mtime, "fallback reescribio"
            assert _json.loads(cache.read_text()) == payload
    finally:
        data_mod.RAW, data_mod._fetch_one = raw_orig, fetch_orig
        data_mod.time.sleep = sleep_orig


if __name__ == "__main__":
    for name, fn in sorted(dict(globals()).items()):
        if name.startswith("test_"):
            fn()
            print(f"  unit_v2 {name} OK")
    print("UNIT V2 OK")
