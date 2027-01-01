#!/usr/bin/env python3
"""Pipeline semanal: datos -> EDA -> estimación -> optimización -> riesgo
-> Monte Carlo -> walk-forward -> ranking -> reporte.

v2: corre AMBOS universos por defecto (weekly_universes en config):
combined en reports/<corte>/ (principal, alimenta latest.json) y etf_clean
en reports/<corte>/etf_clean/. Fase 5: DSR, bootstrap estacionario,
breakeven vs 1/N, backtest de VaR Kupiec/Christoffersen, EVT-GPD,
atribucion por factores, FHS en Monte Carlo, IC/ICIR de ranking y
series de pesos OOS por estrategia (weights_oos/).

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

from src.backtest import (breakeven_cost_bps, dsr_table, regime_split,
                          sharpe_diff_ci_stationary, summarize_backtest,
                          walk_forward)
from src.covariance import (cov_diagnostics, covariance_matrices, estimate_cov,
                            estimate_mu, pca_factor_decomposition)
from src.data import daily_returns, etf_tickers, load_universe, universe_tickers
from src.montecarlo import simulate
from src.optimize import OPTIMIZERS, portfolio_stats, utility
from src.optimize_cvxpy import mean_cvar_cvxpy, nco_cvxpy, robust_cvxpy, utility_cvxpy
from src.regime import (filtered_regime_probs, probs_at, regime_covariance,
                        regime_features, vol_target_weights)
from src.ranking import rank_assets, ranking_ic
from src.risk import (evt_pot_gpd, factor_attribution, factor_returns,
                      risk_contributions, stress_replay, ulcer_index,
                      var_backtest, var_cvar_historical,
                      var_cvar_parametric)
from src.stats_eda import asset_stats, perf_metrics

plt.rcParams.update({"figure.figsize": (10, 5), "axes.grid": True, "grid.alpha": 0.3})


def pct(x, d=1):
    return "—" if x is None or (isinstance(x, float) and np.isnan(x)) else f"{x*100:.{d}f}%"

def validacion_avanzada(cfg, mode, diarios, returns_all, tickers, rf_series,
                        as_of):
    """Fase V v3: PBO/CSCV + purged/CPCV + nested tau. Diagnóstico de
    selección retrospectiva; no cambia defaults. Devuelve (dict,
    entradas_registro_nuevas): las configs nested/tau=0.10 evaluadas
    OOS cuentan como ensayos en el registro (DSR honesto)."""
    from src.registry import git_sha, make_entry
    from src.validation import (cpcv_n_paths, cpcv_splits, cscv_pbo,
                                cv_stability, nested_walk_forward,
                                purged_kfold_splits)
    acfg = (cfg.get("validation", {}) or {}).get("avanzada", {}) or {}
    estrategias = {k: v for k, v in diarios.items()
                   if not k.endswith("_buy_hold")}
    df = pd.DataFrame(estrategias).dropna()
    rf = rf_series if isinstance(rf_series, pd.Series) else None
    embargo = int(acfg.get("purged_embargo_dias", 21))
    out = {
        "estado": "experimental_diagnostico",
        "nota": "PBO/CPCV/purged miden seleccion retrospectiva y "
                "estabilidad entre particiones sobre series OOS ya "
                "causales; CPCV NO sustituye el walk-forward "
                "cronologico. Nested selecciona tau solo con anos "
                "anteriores al fold externo.",
        "pbo_cscv": cscv_pbo(df, n_blocks=int(acfg.get("pbo_bloques", 16)),
                             rf_diario=rf),
        "purged_cv": cv_stability(
            df, purged_kfold_splits(len(df),
                                    int(acfg.get("purged_splits", 5)),
                                    embargo=embargo), rf_diario=rf),
        "cpcv": {**cv_stability(
            df, cpcv_splits(len(df), int(acfg.get("cpcv_grupos", 10)),
                            int(acfg.get("cpcv_grupos_test", 2)),
                            embargo=embargo), rf_diario=rf),
            "n_caminos": cpcv_n_paths(int(acfg.get("cpcv_grupos", 10)),
                                      int(acfg.get("cpcv_grupos_test", 2)))},
    }
    entradas = []
    if acfg.get("nested_en_semanal", True):
        taus = [float(t) for t in acfg.get("nested_taus",
                                           [0.0, 0.02, 0.05, 0.10])]
        series = {}
        for tau in taus:
            bt_tau = walk_forward(returns_all, tickers, cfg, rf_series,
                                  "rolling", strategies=["perfil_moderado"],
                                  no_trade_tau=tau)
            series[f"tau_{tau:g}"] = bt_tau["daily"]["perfil_moderado"]
        nested = nested_walk_forward(
            series, rf_diario=rf,
            min_inner_years=int(acfg.get("nested_min_inner_years", 3)))
        out["nested_tau_perfil_moderado"] = nested
        for tau in taus:
            entradas.append(make_entry(
                fecha=as_of, fuente="live", origen="validacion_avanzada",
                etapa="nested_tau", estrategia="perfil_moderado",
                universo=mode, ventana="rolling",
                descriptor={"universo": mode, "ventana": "rolling",
                            "estrategia": "perfil_moderado",
                            "variante": "mu=anchor8,cov=ledoit_wolf,topes",
                            "no_trade_tau": tau},
                metricas={"sharpe": nested["fijas"][f"tau_{tau:g}"]["sharpe"]},
                hiperparams={"no_trade_tau": tau}, semilla=cfg["seed"],
                nota="rejilla nested Fase V; Sharpe en ventana externa "
                     "nested (no comparable 1:1 con OOS completo)",
                sha=git_sha()))
        entradas.append(make_entry(
            fecha=as_of, fuente="live", origen="validacion_avanzada",
            etapa="nested_tau", estrategia="perfil_moderado_nested_tau",
            universo=mode, ventana="rolling",
            descriptor={"universo": mode, "ventana": "rolling",
                        "estrategia": "perfil_moderado_nested_tau",
                        "variante": "seleccion_tau_inner_expanding",
                        "rejilla_tau": taus},
            metricas={"sharpe": nested["nested"]["sharpe"]},
            hiperparams={"rejilla_tau": taus}, semilla=cfg["seed"],
            nota="procedimiento de seleccion nested evaluado OOS: "
                 "cuenta como ensayo", sha=git_sha()))
    return out, entradas


def run_one(cfg, mode, skip_backtest=False, out_root=None,
            max_age_hours=20.0):
    np.random.seed(cfg["seed"])
    tickers = universe_tickers(cfg, mode)
    etfs = etf_tickers(cfg)

    prices, closes, context, meta = load_universe(
        cfg, mode, max_age_hours=max_age_hours)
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
    # Fase 0 v3: un motor extra infactible (p. ej. mean-CVaR) se registra
    # y se omite de la foto; no tumba la corrida ni inventa pesos.
    extras, extras_fallos = {}, {}
    for _nombre, _fn in {
        "perfil_moderado_cvxpy": lambda: utility_cvxpy(
            mu, cov, tickers, cfg, lam_mod),
        "robusto_moderado": lambda: robust_cvxpy(
            mu, cov, tickers, cfg, lam_mod, n_obs=len(est)),
        "mean_cvar": lambda: mean_cvar_cvxpy(
            mu, cov, tickers, cfg, rf=rf, returns=est),
        "nco": lambda: nco_cvxpy(mu, cov, tickers, cfg),
    }.items():
        try:
            extras[_nombre] = _fn()
        except Exception as e:  # noqa: BLE001 - registrado en run_meta
            extras_fallos[_nombre] = f"{type(e).__name__}: {e}"
            print(f"AVISO motor extra {_nombre} falló: {extras_fallos[_nombre]}")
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
            ctx_reg["HYG"] = fetch_ticker(
                "HYG", cfg["history_start"],
                max_age_hours=max_age_hours)["close"]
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
            "beta_vs_spy": float(np.cov(port_hist, spy_hist)[0, 1] / spy_hist.var()),
            # fase 5: EVT POT-GPD sobre la ventana de estimacion (actual)
            "evt_pot_ventana": evt_pot_gpd(port_hist, cfg)}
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
    # fase 5: IC/ICIR cross-sectional causal del score (OOS mensual)
    ic_df, ic_resumen = ranking_ic(returns_all, tickers, cfg, rf_series)
    ic_df.to_csv(out / "ranking_ic.csv", index=False)
    # fase 5: atribucion por factores de los perfiles actuales
    # (descriptiva sobre la ventana de estimacion, no OOS)
    factores_panel = factor_returns(est, cfg)
    factor_rows, factor_por_perfil = [], {}
    for pname in cfg["profiles"]:
        w_p = profiles[pname]
        fa = factor_attribution(est @ w_p, factores_panel)
        factor_por_perfil[pname] = fa
        for fname, vals in fa["factores"].items():
            factor_rows.append({"perfil": pname, "factor": fname,
                                "beta": vals["beta"],
                                "share_varianza": vals["share_varianza"],
                                "r2": fa["r2"], "alfa_anual": fa["alfa_anual"]})
    pd.DataFrame(factor_rows).to_csv(out / "factor_attribution.csv",
                                     index=False)

    # --- Walk-forward por sleeve ---
    bt_summaries, curves = {}, {}
    bt_principal, bench_principal = None, {}
    validacion = {"ranking_ic": ic_resumen,
                  "factores_por_perfil": factor_por_perfil,
                  "evt_pot_ventana_moderado": risk["evt_pot_ventana"]}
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
                    bt_principal, bench_principal = bt, bench
                    curves = {**bt["daily"], **bench}
                    regime = regime_split(bt["daily"]["max_sharpe"],
                                          returns_all["SPY"],
                                          context.get("^VIX"), rf_series)
                    regime.to_csv(out / "regimes_maxsharpe.csv")
                    pd.DataFrame({k: v for k, v in bt["daily"].items()}).to_csv(
                        out / "oos_daily_returns.csv")
                    # fase 5: serie de pesos OOS por estrategia (CSV)
                    (out / "weights_oos").mkdir(exist_ok=True)
                    for sname, wh in bt["weights"].items():
                        pd.DataFrame(wh).to_csv(
                            out / "weights_oos" / f"{sname}.csv")

    # --- Validacion fase 5 sobre el sleeve principal (rolling) ---
    if bt_principal is not None:
        diarios = {**bt_principal["daily"], **bench_principal}
        # Fase V: validacion avanzada ANTES del DSR para que los
        # ensayos nuevos (nested/tau) entren en el conteo honesto.
        avanzada, entradas_avanzada = validacion_avanzada(
            cfg, mode, diarios, returns_all, tickers, rf_series, as_of)
        json.dump(avanzada, open(out / "validation_avanzada.json", "w"),
                  indent=1, default=float)
        stat_ci = sharpe_diff_ci_stationary(diarios, rf_series, cfg)
        fallos_bt = bt_principal.get("fallos") or {}
        be = {sname: ({"breakeven_bps_vs_ew": float("nan"),
                       "nota": f"estrategia fallida: "
                               f"{fallos_bt[sname]['motivo']}"}
                      if sname in fallos_bt else breakeven_cost_bps(
                  bt_principal["daily_gross"][sname],
                  bt_principal["traded"][sname],
                  bt_principal["daily_gross"]["equal_weight"],
                  bt_principal["traded"]["equal_weight"], rf_series, cfg))
              for sname in bt_principal["daily"]
              if sname != "equal_weight"}
        var_bt = var_backtest(
            bt_principal["daily"][f"perfil_{cfg['profile_default']}"], cfg)
        var_bt.to_csv(out / "var_backtest.csv", index=False)
        summ_p = bt_summaries[f"{'combinado' if mode == 'combined' else mode}_rolling"]
        pesos_resumen = {}
        for sname, wh in bt_principal["weights"].items():
            wdf = pd.DataFrame(wh)
            pesos_resumen[sname] = {
                "n_rebalanceos": int(len(wdf)),
                "turnover_anual": float(
                    summ_p.loc[sname, "turnover_anual"])
                    if pd.notna(summ_p.loc[sname, "turnover_anual"]) else None,
                "pct_rebalanceos_sin_operar": float(
                    summ_p.loc[sname, "pct_rebalanceos_sin_operar"])
                if "pct_rebalanceos_sin_operar" in summ_p else 0.0,
                "pos_gt_1pct_ultimo": int((wdf.iloc[-1] > 0.01).sum()),
                "pos_gt_1pct_media": float((wdf > 0.01).sum(axis=1).mean()),
                "peso_max_ultimo": float(wdf.iloc[-1].max()),
                "estabilidad_pesos": float(
                    summ_p.loc[sname, "estabilidad_pesos"])
                    if pd.notna(summ_p.loc[sname, "estabilidad_pesos"]) else None,
            }
        # Fase 0 v3: registro de experimentos (append live idempotente;
        # misma config en otro corte no crea ensayo nuevo) + DSR honesto
        from src.registry import (append_entries, dsr_inputs, git_sha,
                                  load_registry, make_entry,
                                  registry_summary, resolve_path)
        tau_cfg = float((cfg.get("validation", {}) or {}).get(
            "no_trade_tau", 0.0) or 0.0)
        entradas_live = []
        for sname in bt_principal["daily"]:
            fila = summ_p.loc[sname] if sname in summ_p.index else {}
            entradas_live.append(make_entry(
                fecha=as_of, fuente="live", origen="run_weekly",
                etapa=f"{mode}_rolling", estrategia=sname, universo=mode,
                ventana="rolling",
                descriptor={"universo": mode, "ventana": "rolling",
                            "estrategia": sname,
                            "variante": "equal_weight,topes"
                            if sname == "equal_weight" else
                            "mu=anchor8,cov=ledoit_wolf,topes",
                            "no_trade_tau": tau_cfg,
                            **({"hrp_min_weight_exempt": True}
                               if sname == "hrp" else {})},
                metricas={k: (float(fila[k]) if k in fila
                              and pd.notna(fila[k]) else None)
                          for k in ("sharpe", "cagr", "vol", "max_drawdown",
                                    "turnover_anual")},
                hiperparams={"no_trade_tau": tau_cfg},
                semilla=cfg["seed"],
                estado="failed" if sname in fallos_bt else "success",
                nota=(fallos_bt[sname]["motivo"] if sname in fallos_bt
                      else "corrida semanal; turnover una vía"),
                sha=git_sha()))
        reg_append = append_entries(entradas_live + entradas_avanzada,
                                    resolve_path(cfg))
        dsr = dsr_table(diarios, rf_series, cfg)
        dsr.to_csv(out / "dsr.csv")
        reg_inputs = dsr_inputs(cfg)
        validacion.update({
            "dsr_trials": (reg_inputs["n_trials"] if reg_inputs else
                           cfg.get("validation", {}).get("dsr_trials")),
            "dsr_trials_legacy": cfg.get("validation", {}).get(
                "dsr_legacy_trials", 35),
            "dsr_fuente": "registro" if reg_inputs else
                          "fallback_config_sin_registro",
            "registro": {**registry_summary(
                load_registry(resolve_path(cfg))),
                "append_live": reg_append},
            "fallos_estrategias": fallos_bt,
            "turnover_definicion": "una vía: media mensual de "
                                   "(1/2)Σ|Δw| × 12",
            "dsr": dsr.reset_index(names="estrategia").to_dict("records"),
            "stationary_vs_ew": stat_ci.reset_index(
                names="estrategia").to_dict("records"),
            "breakeven_vs_ew": be,
            "var_backtest_oos_moderado": var_bt.to_dict("records"),
            "evt_oos_moderado": evt_pot_gpd(
                bt_principal["daily"][f"perfil_{cfg['profile_default']}"],
                cfg),
            "pesos_oos_resumen": pesos_resumen,
            "no_trade_tau": bt_principal.get("no_trade_tau", 0.0),
            "validacion_avanzada": avanzada,
        })
    json.dump(validacion, open(out / "validation.json", "w"), indent=1,
              default=float)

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
        "data_sources": meta.get("data_sources"),
        "cache_fallback_tickers": meta.get("cache_fallback_tickers"),
        "max_age_hours": meta.get("max_age_hours"),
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
        "mc_fhs": mc.attrs.get("fhs"),
        "mc_align_vol_model": mc.attrs.get("mc_align_vol_model"),
        "mc_escala_bootstrap_vol": mc.attrs.get("escala_bootstrap_vol"),
        "extras_fallos": extras_fallos,
        "validation": cfg.get("validation", {}),
        "ranking_ic": ic_resumen,
    }
    json.dump(run_meta, open(out / "run_meta.json", "w"), indent=1)

    from src.report import build_report
    report = build_report(cfg, out, as_of, alloc, stats_df, weights_df, risk,
                          stress, mc, ranking, bt_summaries, eda, diag,
                          run_meta, dropped, universe_mode=mode,
                          validacion=validacion)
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
    ap.add_argument("--fresh", action="store_true",
                    help="forzar descarga fresca de Yahoo (fallback cache)")
    args = ap.parse_args()
    cfg = yaml.safe_load((ROOT / "config.yaml").read_text())
    modes = cfg.get("weekly_universes", ["combined"]) \
        if args.universe == "both" else [args.universe]
    for mode in modes:
        run_one(cfg, mode, skip_backtest=args.skip_backtest,
                out_root=args.out_root,
                max_age_hours=0.0 if args.fresh else 20.0)


if __name__ == "__main__":
    main()
