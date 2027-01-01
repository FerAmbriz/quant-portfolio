"""Validación avanzada v3 (Fase V): purged CV, CPCV, PBO/CSCV y
nested walk-forward.

Motivación (auditoría v3 §5, §8 paso 2): la ablación v1/v2 inspeccionó
~195 configuraciones distintas sobre la MISMA trayectoria OOS; cada
adopción consume ese OOS. Estas herramientas miden el riesgo de
selección retrospectiva (data snooping) en vez de asumirlo cero:

- Purged K-fold con embargo (López de Prado): bloques de test
  contiguos; del train se purga todo lo que solapa la ventana de
  etiqueta del test (horizonte `label_horizon`) y se embarga un
  tramo posterior al test para romper dependencia serial.
- CPCV (combinatorial purged CV): N grupos, k de test por split,
  C(N,k) splits y C(N-1,k-1) caminos; mide estabilidad entre
  particiones. NO sustituye al backtest cronológico causal: los
  grupos de test no son futuros respecto a todo el train. Se
  etiqueta como diagnóstico de estabilidad, no como OOS causal.
- PBO vía CSCV (Bailey, Borwein, López de Prado & Zhu 2017): S
  bloques, todas las mitades IS/OOS; en cada combinación se elige
  la mejor estrategia IS (Sharpe) y se mira su rango relativo OOS.
  PBO = P(lambda <= 0), lambda = logit del rango relativo. PBO
  cercano a 0.5 = la selección IS no predice OOS (ruido); cercano
  a 0 = la mejor IS tiende a seguir arriba OOS.
- Nested walk-forward: selección de hiperparámetro SOLO con datos
  anteriores al fold externo; el fold externo se evalúa una vez
  con lo seleccionado. Compara contra default fijo y contra el
  oráculo (mejor ex-post por fold, inalcanzable, solo referencia).

Todo es determinista dada la semilla/config; sin look-ahead: las
funciones de splits no miran valores, y la selección nested recibe
únicamente el tramo interno (verificable por test de mutación).
"""
from __future__ import annotations

import itertools
import math

import numpy as np
import pandas as pd

TD = 252


def sharpe_anual(ret: np.ndarray, rf_diario: np.ndarray | None = None) -> float:
    """Sharpe anualizado de retornos diarios (exceso si rf_diario)."""
    r = np.asarray(ret, dtype=float)
    r = r[np.isfinite(r)]
    if rf_diario is not None:
        rf = np.asarray(rf_diario, dtype=float)[: len(r)]
        r = r - rf
    if len(r) < 2:
        return float("nan")
    sd = r.std(ddof=1)
    if sd <= 0 or not np.isfinite(sd):
        return float("nan")
    return float(r.mean() / sd * math.sqrt(TD))


def _bloques(n: int, n_bloques: int) -> list[np.ndarray]:
    """Índices 0..n-1 partidos en n_bloques contiguos casi iguales."""
    if n_bloques < 2 or n < n_bloques:
        raise ValueError(f"n={n}, n_bloques={n_bloques}: partición imposible")
    return [b for b in np.array_split(np.arange(n), n_bloques) if len(b)]


def purged_kfold_splits(n: int, n_splits: int = 5, embargo: int = 21,
                        label_horizon: int = 0) -> list[tuple[np.ndarray, np.ndarray]]:
    """Purged K-fold: test contiguo; train sin solape de etiquetas
    (purga `label_horizon` obs. antes del test, cuyas etiquetas
    mirarían dentro del test) ni embargo posterior (`embargo` obs.
    tras el test, contra dependencia serial). Devuelve
    [(train_idx, test_idx), ...] sin intersección y con hueco
    >= embargo tras cada test (salvo al final de la serie)."""
    if embargo < 0 or label_horizon < 0:
        raise ValueError("embargo/label_horizon deben ser >= 0")
    splits = []
    for test in _bloques(n, n_splits):
        lo, hi = int(test[0]), int(test[-1])
        prohibido = np.zeros(n, dtype=bool)
        prohibido[max(0, lo - label_horizon):min(n, hi + 1 + embargo)] = True
        train = np.where(~prohibido)[0]
        splits.append((train, test))
    return splits


def cpcv_splits(n: int, n_groups: int = 10, n_test_groups: int = 2,
                embargo: int = 21, label_horizon: int = 0
                ) -> list[tuple[np.ndarray, np.ndarray]]:
    """CPCV: C(n_groups, n_test_groups) splits; test = unión de los
    grupos elegidos, train = resto purgado/embargado alrededor de
    cada grupo de test. Caminos combinatorios = C(N-1, k-1)."""
    if not 1 <= n_test_groups < n_groups:
        raise ValueError("se requiere 1 <= n_test_groups < n_groups")
    grupos = _bloques(n, n_groups)
    splits = []
    for combo in itertools.combinations(range(n_groups), n_test_groups):
        prohibido = np.zeros(n, dtype=bool)
        test_parts = []
        for g in combo:
            idx = grupos[g]
            test_parts.append(idx)
            lo, hi = int(idx[0]), int(idx[-1])
            prohibido[max(0, lo - label_horizon):
                      min(n, hi + 1 + embargo)] = True
        test = np.concatenate(test_parts)
        prohibido[test] = True
        train = np.where(~prohibido)[0]
        splits.append((train, np.sort(test)))
    return splits


