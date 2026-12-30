"""Gráficas adicionales para el dashboard, desde salidas reales de la corrida 2026-12-28."""
import json
from pathlib import Path
import numpy as np
import pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from scipy import stats

ROOT = Path(__file__).parent
REP = ROOT / "reports" / "2026-12-28"
CH = REP / "charts"
CH.mkdir(exist_ok=True)
plt.rcParams.update({"figure.dpi": 150, "font.size": 9, "axes.grid": True,
                     "grid.alpha": 0.3, "axes.spines.top": False, "axes.spines.right": False})

prices = pd.read_csv(ROOT / "data/clean/adjclose.csv", index_col=0, parse_dates=True)
rets = prices.pct_change().dropna(how="all")
alloc = pd.read_csv(REP / "allocation_moderado.csv", index_col=0)
w = alloc["peso"]
port_ret = (rets[w.index].dropna() @ w.values)
port_ret = port_ret.loc[:"2026-12-28"]
risk = json.loads((REP / "risk.json").read_text())

# 1. Histograma rendimientos diarios portafolio moderado (pesos actuales, historia completa)
fig, ax = plt.subplots(figsize=(7, 3.6))
x = port_ret.values * 100
ax.hist(x, bins=90, density=True, alpha=0.65, label="Rendimientos diarios (pesos actuales)")
xs = np.linspace(x.min(), x.max(), 400)
ax.plot(xs, stats.norm.pdf(xs, x.mean(), x.std()), color="crimson", lw=1.6,
        label="Normal con misma media y σ")
for val, lab, c in [(-risk["var95_hist_1d"]*100, "VaR hist. 95%", "darkorange"),
                    (-risk["cvar99_hist_1d"]*100, "CVaR hist. 99%", "purple")]:
    ax.axvline(val, color=c, ls="--", lw=1.4, label=f"{lab} = {val:.2f}%")
ax.set_xlim(-4.5, 3.5)
ax.set_xlabel("Rendimiento diario del portafolio moderado (%) — eje recortado; hay días peores que −4,5%")
ax.set_ylabel("Densidad")
ax.set_title("Distribución de rendimientos diarios vs normal (corte 2026-12-28)")
ax.legend(fontsize=7.5)
fig.tight_layout(); fig.savefig(CH / "histograma_rendimientos.png"); plt.close(fig)

# 2. Heatmap correlaciones top 15 por peso (últimos 5 años)
top = alloc.sort_values("peso", ascending=False).head(15).index.tolist()
corr = rets[top].tail(252*5).corr()
fig, ax = plt.subplots(figsize=(7, 5.6))
im = ax.imshow(corr.values, vmin=-0.4, vmax=1, cmap="RdYlBu_r")
ax.set_xticks(range(len(top)), top, rotation=45, ha="left", fontsize=8)
ax.set_yticks(range(len(top)), top, fontsize=8)
for i in range(len(top)):
    for j in range(len(top)):
        ax.text(j, i, f"{corr.values[i,j]:.2f}", ha="center", va="center", fontsize=6,
                color="white" if abs(corr.values[i, j]) > 0.6 else "black")
ax.set_title("Correlaciones (5 años) — 15 mayores pesos del portafolio moderado")
fig.colorbar(im, ax=ax, shrink=0.85, label="ρ")
fig.tight_layout(); fig.savefig(CH / "correlaciones_top15.png"); plt.close(fig)

# 3. Riesgo-retorno: optimizadores, perfiles, benchmarks (mu modelo; SPY/QQQ mu esperado del CSV)
ps = pd.read_csv(REP / "portfolio_stats.csv", index_col=0)
eda = pd.read_csv(REP / "eda.csv", index_col=0)
mu = pd.read_csv(REP / "expected_returns.csv", index_col=0)["ret_esperado"]
fig, ax = plt.subplots(figsize=(7, 4))
labels = {"min_varianza": "Mín. varianza", "max_sharpe": "Máx. Sharpe", "risk_parity": "Risk parity",
          "hrp": "HRP", "max_diversificacion": "Máx. diversificación", "equal_weight": "Equal weight",
          "perfil_conservador": "Conservador", "perfil_moderado": "Moderado", "perfil_agresivo": "Agresivo"}
for k, lab in labels.items():
    perfil = k.startswith("perfil")
    ax.scatter(ps.loc[k, "vol_anual"]*100, ps.loc[k, "ret_esperado_anual"]*100,
               s=110 if perfil else 60, marker="*" if perfil else "o",
               label=lab, edgecolors="black", linewidths=0.4, zorder=3)
for b in ["SPY", "QQQ"]:
    ax.scatter(eda.loc[b, "vol_anual"]*100, mu[b]*100, s=90, marker="s",
               label=f"{b} (vol hist., μ modelo)", edgecolors="black", linewidths=0.4, zorder=3)
ax.set_xlabel("Volatilidad anual (%)"); ax.set_ylabel("Retorno esperado del modelo (% anual)")
ax.set_title("Riesgo vs retorno esperado — optimizadores, perfiles y benchmarks")
ax.legend(fontsize=7, ncol=2)
fig.tight_layout(); fig.savefig(CH / "riesgo_retorno.png"); plt.close(fig)

