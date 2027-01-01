"""Tests unitarios/numericos Fase V: purged CV, CPCV, PBO/CSCV, nested WF.
Casos sinteticos con respuesta conocida; correr: python tests/unit_validacion.py
"""
import math
import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from src.validation import (cpcv_n_paths, cpcv_splits, cscv_pbo,  # noqa: E402
                            nested_walk_forward, purged_kfold_splits)

rng = np.random.default_rng(20261229)

# 1) Purged K-fold: sin solape, embargo tras test, purga antes
for train, test in purged_kfold_splits(1000, 5, embargo=21, label_horizon=5):
    assert not set(train) & set(test)
    lo, hi = test.min(), test.max()
    assert not any(lo - 5 <= i < lo for i in train), "purga etiqueta"
    assert not any(hi < i <= hi + 21 for i in train), "embargo"
print("OK purged kfold: sin solape, purga y embargo verificados")

# 2) CPCV: conteo combinatorio de splits y caminos
splits = cpcv_splits(1000, n_groups=10, n_test_groups=2, embargo=21)
assert len(splits) == math.comb(10, 2) == 45
assert cpcv_n_paths(10, 2) == math.comb(9, 1) == 9
for train, test in splits:
    assert not set(train) & set(test)
# cada observacion cae en test exactamente C(N-1,k-1) veces (por grupo)
conteo = np.zeros(1000, dtype=int)
for _tr, te in splits:
    conteo[te] += 1
assert set(np.unique(conteo)) == {9}, np.unique(conteo)
print("OK CPCV: 45 splits, 9 caminos, cobertura exacta")

# 3) PBO con ruido puro: en UNA realizacion el PBO varia mucho
# (sd ~0.23 entre semillas: una estrategia afortunada persiste entre
# mitades). La respuesta conocida es el PROMEDIO sobre realizaciones:
# con N=9, rango uniforme -> P(lambda<=0)=5/9=0.556 por discretitud.
pbos = []
for seed in range(40):
    r = np.random.default_rng(seed)
    ruido_s = pd.DataFrame(r.normal(0, 0.01, (2520, 9)),
                           index=pd.bdate_range("2016-01-04", periods=2520))
    pbos.append(cscv_pbo(ruido_s, n_blocks=8)["pbo"])
print(f"   PBO ruido puro medio (40 semillas) = {np.mean(pbos):.3f}")
assert 0.45 < np.mean(pbos) < 0.68, np.mean(pbos)

# 4) PBO con estrategia dominante real: PBO bajo; ganador rotativo: alto
T, N = 2520, 20
ruido = pd.DataFrame(rng.normal(0, 0.01, (T, N)),
                     columns=[f"n{i}" for i in range(N)],
                     index=pd.bdate_range("2016-01-04", periods=T))
dom = ruido.copy()
dom["n0"] = rng.normal(0.0012, 0.01, T)  # Sharpe ~1.9 real
res2 = cscv_pbo(dom, n_blocks=16)
print(f"   PBO con dominante = {res2['pbo']:.3f}, "
      f"seleccion n0 = {res2['frecuencia_seleccion_is'].get('n0', 0):.2f}")
assert res2["pbo"] < 0.10
assert res2["frecuencia_seleccion_is"]["n0"] > 0.9
rot = pd.DataFrame(rng.normal(0, 0.01, (2560, 16)),
                   index=pd.bdate_range("2016-01-04", periods=2560))
for j in range(16):
    rot.iloc[j * 160:(j + 1) * 160, j] += 0.004
res3 = cscv_pbo(rot, n_blocks=16)
print(f"   PBO ganador rotativo = {res3['pbo']:.3f}")
assert res3["pbo"] > 0.65
print("OK CSCV/PBO: ruido ~0.56 medio, dominante ~0, rotativo alto")

# 5) Nested WF: la seleccion inner no ve el fold externo.
# Config A gana 2016-2020, B gana 2021-2026. Con min_inner=3 el primer
# fold externo (2019) debe elegir A; mutar el futuro no cambia elecciones
# de folds cuyo inner no incluye lo mutado.
idx = pd.bdate_range("2016-01-04", "2026-12-31")
a = pd.Series(rng.normal(0.0008, 0.008, len(idx)), index=idx)
b = pd.Series(rng.normal(-0.0002, 0.008, len(idx)), index=idx)
tarde = idx.year >= 2021
a[tarde] = rng.normal(-0.0002, 0.008, tarde.sum())
b[tarde] = rng.normal(0.0008, 0.008, tarde.sum())
series = {"tau_0": a, "tau_5": b}
out = nested_walk_forward(series, min_inner_years=3)
assert out["folds"][0]["elegida_inner"] == "tau_0", out["folds"][0]
# mutacion futura: invertir B desde 2024; elecciones <=2024 intactas
b_mut = b.copy()
b_mut[idx.year >= 2024] = rng.normal(-0.005, 0.008, (idx.year >= 2024).sum())
out_mut = nested_walk_forward({"tau_0": a, "tau_5": b_mut}, min_inner_years=3)
for f1, f2 in zip(out["folds"], out_mut["folds"]):
    if f1["ano_externo"] <= 2024:
        assert f1["elegida_inner"] == f2["elegida_inner"], (f1, f2)
        assert abs(f1["sharpe_inner_elegida"]
                   - f2["sharpe_inner_elegida"]) < 1e-12
# oraculo >= nested en Sharpe externo agregado no garantizado por fold,
# pero el oraculo elige el mejor de cada ano: su Sharpe por fold domina
for f in out["folds"]:
    assert f["sharpe_externo_oraculo"] >= f["sharpe_externo_elegida"] - 1e-12
print("OK nested WF: seleccion causal, mutacion futura no altera inner")

print("unit_validacion: TODOS OK")
