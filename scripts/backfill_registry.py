#!/usr/bin/env python3
"""Backfill histórico del registro de experimentos (Fase 0 v3).

Fuentes (todas marcadas fuente=historical):
- Ablación v2: 153 filas (11 v1_baseline de reports/ablation_v2.md +
  142 de reports/ablation_phase{1..5}.csv; incluye rejillas gamma
  fase 3 y tau fase 5).
- Sleeves/ventanas de la corrida semanal corte 2026-12-31:
  combinado/solo_etfs/solo_acciones/etf_clean x rolling/expanding
  (reports/2026-12-31/backtest_*.csv y etf_clean/).
- PR B CAPM: reports/2026-12-30/comparacion_mu.csv (48 filas: 24 CAPM
  nuevas + 24 ancla baseline) buscado en ~/workspace/quant-work y
  ~/workspace/quant-stages; si no existe, una entrada agregada de 24
  ensayos citando la auditoría, marcada summary.

Deduplicación: descriptor canónico (ver src/registry.py). La misma
configuración re-evaluada como baseline en otra fase/corte no cuenta
dos veces; benchmarks buy&hold con Sharpe idéntico cuentan una vez.
Idempotente por id (append-only): re-correr no duplica.
Uso: .venv/bin/python scripts/backfill_registry.py
"""
from __future__ import annotations

import sys
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from src.registry import append_entries, make_entry, registry_summary, load_registry  # noqa: E402

SEED = 20261229
BENCH = ("SPY_buy_hold", "QQQ_buy_hold")
DESCARTADAS = ("cvxpy_g", "robusto", "mean_cvar", "nco", "_regime",
               "_voltarget")


def _f(x):
    try:
        v = float(x)
        return None if pd.isna(v) else v
    except (TypeError, ValueError):
        return None


def descriptor(universo, ventana, estrategia, variante, tau=0.0,
               hrp_exento=None, sharpe=None):
    if estrategia in BENCH:
        # misma serie OOS <=> mismo Sharpe exacto: cuenta una vez
        return {"benchmark": estrategia,
                "sharpe_oos": round(float(sharpe), 6) if sharpe is not None else None}
    d = {"universo": universo, "ventana": ventana,
         "estrategia": estrategia, "variante": variante,
         "no_trade_tau": tau}
    if estrategia == "hrp" and hrp_exento is not None:
        d["hrp_min_weight_exempt"] = bool(hrp_exento)
    return d


def entradas_ablacion():
    out = []
    # v1_baseline: tabla en ablation_v2.md (combined, sin topes consolidados)
    for linea in (ROOT / "reports/ablation_v2.md").read_text().splitlines():
        if linea.startswith("| v1_baseline |"):
            c = [x.strip() for x in linea.strip().strip("|").split("|")]
            sharpe = float(c[2])
            out.append(make_entry(
                fecha="2026-12-30", fuente="historical", origen="ablacion_v2",
                etapa="v1_baseline", estrategia=c[1], universo="combined",
                ventana="rolling",
                descriptor=descriptor("combined", "rolling", c[1],
                                      "v1_sin_topes_consolidados",
                                      sharpe=sharpe),
                metricas={"sharpe": sharpe,
                          "turnover_anual_una_via": _f(c[7])},
                semilla=SEED, nota="v1_baseline ablation_v2.md; turnover "
                                   "una vía (corrección Fase 0)"))
    for fase in range(1, 6):
        df = pd.read_csv(ROOT / f"reports/ablation_phase{fase}.csv")
        for _, r in df.iterrows():
            etapa, est = str(r.etapa), str(r.estrategia)
            universo = "etf_clean" if "etf_clean" in etapa else "combined"
            tau = 0.02 if "notrade2pct" in etapa else \
                0.05 if "notrade5pct" in etapa else 0.0
            if "bl_mp" in etapa:
                variante = "mu=black_litterman,cov=mp_denoised,topes"
            elif "bl_ewma" in etapa:
                variante = "mu=black_litterman,cov=ewma_denoised,topes"
            else:
                variante = "mu=anchor8,cov=ledoit_wolf,topes"
            if est == "equal_weight":
                variante = "equal_weight,topes"  # mu/Sigma no lo afectan
            hiper = {}
            if est.startswith("cvxpy_g"):
                hiper["gamma_turnover"] = {"cvxpy_g0": 0.0,
                                           "cvxpy_g005": 0.005,
                                           "cvxpy_g02": 0.02}[est]
            if tau:
                hiper["no_trade_tau"] = tau
            estado = "discarded" if (
                "bl_" in etapa and est not in BENCH + ("equal_weight",)
                or any(est.startswith(p) or p in est
                       for p in DESCARTADAS)) else "success"
            out.append(make_entry(
                fecha="2026-12-31", fuente="historical", origen="ablacion_v2",
                etapa=etapa, estrategia=est, universo=universo,
                ventana="rolling",
                descriptor=descriptor(universo, "rolling", est, variante,
                                      tau=tau, hrp_exento=fase >= 3,
                                      sharpe=r.sharpe),
                metricas={"sharpe": _f(r.sharpe), "cagr": _f(r.cagr),
                          "vol": _f(r.vol), "max_dd": _f(r.max_dd),
                          "turnover_anual_una_via": _f(r.turnover_anual)},
                hiperparams=hiper, semilla=SEED, estado=estado,
                nota=f"ablation_phase{fase}.csv"))
    return out


