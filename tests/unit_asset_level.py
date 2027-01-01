"""Tests Asset-Level Research (v3 fases C-G): descomposición mu,
factores proxy con inferencia, rolling causal, contrafactual LOO y
consistencia assets.json vs CSV del pipeline. Sin red."""
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import yaml

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from src.asset_level import (counterfactual_loo, factor_proxy_regression,
                             momentum_k_1, mu_decomposition, rolling_monthly)
from src.covariance import estimate_cov, estimate_mu

CFG = yaml.safe_load((ROOT / "config.yaml").read_text())


def _panel(n=800, seed=7):
    rng = np.random.default_rng(seed)
    idx = pd.bdate_range("2023-01-02", periods=n)
    base = rng.normal(0.0004, 0.01, n)
    cols = {}
    for i, t in enumerate(["SPY", "KO", "SHY", "GLD"]):
        cols[t] = base * (1 - 0.2 * i) + rng.normal(0, 0.006, n)
    prices = 100 * np.exp(pd.DataFrame(cols, index=idx).cumsum())
    return prices, prices.pct_change().dropna()


def test_momentum_k1():
    _, r = _panel()
    for k in (3, 6, 12):
        m = momentum_k_1(r, k)
        esperado = (1 + r.iloc[-k * 21:-21]).prod() - 1
        assert np.allclose(m.values, esperado.values), k


def test_descomposicion_mu_aditiva_y_consistente():
    _, r = _panel()
    cov = estimate_cov(r, CFG)
    desc = mu_decomposition(r, CFG, 0.04, cov)
    t = desc["tabla"]
    suma = t["componente_media"] + t["componente_ancla"] + t["tilt_momentum"]
    assert np.allclose(suma, t["mu_pre_clip"])
    assert np.allclose(t["mu_esperado"],
                       estimate_mu(r, CFG, 0.04, cov=cov))
    assert t["bl_pi"].notna().all() and t["prior_clase"].notna().all()


def test_factor_proxy_inferencia():
    rng = np.random.default_rng(3)
    idx = pd.bdate_range("2022-01-03", periods=600)
    f = pd.DataFrame({"mercado_equity": rng.normal(0, 0.01, 600),
                      "duracion_bonos": rng.normal(0, 0.004, 600)}, index=idx)
    y = pd.Series(0.0002 + 1.5 * f["mercado_equity"]
                  - 0.5 * f["duracion_bonos"]
                  + rng.normal(0, 0.003, 600), index=idx)
    filas = factor_proxy_regression(y, f)
    por = {x["factor"]: x for x in filas}
    assert abs(por["mercado_equity"]["coef"] - 1.5) < 0.1
    assert por["mercado_equity"]["ic95_lo"] < 1.5 < \
        por["mercado_equity"]["ic95_hi"]
    assert por["mercado_equity"]["p_valor"] < 0.001
    assert por["alfa_proxy"]["r2"] > 0.8


def test_rolling_causal_truncamiento():
    prices, r = _panel(900)
    vol = pd.DataFrame(1e6, index=prices.index, columns=prices.columns)
    completo = rolling_monthly(prices, r, vol, CFG)
    corte = prices.index[700]
    truncado = rolling_monthly(prices.loc[:corte], r.loc[:corte],
                               vol.loc[:corte], CFG)
    # los puntos <= corte no cambian al truncar el futuro
    # la ventana "ultimos N anos" se ancla al corte, asi que el inicio
    # difiere; lo causal es que el valor de cada fecha comun no cambie
    comunes = [f for f in truncado["fechas"] if f in completo["fechas"]]
    assert comunes
    for t in prices.columns:
        for serie in ("vol_anual", "beta_spy", "drawdown"):
            for f in comunes:
                a = truncado["series"][t][serie][
                    truncado["fechas"].index(f)]
                b = completo["series"][t][serie][
                    completo["fechas"].index(f)]
                assert a == b, (t, serie, f)


def test_contrafactual_loo():
    _, r = _panel()
    cov = estimate_cov(r, CFG)
    mu = estimate_mu(r, CFG, 0.04, cov=cov)
    from src.optimize import utility
    w = utility(mu, cov, list(r.columns), CFG, 8.0)
    contra = counterfactual_loo(mu, cov, r, w, CFG, 0.04)
    for t, c in contra.items():
        assert "sharpe_esperado" in c["eliminacion_directa"]
        assert "sharpe_esperado" in c["reoptimizado_sin_activo"] or \
            "error" in c["reoptimizado_sin_activo"]
        assert c["eliminacion_directa"]["turnover_cambio_una_via"] >= 0
    # retirar un activo con peso 0 no cambia la eliminación directa
    cero = [t for t, wi in zip(r.columns, w) if wi == 0]
    if cero:
        c = contra[cero[0]]
        assert abs(c["eliminacion_directa"]["sharpe_esperado"]
                   - c["base_moderado"]["sharpe_esperado"]) < 1e-9


def test_assets_json_consistencia_con_csv():
    f = ROOT / "frontend" / "data" / "assets.json"
    if not f.exists():
        return  # exportador aún no corrido en este entorno
    a = json.loads(f.read_text())
    rep = sorted((ROOT / "reports").glob("*/allocation_moderado.csv"))[-1]
    # En Actions el smoke corre tras el pipeline y antes del exportador:
    # si assets.json es de un corte anterior, la consistencia se verifica
    # tras exportar (CI), no contra reportes de otro corte.
    if a.get("meta", {}).get("as_of") != rep.parent.name:
        print("consistencia assets omitida: corte assets",
              a.get("meta", {}).get("as_of"), "vs reportes", rep.parent.name)
        return
    alloc = pd.read_csv(rep, index_col=0)
    fichas = a["universos"]["combined"]["activos"]
    for t in alloc.index:
        if t not in fichas:
            continue
        assert abs(fichas[t]["posicion"]["peso_moderado"]
                   - alloc.loc[t, "peso"]) < 2e-6, t
        assert abs(fichas[t]["retorno_esperado"]
                   ["descomposicion_anchor8"]["mu_esperado_activo"]
                   - alloc.loc[t, "ret_esperado"]) < 2e-6, t
    # nada inventado: market cap/industria siempre no disponibles
    for b in a["universos"].values():
        if not b:
            continue
        for ficha in b["activos"].values():
            assert ficha["identidad"]["market_cap"] is None
            assert ficha["identidad"]["industria"] is None


def test_pipeline_no_lee_notas_humanas():
    """Separación humano/cuantitativo: ningún módulo de cálculo lee
    human/notes.json ni localStorage."""
    for carpeta in ("src", "scripts"):
        for f in (ROOT / carpeta).glob("*.py"):
            if f.name == "export_frontend_data.py":
                continue  # solo declara la ruta en el esquema
            texto = f.read_text()
            assert "human/notes" not in texto, f
            assert "localStorage" not in texto, f


if __name__ == "__main__":
    for nombre, fn in sorted(globals().items()):
        if nombre.startswith("test_"):
            fn()
            print("OK", nombre)
    print("unit_asset_level: todo verde")
