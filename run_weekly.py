#!/usr/bin/env python3
"""Pipeline semanal: datos -> EDA -> estimación -> optimización -> riesgo
-> Monte Carlo -> walk-forward -> ranking -> reporte.

v2 fase 1: corre AMBOS universos por defecto (weekly_universes en config):
combined en reports/<corte>/ (principal, alimenta latest.json) y etf_clean
en reports/<corte>/etf_clean/.

Uso: .venv/bin/python run_weekly.py [--skip-backtest]
     [--universe combined|etf_clean|both] [--out-root RUTA]
Investigación educativa; no es asesoría financiera personalizada.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import yaml

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT))

from src.backtest import regime_split, summarize_backtest, walk_forward
from src.covariance import (cov_diagnostics, covariance_matrices, estimate_cov,
                            estimate_mu, pca_factor_decomposition)
from src.data import daily_returns, etf_tickers, load_universe, universe_tickers
from src.montecarlo import simulate
from src.optimize import OPTIMIZERS, portfolio_stats, utility
from src.optimize_cvxpy import mean_cvar_cvxpy, nco_cvxpy, robust_cvxpy, utility_cvxpy
from src.regime import (filtered_regime_probs, probs_at, regime_covariance,
                        regime_features, vol_target_weights)
from src.ranking import rank_assets
from src.risk import (risk_contributions, stress_replay, ulcer_index,
                      var_cvar_historical, var_cvar_parametric)
from src.stats_eda import asset_stats, perf_metrics

plt.rcParams.update({"figure.figsize": (10, 5), "axes.grid": True, "grid.alpha": 0.3})


def pct(x, d=1):
    return "—" if x is None or (isinstance(x, float) and np.isnan(x)) else f"{x*100:.{d}f}%"


def run_one(cfg, mode, skip_backtest=False, out_root=None):
    np.random.seed(cfg["seed"])
    tickers = universe_tickers(cfg, mode)
    etfs = etf_tickers(cfg)

    prices, closes, context, meta = load_universe(cfg, mode)
    as_of = meta["as_of"]
    base = Path(out_root) if out_root else ROOT / "reports"
    out = base / as_of if mode == cfg.get("universe_mode", "combined") \
        else base / as_of / mode
    (out / "charts").mkdir(parents=True, exist_ok=True)
    returns_all = daily_returns(prices)
    # ventana de estimación: últimos N años, activos con historia completa ahí
    est = returns_all.iloc[-cfg["estimation_years"] * 252:].dropna(axis=1, how="any")
    dropped = [t for t in tickers if t not in est.columns]
    tickers = list(est.columns)
    rf = cfg["risk_free_fallback"]
    rf_label = f"supuesto {pct(rf)} (fallback)"
    rf_series = rf  # escalar fallback; serie si ^IRX descargó
    if "^IRX" in context and context["^IRX"].notna().any():
        rf_series = (context["^IRX"] / 100).dropna()
        rf = float(rf_series.iloc[-1])
        rf_label = f"^IRX último valor {pct(rf,2)} (serie histórica en backtest)"

    # --- EDA (historia completa por activo) ---
    eda = asset_stats(returns_all[tickers], prices[tickers], rf)
    eda.to_csv(out / "eda.csv")

    # --- Estimación (métodos de config estimation.*; default v1) ---
    mats = covariance_matrices(est)
    mats["mp_denoised"] = estimate_cov(est, cfg, method="mp_denoised")
    mats["ewma_denoised"] = estimate_cov(est, cfg, method="ewma_denoised")
    cov = estimate_cov(est, cfg)
    mu = estimate_mu(est, cfg, rf, cov=cov)
    diag = cov_diagnostics(mats)
    diag.to_csv(out / "covariance_diagnostics.csv")
    pca = pca_factor_decomposition(cov)
    pd.DataFrame({"eigenvalue": pca["eigenvalues"],
                  "var_explained_cum": pca["var_explained_cum"]}).to_csv(
        out / "pca_diagnostic.csv", index=False)
    pd.DataFrame({"ret_esperado": mu}).to_csv(out / "expected_returns.csv")

    # --- Optimizadores y perfiles ---
    results = {}
    for name, fn in OPTIMIZERS.items():
        w = fn(mu, cov, tickers, cfg, rf) if name == "max_sharpe" else fn(mu, cov, tickers, cfg)
        results[name] = w
    profiles = {}
    engine = (cfg.get("optimizer", {}) or {}).get("engine", "slsqp")
    for pname, lam in cfg["profiles"].items():
        # sin w_prev en la foto actual (no hay portafolio previo registrado):
        # la penalización de turnover solo actúa en el walk-forward
        profiles[pname] = utility_cvxpy(mu, cov, tickers, cfg, lam) \
            if engine == "cvxpy" else utility(mu, cov, tickers, cfg, lam)
    # fase 3: motores alternativos como columnas extra (no alimentan el
    # frontend salvo que engine/default cambie tras ablación)
    lam_mod = cfg["profiles"][cfg["profile_default"]]
    extras = {
        "perfil_moderado_cvxpy": utility_cvxpy(mu, cov, tickers, cfg, lam_mod),
        "robusto_moderado": robust_cvxpy(mu, cov, tickers, cfg, lam_mod,
                                         n_obs=len(est)),
        "mean_cvar": mean_cvar_cvxpy(mu, cov, tickers, cfg, rf=rf, returns=est),
        "nco": nco_cvxpy(mu, cov, tickers, cfg),
    }
    # fase 4: variantes de régimen/vol-target como columnas extra; los
    # defaults regime.enabled/vol_target_enabled están apagados tras la
    # ablación (ver reports/ablation_v2.md), esto solo reporta.
    regime_meta = {"enabled": bool((cfg.get("regime", {}) or {}).get("enabled")),
                   "vol_target_enabled": bool(
                       (cfg.get("regime", {}) or {}).get("vol_target_enabled"))}
    try:
        ctx_reg = context.copy()
        if "HYG" not in prices.columns and "HYG" not in ctx_reg.columns:
            from src.data import fetch_ticker
            ctx_reg["HYG"] = fetch_ticker("HYG", cfg["history_start"])["close"]
        feats, dropped_feats = regime_features(
            prices, ctx_reg, cfg, panel_returns=returns_all[tickers])
        probs_reg, info_reg = filtered_regime_probs(feats, cfg)
        p_now = probs_reg.iloc[-1].values.astype(float)
        cov_reg = regime_covariance(est, probs_reg, p_now, cov, cfg)
        w_reg = utility(mu, cov_reg, tickers, cfg, lam_mod)
        safe = (cfg.get("regime", {}) or {}).get("safe_asset", "SHY")
        extras["perfil_moderado_regime"] = w_reg
        extras["perfil_moderado_voltarget"] = vol_target_weights(
            profiles[cfg["profile_default"]], cov, tickers, cfg, safe=safe)[0]
        extras["perfil_moderado_regime_voltarget"] = vol_target_weights(
            w_reg, cov_reg, tickers, cfg, safe=safe)[0]
        regime_meta.update(
            probs=dict(zip(["calma", "transicion", "estres"],
                           [float(x) for x in p_now])),
            features=list(feats.columns), features_omitidas=dropped_feats,
            sigma_target=cfg["constraints"].get("sigma_target"))
    except Exception as e:  # noqa: BLE001 - documentado, no tumba la corrida
        regime_meta["error"] = f"{type(e).__name__}: {e}"
    all_w = {**results, **{f"perfil_{k}": v for k, v in profiles.items()},
             **extras}
    weights_df = pd.DataFrame(all_w, index=tickers)
    weights_df.to_csv(out / "weights.csv")
    stats_df = pd.DataFrame({k: portfolio_stats(v, mu, cov, rf)
                             for k, v in all_w.items()}).T
    stats_df.to_csv(out / "portfolio_stats.csv")

    w_mod = pd.Series(profiles[cfg["profile_default"]], index=tickers)
    rc = risk_contributions(w_mod.values, cov)
    latest_close = closes[tickers].ffill().iloc[-1]
    alloc = pd.DataFrame({
        "peso": w_mod, "capital_usd": w_mod * cfg["capital_usd"],
        "precio": latest_close,
        "acciones_est": (w_mod * cfg["capital_usd"] / latest_close).round(2),
        "ret_esperado": mu, "vol": np.sqrt(np.diag(cov.values)),
        "contrib_riesgo": rc,
        "tipo": ["ETF" if t in etfs else "Acción" for t in tickers],
    }).sort_values("peso", ascending=False)
    alloc.to_csv(out / "allocation_moderado.csv")

    # --- Riesgo del perfil moderado (historia de la ventana de estimación) ---
    port_hist = est @ w_mod.values
    spy_hist = est["SPY"]
    risk = {**var_cvar_historical(port_hist),
            **var_cvar_parametric(stats_df.loc[f"perfil_{cfg['profile_default']}",
                                              "ret_esperado_anual"],
                                  stats_df.loc[f"perfil_{cfg['profile_default']}",
                                               "vol_anual"]),
            "ulcer_index": ulcer_index(port_hist),
            "downside_dev_anual": float(port_hist[port_hist < 0].std() * np.sqrt(252)),
            "tracking_error_vs_spy": float((port_hist - spy_hist).std() * np.sqrt(252)),
            "beta_vs_spy": float(np.cov(port_hist, spy_hist)[0, 1] / spy_hist.var())}
    stress = stress_replay(returns_all[tickers].dropna(), w_mod, {
        "COVID_mar_2020": ("2020-02-19", "2020-03-23"),
        "Bear_2022": ("2022-01-03", "2022-10-14"),
        "Caida_2018Q4": ("2018-10-01", "2018-12-24"),
        "Peor_mes_ventana": (str(port_hist.rolling(21).sum().idxmin().date()),
                             str(port_hist.index[port_hist.index.get_loc(
                                 port_hist.rolling(21).sum().idxmin())].date())),
    })
    stress.to_csv(out / "stress.csv")
    json.dump(risk, open(out / "risk.json", "w"), indent=1)

    # --- Monte Carlo ---
    mc = simulate(port_hist, spy_hist,
                  stats_df.loc[f"perfil_{cfg['profile_default']}", "ret_esperado_anual"],
                  stats_df.loc[f"perfil_{cfg['profile_default']}", "vol_anual"], cfg,
                  spy_mu_ann=float(mu["SPY"]))
    mc.to_csv(out / "montecarlo.csv", index=False)

    # --- Ranking ---
    corr_port = est.corrwith(port_hist)
    ranking = rank_assets(eda, mu, est, corr_port)
    ranking.to_csv(out / "ranking.csv")

    # --- Walk-forward por sleeve ---
    bt_summaries, curves = {}, {}
    if not skip_backtest:
        if mode == "combined":
            sleeves = {"combinado": tickers,
                       "solo_etfs": [t for t in cfg["etfs"] if t in tickers],
                       "solo_acciones": [t for t in cfg["stocks"] if t in tickers]}
        else:
            sleeves = {mode: tickers}
        for sleeve, ts in sleeves.items():
            for window in ("rolling", "expanding"):
                bt = walk_forward(returns_all, ts, cfg, rf_series, window,
                                  regime=probs_reg if (
                                      regime_meta.get("enabled") or
                                      regime_meta.get("vol_target_enabled"))
                                  and "probs_reg" in dir() else None)
                oos_start = min(r.index.min() for r in bt["daily"].values() if len(r))
                bench = {f"{b}_buy_hold": returns_all[b].loc[oos_start:].dropna()
                         for b in cfg["benchmarks"] if b in returns_all.columns}
                summ = summarize_backtest(bt, bench, rf_series, cfg)
                summ.to_csv(out / f"backtest_{sleeve}_{window}.csv")
                bt_summaries[f"{sleeve}_{window}"] = summ
                if sleeve in ("combinado", mode) and window == "rolling":
                    curves = {**bt["daily"], **bench}
                    regime = regime_split(bt["daily"]["max_sharpe"],
                                          returns_all["SPY"],
                                          context.get("^VIX"), rf_series)
                    regime.to_csv(out / "regimes_maxsharpe.csv")
                    pd.DataFrame({k: v for k, v in bt["daily"].items()}).to_csv(
                        out / "oos_daily_returns.csv")

    # --- Gráficos ---
    fig, ax = plt.subplots()
    alloc[alloc.peso > 0.005].sort_values("peso").peso.plot.barh(ax=ax)
    ax.set_title(f"Pesos perfil {cfg['profile_default']} (corte {as_of})")
    fig.tight_layout(); fig.savefig(out / "charts" / "weights.png", dpi=130); plt.close(fig)

    if curves:
        fig, ax = plt.subplots()
        for k, r in curves.items():
            (1 + r.dropna()).cumprod().plot(ax=ax, label=k, lw=1.2)
        ax.set_yscale("log"); ax.legend(fontsize=7, ncol=2)
        ax.set_title("Walk-forward OOS (rodante 3a, costos incluidos) vs benchmarks")
        fig.tight_layout(); fig.savefig(out / "charts" / "backtest.png", dpi=130); plt.close(fig)

    fig, ax = plt.subplots()
    m12 = mc[mc.horizonte == "12_meses"]
    x = np.arange(len(m12))
    ax.bar(x - 0.2, m12.p5 * 100, 0.2, label="p5")
    ax.bar(x, m12.p50 * 100, 0.2, label="mediana")
    ax.bar(x + 0.2, m12.p95 * 100, 0.2, label="p95")
    ax.set_xticks(x, m12.metodo); ax.set_ylabel("Retorno 12 meses (%)")
    ax.set_title("Monte Carlo 12 meses por método (50,000 trayectorias)")
    ax.legend(); fig.tight_layout()
    fig.savefig(out / "charts" / "montecarlo.png", dpi=130); plt.close(fig)

    corr = est.corr()
    fig, ax = plt.subplots(figsize=(11, 9))
    im = ax.imshow(corr, vmin=-1, vmax=1, cmap="RdBu_r")
    ax.set_xticks(range(len(tickers)), tickers, rotation=90, fontsize=6)
    ax.set_yticks(range(len(tickers)), tickers, fontsize=6)
    fig.colorbar(im); ax.set_title("Correlaciones (ventana de estimación)")
    fig.tight_layout(); fig.savefig(out / "charts" / "correlations.png", dpi=130)
    plt.close(fig)

    # --- Metadatos de corrida ---
    run_meta = {
        "as_of": as_of, "fetched_at_utc": meta["fetched_at_utc"],
        "universe_mode": mode, "alignment": meta.get("alignment"),
        "mu_method": cfg.get("estimation", {}).get("mu_method", "anchor8"),
        "cov_method": cfg.get("estimation", {}).get("cov_method", "ledoit_wolf"),
        "pca_k_90pct": pca["k"],
        "optimizer": cfg.get("optimizer", {}),
        "regime": {**(cfg.get("regime", {}) or {}), **regime_meta},
        "constraints": cfg.get("constraints", {}),
        "seed": cfg["seed"], "rf": rf, "rf_label": rf_label,
        "config_sha256": hashlib.sha256((ROOT / "config.yaml").read_bytes()).hexdigest(),
        "tickers": tickers, "dropped_no_full_history": dropped,
        "mc_df_t": mc.attrs.get("df_t"),
    }
    json.dump(run_meta, open(out / "run_meta.json", "w"), indent=1)

    from src.report import build_report
    report = build_report(cfg, out, as_of, alloc, stats_df, weights_df, risk,
                          stress, mc, ranking, bt_summaries, eda, diag,
                          run_meta, dropped, universe_mode=mode)
    (out / "report.md").write_text(report)
    print(f"OK universo={mode} corte={as_of} reporte={out/'report.md'}")
    print(alloc[alloc.peso > 0.01][["peso", "contrib_riesgo"]].round(4).to_string())
    print(stats_df.round(4).to_string())
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--skip-backtest", action="store_true")
    ap.add_argument("--universe", default="both",
                    choices=["combined", "etf_clean", "both"],
                    help="default both: weekly_universes de config")
    ap.add_argument("--out-root", default=None,
                    help="raíz alternativa de reportes (pruebas)")
    args = ap.parse_args()
    cfg = yaml.safe_load((ROOT / "config.yaml").read_text())
    modes = cfg.get("weekly_universes", ["combined"]) \
        if args.universe == "both" else [args.universe]
    for mode in modes:
        run_one(cfg, mode, skip_backtest=args.skip_backtest,
                out_root=args.out_root)


if __name__ == "__main__":
    main()