def entradas_sleeves():
    base = ROOT / "reports/2026-12-31"
    fuentes = [
        ("combined", "rolling", base / "backtest_combinado_rolling.csv"),
        ("combined", "expanding", base / "backtest_combinado_expanding.csv"),
        ("solo_etfs", "rolling", base / "backtest_solo_etfs_rolling.csv"),
        ("solo_etfs", "expanding", base / "backtest_solo_etfs_expanding.csv"),
        ("solo_acciones", "rolling", base / "backtest_solo_acciones_rolling.csv"),
        ("solo_acciones", "expanding", base / "backtest_solo_acciones_expanding.csv"),
        ("etf_clean", "rolling", base / "etf_clean/backtest_etf_clean_rolling.csv"),
        ("etf_clean", "expanding", base / "etf_clean/backtest_etf_clean_expanding.csv"),
    ]
    out = []
    for universo, ventana, f in fuentes:
        if not f.exists():
            print(f"AVISO: falta {f}, sleeve omitido del backfill")
            continue
        df = pd.read_csv(f, index_col=0)
        for est, r in df.iterrows():
            variante = "equal_weight,topes" if est == "equal_weight" else \
                "mu=anchor8,cov=ledoit_wolf,topes"
            out.append(make_entry(
                fecha="2026-12-31", fuente="historical",
                origen="sleeves_ventanas_semanal", etapa=f"{universo}_{ventana}",
                estrategia=str(est), universo=universo, ventana=ventana,
                descriptor=descriptor(universo, ventana, str(est), variante,
                                      tau=0.05, hrp_exento=True,
                                      sharpe=r.sharpe),
                metricas={"sharpe": _f(r.sharpe), "cagr": _f(r.cagr),
                          "vol": _f(r.vol), "max_dd": _f(r.max_drawdown),
                          "turnover_anual_una_via": _f(
                              r.get("turnover_anual"))},
                hiperparams={"no_trade_tau": 0.05}, semilla=SEED,
                nota=f"{f.relative_to(ROOT)} corte 2026-12-31"))
    return out


def entradas_prb():
    candidatos = [Path.home() / "workspace/quant-work/reports/2026-12-30/comparacion_mu.csv",
                  Path.home() / "workspace/quant-stages/comparacion_mu.csv",
                  ROOT / "reports/2026-12-30/comparacion_mu.csv"]
    f = next((c for c in candidatos if c.exists()), None)
    if f is None:
        # Agregado honesto: 24 celdas CAPM citadas por la auditoría v3,
        # sin métricas por celda (no cuentan para V, sí para N vía 24
        # descriptores distintos marcados summary).
        out = []
        for i in range(24):
            out.append(make_entry(
                fecha="2026-12-30", fuente="historical", origen="pr_b_capm",
                etapa="summary", estrategia=f"capm_celda_{i+1}",
                universo="summary", ventana="summary",
                descriptor={"pr_b_capm_celda": i + 1},
                estado="discarded", semilla=SEED,
                nota="summary: comparacion_mu.csv no encontrado; 24 celdas "
                     "según auditoría v3 §2 (IC incluye 0 en 24/24)"))
        return out
    df = pd.read_csv(f)
    mapa = {"combinado": "combined", "solo_etfs": "solo_etfs",
            "solo_acciones": "solo_acciones"}
    out = []
    for _, r in df.iterrows():
        universo = mapa.get(str(r.universo), str(r.universo))
        variante = "mu=capm,cov=ledoit_wolf,topes" if r.metodo == "capm" \
            else "mu=anchor8,cov=ledoit_wolf,topes"
        out.append(make_entry(
            fecha="2026-12-30", fuente="historical", origen="pr_b_capm",
            etapa=f"comparacion_mu_{r.metodo}", estrategia=str(r.estrategia),
            universo=universo, ventana=str(r.ventana),
            descriptor=descriptor(universo, str(r.ventana),
                                  str(r.estrategia), variante, tau=0.0),
            metricas={"sharpe": _f(r.sharpe), "cagr": _f(r.cagr),
                      "vol": _f(r.vol), "max_dd": _f(r.max_drawdown)},
            semilla=SEED,
            estado="discarded" if r.metodo == "capm" else "success",
            nota=f"comparacion_mu.csv ({f}); filas ancla = baseline, "
                 "deduplican contra ablación cuando la config coincide"))
    return out


def main():
    entradas = entradas_ablacion() + entradas_sleeves() + entradas_prb()
    res = append_entries(entradas)
    resumen = registry_summary(load_registry())
    print(f"backfill: {res}")
    for k, v in resumen.items():
        print(f"  {k}: {v}")


if __name__ == "__main__":
    main()