# 4. Monte Carlo: bandas de percentiles por horizonte (3 métodos)
mc = pd.read_csv(REP / "montecarlo.csv")
horiz = ["1_mes", "3_meses", "6_meses", "12_meses"]; hlab = ["1 mes", "3 meses", "6 meses", "12 meses"]
fig, axes = plt.subplots(1, 3, figsize=(7.5, 3.4), sharey=True)
for ax, metodo, titulo in zip(axes, ["normal", "t_student", "block_bootstrap"],
                              ["Normal", "t-Student", "Block bootstrap"]):
    d = mc[mc.metodo == metodo].set_index("horizonte").loc[horiz]
    xx = range(4)
    ax.fill_between(xx, d.p5*100, d.p95*100, alpha=0.18, label="p5–p95")
    ax.fill_between(xx, d.p25*100, d.p75*100, alpha=0.35, label="p25–p75")
    ax.plot(xx, d.p50*100, marker="o", lw=1.8, label="Mediana")
    ax.axhline(0, color="black", lw=0.8)
    ax.set_xticks(list(xx), hlab, rotation=30, fontsize=7.5)
    ax.set_title(titulo, fontsize=9)
axes[0].set_ylabel("Rendimiento acumulado (%)")
axes[0].legend(fontsize=7)
fig.suptitle("Monte Carlo 50.000 trayectorias — bandas de percentiles por horizonte", fontsize=10)
fig.tight_layout(); fig.savefig(CH / "montecarlo_bandas.png"); plt.close(fig)

# 5. Curvas OOS walk-forward combinado (rolling) vs SPY/QQQ + drawdown equal-weight/max_sharpe
oos = pd.read_csv(REP / "oos_daily_returns.csv", index_col=0, parse_dates=True)
bench = rets[["SPY", "QQQ"]].reindex(oos.index)
fig, (ax, ax2) = plt.subplots(2, 1, figsize=(7, 5), sharex=True,
                              gridspec_kw={"height_ratios": [2, 1]})
for col, lab in [("equal_weight", "Equal weight"), ("max_sharpe", "Máx. Sharpe"),
                 ("risk_parity", "Risk parity"), ("hrp", "HRP"), ("min_varianza", "Mín. varianza")]:
    ax.plot(oos.index, (1+oos[col]).cumprod(), lw=1.3, label=lab)
for b in ["SPY", "QQQ"]:
    ax.plot(bench.index, (1+bench[b]).cumprod(), lw=1.3, ls="--", label=b)
ax.set_yscale("log"); ax.set_ylabel("Crecimiento de $1 (log)")
ax.set_title("Walk-forward fuera de muestra (combinado, ventana rodante, costos 10 bps)")
ax.legend(fontsize=7.5, ncol=3)
for col, lab in [("equal_weight", "Equal weight"), ("max_sharpe", "Máx. Sharpe")]:
    curve = (1+oos[col]).cumprod()
    ax2.fill_between(oos.index, (curve/curve.cummax()-1)*100, 0, alpha=0.4, label=lab)
curve = (1+bench["SPY"]).cumprod()
ax2.plot(bench.index, (curve/curve.cummax()-1)*100, lw=1.1, ls="--", label="SPY")
ax2.set_ylabel("Drawdown (%)"); ax2.legend(fontsize=7.5, ncol=3)
fig.tight_layout(); fig.savefig(CH / "walkforward_curvas.png"); plt.close(fig)

# 6. Pesos vs contribución al riesgo (top 15)
d = alloc.sort_values("peso", ascending=False).head(15).iloc[::-1]
fig, ax = plt.subplots(figsize=(7, 4.4))
y = np.arange(len(d))
ax.barh(y - 0.2, d.peso*100, height=0.4, label="Peso (%)")
ax.barh(y + 0.2, d.contrib_riesgo*100, height=0.4, label="Contribución al riesgo (%)")
ax.set_yticks(y, d.index)
ax.set_xlabel("% del portafolio moderado")
ax.set_title("Peso vs contribución al riesgo — 15 mayores posiciones")
ax.legend(fontsize=8)
fig.tight_layout(); fig.savefig(CH / "peso_vs_riesgo.png"); plt.close(fig)

# 7. Volatilidad rodante 63d portafolio vs SPY
fig, ax = plt.subplots(figsize=(7, 3.4))
ax.plot(port_ret.index, port_ret.rolling(63).std()*np.sqrt(252)*100, lw=1.3,
        label="Portafolio moderado (pesos actuales)")
spy = rets["SPY"].reindex(port_ret.index)
ax.plot(spy.index, spy.rolling(63).std()*np.sqrt(252)*100, lw=1.3, ls="--", label="SPY")
ax.set_ylabel("Volatilidad anualizada (%)")
ax.set_title("Volatilidad rodante de 63 días")
ax.legend(fontsize=8)
fig.tight_layout(); fig.savefig(CH / "volatilidad_rodante.png"); plt.close(fig)

# 8. Sharpe histórico vs volatilidad por activo, color por categoría
rank = pd.read_csv(REP / "ranking.csv", index_col=0)
fig, ax = plt.subplots(figsize=(7, 4.2))
for cat, g in rank.groupby("categoria"):
    ax.scatter(g.vol*100, g.sharpe_hist, s=55, label=cat, edgecolors="black", linewidths=0.4)
for t in rank.index:
    ax.annotate(t, (rank.loc[t, "vol"]*100, rank.loc[t, "sharpe_hist"]),
                fontsize=6, xytext=(2, 2), textcoords="offset points")
ax.axhline(0, color="black", lw=0.8)
ax.set_xlabel("Volatilidad anual histórica (%)"); ax.set_ylabel("Sharpe histórico")
ax.set_title("Activos del universo: Sharpe histórico vs volatilidad, por categoría del ranking")
ax.legend(fontsize=7)
fig.tight_layout(); fig.savefig(CH / "sharpe_vs_vol.png"); plt.close(fig)

print("charts:", sorted(p.name for p in CH.glob("*.png")))
print("port_ret obs", len(port_ret), port_ret.index.min().date(), port_ret.index.max().date(),
      "skew", round(float(port_ret.skew()), 3), "kurt", round(float(port_ret.kurtosis()), 2))
