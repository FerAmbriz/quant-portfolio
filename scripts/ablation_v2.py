#!/usr/bin/env python3
"""Ablación v2 por fases (registro en reports/ablation_v2.md).

Reglas: misma descarga/caché por comparación, mismo periodo OOS entre
universos (índice común completo), walk-forward rodante mensual con
costos, IC95 block bootstrap pareado vs 1/N, semilla de config.
Ningún default cambia sin evidencia OOS; este script solo mide.

Uso: .venv/bin/python scripts/ablation_v2.py --phase 1|2|3|4|5
Escribe reports/ablation_phase<N>.csv e imprime la tabla markdown.
"""
from __future__ import annotations

import argparse
import sys
import time
from pathlib import Path

import numpy as np
import pandas as pd
import yaml

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from src.backtest import sharpe_diff_ci, summarize_backtest, walk_forward
from src.data import daily_returns, load_universe, universe_tickers

STRATEGIES_FASE2 = ["min_varianza", "max_sharpe", "risk_parity", "hrp",
                    "perfil_moderado", "equal_weight"]


def cargar_alineado(cfg):
    """Precios de ambos universos sobre el índice común completo: el OOS
    es el mismo periodo para combined y etf_clean (comparación justa)."""
    panels, metas = {}, {}
    for mode in ("combined", "etf_clean"):
        prices, _closes, context, meta = load_universe(cfg, mode)
        panels[mode], metas[mode] = prices, meta
    union = pd.concat([panels["combined"],
                       panels["etf_clean"].drop(columns=[
                           c for c in panels["etf_clean"].columns
                           if c in panels["combined"].columns])], axis=1)
    common = union.dropna(how="any")
    returns = daily_returns(common).dropna(how="any")
    rf = cfg["risk_free_fallback"]
    if "^IRX" in context and context["^IRX"].notna().any():
        rf = (context["^IRX"] / 100).dropna()
    return returns, rf, metas


def tabla(bt, bench, rf, cfg, etapa):
    summ = summarize_backtest(bt, bench, rf, cfg)
    rows = []
    for name, r in summ.iterrows():
        pos = np.nan
        if name in bt["weights"] and bt["weights"][name]:
            pos = int((bt["weights"][name][-1] > 0.01).sum())
        rows.append({
            "etapa": etapa, "estrategia": name,
            "sharpe": r["sharpe"], "cagr": r["cagr"], "vol": r["vol"],
            "max_dd": r["max_drawdown"], "calmar": r["calmar"],
            "turnover_anual": (r["rotacion_mensual_media"] * 12
                               if "rotacion_mensual_media" in r
                               and pd.notna(r["rotacion_mensual_media"])
                               else np.nan),
            "pos_gt_1pct_ultimo": pos,
            "pct_rebalanceos_sin_operar": r.get(
                "pct_rebalanceos_sin_operar", np.nan),
            "ic95_lo": r.get("ic95_lo"), "ic95_hi": r.get("ic95_hi"),
        })
    return pd.DataFrame(rows)


def imprimir_md(df):
    def pct(x):
        return "—" if pd.isna(x) else f"{x*100:.2f}%"
    print("| Etapa | Estrategia | Sharpe | CAGR | Vol | MaxDD | Calmar | "
          "Turnover anual | Pos >1% (último) | IC95 ΔSharpe vs 1/N |")
    print("|---|---|---:|---:|---:|---:|---:|---:|---:|---|")
    for _, r in df.iterrows():
        ic = ("—" if pd.isna(r.ic95_lo)
              else f"[{r.ic95_lo:.3f}, {r.ic95_hi:.3f}]")
        turn = "—" if pd.isna(r.turnover_anual) else f"{r.turnover_anual:.3f}"
        pos = "—" if pd.isna(r.pos_gt_1pct_ultimo) else str(int(r.pos_gt_1pct_ultimo))
        print(f"| {r.etapa} | {r.estrategia} | {r.sharpe:.3f} | {pct(r.cagr)} "
              f"| {pct(r.vol)} | {pct(r.max_dd)} | {r.calmar:.3f} | {turn} "
              f"| {pos} | {ic} |")


