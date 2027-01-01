#!/usr/bin/env python3
"""Tests unitarios v2 (sintéticos, sin datos ni red).

Fase 1: universos, cobertura/alineación, topes consolidados sector/clase,
posición mínima. Fase 2: priors por clase, Black-Litterman, compresión
tanh, denoising Marchenko-Pastur, EWMA/GARCH híbrido, PCA.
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


if __name__ == "__main__":
    for name, fn in sorted(dict(globals()).items()):
        if name.startswith("test_"):
            fn()
            print(f"  unit_v2 {name} OK")
    print("UNIT V2 OK")