def cpcv_n_paths(n_groups: int, n_test_groups: int) -> int:
    """Caminos CPCV: cada grupo aparece en test en C(N-1, k-1) splits."""
    return math.comb(n_groups - 1, n_test_groups - 1)


def cscv_pbo(returns: pd.DataFrame, n_blocks: int = 16,
             rf_diario: pd.Series | None = None) -> dict:
    """PBO por CSCV (Bailey et al. 2017) sobre una matriz T×N de
    retornos diarios de estrategias/configuraciones ya evaluadas.

    S=n_blocks bloques contiguos; las C(S,S/2) mitades IS (y su
    complemento OOS). En cada combinación: mejor Sharpe IS ->
    rango relativo OOS omega = rango/(N+1) (rango 1 = peor) ->
    lambda = log(omega/(1-omega)). PBO = fracción lambda <= 0.
    También: degradación (regresión Sharpe OOS ~ IS del elegido),
    prob. de que el elegido IS pierda contra la mediana OOS y
    frecuencia de selección por estrategia.
    """
    if n_blocks % 2 or n_blocks < 4:
        raise ValueError("n_blocks debe ser par >= 4")
    df = returns.dropna()
    T, N = df.shape
    if N < 2 or T < n_blocks * 10:
        raise ValueError(f"matriz insuficiente para CSCV: {df.shape}")
    valores = df.values
    if rf_diario is not None:
        valores = valores - (rf_diario.reindex(df.index).ffill()
                             .fillna(0.0).values / TD)[:, None]
    bloques = _bloques(T, n_blocks)
    # Agregados por bloque: Sharpe de cualquier unión de bloques sale
    # de suma/suma de cuadrados/conteo (vectorizado; C(16,8)=12870
    # combinaciones sin re-recorrer la matriz).
    suma_b = np.array([valores[b].sum(axis=0) for b in bloques])
    cuad_b = np.array([(valores[b] ** 2).sum(axis=0) for b in bloques])
    n_b = np.array([len(b) for b in bloques], dtype=float)
    suma_tot, cuad_tot, n_tot = suma_b.sum(0), cuad_b.sum(0), n_b.sum()

    def sharpes_desde(suma, cuad, n):
        media = suma / n
        var = (cuad - n * media ** 2) / (n - 1)
        with np.errstate(invalid="ignore", divide="ignore"):
            return np.where(var > 0, media / np.sqrt(var) * math.sqrt(TD),
                            np.nan)

    lambdas, is_sh, oos_sh, elegidas = [], [], [], []
    for combo in itertools.combinations(range(n_blocks), n_blocks // 2):
        sel = list(combo)
        s_is = sharpes_desde(suma_b[sel].sum(0), cuad_b[sel].sum(0),
                             n_b[sel].sum())
        s_oos = sharpes_desde(suma_tot - suma_b[sel].sum(0),
                              cuad_tot - cuad_b[sel].sum(0),
                              n_tot - n_b[sel].sum())
        if not (np.isfinite(s_is).all() and np.isfinite(s_oos).all()):
            continue
        mejor = int(np.argmax(s_is))
        # rango relativo OOS: 1 = peor ... N = mejor (empates: rango medio)
        orden = np.argsort(np.argsort(s_oos)) + 1
        omega = orden[mejor] / (N + 1)
        lambdas.append(math.log(omega / (1 - omega)))
        is_sh.append(s_is[mejor])
        oos_sh.append(s_oos[mejor])
        elegidas.append(df.columns[mejor])
    if not lambdas:
        raise ValueError("CSCV sin combinaciones válidas")
    lambdas = np.array(lambdas)
    is_sh, oos_sh = np.array(is_sh), np.array(oos_sh)
    # degradación: pendiente OOS ~ IS del seleccionado
    pendiente = float(np.polyfit(is_sh, oos_sh, 1)[0]) \
        if is_sh.std() > 0 else float("nan")
    conteo = pd.Series(elegidas).value_counts(normalize=True)
    return {
        "pbo": float((lambdas <= 0).mean()),
        "n_combinaciones": int(len(lambdas)),
        "n_bloques": n_blocks, "n_estrategias": int(N), "n_dias": int(T),
        "desde": str(df.index.min().date()), "hasta": str(df.index.max().date()),
        "lambda_media": float(lambdas.mean()),
        "lambda_mediana": float(np.median(lambdas)),
        "sharpe_is_elegida_media": float(is_sh.mean()),
        "sharpe_oos_elegida_media": float(oos_sh.mean()),
        "degradacion_pendiente_oos_sobre_is": pendiente,
        "frecuencia_seleccion_is": {str(k): float(v)
                                    for k, v in conteo.items()},
        "estrategias": [str(c) for c in df.columns],
    }


def cv_stability(returns: pd.DataFrame, splits, rf_diario=None) -> dict:
    """Estabilidad entre particiones: Sharpe de test por estrategia
    en cada split (purged/CPCV). No es OOS causal (ver docstring
    del módulo): mide dispersión y frecuencia de liderazgo."""
    df = returns.dropna()
    rf = None
    if rf_diario is not None:
        rf = rf_diario.reindex(df.index).ffill().fillna(0.0).values / TD
    valores = df.values
    filas = []
    for _train, test in splits:
        filas.append([sharpe_anual(valores[test, j],
                                   None if rf is None else rf[test])
                      for j in range(df.shape[1])])
    M = np.array(filas)
    lider = np.nanargmax(M, axis=1)
    por_estrategia = {}
    for j, nombre in enumerate(df.columns):
        col = M[:, j]
        por_estrategia[str(nombre)] = {
            "sharpe_test_media": float(np.nanmean(col)),
            "sharpe_test_mediana": float(np.nanmedian(col)),
            "sharpe_test_std_entre_splits": float(np.nanstd(col, ddof=1)),
            "sharpe_test_p10": float(np.nanpercentile(col, 10)),
            "sharpe_test_p90": float(np.nanpercentile(col, 90)),
            "pct_splits_lider": float((lider == j).mean()),
            "pct_splits_sharpe_positivo": float((col > 0).mean()),
        }
    return {"n_splits": int(len(splits)), "por_estrategia": por_estrategia}


def nested_walk_forward(series_por_config: dict[str, pd.Series],
                        rf_diario: pd.Series | None = None,
                        min_inner_years: int = 3,
                        criterio: str = "sharpe") -> dict:
    """Nested WF sobre series diarias ya causales por configuración
    (p. ej. perfil_moderado con tau en una rejilla; cada serie es
    walk-forward causal, la selección es lo que se anida).

    Folds externos = años calendario con al menos `min_inner_years`
    de historia previa. Para el año Y la configuración se elige
    SOLO con datos < Y (Sharpe interno expanding); el retorno
    externo es el de la elegida en Y. Comparaciones: default fijo
    (la config marcada en `series_por_config` con clave que el
    llamador pasa aparte vía `default`) — aquí se reportan todas
    las fijas, el nested y el oráculo ex-post por año (inalcanzable).
    """
    if criterio != "sharpe":
        raise ValueError(f"criterio no soportado: {criterio}")
    df = pd.DataFrame(series_por_config).dropna()
    rf = None
    if rf_diario is not None:
        rf = rf_diario.reindex(df.index).ffill().fillna(0.0) / TD
    anos = sorted(df.index.year.unique())
    folds, ret_nested, ret_oraculo = [], [], []
    for ano in anos:
        inner = df[df.index.year < ano]
        outer = df[df.index.year == ano]
        if len(inner) < min_inner_years * TD or len(outer) < 100:
            continue
        rf_in = None if rf is None else rf.loc[inner.index].values
        scores = {c: sharpe_anual(inner[c].values, rf_in)
                  for c in df.columns}
        elegida = max(scores, key=lambda c: scores[c])
        rf_out = None if rf is None else rf.loc[outer.index].values
        outer_scores = {c: sharpe_anual(outer[c].values, rf_out)
                        for c in df.columns}
        oraculo = max(outer_scores, key=lambda c: outer_scores[c])
        folds.append({
            "ano_externo": int(ano), "elegida_inner": str(elegida),
            "sharpe_inner_elegida": float(scores[elegida]),
            "sharpe_externo_elegida": float(outer_scores[elegida]),
            "oraculo_expost": str(oraculo),
            "sharpe_externo_oraculo": float(outer_scores[oraculo]),
            "sharpe_externo_por_config": {str(k): float(v)
                                          for k, v in outer_scores.items()},
            "n_dias_inner": int(len(inner)), "n_dias_externo": int(len(outer)),
        })
        ret_nested.append(outer[elegida])
        ret_oraculo.append(outer[oraculo])
    if not folds:
        raise ValueError("sin folds externos: historia insuficiente")
    idx = pd.concat(ret_nested).index
    rf_ext = None if rf is None else rf.loc[idx].values

    def resumen(serie: pd.Series) -> dict:
        r = serie.values
        eq = np.cumprod(1 + r)
        dd = float((eq / np.maximum.accumulate(eq) - 1).min())
        return {"sharpe": sharpe_anual(r, rf_ext),
                "cagr": float(eq[-1] ** (TD / len(r)) - 1),
                "vol": float(r.std(ddof=1) * math.sqrt(TD)),
                "max_drawdown": dd, "n_dias": int(len(r)),
                "desde": str(idx.min().date()), "hasta": str(idx.max().date())}

    nested = pd.concat(ret_nested)
    return {
        "folds": folds,
        "nested": resumen(nested),
        "oraculo_expost_inalcanzable": resumen(pd.concat(ret_oraculo)),
        "fijas": {str(c): resumen(df.loc[idx, c]) for c in df.columns},
        "frecuencia_seleccion": pd.Series(
            [f["elegida_inner"] for f in folds]).value_counts(
                normalize=True).to_dict(),
    }