def correr(cfg, returns, rf, mode, etapa, **kwargs):
    tickers = universe_tickers(cfg, mode)
    t0 = time.time()
    bt = walk_forward(returns, tickers, cfg, rf, window="rolling", **kwargs)
    oos_start = min(r.index.min() for r in bt["daily"].values() if len(r))
    bench = {f"{b}_buy_hold": returns[b].loc[oos_start:].dropna()
             for b in cfg["benchmarks"] if b in returns.columns}
    print(f"[{etapa}] OOS desde {oos_start.date()} "
          f"({time.time()-t0:.0f}s)", file=sys.stderr)
    return bt, tabla(bt, bench, rf, cfg, etapa)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--phase", type=int, required=True, choices=[1, 2, 3, 4, 5])
    args = ap.parse_args()
    cfg = yaml.safe_load((ROOT / "config.yaml").read_text())
    returns, rf, metas = cargar_alineado(cfg)
    print(f"Datos: corte {metas['combined']['as_of']}, índice común "
          f"{returns.index.min().date()}..{returns.index.max().date()} "
          f"({len(returns)} días), rf ^IRX serie" if isinstance(rf, pd.Series)
          else f"Datos: corte {metas['combined']['as_of']}, rf fallback",
          file=sys.stderr)

    frames = []
    if args.phase == 1:
        # combined con topes consolidados+min_weight (atribución vs
        # v1_baseline) y etf_clean con las mismas reglas, mismo OOS.
        for mode, etapa in [("combined", "fase1_combined_topes"),
                            ("etf_clean", "fase1_etf_clean")]:
            _bt, df = correr(cfg, returns, rf, mode, etapa)
            frames.append(df)
            pd.concat(frames, ignore_index=True).to_csv(
                ROOT / "reports" / f"ablation_phase{args.phase}.csv",
                index=False)
    elif args.phase == 3:
        # Rejilla PREDECLARADA en config: gamma_turnover {0,0.005,0.02},
        # gamma_l2=0.02. Elección por turnover/estabilidad, no Sharpe max.
        strats = ["perfil_moderado", "equal_weight", "hrp", "min_varianza",
                  "max_sharpe", "risk_parity", "cvxpy_g0", "cvxpy_g005",
                  "cvxpy_g02", "robusto_moderado", "mean_cvar", "nco"]
        params = {"cvxpy_g0": {"gamma_turnover": 0.0},
                  "cvxpy_g005": {"gamma_turnover": 0.005},
                  "cvxpy_g02": {"gamma_turnover": 0.02}}
        diarios = {}
        for mode in ("etf_clean", "combined"):
            etapa = f"fase3_{mode}"
            bt, df = correr(cfg, returns, rf, mode, etapa,
                            strategies=strats, strategy_params=params)
            frames.append(df)
            pd.concat(frames, ignore_index=True).to_csv(
                ROOT / "reports" / "ablation_phase3.csv", index=False)
            diarios[mode] = bt["daily"]
            # IC95 vs perfil_moderado SLSQP (baseline de perfiles)
            for cand in ["cvxpy_g0", "cvxpy_g005", "cvxpy_g02",
                         "robusto_moderado", "mean_cvar", "nco", "hrp"]:
                ci = sharpe_diff_ci(
                    {"base": bt["daily"]["perfil_moderado"],
                     "cand": bt["daily"][cand]}, rf, cfg, base="base")
                print(f"IC95 ΔSharpe {mode} {cand} vs perfil_moderado: "
                      f"dif={ci.loc['cand','sharpe_diff_vs_ew']:.3f} "
                      f"[{ci.loc['cand','ic95_lo']:.3f}, "
                      f"{ci.loc['cand','ic95_hi']:.3f}]", file=sys.stderr)
    elif args.phase == 4:
        # HMM multivariado: probs filtradas precalculadas una vez (causal,
        # refit trimestral anclado al inicio) y reusadas en ambos universos.
        # Criterio predeclared en config regime.* antes de correr.
        from src.data import load_universe as _lu
        from src.regime import filtered_regime_probs, regime_features
        prices_c, _c, context, _m = _lu(cfg, "combined")
        prices_e, _c2, _x, _m2 = _lu(cfg, "etf_clean")
        union_prices = pd.concat([prices_c, prices_e.drop(columns=[
            c for c in prices_e.columns if c in prices_c.columns])], axis=1)
        feats, dropped = regime_features(union_prices, context, cfg,
                                         panel_returns=returns)
        probs, info = filtered_regime_probs(feats, cfg)
        print(f"Features régimen: {list(feats.columns)} omitidas={dropped} "
              f"probs {probs.index.min().date()}..{probs.index.max().date()} "
              f"última={probs.iloc[-1].round(3).tolist()}", file=sys.stderr)
        strats = ["perfil_moderado", "equal_weight",
                  "perfil_moderado_regime", "perfil_moderado_voltarget",
                  "perfil_moderado_regime_voltarget"]
        for mode in ("etf_clean", "combined"):
            etapa = f"fase4_{mode}"
            bt, df = correr(cfg, returns, rf, mode, etapa,
                            strategies=strats, regime=probs)
            frames.append(df)
            pd.concat(frames, ignore_index=True).to_csv(
                ROOT / "reports" / "ablation_phase4.csv", index=False)
            for cand in strats[2:]:
                ci = sharpe_diff_ci(
                    {"base": bt["daily"]["perfil_moderado"],
                     "cand": bt["daily"][cand]}, rf, cfg, base="base")
                shy = [float(w.get("SHY", 0)) for w in bt["weights"][cand]]
                print(f"IC95 ΔSharpe {mode} {cand} vs perfil_moderado: "
                      f"dif={ci.loc['cand','sharpe_diff_vs_ew']:.3f} "
                      f"[{ci.loc['cand','ic95_lo']:.3f}, "
                      f"{ci.loc['cand','ic95_hi']:.3f}] "
                      f"SHY max={max(shy):.3f} medio={np.mean(shy):.3f}",
                      file=sys.stderr)
    elif args.phase == 5:
        # Validacion/riesgo/MC/ranking. No-trade: rejilla y criterio
        # PREDECLARADOS en config validation.* antes de correr.
        import json as _json
        from src.backtest import (breakeven_cost_bps, dsr_table,
                                  sharpe_diff_ci_stationary)
        from src.covariance import estimate_cov, estimate_mu
        from src.montecarlo import simulate
        from src.optimize import portfolio_stats, utility
        from src.ranking import ranking_ic
        from src.risk import (evt_pot_gpd, factor_attribution,
                              factor_returns, var_backtest)
        resumen = {"corte": metas["combined"]["as_of"],
                   "dsr_trials": cfg["validation"]["dsr_trials"],
                   "universos": {}}
        rf_last = float(rf.iloc[-1]) if isinstance(rf, pd.Series) else rf
        for mode in ("etf_clean", "combined"):
            tickers = universe_tickers(cfg, mode)
            bt, df = correr(cfg, returns, rf, mode, f"fase5_{mode}")
            oos_start = min(r.index.min() for r in bt["daily"].values()
                            if len(r))
            bench = {f"{b}_buy_hold": returns[b].loc[oos_start:].dropna()
                     for b in cfg["benchmarks"] if b in returns.columns}
            diarios = {**bt["daily"], **bench}
            dsr = dsr_table(diarios, rf, cfg)
            stat = sharpe_diff_ci_stationary(diarios, rf, cfg)
            be = {s_: breakeven_cost_bps(
                      bt["daily_gross"][s_], bt["traded"][s_],
                      bt["daily_gross"]["equal_weight"],
                      bt["traded"]["equal_weight"], rf, cfg)
                  for s_ in bt["daily"] if s_ != "equal_weight"}
            df = df.set_index("estrategia")
            df["dsr"] = dsr["dsr"]
            df["sr0_anual"] = dsr["sr0_anual"]
            df["breakeven_bps_vs_ew"] = pd.Series(
                {k: v["breakeven_bps_vs_ew"] for k, v in be.items()})
            df["ic95_lo_stat"] = stat["ic95_lo_stat"]
            df["ic95_hi_stat"] = stat["ic95_hi_stat"]
            df["p_valor_stat"] = stat["p_valor_stat"]
            frames.append(df.reset_index())
            # no-trade zones tau predeclared sobre moderado + 1/N
            notrade = {}
            base_row = df.loc["perfil_moderado"]
            notrade["tau_0"] = {
                "sharpe": float(base_row.sharpe), "max_dd": float(base_row.max_dd),
                "turnover_anual": float(base_row.turnover_anual),
                "pct_sin_operar": 0.0}
            for tau in cfg["validation"]["no_trade_taus_ablacion"]:
                etapa_t = f"fase5_{mode}_notrade{int(round(tau * 100))}pct"
                _bt_t, df_t = correr(
                    cfg, returns, rf, mode, etapa_t,
                    strategies=["perfil_moderado", "equal_weight"],
                    no_trade_tau=float(tau))
                frames.append(df_t[df_t.estrategia.isin(
                    ["perfil_moderado", "equal_weight"])])
                fila = df_t[df_t.estrategia == "perfil_moderado"].iloc[0]
                notrade[f"tau_{tau}"] = {
                    "sharpe": float(fila.sharpe), "cagr": float(fila.cagr),
                    "vol": float(fila.vol), "max_dd": float(fila.max_dd),
                    "turnover_anual": float(fila.turnover_anual),
                    "pct_sin_operar": float(
                        fila.pct_rebalanceos_sin_operar)}
            # riesgo: VaR backtest + EVT sobre OOS moderado
            var_bt = var_backtest(bt["daily"]["perfil_moderado"], cfg)
            evt_oos = evt_pot_gpd(bt["daily"]["perfil_moderado"], cfg)
            # foto actual (ventana 5a): factores + FHS vs metodos MC
            est = returns[tickers].iloc[-5 * 252:].dropna(how="any")
            cov = estimate_cov(est, cfg)
            mu = estimate_mu(est, cfg, rf_last, cov=cov)
            w_mod = utility(mu, cov, tickers, cfg,
                            cfg["profiles"]["moderado"])
            port_hist = est @ w_mod
            stats_mod = portfolio_stats(w_mod, mu, cov, rf_last)
            factores = factor_attribution(port_hist, factor_returns(est, cfg))
            mc = simulate(port_hist, est["SPY"],
                          stats_mod["ret_esperado_anual"],
                          stats_mod["vol_anual"], cfg,
                          spy_mu_ann=float(mu["SPY"]))
            mc12 = mc[mc.horizonte == "12_meses"]
            _ic_df, ic_res = ranking_ic(returns, tickers, cfg, rf)
            resumen["universos"][mode] = {
                "dsr": dsr.reset_index(names="estrategia").to_dict("records"),
                "stationary_vs_ew": stat.reset_index(
                    names="estrategia").to_dict("records"),
                "breakeven_vs_ew": be,
                "no_trade_moderado": notrade,
                "var_backtest_oos_moderado": var_bt.to_dict("records"),
                "evt_oos_moderado": evt_oos,
                "evt_ventana_actual_moderado": evt_pot_gpd(port_hist, cfg),
                "factores_moderado_actual": factores,
                "montecarlo_12m": mc12.to_dict("records"),
                "mc_fhs_info": mc.attrs.get("fhs"),
                "ranking_ic": ic_res,
            }
            pd.concat(frames, ignore_index=True).to_csv(
                ROOT / "reports" / "ablation_phase5.csv", index=False)
            (ROOT / "reports" / "ablation_phase5_resumen.json").write_text(
                _json.dumps(resumen, indent=1, default=float))
            print(f"[fase5 {mode}] DSR moderado="
                  f"{dsr.loc['perfil_moderado','dsr']:.3f} 1/N="
                  f"{dsr.loc['equal_weight','dsr']:.3f} IC ranking media="
                  f"{ic_res.get('ic_media', float('nan')):.3f} t="
                  f"{ic_res.get('t_stat', float('nan')):.2f}",
                  file=sys.stderr)

    else:
        combos = [("anchor8", "ledoit_wolf", "lw_anchor8"),
                  ("black_litterman", "mp_denoised", "bl_mp"),
                  ("black_litterman", "ewma_denoised", "bl_ewma_denoised")]
        diarios = {}
        for mode in ("etf_clean", "combined"):
            for mu_m, cov_m, etiqueta in combos:
                etapa = f"fase2_{mode}_{etiqueta}"
                bt, df = correr(cfg, returns, rf, mode, etapa,
                                mu_method=mu_m, cov_method=cov_m,
                                strategies=STRATEGIES_FASE2)
                frames.append(df)
                pd.concat(frames, ignore_index=True).to_csv(
                    ROOT / "reports" / f"ablation_phase{args.phase}.csv",
                    index=False)
                diarios[(mode, etiqueta)] = bt["daily"]["perfil_moderado"]
        # IC95 pareado perfil_moderado de cada combo vs baseline lw_anchor8
        for mode in ("etf_clean", "combined"):
            base = diarios[(mode, "lw_anchor8")]
            for etiqueta in ("bl_mp", "bl_ewma_denoised"):
                ci = sharpe_diff_ci(
                    {"base": base, "combo": diarios[(mode, etiqueta)]},
                    rf, cfg, base="base")
                print(f"IC95 ΔSharpe perfil_moderado {mode} {etiqueta} vs "
                      f"lw_anchor8: dif={ci.loc['combo','sharpe_diff_vs_ew']:.3f} "
                      f"[{ci.loc['combo','ic95_lo']:.3f}, "
                      f"{ci.loc['combo','ic95_hi']:.3f}]", file=sys.stderr)

    out = pd.concat(frames, ignore_index=True)
    destino = ROOT / "reports" / f"ablation_phase{args.phase}.csv"
    out.to_csv(destino, index=False)
    print(f"CSV: {destino}", file=sys.stderr)
    imprimir_md(out)


if __name__ == "__main__":
    main()
