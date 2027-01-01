#!/usr/bin/env python3
"""Verifica pesos del reporte mas reciente (ambos universos si existen):
suma 1, no negativos, topes por activo/sector/clase y sin polvo (<1%)
en perfiles y motores. Exentos documentados: HRP (min_weight exento,
fase 3: el polvo es diversificacion) y overlay vol-target (escala pesos
y suma el resto a SHY: puede crear polvo y superar el tope de SHY en
estres). Uso: .venv/bin/python scripts/check_weights.py [dir_reporte]
"""
from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import pandas as pd
import yaml

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from src.data import etf_tickers  # noqa: E402
from src.optimize import cap_groups  # noqa: E402

EXENTOS_POLVO = {"hrp"}
EXENTOS_OVERLAY = {"perfil_moderado_voltarget",
                   "perfil_moderado_regime_voltarget"}


def revisar(out: Path, cfg: dict) -> list[str]:
    w = pd.read_csv(out / "weights.csv", index_col=0)
    tickers = list(w.index)
    etfs = etf_tickers(cfg)
    cons = cfg["constraints"]
    caps = np.array([cons["max_weight_etf"] if t in etfs
                     else cons["max_weight_stock"] for t in tickers])
    min_w = float(cons.get("min_weight", 0.01))
    problemas = []
    print(f"== {out} ({len(tickers)} activos, {len(w.columns)} carteras)")
    for col in w.columns:
        v = w[col].values.astype(float)
        polvo = int(((v > 1e-12) & (v < min_w - 1e-9)).sum())
        viol_activo = [tickers[i] for i in range(len(v))
                       if v[i] > caps[i] + 1e-6]
        viol_grupo = [f"{nombre}={v[idx].sum():.3f}>{cap}"
                      for nombre, idx, cap in cap_groups(tickers, cfg)
                      if len(idx) < len(tickers)
                      and v[idx].sum() > cap + 1e-6]
        exento = col in EXENTOS_POLVO or col in EXENTOS_OVERLAY
        estado = "OK"
        if abs(v.sum() - 1) > 1e-6 or (v < -1e-9).any():
            estado = "FALLA suma/negativos"
            problemas.append(f"{out.name}/{col}: suma={v.sum():.8f}")
        if polvo and not exento:
            estado = "FALLA polvo"
            problemas.append(f"{out.name}/{col}: {polvo} posiciones <1%")
        if (viol_activo or viol_grupo) and col not in EXENTOS_OVERLAY:
            estado = "FALLA topes"
            problemas.append(f"{out.name}/{col}: activo={viol_activo} "
                             f"grupo={viol_grupo}")
        print(f"  {col:38s} suma={v.sum():.6f} max={v.max():.3f} "
              f"pos>1%={int((v > 0.01).sum()):2d} polvo={polvo} "
              f"topes_viol={len(viol_activo) + len(viol_grupo)} {estado}"
              + (" (exento documentado)" if exento and (polvo or viol_activo or viol_grupo) else ""))
    return problemas


def main() -> int:
    cfg = yaml.safe_load((ROOT / "config.yaml").read_text())
    if len(sys.argv) > 1:
        dirs = [Path(sys.argv[1])]
    else:
        rep = sorted((ROOT / "reports").glob("*/report.md"))[-1].parent
        dirs = [rep] + ([rep / "etf_clean"]
                        if (rep / "etf_clean" / "weights.csv").exists()
                        else [])
    problemas: list[str] = []
    for d in dirs:
        problemas += revisar(d, cfg)
    if problemas:
        print("CHECK WEIGHTS FALLA:")
        for p in problemas:
            print(" -", p)
        return 1
    print("CHECK WEIGHTS OK — suma 1, sin polvo en perfiles/motores, "
          "topes respetados (exentos documentados aparte)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
