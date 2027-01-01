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




def test_contraste_activos_sintetico():
    from src.asset_level import contraste_activos
    idx = pd.bdate_range("2020-01-01", periods=300)
    # AAA alterna +2%/-1% diario; BBB plano. Antes de la ventana AAA
    # cae -50% diario: no debe contaminar (solo entra el retorno del
    # primer dia de ventana, calculado contra el cierre previo).
    r_aaa = np.where(np.arange(300) % 2 == 0, 0.02, -0.01)
    r_aaa[:100] = -0.5
    precios = pd.DataFrame({
        "AAA": 100 * np.cumprod(1 + r_aaa),
        "BBB": np.full(300, 50.0),
    }, index=idx)
    ventana = idx[100:]
    fichas = {"AAA": {
        "identidad": {"nombre": "Sintetico A", "tipo": "accion",
                      "clase_activo": "equity", "sector": None},
        "posicion": {"peso_moderado": 0.07},
        "riesgo": {"contrib_riesgo_moderado": 0.11},
        "contrafactual": {
            "base_moderado": {"sharpe_esperado": 0.80, "vol_anual": 0.10},
            "reoptimizado_sin_activo": {"sharpe_esperado": 0.75,
                                        "vol_anual": 0.09}}}}
    refs = {"moderado": {"etiqueta": "Perfil moderado (modelo)",
                         "sharpe": 0.8}}
    out = contraste_activos(precios, ventana, 0.0, fichas=fichas,
                            referencias=refs, universo="combined")
    por = {a["ticker"]: a for a in out["activos"]}
    a = por["AAA"]
    r_win = pd.Series(r_aaa[100:], index=ventana)
    # respuesta conocida: CAGR/vol/CVaR desde la serie de la ventana
    assert a["n_obs"] == 200 and a["cobertura_ventana"] == 1.0
    assert abs(a["cagr"] - ((1 + r_win).prod() ** (252 / 200) - 1)) < 1e-9
    assert abs(a["vol"] - r_win.std() * np.sqrt(252)) < 1e-9
    assert abs(a["cvar95_hist_1d"] - 0.01) < 1e-9  # cola = dias -1%
    assert a["max_drawdown"] < 0 and a["turnover_anual"] == 0.0
    assert a["peso_moderado"] == 0.07
    assert a["contrib_riesgo_moderado"] == 0.11
    assert abs(a["delta_sharpe_reopt_sin_activo_insample"] + 0.05) < 1e-12
    assert abs(a["delta_vol_reopt_sin_activo_insample"] + 0.01) < 1e-12
    # BBB plano: sin varianza -> Sharpe no definido (None), CAGR 0
    b = por["BBB"]
    assert b["sharpe"] is None and abs(b["cagr"]) < 1e-12
    assert b["peso_moderado"] is None  # sin ficha: no inventado
    assert out["referencias"] == refs
    assert out["ventana"]["desde"] == str(ventana.min().date())
    assert any("supervivencia" in c for c in out["caveats"])
    out_etf = contraste_activos(precios, ventana, 0.02,
                                universo="etf_clean")
    assert any("retrospectivamente" in c for c in out_etf["caveats"])
    assert "escalar" in out_etf["rf_descripcion"]


def test_contraste_assets_json_consistencia_manual():
    f = ROOT / "frontend" / "data" / "assets.json"
    if not f.exists():
        return
    a = json.loads(f.read_text())
    bloque = (a.get("universos") or {}).get("combined") or {}
    contraste = bloque.get("contraste")
    if not contraste:
        print("contraste omitido: assets.json sin bloque (exportador "
              "anterior); se verifica tras exportar")
        return
    rep = sorted((ROOT / "reports").glob("*/oos_daily_returns.csv"))[-1]
    if a.get("meta", {}).get("as_of") != rep.parent.name:
        print("contraste omitido: corte assets",
              a.get("meta", {}).get("as_of"), "vs reportes",
              rep.parent.name)
        return
    precios_f = ROOT / "data" / "clean" / "adjclose.csv"
    if not precios_f.exists():
        # CI sin data/clean (gitignored): la consistencia dashboard=Python
        # se verifica donde el exportador corrio con datos; aqui degrada.
        print("contraste omitido: sin data/clean/adjclose.csv en este "
              "entorno (CI); verificado localmente tras exportar")
        return
    from src.stats_eda import perf_metrics
    prices = pd.read_csv(precios_f, index_col=0, parse_dates=True)
    oos = pd.read_csv(rep, index_col=0, parse_dates=True)
    ctx_f = ROOT / "data" / "clean" / "context.csv"
    rf = 0.04
    if ctx_f.exists():
        ctx = pd.read_csv(ctx_f, index_col=0, parse_dates=True)
        if "^IRX" in ctx and ctx["^IRX"].notna().any():
            rf = (ctx["^IRX"] / 100).dropna()
    rets = prices.pct_change().reindex(oos.index)
    por = {x["ticker"]: x for x in contraste["activos"]}
    for t in ("KO", "SPY", "NVDA"):
        if t not in por or t not in rets.columns:
            continue
        r = rets[t].dropna()
        m = perf_metrics(r, rf)
        q05 = r.quantile(0.05)
        assert abs(por[t]["sharpe"] - m["sharpe"]) < 2e-6, t
        assert abs(por[t]["cagr"] - m["cagr"]) < 2e-6, t
        assert abs(por[t]["vol"] - m["vol"]) < 2e-6, t
        assert abs(por[t]["max_drawdown"] - m["max_drawdown"]) < 2e-6, t
        assert abs(por[t]["cvar95_hist_1d"]
                   - (-r[r <= q05].mean())) < 2e-6, t
    # la fila SPY (activo) y la referencia SPY buy&hold son el mismo
    # calculo sobre la misma ventana: deben coincidir
    ref_spy = (contraste.get("referencias") or {}).get("spy")
    if ref_spy and "SPY" in por:
        assert abs(por["SPY"]["sharpe"] - ref_spy["sharpe"]) < 2e-6
    assert contraste["ventana"]["desde"] == str(oos.index.min().date())
    assert contraste["ventana"]["hasta"] == str(oos.index.max().date())


if __name__ == "__main__":
    for nombre, fn in sorted(globals().items()):
        if nombre.startswith("test_"):
            fn()
            print("OK", nombre)
    print("unit_asset_level: todo verde")
