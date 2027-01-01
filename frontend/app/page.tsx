// Página única del Sistema Cuantitativo de Portafolios (v2).
// Todas las cifras salen de data/latest.json (ver lib/data.ts), incluido
// el bloque v2 (ambos universos, ablación fases 1-5, validación fase 5);
// el texto de metodología/veredictos sigue README.md y
// reports/ablation_v2.md del repo.
import { data, etiqueta, type Cartera, type Num } from "../lib/data";
import { pct, num, int, usd, score, fechaLarga, NA } from "../lib/format";
import { Section, Table, Stat, Callout, MathBlock } from "../components/ui";
import {
  LineChart, BandChart, Scatter, DivergingBars, HBars, ChartNote, PALETA,
} from "../components/charts";

const { meta, riesgo, timing } = data;
const moderado = data.perfiles.find((p) => p.id === "perfil_moderado");
const btRolling = data.backtest["combinado_rolling"] ?? [];
const filaBt = (id: string) => btRolling.find((r) => r.estrategia === id);
const bb12 = data.montecarlo.find(
  (m) => m.metodo === "block_bootstrap" && m.horizonte === "12_meses",
);
const valTiming = (id: string) => timing.validacion.find((r) => r.regla === id);
// --- Bloque v2 (opcional: la página degrada a v1 si el JSON es viejo) ---
const v2 = data.v2;
const uniC = v2?.universos?.combined ?? null;
const uniE = v2?.universos?.etf_clean ?? null;
const filaUni = (u: typeof uniC, id: string) =>
  u?.backtest_rolling.find((r) => r.estrategia === id);
const dsrPorEstrategia = Object.fromEntries(
  (uniC?.validacion?.dsr ?? []).map((r) => [String(r.estrategia), r]));
const breakevenC = uniC?.validacion?.breakeven_vs_ew ?? {};
const statPorEstrategia = Object.fromEntries(
  (uniC?.validacion?.stationary_vs_ew ?? []).map(
    (r) => [String(r.estrategia), r]));
const numO = (v: unknown): number | null =>
  typeof v === "number" && Number.isFinite(v) ? v : null;
const porEstrategia = (
  filas: Record<string, Num | string>[] | undefined,
) => Object.fromEntries((filas ?? []).map((r) => [String(r.estrategia), r]));
const dsrE = porEstrategia(uniE?.validacion?.dsr);
const statE = porEstrategia(uniE?.validacion?.stationary_vs_ew);
const breakevenE = uniE?.validacion?.breakeven_vs_ew ?? {};

const NAV: [string, string][] = [
  ["resumen", "Resumen"],
  ["v2", "Veredicto v2"],
  ["perfiles", "Perfiles"],
  ["optimizadores", "Optimizadores"],
  ["riesgo", "Riesgo"],
  ["montecarlo", "Monte Carlo"],
  ["walk-forward", "Walk-forward"],
  ["ranking", "Ranking"],
  ["regimenes", "Regímenes"],
  ["metodologia", "Metodología"],
  ["apendice", "Apéndice"],
];

function topPesos(c: Cartera, n = 6) {
  return [...c.pesos]
    .sort((a, b) => b.peso - a.peso)
    .slice(0, n)
    .map((p) => ({ etiqueta: p.ticker, valor: p.peso }));
}

const claseSigno = (v: number | null | undefined) =>
  v == null ? undefined : v < 0 ? "neg" : "pos";

export default function Page() {
  const eq = filaBt("equal_weight");
  const ms = filaBt("max_sharpe");
  const spyBh = filaBt("SPY_buy_hold");
  const bh = valTiming("buy_hold");
  const escala = valTiming("escala_score");
  const ic = timing.resumen.ic_spearman;

  return (
    <>
      <header className="hero">
        <div className="hero-inner">
          <h1>Sistema Cuantitativo de Portafolios</h1>
          <p className="subtitle">
            Investigación cuantitativa y optimización de portafolios con un
            pipeline estadístico reproducible y auditable: dos universos
            (combined y etf_clean sin acciones), perfiles por utilidad,
            riesgo con EVT/factores, Monte Carlo con FHS, validación fuera
            de muestra con DSR y ablación v2 por fases. No es un
            recomendador de acciones.
          </p>
          <div className="hero-meta">
            <span>Corte de datos: <strong>{fechaLarga(meta.as_of)}</strong></span>
            <span>Timing al: <strong>{fechaLarga(meta.timing_as_of)}</strong></span>
            <span>
              Capital de referencia:{" "}
              <strong>{usd(meta.capital_usd_ilustrativo)} (ilustrativo)</strong>
            </span>
            <span>
              Universos: <strong>combined ({meta.etfs.length} ETFs + {meta.stocks.length} acciones) y etf_clean (18 ETFs)</strong>
            </span>
            <span>
              No-trade τ: <strong>{pct(meta.no_trade_tau, 0)}</strong> · Ensayos DSR: <strong>{int(meta.dsr_trials)}</strong>
            </span>
            <span>Tasa libre de riesgo: <strong>{meta.rf_label}</strong></span>
            {meta.data_sources ? (
              <span>
                Origen de series:{" "}
                <strong>
                  {meta.data_sources.yahoo_fresh ?? 0} descarga fresca ·{" "}
                  {meta.data_sources.cache ?? 0} caché ·{" "}
                  {meta.data_sources.cache_fallback ?? 0} fallback caché
                  {meta.cache_fallback_tickers?.length
                    ? ` (${meta.cache_fallback_tickers.join(", ")})`
                    : ""}
                </strong>
              </span>
            ) : null}
          </div>
          <div className="disclaimer" role="note">
            <p>
              <strong>⚠️ Contenido educativo y de investigación. No es asesoría
              financiera personalizada</strong> ni una recomendación de compra o
              venta. Ningún rendimiento está garantizado: los rendimientos
              esperados son estimaciones de modelo con incertidumbre alta, y el
              pasado no predice el futuro.
            </p>
            <p>
              El capital de {usd(meta.capital_usd_ilustrativo)} es{" "}
              <strong>ilustrativo</strong> (un supuesto etiquetado para expresar
              montos y acciones estimadas), no el capital de ninguna persona.
              No se ejecutan operaciones reales automáticas.
            </p>
          </div>
        </div>
      </header>

      <nav className="nav" aria-label="Secciones">
        <div className="nav-inner">
          {NAV.map(([id, label]) => (
            <a key={id} href={`#${id}`}>{label}</a>
          ))}
        </div>
      </nav>

      <main>
        {/* ---------------- Resumen ejecutivo ---------------- */}
        <Section
          id="resumen"
          titulo="Resumen ejecutivo"
          intro={
            <p>
              La lectura honesta, antes que las cifras bonitas: tras la
              ablación v2 completa (fases 1-5, dos universos, mismo periodo
              fuera de muestra), <strong>equal weight (1/N) sigue ganando
              en Sharpe y la complejidad no demostró mejorarla</strong>.
              Los defaults se quedan en v1 donde la evidencia faltó; solo
              entraron la exención de polvo de HRP y la zona no-trade
              τ=5%. Eso no es un fracaso: es el veredicto que el pipeline
              existe para producir.
            </p>
          }
        >
          <div className="grid grid-4">
            <Stat
              etiqueta="Perfil moderado · retorno esperado del modelo"
              valor={pct(moderado?.ret_esperado_anual)}
              nota={`Volatilidad esperada ${pct(moderado?.vol_anual)} anual · ${int(moderado?.n_posiciones_1pct)} posiciones > 1%`}
            />
            <Stat
              etiqueta="VaR histórico 95% a 1 día"
              valor={pct(riesgo.var95_hist_1d, 2)}
              nota={`CVaR 99%: ${pct(riesgo.cvar99_hist_1d, 2)} (perfil moderado)`}
            />
            <Stat
              etiqueta="Monte Carlo 12 meses (block bootstrap)"
              valor={`mediana ${pct(bb12?.p50)}`}
              nota={`p5 ${pct(bb12?.p5)} · p95 ${pct(bb12?.p95)} · prob. de pérdida ${pct(bb12?.prob_perdida)}`}
            />
            <Stat
              etiqueta="1/N Sharpe OOS corrida actual · combined / etf_clean"
              valor={`${num(filaUni(uniC, "equal_weight")?.sharpe)} / ${num(filaUni(uniE, "equal_weight")?.sharpe)}`}
              nota={`Moderado: ${num(filaUni(uniC, "perfil_moderado")?.sharpe)} / ${num(filaUni(uniE, "perfil_moderado")?.sharpe)} · DSR moderado combined ${num(numO(dsrPorEstrategia["perfil_moderado"]?.dsr))}`}
            />
          </div>

          <Callout tono="warn">
            <p>
              <strong>Veredicto científico v2:</strong> en la corrida
              actual (con no-trade τ=5%; OOS desde 2016 combined y desde
              2013 etf_clean por su historia más larga — la comparación
              con OOS común es la ablación de abajo) 1/N Sharpe OOS{" "}
              {num(filaUni(uniC, "equal_weight")?.sharpe)} (combined, con
              sesgo de supervivencia) y{" "}
              {num(filaUni(uniE, "equal_weight")?.sharpe)} (etf_clean, el
              universo limpio); perfil moderado{" "}
              {num(filaUni(uniC, "perfil_moderado")?.sharpe)} /{" "}
              {num(filaUni(uniE, "perfil_moderado")?.sharpe)}. Ningún
              método —Black-Litterman, Sigma denoised, cvxpy con turnover,
              robusto, mean-CVaR, NCO, Σ por régimen HMM, vol targeting—
              superó a 1/N de forma significativa (IC95 block y
              estacionario incluyen 0; en la ablación con OOS común
              ningún DSR etf_clean llegó a 0.95 tras {int(meta.dsr_trials)}{" "}
              ensayos). Candidatos no
              demostrados: cvxpy γ=0.02 (turnover ÷4-5) y NCO. La
              complejidad compra menor volatilidad/drawdown/turnover, no
              Sharpe probado. <strong>Defaults sin cambio</strong> donde
              faltó evidencia (μ anchor8, Σ Ledoit-Wolf, motor SLSQP,
              régimen/vol-target apagados).
            </p>
            <p>
              <strong>Régimen/timing:</strong> el score 0-100 queda como{" "}
              <strong>contexto legado, no señal de compra</strong>: no
              aporta alfa fuera de muestra (IC Spearman 1 m{" "}
              {num(ic["fwd_1m"])}; 3 m {num(ic["fwd_3m"])}; 6 m{" "}
              {num(ic["fwd_6m"])}; escalar exposición Sharpe{" "}
              {num(escala?.sharpe)} vs {num(bh?.sharpe)} buy &amp; hold,
              recortando drawdown a costa de CAGR). El IC cross-sectional
              del ranking tampoco es significativo (|t| &lt; 2 en ambos
              universos; ver Ranking).
            </p>
          </Callout>

          <Callout tono="bad">
            <p>
              <strong>Sesgo de supervivencia/selección:</strong> las acciones del
              universo son mega-caps y defensivas conocidas <em>hoy</em>,
              elegidas con retrospectiva. Eso infla los backtests frente a lo
              que un inversionista habría elegido en el pasado: interpreta el
              walk-forward como una cota optimista, no como una promesa.
              Además, SPY/QQQ ya contienen a esas mega-caps, así que hay{" "}
              <strong>doble exposición</strong>, visible en las contribuciones
              al riesgo.
            </p>
          </Callout>
        </Section>

        {/* ---------------- Veredicto v2 / ablación ---------------- */}
        <Section
          id="v2"
          titulo="Veredicto v2: ablación por fases y defaults"
          intro={
            <p>
              Cada pieza de complejidad v2 se midió fuera de muestra contra
              el baseline v1 en <strong>ambos universos</strong> con el
              mismo periodo OOS, criterios de adopción pre-declarados en{" "}
              <code>config.yaml</code> y registro acumulativo en{" "}
              <code>reports/ablation_v2.md</code>. Regla: ningún default
              cambia sin evidencia. Resultado:{" "}
              <strong>1/N sigue ganando; casi todo lo demás quedó como
              opción documentada</strong>.
            </p>
          }
        >
          <h3>Defaults vigentes (y por qué)</h3>
          <Table
            caption="Configuración por defecto tras la ablación v2"
            headers={["Pieza", "Default", "Evidencia / veredicto"]}
          >
            <tr><td><strong>μ esperado</strong></td><td>anchor8 (v1)</td>
              <td>Black-Litterman + MP/EWMA: Sharpe puntual +0.03..+0.08 en moderado, IC95 vs baseline incluye 0 y MaxDD empeora. Opción, no default.</td></tr>
            <tr><td><strong>Σ covarianza</strong></td><td>Ledoit-Wolf (v1)</td>
              <td>MP denoised ayuda leve a risk parity etf_clean; EWMA-denoised empeora min-var/HRP. Opciones disponibles.</td></tr>
            <tr><td><strong>Motor</strong></td><td>SLSQP (v1)</td>
              <td>cvxpy γ_turnover=0.02: turnover ÷4-5 y Sharpe puntual arriba en ambos universos, IC95 incluye 0. Candidato recomendado, no demostrado. NCO: candidato consistente. Robusto/mean-CVaR: opciones defensivas.</td></tr>
            <tr><td><strong>HRP</strong></td><td>Exento de min_weight</td>
              <td><strong>Adoptado</strong>: podar polvo destruía HRP (Sharpe combined 0.437→0.784 al eximir). Los perfiles sí quedan sin polvo &lt;1%.</td></tr>
            <tr><td><strong>Régimen HMM / vol target</strong></td><td>Apagados</td>
              <td>Σ por régimen mejora MaxDD pero no cumple el umbral pre-declarado en ambos universos; vol target 10% es inerte sobre el moderado. Columnas extra, no default.</td></tr>
            <tr><td><strong>No-trade zone</strong></td><td>τ = {pct(meta.no_trade_tau, 0)}</td>
              <td><strong>Adoptado</strong> (fase 5): turnover −43%/−53% sin perder Sharpe (sube +0.006/+0.065 en moderado). Banda ancha: parte es dejar correr ganadores.</td></tr>
            <tr><td><strong>Universo principal</strong></td><td>combined + etf_clean semanal</td>
              <td>combined comparable con v1 pero con sesgo de supervivencia; etf_clean (18 ETFs) es la referencia limpia para juzgar métodos.</td></tr>
          </Table>

          <h3>Ambos universos en la corrida actual (walk-forward rodante, costos y no-trade)</h3>
          <Table
            caption="Sharpe/CAGR/vol/MaxDD/turnover fuera de muestra por universo"
            headers={["Estrategia", "Sharpe combined", "Sharpe etf_clean", "CAGR combined", "CAGR etf_clean", "Vol combined", "Vol etf_clean", "MaxDD combined", "MaxDD etf_clean", "Turnover combined", "Turnover etf_clean"]}
          >
            {["equal_weight", "perfil_moderado", "perfil_conservador",
              "perfil_agresivo", "risk_parity", "hrp", "min_varianza",
              "max_sharpe", "SPY_buy_hold"].map((id) => {
              const c = filaUni(uniC, id);
              const e = filaUni(uniE, id);
              return (
                <tr key={id} className={id === "equal_weight" ? "fila-destacada" : undefined}>
                  <td><strong>{etiqueta(id)}</strong></td>
                  <td>{num(c?.sharpe)}</td><td>{num(e?.sharpe)}</td>
                  <td>{pct(c?.cagr)}</td><td>{pct(e?.cagr)}</td>
                  <td>{pct(c?.vol)}</td><td>{pct(e?.vol)}</td>
                  <td className="neg">{pct(c?.max_drawdown)}</td>
                  <td className="neg">{pct(e?.max_drawdown)}</td>
                  <td>{num(c?.turnover_anual)}</td>
                  <td>{num(e?.turnover_anual)}</td>
                </tr>
              );
            })}
          </Table>
          <ChartNote>
            Ojo: la corrida semanal usa la historia completa de cada
            universo (OOS combined desde 2016, etf_clean desde 2013);
            la comparación con OOS idéntico es la ablación siguiente.
            El Sharpe combined viene inflado por elegir hoy las mega-caps
            ganadoras; etf_clean es la referencia limpia. En ambos, 1/N
            encabeza el Sharpe entre las estrategias optimizables y los
            optimizadores compran menor volatilidad/drawdown a costa de
            CAGR (SPY buy &amp; hold supera en Sharpe a 1/N en etf_clean
            en esta ventana larga, con mucho más drawdown).
          </ChartNote>

          <h3>Ablación acumulativa (filas clave; tabla completa en el repo)</h3>
          <Table
            caption="reports/ablation_phase1-5.csv: mismo OOS, costos incluidos"
            headers={["Etapa", "Estrategia", "Sharpe", "CAGR", "Vol", "MaxDD", "Turnover anual", "IC95 ΔSharpe vs 1/N"]}
          >
            {(v2?.ablacion.filas ?? []).filter((f) =>
              (f.etapa === "v1_baseline" && ["perfil_moderado", "equal_weight", "hrp"].includes(f.estrategia)) ||
              (f.etapa.startsWith("fase1_") && ["perfil_moderado", "equal_weight"].includes(f.estrategia)) ||
              (f.etapa.includes("bl_mp") && f.estrategia === "perfil_moderado") ||
              (f.etapa.startsWith("fase3_") && ["cvxpy_g02", "nco", "hrp"].includes(f.estrategia)) ||
              (f.etapa.startsWith("fase4_") && f.estrategia === "perfil_moderado_regime") ||
              (f.etapa.includes("notrade5pct") && ["perfil_moderado", "equal_weight"].includes(f.estrategia)),
            ).map((f, i) => (
              <tr key={`${f.etapa}-${f.estrategia}-${i}`}>
                <td>{f.etapa}</td>
                <td><strong>{etiqueta(f.estrategia)}</strong></td>
                <td>{num(f.sharpe)}</td><td>{pct(f.cagr)}</td>
                <td>{pct(f.vol)}</td>
                <td className="neg">{pct(f.max_dd)}</td>
                <td>{num(f.turnover_anual)}</td>
                <td>{f.ic95_lo == null ? NA : `[${num(f.ic95_lo)}, ${num(f.ic95_hi)}]`}</td>
              </tr>
            ))}
          </Table>
          <MathBlock
            formulas={[
              "Black-Litterman:  Π = δ·Σ·w_ref ,  μ_BL = [(τΣ)⁻¹ + PᵀΩ⁻¹P]⁻¹[(τΣ)⁻¹Π + PᵀΩ⁻¹Q] ,  Ω = diag(τ·diag(PΣPᵀ))",
              "Denoising Marchenko-Pastur:  λ₊ = (1+√(N/T))² ; eigenvalores de correlación ≤ λ₊ se reemplazan por su media (traza preservada, PSD)",
              "Compresión tanh:  μ = centro + escala·tanh((μ−centro)/escala)  (monótona, sin apilar masa en el clip)",
              "Utilidad cvxpy:  max_w wᵀμ − (λ/2)wᵀΣw − γ_L2‖w‖² − γ_turn‖w−w_prev‖₁ (+ γ_ent·Σentr(w), apagada)",
              "Robusto SOCP:  −κ‖Σ_μ^{1/2}w‖ ,  Σ_μ = (1−shrink)²Σ/años ;  Mean-CVaR Rockafellar-Uryasev α=95% con wᵀμ ≥ rf+2pp",
            ]}
            archivo="src/covariance.py · src/optimize_cvxpy.py"
            codigo={`def black_litterman(cov, cfg, views=None, w_ref=None):
    delta = float(bl.get("delta", 2.5)); tau = float(bl.get("tau", 0.05))
    pi = delta * S @ w_ref.values          # Pi = delta Sigma w_ref
    ...
    M = np.linalg.inv(tauS_inv + P.T @ omega_inv @ P)
    mu = M @ (tauS_inv @ pi + P.T @ omega_inv @ Q)

# utilidad cvxpy (extracto): penaliza turnover contra peso derivado
objetivo = (mu @ w - lam/2 * cp.quad_form(w, Sigma)
            - gamma_l2 * cp.sum_squares(w)
            - gamma_turnover * cp.norm1(w - w_prev))`}
            comoLeer="BL parte del equilibrio implícito en w_ref y mezcla views de momentum con incertidumbre Ω; MP limpia el ruido espectral de la correlación; cvxpy pone el costo de rotar dentro del objetivo en vez de pagarlo después. Todo eso es razonable — y aun así no batió a 1/N fuera de muestra de forma significativa."
            limitantes={[
              "w_ref equal/clase/risk-parity y δ=2.5, τ=0.05 son juicios: BL hereda el juicio disfrazado de equilibrio.",
              "MP asume ruido tipo Wishart iid; con clustering de vol y regímenes, el umbral λ₊ es aproximado.",
              "γ_turnover=0.02 se eligió por turnover/estabilidad en rejilla pre-declarada, no por Sharpe máximo; aun así es un parámetro mirado en la misma historia.",
              "NCO/robusto/mean-CVaR solo se ablacionaron en perfil moderado; no hay evidencia para conservador/agresivo.",
            ]}
          />
        </Section>


        {/* ---------------- Perfiles ---------------- */}
        <Section
          id="perfiles"
          titulo="Perfiles por utilidad (modelo, no asesoría)"
          intro={
            <p>
              Tres perfiles de aversión al riesgo resueltos por utilidad
              media-varianza con regularización de entropía (para no
              concentrar por error de estimación), long-only y totalmente
              invertidos, con topes consolidados v2: 20% por acción, 35%
              por ETF, 40% por sector (ETF sectorial + acciones del
              sector), topes por clase de activo y posición mínima 1%
              (0 o ≥1%: sin polvo en perfiles, verificado por script).
              El retorno esperado es el insumo más frágil del sistema.
            </p>
          }
        >
          <div className="grid grid-3">
            {data.perfiles.map((p) => (
              <article
                key={p.id}
                className={`card${p.id === "perfil_moderado" ? " destacada" : ""}`}
              >
                <h3>
                  {etiqueta(p.id)}
                  {p.id === "perfil_moderado" ? " · referencia" : ""}
                </h3>
                <div className="grid grid-2">
                  <Stat etiqueta="Ret. esperado anual" valor={pct(p.ret_esperado_anual)} />
                  <Stat etiqueta="Volatilidad anual" valor={pct(p.vol_anual)} />
                  <Stat etiqueta="Sharpe esperado" valor={num(p.sharpe_esperado)} />
                  <Stat etiqueta="Posiciones > 1%" valor={int(p.n_posiciones_1pct)} />
                </div>
                <h4>Mayores pesos</h4>
                <HBars datos={topPesos(p)} fmt={(v) => pct(v)} />
              </article>
            ))}
          </div>

          <h3>Asignación del perfil moderado</h3>
          <p>
            Montos y acciones estimadas sobre el capital{" "}
            <strong>ilustrativo</strong> de {usd(meta.capital_usd_ilustrativo)}{" "}
            y precios al corte; las acciones son fraccionarias y estimadas, no
            una orden de compra. La contribución al riesgo muestra dónde se
            concentra de verdad el riesgo (no siempre donde está el peso).
          </p>
          <Table
            caption="Asignación moderada completa, ordenada por peso"
            headers={["Activo", "Tipo", "Peso", "Capital ilustrativo", "Precio", "Acciones est.", "Ret. esperado", "Volatilidad", "Contrib. al riesgo"]}
          >
            {[...data.asignacion_moderado]
              .sort((a, b) => (b.peso ?? 0) - (a.peso ?? 0))
              .map((a) => (
                <tr key={a.ticker}>
                  <td><strong>{a.ticker}</strong></td>
                  <td>{a.tipo}</td>
                  <td>{pct(a.peso)}</td>
                  <td>{usd(a.capital_usd)}</td>
                  <td>{usd(a.precio, 2)}</td>
                  <td>{num(a.acciones_est)}</td>
                  <td>{pct(a.ret_esperado)}</td>
                  <td>{pct(a.vol)}</td>
                  <td>{pct(a.contrib_riesgo)}</td>
                </tr>
              ))}
          </Table>

          <MathBlock
            formulas={[
              "Utilidad:  U(w) = wᵀμ − (λ/2)·wᵀΣw − γ·Σᵢ wᵢ·log wᵢ ,   Σᵢ wᵢ = 1 ,  wᵢ ≥ 0",
              "μ encogida:  μ = 0.30·μ_histórica + 0.70·8% + tilt de momentum 12−1 (z·2 pp, acotado a ±4 pp), con techo 16%",
              "Sharpe esperado = (wᵀμ − r_f) / √(wᵀΣw) ,   r_f = " + pct(meta.rf, 2),
            ]}
            archivo="src/optimize.py · src/covariance.py"
            codigo={`def utility(mu, cov, tickers, cfg, lam, gamma=0.03):
    """Utilidad media-varianza + regularización de entropía (gamma) para
    evitar concentraciones extremas por error de estimación."""
    S, m = cov.values, mu.values
    eps = 1e-10
    return _solve(
        lambda w: -(w @ m - lam / 2 * w @ S @ w - gamma * np.sum(w * np.log(w + eps))),
        lambda w: -(m - lam * S @ w - gamma * (np.log(w + eps) + 1)),
        len(tickers), tickers, cfg)`}
            comoLeer="λ es la aversión al riesgo de cada perfil (conservador 20, moderado 8, agresivo 3). El término de entropía penaliza concentrar todo en pocos activos cuando μ y Σ están estimados con ruido."
            limitantes={[
              "El rendimiento esperado μ es el insumo más frágil: media histórica encogida + momentum no es un pronóstico; un quinquenio alcista contamina la media aunque se encoja hacia el ancla del 8%.",
              "Los topes consolidados (20% acción / 35% ETF / 40% sector ETF+acciones / clase / min 1%) son supuestos de configuración, no verdades; su costo OOS se midió en la fase 1 de la ablación.",
              "Sin impuestos ni restricciones de bróker; las acciones fraccionarias estimadas pueden no ser ejecutables tal cual.",
              "Doble exposición: SPY/QQQ y los ETFs sectoriales ya contienen a varias acciones del universo.",
            ]}
          />
        </Section>

        {/* ---------------- Optimizadores ---------------- */}
        <Section
          id="optimizadores"
          titulo="Optimizadores comparados"
          intro={
            <p>
              Seis formas de construir la cartera sobre el mismo μ y la misma
              covarianza Ledoit-Wolf, más los tres perfiles. Ojo: esta tabla es{" "}
              <em>dentro de muestra</em> (lo que el modelo cree hoy); el juicio
              serio está en el walk-forward de abajo, donde equal weight les
              ganó en Sharpe.
            </p>
          }
        >
          <Table
            caption="Retorno/volatilidad esperados por el modelo (no realizados)"
            headers={["Estrategia", "Ret. esperado anual", "Volatilidad anual", "Sharpe esperado", "Posiciones > 1%", "Mayor peso"]}
          >
            {[...data.optimizadores, ...data.perfiles].map((c) => {
              const top = [...c.pesos].sort((a, b) => b.peso - a.peso)[0];
              return (
                <tr key={c.id} className={c.id.startsWith("perfil_") ? "fila-destacada" : undefined}>
                  <td><strong>{etiqueta(c.id)}</strong></td>
                  <td>{pct(c.ret_esperado_anual)}</td>
                  <td>{pct(c.vol_anual)}</td>
                  <td>{num(c.sharpe_esperado)}</td>
                  <td>{int(c.n_posiciones_1pct)}</td>
                  <td>{top ? `${top.ticker} ${pct(top.peso)}` : NA}</td>
                </tr>
              );
            })}
          </Table>
          <Scatter
            titulo="Riesgo-retorno esperado: optimizadores y perfiles"
            ejeX="Volatilidad anual esperada"
            ejeY="Retorno anual esperado"
            fmtX={(v) => pct(v, 0)}
            fmtY={(v) => pct(v, 0)}
            puntos={[
              ...data.optimizadores.map((c, i) => ({
                nombre: etiqueta(c.id), x: c.vol_anual ?? 0, y: c.ret_esperado_anual ?? 0,
                color: PALETA[i % PALETA.length],
              })),
              ...data.perfiles.map((c) => ({
                nombre: etiqueta(c.id), x: c.vol_anual ?? 0, y: c.ret_esperado_anual ?? 0,
                color: "#0f766e", rombo: true,
              })),
            ]}
          />
          <ChartNote>
            Arriba a la izquierda es «mejor» según el modelo, pero el modelo se
            equivoca: el máximo-Sharpe dentro de muestra es justo el que más
            sobreajusta μ. Por eso la comparación que cuenta es fuera de muestra.
          </ChartNote>

          <h3>Motores v2 (foto actual, no defaults): cvxpy, robusto, mean-CVaR, NCO, régimen</h3>
          <p>
            Columnas extra de la corrida semanal sobre el mismo μ/Σ.
            Dentro de muestra, como todo lo de esta sección: su juicio
            está en la ablación (cvxpy γ=0.02 y NCO candidatos no
            demostrados; régimen/vol-target apagados).
          </p>
          <Table
            caption="Retorno/volatilidad esperados por el modelo, ambos universos"
            headers={["Motor", "Ret. esp. combined", "Vol combined", "Sharpe esp. combined", "Pos >1% combined", "Mayor peso combined", "Ret. esp. etf_clean", "Vol etf_clean", "Sharpe esp. etf_clean"]}
          >
            {(uniC?.motores ?? []).map((c) => {
              const e = uniE?.motores.find((x) => x.id === c.id);
              const top = [...c.pesos].sort((a, b) => b.peso - a.peso)[0];
              return (
                <tr key={c.id}>
                  <td><strong>{etiqueta(c.id)}</strong></td>
                  <td>{pct(c.ret_esperado_anual)}</td>
                  <td>{pct(c.vol_anual)}</td>
                  <td>{num(c.sharpe_esperado)}</td>
                  <td>{int(c.n_posiciones_1pct)}</td>
                  <td>{top ? `${top.ticker} ${pct(top.peso)}` : NA}</td>
                  <td>{pct(e?.ret_esperado_anual)}</td>
                  <td>{pct(e?.vol_anual)}</td>
                  <td>{num(e?.sharpe_esperado)}</td>
                </tr>
              );
            })}
          </Table>
          <MathBlock
            formulas={[
              "Mínima varianza:  min_w wᵀΣw",
              "Máximo Sharpe:  max_w (wᵀμ − r_f) / √(wᵀΣw)",
              "Risk parity:  contribuciones wᵢ·(Σw)ᵢ iguales entre activos",
              "Máxima diversificación:  max_w (wᵀσ) / √(wᵀΣw) ,  σ = volatilidades individuales",
              "HRP: agrupamiento jerárquico por correlación + bisección recursiva inversa-varianza (sin invertir Σ)",
            ]}
            archivo="src/optimize.py"
            codigo={`def max_sharpe(mu, cov, tickers, cfg, rf):
    S, m = cov.values, mu.values - rf
    def obj(w):
        return -(w @ m) / np.sqrt(w @ S @ w)
    def jac(w):
        v = w @ S @ w
        return -(m * np.sqrt(v) - (w @ m) * (S @ w) / np.sqrt(v)) / v
    return _solve(obj, jac, len(tickers), tickers, cfg)`}
            comoLeer="Los clásicos se resuelven con SLSQP y gradientes analíticos; los motores v2 con cvxpy (CLARABEL) y los mismos topes consolidados. Equal weight (1/N) no optimiza nada: es el patrón simple contra el que se juzga a los demás, y sigue ganando en Sharpe OOS."
            limitantes={[
              "Optimizar sobre μ y Σ estimados amplifica el error de estimación (el «maximizador de errores» clásico de Markowitz).",
              "La covarianza Ledoit-Wolf estabiliza Σ, pero no corrige un μ sesgado ni un universo con sesgo de supervivencia.",
              "HRP y risk parity ignoran μ (solo usan riesgo): más estables, pero pueden cargar activos de bajo retorno esperado.",
              "Los motores v2 (cvxpy/robusto/mean-CVaR/NCO/régimen) existen y se ablacionaron: ninguno batió a 1/N significativamente; ver Veredicto v2.",
            ]}
          />
        </Section>

        {/* ---------------- Riesgo ---------------- */}
        <Section
          id="riesgo"
          titulo="Riesgo del perfil moderado"
          intro={
            <p>
              VaR/CVaR a 1 día por dos vías: histórica (cuantiles empíricos de
              los retornos del portafolio) y paramétrica (normal). Cuando la
              histórica supera a la paramétrica en la cola, es la firma de las
              colas pesadas que la normal no ve.
            </p>
          }
        >
          <div className="grid grid-4">
            <Stat etiqueta="Beta vs SPY" valor={num(riesgo.beta_vs_spy)} nota="Sensibilidad al mercado" />
            <Stat etiqueta="Tracking error vs SPY" valor={pct(riesgo.tracking_error_vs_spy)} nota="Desviación anual frente a SPY" />
            <Stat etiqueta="Desviación a la baja anual" valor={pct(riesgo.downside_dev_anual)} nota="Solo retornos negativos" />
            <Stat etiqueta="Ulcer Index" valor={num(riesgo.ulcer_index)} nota="Profundidad y duración de drawdowns" />
          </div>
          <Table
            caption="VaR y CVaR a 1 día (pérdida, en % del portafolio)"
            headers={["Método", "VaR 95%", "CVaR 95%", "VaR 99%", "CVaR 99%"]}
          >
            <tr>
              <td><strong>Histórico</strong></td>
              <td>{pct(riesgo.var95_hist_1d, 2)}</td>
              <td>{pct(riesgo.cvar95_hist_1d, 2)}</td>
              <td>{pct(riesgo.var99_hist_1d, 2)}</td>
              <td>{pct(riesgo.cvar99_hist_1d, 2)}</td>
            </tr>
            <tr>
              <td><strong>Paramétrico (normal)</strong></td>
              <td>{pct(riesgo.var95_param_1d, 2)}</td>
              <td>{pct(riesgo.cvar95_param_1d, 2)}</td>
              <td>{pct(riesgo.var99_param_1d, 2)}</td>
              <td>{pct(riesgo.cvar99_param_1d, 2)}</td>
            </tr>
            <tr>
              <td><strong>EVT POT-GPD (solo 99%)</strong></td>
              <td>{NA}</td><td>{NA}</td>
              <td>{pct(numO(uniC?.validacion?.evt_pot_ventana_moderado?.var99_evt_1d), 2)}</td>
              <td>{pct(numO(uniC?.validacion?.evt_pot_ventana_moderado?.cvar99_evt_1d), 2)}</td>
            </tr>
          </Table>
          <ChartNote>
            EVT (peaks-over-threshold, umbral p95 de pérdidas,{" "}
            {int(numO(uniC?.validacion?.evt_pot_ventana_moderado?.n_excedencias))}{" "}
            excedencias, ξ={num(numO(uniC?.validacion?.evt_pot_ventana_moderado?.xi_forma))}):
            ξ&gt;0 confirma cola pesada tipo Pareto; su VaR/CVaR 99% queda
            ligeramente sobre el histórico, así que el cuantil empírico
            no exagera la cola. Con pocas excedencias ξ es ruidoso:
            contraste, no cifra única.
          </ChartNote>
          <HBars
            datos={[
              { etiqueta: "CVaR 99% histórico", valor: riesgo.cvar99_hist_1d },
              { etiqueta: "VaR 99% histórico", valor: riesgo.var99_hist_1d },
              { etiqueta: "CVaR 99% paramétrico", valor: riesgo.cvar99_param_1d },
              { etiqueta: "VaR 95% histórico", valor: riesgo.var95_hist_1d },
            ]}
            fmt={(v) => pct(v, 2)}
          />
          <ChartNote>
            En dólares ilustrativos: un CVaR 99% histórico de{" "}
            {pct(riesgo.cvar99_hist_1d, 2)} equivale a perder en promedio unos{" "}
            {usd((riesgo.cvar99_hist_1d ?? 0) * meta.capital_usd_ilustrativo)} en
            el peor 1% de los días, si el futuro se pareciera a la muestra.
          </ChartNote>

          <h3>Estrés: pesos actuales reproducidos en crisis históricas</h3>
          <p>
            Qué le habría pasado a <em>esta</em> cartera (pesos de hoy) en
            ventanas de crisis pasadas. Es una reproducción contrafactual, no
            una predicción de la próxima crisis, que tendrá otra forma.
          </p>
          <Table
            headers={["Escenario", "Retorno del periodo", "Drawdown máximo", "Peor día", "Días"]}
          >
            {riesgo.estres.map((e) => (
              <tr key={e.escenario}>
                <td><strong>{etiqueta(e.escenario)}</strong></td>
                <td className={claseSigno(e.retorno_periodo)}>{pct(e.retorno_periodo)}</td>
                <td className="neg">{pct(e.max_drawdown)}</td>
                <td className="neg">{pct(e.peor_dia)}</td>
                <td>{int(e.dias)}</td>
              </tr>
            ))}
          </Table>

          <h3>Backtest causal de VaR (Kupiec / Christoffersen, OOS moderado)</h3>
          <p>
            Pronóstico de cada día solo con la ventana previa de 756 días
            (sin look-ahead) sobre los retornos OOS del moderado. La
            cobertura histórica pasa; la paramétrica normal subestima la
            cola 99% y la independencia se rechaza casi siempre:
            las excepciones se agrupan en crisis.
          </p>
          <Table
            caption="Excepciones VaR por método/nivel, ambos universos"
            headers={["Universo", "Método", "Nivel", "Excepciones", "Esperadas", "Tasa", "Kupiec p", "Christoffersen ind. p", "Cobertura cond. p"]}
          >
            {([["combined", uniC], ["etf_clean", uniE]] as const).flatMap(
              ([nombre, u]) =>
                (u?.validacion?.var_backtest_oos_moderado ?? []).map((v, i) => (
                  <tr key={`${nombre}-${i}`}>
                    <td>{nombre}</td>
                    <td><strong>{etiqueta(String(v.metodo))}</strong></td>
                    <td>{pct(numO(v.nivel), 0)}</td>
                    <td>{int(numO(v.excepciones))}</td>
                    <td>{num(numO(v.excepciones_esperadas), 1)}</td>
                    <td>{pct(numO(v.tasa_excepciones))}</td>
                    <td>{num(numO(v.kupiec_p), 3)}</td>
                    <td>{num(numO(v.christoffersen_p_ind), 4)}</td>
                    <td>{num(numO(v.cobertura_condicional_p), 4)}</td>
                  </tr>
                )),
            )}
          </Table>

          <h3>Atribución por factores (perfil moderado actual, descriptiva)</h3>
          <p>
            Regresión sobre la ventana de estimación con pesos de hoy (no
            OOS): shares de varianza firmados que suman R², residuo
            idiosincrásico 1−R². El riesgo no es solo mercado equity:
            commodities/energía y defensivos pesan tanto o más.
          </p>
          <Table
            caption="Beta y share de varianza por factor proxy, ambos universos"
            headers={["Factor", "Beta combined", "Share combined", "Beta etf_clean", "Share etf_clean"]}
          >
            {Object.keys(
              uniC?.validacion?.factores_por_perfil?.moderado?.factores ?? {},
            ).map((f) => {
              const fc = uniC?.validacion?.factores_por_perfil?.moderado?.factores[f];
              const fe = uniE?.validacion?.factores_por_perfil?.moderado?.factores[f];
              return (
                <tr key={f}>
                  <td><strong>{etiqueta(f)}</strong></td>
                  <td>{num(fc?.beta)}</td>
                  <td>{pct(fc?.share_varianza)}</td>
                  <td>{num(fe?.beta)}</td>
                  <td>{pct(fe?.share_varianza)}</td>
                </tr>
              );
            })}
          </Table>
          <ChartNote>
            R² combined {num(uniC?.validacion?.factores_por_perfil?.moderado?.r2)} ·
            etf_clean {num(uniE?.validacion?.factores_por_perfil?.moderado?.r2)};
            alfa anual combined {pct(uniC?.validacion?.factores_por_perfil?.moderado?.alfa_anual)} ·
            etf_clean {pct(uniE?.validacion?.factores_por_perfil?.moderado?.alfa_anual)}.
            Proxies ETF, no factores Fama-French; shares negativos serían
            cobertura (p. ej. duración en crisis).
          </ChartNote>
          <MathBlock
            formulas={[
              "VaR histórico (nivel α):  VaR_α = −q_{1−α}(retornos diarios del portafolio)",
              "CVaR histórico:  CVaR_α = −media(retornos ≤ q_{1−α})  — la pérdida media en la cola",
              "VaR paramétrico normal:  −(μ_d − z_α·σ_d) ,  con μ_d = μ/252 , σ_d = σ/√252",
              "Contribución al riesgo:  CRCᵢ = wᵢ·(Σw)ᵢ / (σ_p · Σⱼ wⱼ·(Σw)ⱼ/σ_p)  → suma 100%",
              "EVT POT-GPD:  VaR_q = u + (β/ξ)[((1−p_u)/(1−q))^ξ − 1] ,  CVaR_q = (VaR_q + β − ξu)/(1−ξ) ,  u = percentil 95 de pérdidas",
              "Kupiec POF:  LR = −2·log[ L(p) / L(x/n) ] ~ χ²(1) ;  Christoffersen: LR_ind sobre transiciones de excepciones ~ χ²(1) ;  LR_cc = LR_pof + LR_ind ~ χ²(2)",
              "Factores:  r_p = α + B·f + ε ,  share_j = β_j·Cov(f_j, r_p)/Var(r_p) ,  Σ share_j = R² ,  residuo = 1−R²",
            ]}
            archivo="src/risk.py"
            codigo={`def evt_pot_gpd(port_ret, cfg):
    losses = -port_ret.dropna().values
    u = float(np.quantile(losses, 0.95))       # umbral POT
    exc = losses[losses > u] - u
    xi, _loc, beta = stats.genpareto.fit(exc, floc=0)   # MLE
    ratio = (1 - p_u) / (1 - level)
    var_q = u + beta / xi * (ratio ** xi - 1)
    cvar_q = (var_q + beta - xi * u) / (1 - xi)         # xi < 1

def var_backtest(port_ret, cfg):  # causal: ventana previa, shift(1)
    var_f = -r.rolling(756).quantile(1 - lv).shift(1)
    hits = (r < -var_f)  # excepcion; Kupiec + Christoffersen`}
            comoLeer="El VaR dice «en el 5% de los días se pierde al menos esto»; el CVaR dice cuánto se pierde en promedio cuando eso pasa. El CVaR es la cifra que importa para dimensionar el golpe."
            limitantes={[
              "El VaR histórico hereda la muestra: si la próxima crisis no se parece a ninguna ventana pasada, subestima la cola.",
              "El paramétrico normal subestima colas con kurtosis (Jarque-Bera rechaza normalidad en todo el universo, ver apéndice).",
              "La reproducción de estrés usa pesos de hoy en crisis de ayer: la cartera real de entonces era otra, y la liquidez/costos de crisis no están modelados.",
              "VaR a 1 día no captura riesgo de trayectoria: un drawdown largo y profundo puede doler más que un mal día.",
              "EVT con 63 excedencias en ventana: ξ estimado es ruidoso y sensible al umbral p95; otro umbral, otra cola.",
              "La atribución por factores usa pesos de hoy sobre la ventana pasada (descriptiva, no OOS) y proxies ETF correlacionados entre sí: los shares no son causas.",
            ]}
          />
        </Section>

        {/* ---------------- Monte Carlo ---------------- */}
        <Section
          id="montecarlo"
          titulo="Monte Carlo: escenarios, no promesas"
          intro={
            <p>
              50.000 trayectorias por cuatro métodos —normal multivariada,
              t-Student multivariada (grados de libertad ≈{" "}
              {num(meta.mc_df_t, 1)}, estimados por kurtosis), block bootstrap
              pareado con bloques de 10 días y FHS (residuos estandarizados
              GARCH(1,1) con volatilidad dinámica, fase 5)— para el perfil
              moderado, todos recentrados al mismo μ. p5 ≈
              escenario pesimista, p50 = mediana, p95 ≈ optimista. Son
              percentiles estadísticos, <strong>no límites garantizados</strong>:
              el 5% de las trayectorias cae por debajo del p5 por construcción.
            </p>
          }
        >
          {(() => {
            const bb = data.montecarlo.filter((m) => m.metodo === "block_bootstrap");
            return (
              <>
                <BandChart
                  titulo="Bandas de percentiles Monte Carlo (block bootstrap)"
                  fmt={(v) => pct(v, 0)}
                  puntos={bb.map((m) => ({
                    etiqueta: etiqueta(m.horizonte),
                    p5: m.p5 ?? 0, p25: m.p25 ?? 0, p50: m.p50 ?? 0,
                    p75: m.p75 ?? 0, p95: m.p95 ?? 0,
                  }))}
                />
                <ChartNote>
                  Block bootstrap: remuestrea bloques reales de 10 días, así que
                  preserva colas y dependencia temporal que la normal suaviza.
                  Compara su p5 con el de la normal en la tabla: ahí vive la
                  diferencia entre métodos.
                </ChartNote>
              </>
            );
          })()}
          <Table
            caption="Percentiles de retorno por método y horizonte (montos sobre capital ilustrativo)"
            headers={["Método", "Horizonte", "p5", "p25", "p50 (mediana)", "p75", "p95", "Prob. pérdida", "Prob. superar SPY", "VaR 95%", "CVaR 95%", "Mediana ilustrativa"]}
          >
            {data.montecarlo.map((m) => (
              <tr key={`${m.metodo}-${m.horizonte}`}>
                <td><strong>{etiqueta(m.metodo)}</strong></td>
                <td>{etiqueta(m.horizonte)}</td>
                <td className={claseSigno(m.p5)}>{pct(m.p5)}</td>
                <td className={claseSigno(m.p25)}>{pct(m.p25)}</td>
                <td>{pct(m.p50)}</td>
                <td>{pct(m.p75)}</td>
                <td>{pct(m.p95)}</td>
                <td>{pct(m.prob_perdida)}</td>
                <td>{pct(m.prob_superar_spy)}</td>
                <td>{pct(m.var95)}</td>
                <td>{pct(m.cvar95)}</td>
                <td>{usd(m.mediana_usd)}</td>
              </tr>
            ))}
          </Table>
          <MathBlock
            formulas={[
              "Normal / t-Student:  retornos diarios bivariados (portafolio, SPY) ~ N(μ_d, Σ_d) o t_ν escalada a igual covarianza",
              "Block bootstrap:  bloques de 10 días pareados, recentrados al mismo μ (portafolio y SPY) que normal/t: solo difiere la forma, no la media",
              "FHS:  z_t = (r_t−media)/σ_t con σ GARCH(1,1); block bootstrap pareado de z recentrado; r_t = μ_d + σ_t·z_t ,  σ²_{t+1} = ω + α(σ_t z_t)² + βσ²_t",
              "Retorno al horizonte h:  R_h = Π_{t=1..h} (1 + r_t) − 1 ,  h ∈ {21, 63, 126, 252} días",
              "Prob. de pérdida = fracción de trayectorias con R_h < 0 ;  prob. de superar SPY = fracción con R_h > R_h^{SPY}",
            ]}
            archivo="src/montecarlo.py"
            codigo={`    # FHS (fase 5): residuos estandarizados GARCH + vol dinamica
    z = (r - f["media"]) / f["sigma"]
    z = (z - z.mean()) / z.std(ddof=1)        # recentrar al mu modelo
    z_sim = Z[idx]                            # block bootstrap pareado
    for t in range(max_days):
        shock = np.sqrt(sig2) * z_sim[:, t, :]
        draws[:, t, :] = mu_d + shock
        sig2 = omega + alpha * shock ** 2 + beta * sig2`}
            comoLeer="La mediana no es «lo que va a pasar»: es el centro de una distribución ancha. Lee siempre el p5 junto a la mediana, y la probabilidad de pérdida junto a la de superar a SPY."
            limitantes={[
              "Todo Monte Carlo hereda μ y σ del modelo: si μ está sesgado al alza (quinquenio alcista + sesgo de supervivencia), toda la distribución se desplaza con él.",
              "La normal ignora colas pesadas; la t-Student las captura de forma simétrica; el bootstrap no puede generar un día peor que el peor día histórico remuestreado; FHS arranca en la vol condicional al corte y usa GARCH univariado por serie (sin DCC): su cola más pesimista no es 'la verdad'.",
              "Sin cambios de régimen futuros, sin impuestos y con costos simplificados; la semilla fija (" + int(meta.seed) + ") hace la corrida reproducible, no verdadera.",
            ]}
          />
        </Section>

        {/* ---------------- Walk-forward ---------------- */}
        <Section
          id="walk-forward"
          titulo="Validación walk-forward fuera de muestra"
          intro={
            <p>
              Rebalanceo mensual sin look-ahead: en cada fecha solo se usa
              información anterior, con costos de {num(meta.costos_bps, 0)} bps
              por nocional operado (5 bps de costo + 5 bps de slippage sobre Σ|w_objetivo − w_derivado|; los pesos derivan entre rebalanceos) y
              zona no-trade τ={pct(meta.no_trade_tau, 0)} adoptada en fase 5
              (solo se opera si algún peso se desvía más de τ del objetivo).
              Universo combinado, ventana rodante de 3 años. Aquí es donde la
              complejidad tenía que demostrar algo — y no lo hizo en Sharpe.
            </p>
          }
        >
          <Table
            caption="Combinado · ventana rodante (fuera de muestra, con costos)"
            headers={["Estrategia", "CAGR", "Volatilidad", "Sharpe", "Sortino", "Drawdown máx.", "Calmar", "Retorno acumulado", "Turnover anual", "% sin operar", "DSR (N=35)", "Breakeven bps vs 1/N", "ΔSharpe vs 1/N", "IC95 ΔSharpe"]}
          >
            {btRolling.map((r) => (
              <tr
                key={r.estrategia}
                className={r.estrategia === "equal_weight" ? "fila-destacada" : undefined}
              >
                <td><strong>{etiqueta(r.estrategia)}</strong></td>
                <td>{pct(r.cagr)}</td>
                <td>{pct(r.vol)}</td>
                <td>{num(r.sharpe)}</td>
                <td>{num(r.sortino)}</td>
                <td className="neg">{pct(r.max_drawdown)}</td>
                <td>{num(r.calmar)}</td>
                <td>{pct(r.ret_acumulado, 0)}</td>
                <td>{num(r.turnover_anual)}</td>
                <td>{pct(r.pct_rebalanceos_sin_operar, 0)}</td>
                <td>{num(numO(dsrPorEstrategia[r.estrategia]?.dsr))}</td>
                <td>{r.estrategia === "equal_weight" ? "— (ref.)" : breakevenC[r.estrategia] ? (numO(breakevenC[r.estrategia].breakeven_bps_vs_ew) == null ? "sin raíz" : num(numO(breakevenC[r.estrategia].breakeven_bps_vs_ew), 0)) : NA}</td>
                <td>{num(r.sharpe_diff_vs_ew)}</td>
                <td>{r.ic95_lo == null ? NA : `[${num(r.ic95_lo)}, ${num(r.ic95_hi)}]`}</td>
              </tr>
            ))}
          </Table>
          <Callout tono="warn">
            <p>
              <strong>Lectura honesta:</strong> equal weight (Sharpe{" "}
              {num(eq?.sharpe)}, CAGR {pct(eq?.cagr)}) superó en Sharpe a todos
              los optimizadores y a SPY buy &amp; hold ({num(spyBh?.sharpe)}),
              aunque con drawdown profundo ({pct(eq?.max_drawdown)}). Los
              optimizadores sí recortan volatilidad y drawdown —mínima varianza
              llegó a vol {pct(filaBt("min_varianza")?.vol)}—, pero a costa de
              mucho CAGR. Si un optimizador no supera a lo simple fuera de
              muestra, su complejidad no se justifica por rendimiento.
            </p>
          </Callout>

          <h3>Validación fase 5 por universo: DSR, breakeven y bootstrap estacionario</h3>
          <p>
            DSR penaliza haber probado {int(meta.dsr_trials)} configuraciones
            (0.95 ≈ concluyente); breakeven es el costo por nocional que
            empataría el Sharpe con 1/N (negativo = ni a costo cero empata;
            haría falta subsidio). El IC95 estacionario (Politis-Romano,
            bloque medio 21d) contrasta el block fijo: la conclusión no
            depende del esquema.
          </p>
          <Table
            caption="Estrategias clave, ambos universos (rodante, con no-trade τ)"
            headers={["Estrategia", "DSR combined", "DSR etf_clean", "Breakeven bps combined", "Breakeven bps etf_clean", "IC95 estacionario ΔSharpe combined", "IC95 estacionario ΔSharpe etf_clean"]}
          >
            {["equal_weight", "perfil_moderado", "perfil_conservador",
              "perfil_agresivo", "risk_parity", "hrp", "max_sharpe",
              "min_varianza", "SPY_buy_hold", "QQQ_buy_hold"].map((id) => {
              const beC = breakevenC[id];
              const beE = breakevenE[id];
              const stC = statPorEstrategia[id];
              const stE = statE[id];
              const fmtBe = (be: Record<string, Num | string> | undefined) =>
                id === "equal_weight" ? "— (ref.)"
                : !be ? NA
                : numO(be.breakeven_bps_vs_ew) == null ? "sin raíz"
                : num(numO(be.breakeven_bps_vs_ew), 0);
              const fmtIc = (st: Record<string, Num | string> | undefined) =>
                !st || numO(st.ic95_lo_stat) == null ? NA
                : `[${num(numO(st.ic95_lo_stat))}, ${num(numO(st.ic95_hi_stat))}]`;
              return (
                <tr key={id} className={id === "equal_weight" ? "fila-destacada" : undefined}>
                  <td><strong>{etiqueta(id)}</strong></td>
                  <td>{num(numO(dsrPorEstrategia[id]?.dsr))}</td>
                  <td>{num(numO(dsrE[id]?.dsr))}</td>
                  <td>{fmtBe(beC)}</td>
                  <td>{fmtBe(beE)}</td>
                  <td>{fmtIc(stC)}</td>
                  <td>{fmtIc(stE)}</td>
                </tr>
              );
            })}
          </Table>
          <ChartNote>
            En la ablación con OOS común (2016→) ningún DSR etf_clean
            llegó a 0.95 tras {int(meta.dsr_trials)} ensayos; en esta
            corrida semanal etf_clean tiene OOS más largo (2013→) y
            SPY buy &amp; hold sí supera 0.95, sin que eso valide a los
            optimizadores. En combined varios superan 0.95, pero ese
            universo lleva sesgo de supervivencia que el DSR no corrige.
            El costo de 10 bps no explica la derrota frente a 1/N: es el
            Sharpe bruto.
          </ChartNote>

          <h3>Series de pesos OOS: turnover, estabilidad y posiciones</h3>
          <p>
            Resumen de <code>weights_oos/</code> (serie completa por
            estrategia en el repo): rebalanceos mensuales con no-trade
            τ={pct(meta.no_trade_tau, 0)}; estabilidad = correlación media
            entre pesos consecutivos.
          </p>
          <Table
            caption="Resumen de pesos fuera de muestra, ambos universos"
            headers={["Estrategia", "Turnover anual combined", "Turnover anual etf_clean", "% sin operar combined", "% sin operar etf_clean", "Pos. >1% media combined", "Pos. >1% media etf_clean", "Peso máx. último combined", "Estabilidad combined", "Estabilidad etf_clean"]}
          >
            {["equal_weight", "perfil_moderado", "perfil_conservador",
              "perfil_agresivo", "risk_parity", "hrp", "max_sharpe",
              "min_varianza", "max_diversificacion"].map((id) => {
              const pc = uniC?.validacion?.pesos_oos_resumen?.[id];
              const pe = uniE?.validacion?.pesos_oos_resumen?.[id];
              return (
                <tr key={id} className={id === "equal_weight" ? "fila-destacada" : undefined}>
                  <td><strong>{etiqueta(id)}</strong></td>
                  <td>{num(pc?.turnover_anual)}</td>
                  <td>{num(pe?.turnover_anual)}</td>
                  <td>{pct(pc?.pct_rebalanceos_sin_operar, 0)}</td>
                  <td>{pct(pe?.pct_rebalanceos_sin_operar, 0)}</td>
                  <td>{num(pc?.pos_gt_1pct_media, 1)}</td>
                  <td>{num(pe?.pos_gt_1pct_media, 1)}</td>
                  <td>{pct(pc?.peso_max_ultimo)}</td>
                  <td>{num(pc?.estabilidad_pesos, 3)}</td>
                  <td>{num(pe?.estabilidad_pesos, 3)}</td>
                </tr>
              );
            })}
          </Table>

          {(() => {
            const fechas = data.equity_oos.fechas;
            const paso = Math.max(1, Math.floor(fechas.length / 220));
            const idx = fechas.map((_, i) => i).filter((i) => i % paso === 0 || i === fechas.length - 1);
            const etiquetas = idx.map((i) => fechas[i].slice(0, 7));
            const nombres = Object.keys(data.equity_oos.series);
            return (
              <>
                <h3>Curvas de capital fuera de muestra (base 1)</h3>
                <LineChart
                  titulo="Curvas de capital walk-forward por estrategia"
                  etiquetasX={etiquetas}
                  fmt={(v) => num(v, 1)}
                  series={nombres.map((n, i) => ({
                    nombre: etiqueta(n),
                    color: PALETA[i % PALETA.length],
                    valores: idx.map((j) => data.equity_oos.series[n][j]),
                    ancho: n === "equal_weight" ? 2.6 : 1.6,
                  }))}
                />
                <ChartNote>
                  Solo estrategias optimizables (SPY/QQQ buy &amp; hold están en
                  la tabla). Equal weight termina arriba porque carga el
                  universo completo —incluidas las mega-caps ganadoras de hoy—:
                  recuerda el sesgo de supervivencia antes de celebrar.
                </ChartNote>
                <h3>Drawdown fuera de muestra</h3>
                <LineChart
                  titulo="Drawdown walk-forward por estrategia"
                  etiquetasX={etiquetas}
                  fmt={(v) => pct(v, 0)}
                  alto={220}
                  series={nombres.map((n, i) => ({
                    nombre: etiqueta(n),
                    color: PALETA[i % PALETA.length],
                    valores: idx.map((j) => data.equity_oos.drawdown[n][j]),
                    ancho: n === "equal_weight" ? 2.4 : 1.5,
                  }))}
                />
              </>
            );
          })()}

          <h3>Sharpe fuera de muestra según universo y ventana</h3>
          <Table
            caption="Mismo ejercicio, cuatro variantes: la fila «solo acciones» viene inflada por supervivencia"
            headers={["Estrategia", ...Object.keys(data.backtest).map(etiqueta)]}
          >
            {(data.backtest["combinado_rolling"] ?? []).map((r) => (
              <tr key={r.estrategia}>
                <td><strong>{etiqueta(r.estrategia)}</strong></td>
                {Object.keys(data.backtest).map((variante) => {
                  const fila = (data.backtest[variante] ?? []).find(
                    (x) => x.estrategia === r.estrategia,
                  );
                  return <td key={variante}>{num(fila?.sharpe)}</td>;
                })}
              </tr>
            ))}
          </Table>
          <Callout tono="bad">
            <p>
              La variante <strong>solo acciones</strong> muestra los Sharpe más
              altos de la tabla y es la menos creíble: el universo son las
              mega-caps y defensivas que <em>hoy</em> sabemos que ganaron. Un
              inversionista del pasado no conocía esa lista. Interpreta esa
              columna como cota optimista inflada por sesgo de
              supervivencia/selección, no como evidencia de que concentrar en
              acciones sea mejor.
            </p>
          </Callout>
          <MathBlock
            formulas={[
              "En cada rebalanceo t:  μ, Σ se estiman solo con datos < t (rodante 3 años o expandible)",
              "Costo = Σᵢ |wᵢ^{objetivo} − wᵢ^{derivado}| × " + num(meta.costos_bps, 0) + " bps por operación, cargado el primer día; entre rebalanceos los pesos derivan con los precios",
              "Sharpe OOS sobre exceso diario vs serie ^IRX histórica (en cada rebalanceo solo rf anterior a la fecha), retornos ya netos de costos; IC95 = block bootstrap pareado de Sharpe − Sharpe(1/N)",
              "No-trade:  operar solo si max_i |w_derivado,i − w_objetivo,i| > τ (τ=5% adoptado fase 5); turnover anual = rotación mensual media × 12",
              "DSR:  PSR(SR0), SR0 = √V[(1−γ)Φ⁻¹(1−1/N) + γΦ⁻¹(1−1/(Ne))] con N=35 ensayos, V = varianza de Sharpe entre estrategias, corrección skew/kurtosis",
              "Breakeven:  costo c (bps/nocional, igual para ambas) tal que Sharpe_neto(estrategia, c) = Sharpe_neto(1/N, c), resuelto sobre series brutas OOS",
              "Bootstrap estacionario Politis-Romano: longitudes de bloque geométricas (media 21d) con wrap-around; contraste del block fijo",
            ]}
            archivo="src/backtest.py"
            codigo={`        for s in strategies:
            w = _strategy_weights(s, mu, cov, tickers, cfg, rf_t, train,
                                  w_drift, params, cov_regime=cov_regime)
            if (no_trade_tau > 0 and h.sum() > 0
                    and float(np.abs(w - w_drift).max()) <= no_trade_tau):
                w = w_drift.copy()          # no-trade zone: no operar
            traded = float(np.abs(w - w_drift).sum())
            seg_ret[0] = port_growth[0] - 1 - traded * cost_rate`}
            comoLeer="Compara Sharpe y drawdown contra SPY/QQQ y equal weight, no el CAGR solo: ganar más cargando mucho más riesgo no es ganar mejor. Y mira la rotación: el máximo-Sharpe rota mucho más, y cada rotación paga costos reales."
            limitantes={[
              "Sesgo de supervivencia/selección en acciones: la limitante dominante de todo el backtest.",
              "Una sola trayectoria histórica: el orden de los regímenes (crisis, QE, IA) no se repetirá igual; IC95/DSR cuantifican ruido y selección, no un futuro distinto.",
              "Costos simplificados (bps fijos), sin impuestos, sin impacto de mercado ni restricciones de liquidez.",
              "Probar muchos optimizadores y variantes sobre la misma historia invita al sobreajuste por selección: por eso el DSR penaliza N=35 ensayos; aun así no corrige el sesgo de supervivencia.",
            ]}
          />
        </Section>

        {/* ---------------- Ranking ---------------- */}
        <Section
          id="ranking"
          titulo="Ranking de activos"
          intro={
            <p>
              Score compuesto y categorías por reglas explícitas sobre métricas
              del activo. <strong>No es una lista de compra</strong>: es un
              insumo de diagnóstico del optimizador, y hereda todos los sesgos
              del universo.
            </p>
          }
        >
          <Table
            caption={`Ranking completo (${data.ranking.length} activos), ordenado por score`}
            headers={["#", "Activo", "Score", "Categoría", "Ret. esperado", "Sharpe hist.", "Volatilidad", "Drawdown máx.", "Momentum 12−1", "Beta vs SPY", "Corr. con portafolio"]}
          >
            {data.ranking.map((r, i) => (
              <tr key={r.ticker}>
                <td>{i + 1}</td>
                <td><strong>{r.ticker}</strong></td>
                <td>{num(r.score)}</td>
                <td><span className="tag">{etiqueta(r.categoria)}</span></td>
                <td>{pct(r.ret_esperado)}</td>
                <td>{num(r.sharpe_hist)}</td>
                <td>{pct(r.vol)}</td>
                <td className="neg">{pct(r.max_dd)}</td>
                <td className={claseSigno(r.momentum_12_1)}>{pct(r.momentum_12_1)}</td>
                <td>{num(r.beta_spy)}</td>
                <td>{num(r.corr_portafolio)}</td>
              </tr>
            ))}
          </Table>

          <h3>¿Ordena el score el mes siguiente? IC/ICIR cross-sectional (causal)</h3>
          <Table
            caption="Score de fin de mes vs retorno forward del mes siguiente, sin look-ahead"
            headers={["Universo", "IC medio", "IC mediana", "ICIR anualizado", "t", "Meses", "% meses IC>0"]}
          >
            {([["combined", uniC], ["etf_clean", uniE]] as const).map(
              ([nombre, u]) => {
                const icr = u?.validacion?.ranking_ic ?? u?.ranking_ic;
                return (
                  <tr key={nombre}>
                    <td><strong>{nombre}</strong></td>
                    <td>{num(numO(icr?.ic_media), 3)}</td>
                    <td>{num(numO(icr?.ic_mediana), 3)}</td>
                    <td>{num(numO(icr?.icir_anualizado))}</td>
                    <td>{num(numO(icr?.t_stat))}</td>
                    <td>{int(numO(icr?.n_meses))}</td>
                    <td>{pct(numO(icr?.pct_meses_ic_positivo), 0)}</td>
                  </tr>
                );
              },
            )}
          </Table>
          <Callout tono="warn">
            <p>
              <strong>IC no significativo en ningún universo (|t| &lt; 2):</strong>{" "}
              combined ≈ 0 y etf_clean positivo débil en la ventana larga
              de la corrida semanal (en la ablación con OOS común era
              ≈ 0/negativo en ambos). El score ordena el pasado, no
              demuestra ordenar el mes siguiente. Queda como diagnóstico del optimizador, no como
              señal; sus pesos no se re-optimizan contra este IC (sería
              sobreajuste sobre la misma historia).
            </p>
          </Callout>
          <MathBlock
            formulas={[
              "Score = 0.30·z(ret. esperado) + 0.25·z(Sharpe hist.) + 0.15·z(momentum 12−1) − 0.15·z(volatilidad) − 0.15·z(|drawdown máx.|)",
              "IC mensual = Spearman(score_t , retorno forward t→t+1) cross-sectional;  ICIR = media(IC)/std(IC)·√12 ;  t = media/(std/√n_meses)",
              "z(x) = (x − media del universo) / desviación del universo",
            ]}
            archivo="src/ranking.py"
            codigo={`    df["score"] = (0.30 * _z(df.ret_esperado) + 0.25 * _z(df.sharpe_hist)
                   + 0.15 * _z(df.momentum_12_1) - 0.15 * _z(df.vol)
                   - 0.15 * _z(df.max_dd.abs()))`}
            comoLeer="El score es relativo al universo: un activo puede subir en el ranking porque los demás empeoraron. Las categorías salen de reglas sobre cuantiles (beta, volatilidad, correlación, Sharpe), no del score solo."
            limitantes={[
              "Los pesos del score (0.30/0.25/0.15/−0.15/−0.15) son una elección documentada, no un óptimo demostrado.",
              "Momentum y Sharpe histórico miran al pasado del mismo universo con sesgo de supervivencia: los ganadores de hoy encabezan la lista casi por construcción.",
              "Un score alto no implica buen peso en cartera: la correlación con el resto y los topes mandan en el optimizador.",
            ]}
          />
        </Section>

        {/* ---------------- Regímenes y riesgo dinámico ---------------- */}
        <Section
          id="regimenes"
          titulo="Regímenes y riesgo dinámico (score legado de contexto)"
          intro={
            <p>
              Esta sección ya no se presenta como «oportunidad de compra»:
              la validación mostró que el score 0-100{" "}
              <strong>no aporta alfa fuera de muestra</strong>. Lo que sí
              aporta es contexto de régimen y riesgo: probabilidades
              filtradas de un HMM multivariado (log-VIX, vol 21d, crédito
              HYG/IEF, pendiente de curva, absorción), Σ por régimen y vol
              targeting como opciones ablacionadas y apagadas por
              default, y el score legado (tendencia/contrarian/régimen/
              estrés/estacionalidad, pesos-prior 25/20/25/20/10) solo
              como termómetro descriptivo. Corte:{" "}
              {fechaLarga(timing.resumen.as_of)}. Series omitidas:{" "}
              {timing.resumen.series_omitidas?.length
                ? timing.resumen.series_omitidas.join(", ")
                : "ninguna"}.
            </p>
          }
        >
          <h3>Régimen HMM multivariado (fase 4, probabilidades filtradas)</h3>
          <Table
            caption="Probabilidades al corte por panel; defaults de régimen/vol-target apagados tras ablación"
            headers={["Panel", "P(calma)", "P(transición)", "P(estrés)", "Σ régimen default", "Vol target default"]}
          >
            {([["combined", uniC], ["etf_clean", uniE]] as const).map(
              ([nombre, u]) => (
                <tr key={nombre}>
                  <td><strong>{nombre}</strong></td>
                  <td>{pct(u?.regimen?.probs?.calma)}</td>
                  <td>{pct(u?.regimen?.probs?.transicion)}</td>
                  <td>{pct(u?.regimen?.probs?.estres)}</td>
                  <td>{u?.regimen?.enabled ? "sí" : "no (opción)"}</td>
                  <td>{u?.regimen?.vol_target_enabled ? "sí" : "no (inerte a σ=10%)"}</td>
                </tr>
              ),
            )}
          </Table>
          <ChartNote>
            Ojo: las probabilidades dependen del panel de absorción y las
            etiquetas calma/transición son frágiles (en la ablación el
            estado transición casi nunca dominó: en la práctica 2
            estados). Σ por régimen mejoró MaxDD en ambos universos pero
            no cumplió el umbral pre-declarado; no se movieron los
            umbrales a posteriori.
          </ChartNote>
          <div className="grid grid-2">
            <div className="card">
              <h3>Score legado de contexto SPY: {score(timing.resumen.score)} / 100</h3>
              <div className="gauge" aria-hidden="true">
                <div className="gauge-track">
                  <div
                    className="gauge-marker"
                    style={{ left: `${Math.min(Math.max(timing.resumen.score ?? 0, 0), 100)}%` }}
                  />
                </div>
                <div className="gauge-scale"><span>0 · contexto adverso</span><span>50</span><span>100 · contexto favorable</span></div>
              </div>
              <p>
                Percentil histórico {num(timing.resumen.percentil_historico, 0)}{" "}
                desde {timing.historia.fechas[0]}. Es un termómetro de
                contexto, no una señal: la validación de abajo muestra que
                el score apenas ordena el futuro (IC ~0 o negativo).
              </p>
            </div>
            <div className="card">
              <h3>Componentes (0–100) y su peso-prior</h3>
              <HBars
                max={100}
                fmt={(v) => score(v)}
                datos={[
                  { etiqueta: "Tendencia", valor: timing.resumen.componentes["tendencia"], nota: "· peso 25%" },
                  { etiqueta: "Contrarian", valor: timing.resumen.componentes["contrarian"], nota: "· peso 20%" },
                  { etiqueta: "Régimen HMM", valor: timing.resumen.componentes["regimen"], nota: "· peso 25%" },
                  { etiqueta: "Estrés macro/geo", valor: timing.resumen.componentes["estres"], nota: "· peso 20%" },
                  { etiqueta: "Estacionalidad", valor: timing.resumen.componentes["estacionalidad"], nota: "· peso 10%" },
                ]}
              />
            </div>
          </div>

          <h3>Régimen HMM legado del score (log-VIX + vol 21d, filtrado)</h3>
          <div className="grid grid-3">
            {(["calma", "transicion", "estres"] as const).map((estado, i) => (
              <Stat
                key={estado}
                etiqueta={`P(${etiqueta(estado)})`}
                valor={pct(timing.resumen.probs[estado])}
                nota={`Estado: μ anual ${pct(timing.resumen.hmm.mu_ann[i], 0)} · vol anual ${pct(timing.resumen.hmm.vol_ann[i], 0)} · persistencia ${pct(timing.resumen.hmm.transicion[i]?.[i], 0)}`}
              />
            ))}
          </div>
          <ChartNote>
            HMM gaussiano de 3 estados (features: log-VIX y volatilidad realizada de 21 días), EM
            propio, reentrenado trimestralmente con ventana expandible sobre{" "}
            {int(timing.resumen.hmm.n_train)} observaciones; estados ordenados
            por volatilidad. Las etiquetas calma/transición/estrés son una
            lectura posterior, no un descubrimiento: son inestables entre
            reentrenamientos.
          </ChartNote>

          <h3>Historia del score y de SPY</h3>
          <LineChart
            titulo="Historia mensual del score legado de contexto"
            etiquetasX={timing.historia.fechas.map((f) => f.slice(0, 7))}
            fmt={(v) => num(v, 0)}
            alto={240}
            series={[
              { nombre: "Score legado (contexto)", color: PALETA[0], valores: timing.historia.score, ancho: 2.2 },
            ]}
          />
          <LineChart
            titulo="SPY y probabilidades de régimen"
            etiquetasX={timing.historia.fechas.map((f) => f.slice(0, 7))}
            fmt={(v) => pct(v, 0)}
            alto={200}
            min={0}
            max={1}
            series={[
              { nombre: "P(calma)", color: PALETA[6], valores: timing.historia.p_calma },
              { nombre: "P(transición)", color: PALETA[1], valores: timing.historia.p_transicion },
              { nombre: "P(estrés)", color: PALETA[3], valores: timing.historia.p_estres },
            ]}
          />
          {(() => {
            const spy0 = timing.historia.spy.find((v) => v != null) ?? 1;
            return (
              <LineChart
                titulo="SPY rebasado a 100 al inicio de la historia del score"
                etiquetasX={timing.historia.fechas.map((f) => f.slice(0, 7))}
                fmt={(v) => num(v, 0)}
                alto={200}
                series={[
                  {
                    nombre: "SPY (rebasado a 100)",
                    color: PALETA[2],
                    valores: timing.historia.spy.map((v) => (v == null ? null : (v / spy0) * 100)),
                    ancho: 2,
                  },
                ]}
              />
            );
          })()}
          <ChartNote>
            El score oscila en una banda estrecha frente a un SPY que se
            multiplica: visualmente ya se intuye el veredicto — el score no
            anticipa los grandes movimientos, a lo sumo describe el clima.
          </ChartNote>

          <h3>Validación walk-forward de reglas (con costos de {num(meta.costos_bps, 0)} bps)</h3>
          <Table
            caption={`Reglas sobre SPY, ${timing.historia.fechas[0]} → ${timing.resumen.as_of}`}
            headers={["Regla", "CAGR", "Volatilidad", "Sharpe", "Drawdown máx.", "Retorno total", "Rotación mensual", "% invertido", "Aportado (DCA)", "Valor final (DCA)"]}
          >
            {timing.validacion.map((r) => (
              <tr key={r.regla} className={r.regla === "buy_hold" ? "fila-destacada" : undefined}>
                <td><strong>{etiqueta(r.regla)}</strong></td>
                <td>{pct(r.cagr)}</td>
                <td>{pct(r.vol)}</td>
                <td>{num(r.sharpe)}</td>
                <td className="neg">{pct(r.maxdd)}</td>
                <td>{pct(r.retorno_total, 0)}</td>
                <td>{pct(r.rotacion_mensual)}</td>
                <td>{pct(r.pct_invertido, 0)}</td>
                <td>{usd(r.aportado)}</td>
                <td>{usd(r.valor_final)}</td>
              </tr>
            ))}
          </Table>
          <Callout tono="warn">
            <p>
              <strong>Veredicto honesto:</strong> el score legado{" "}
              <strong>no aporta alfa fuera de muestra</strong>. Escalar la
              exposición con el score: Sharpe {num(escala?.sharpe)} vs{" "}
              {num(bh?.sharpe)} de buy &amp; hold, CAGR {pct(escala?.cagr)} vs{" "}
              {pct(bh?.cagr)}, drawdown {pct(escala?.maxdd)} vs{" "}
              {pct(bh?.maxdd)}, con exposición media{" "}
              {pct(escala?.pct_invertido, 0)}. Recorta volatilidad y drawdown a
              costa de rendimiento —útil como contexto de riesgo, no como
              señal de compra—. Por eso esta sección es de regímenes y
              riesgo dinámico, no de oportunidad. El IC de Spearman
              score→retorno futuro es ~0 o
              negativo (1 m: {num(ic["fwd_1m"])}; 3 m: {num(ic["fwd_3m"])};
              6 m: {num(ic["fwd_6m"])}; etiquetas solapadas en 3/6 m, así que
              incluso su significancia está inflada) y los quintiles de score
              no son monótonos.
            </p>
          </Callout>

          <h3>Estacionalidad mensual de SPY (descriptiva)</h3>
          <DivergingBars
            titulo="Retorno mensual medio de SPY por mes calendario"
            fmt={(v) => pct(v, 0)}
            datos={timing.estacionalidad.map((e) => ({
              etiqueta: ["ene", "feb", "mar", "abr", "may", "jun", "jul", "ago", "sep", "oct", "nov", "dic"][e.mes - 1],
              valor: e.media,
            }))}
          />
          <Table
            headers={["Mes", "n", "Media", "Mediana", "% meses positivos", "t", "Media encogida (la que entra al score)"]}
          >
            {timing.estacionalidad.map((e) => (
              <tr key={e.mes}>
                <td><strong>{["Enero", "Febrero", "Marzo", "Abril", "Mayo", "Junio", "Julio", "Agosto", "Septiembre", "Octubre", "Noviembre", "Diciembre"][e.mes - 1]}</strong></td>
                <td>{int(e.n)}</td>
                <td className={claseSigno(e.media)}>{pct(e.media)}</td>
                <td className={claseSigno(e.mediana)}>{pct(e.mediana)}</td>
                <td>{pct(e.pct_positivo, 0)}</td>
                <td>{num(e.t_stat)}</td>
                <td className={claseSigno(e.media_encogida)}>{pct(e.media_encogida)}</td>
              </tr>
            ))}
          </Table>
          <ChartNote>
            Con ~17 observaciones por mes, casi todo esto es probablemente
            ruido (múltiples pruebas: algún mes parecerá «bueno» por azar).
            Por eso entra al score encogida y con peso de solo 10%, como prior
            débil.
          </ChartNote>

          <h3>Subseñales de estrés macro/geo (proxies de mercado)</h3>
          <p>
            100 = sin estrés. Último valor al{" "}
            {fechaLarga(timing.subsenales_estres.ultima_fecha)}. Son proxies
            indirectos —precios, no eventos—: VIX, crédito, oro, petróleo,
            dólar y curva reaccionan a todo, no solo a geopolítica.
          </p>
          <HBars
            max={100}
            fmt={(v) => score(v)}
            datos={Object.entries(timing.subsenales_estres.ultimo).map(([k, v]) => ({
              etiqueta: etiqueta(k), valor: v,
            }))}
          />
          <LineChart
            titulo="Subseñales de estrés, historia mensual"
            etiquetasX={timing.subsenales_estres.mensual.fechas.map((f) => f.slice(0, 7))}
            fmt={(v) => num(v, 0)}
            alto={240}
            min={0}
            max={100}
            series={Object.entries(timing.subsenales_estres.mensual.series).map(
              ([k, valores], i) => ({
                nombre: etiqueta(k), color: PALETA[i % PALETA.length], valores, ancho: 1.4,
              }),
            )}
          />

          <h3>Score por activo (mismo marco, por ticker)</h3>
          <div className="grid grid-2">
            <div>
              <h4>Top {timing.resumen.top_activos.length}</h4>
              <Table headers={["Activo", "Score", "Tendencia", "Contrarian", "Drawdown", "Mom. 12−1", "RSI"]}>
                {timing.resumen.top_activos.map((a) => (
                  <tr key={a.ticker}>
                    <td><strong>{a.ticker}</strong></td>
                    <td>{score(a.score)}</td>
                    <td>{score(a.tendencia)}</td>
                    <td>{score(a.contrarian)}</td>
                    <td className="neg">{pct(a.drawdown)}</td>
                    <td className={claseSigno(a.mom_12_1)}>{pct(a.mom_12_1)}</td>
                    <td>{num(a.rsi, 0)}</td>
                  </tr>
                ))}
              </Table>
            </div>
            <div>
              <h4>Bottom {timing.resumen.bottom_activos.length}</h4>
              <Table headers={["Activo", "Score", "Tendencia", "Contrarian", "Drawdown", "Mom. 12−1", "RSI"]}>
                {timing.resumen.bottom_activos.map((a) => (
                  <tr key={a.ticker}>
                    <td><strong>{a.ticker}</strong></td>
                    <td>{score(a.score)}</td>
                    <td>{score(a.tendencia)}</td>
                    <td>{score(a.contrarian)}</td>
                    <td className="neg">{pct(a.drawdown)}</td>
                    <td className={claseSigno(a.mom_12_1)}>{pct(a.mom_12_1)}</td>
                    <td>{num(a.rsi, 0)}</td>
                  </tr>
                ))}
              </Table>
            </div>
          </div>
          <details className="plain">
            <summary>Ver score de los {timing.scores_activos.length} activos</summary>
            <Table headers={["Activo", "Score", "Tendencia", "Contrarian", "Drawdown", "Mom. 12−1", "RSI"]}>
              {timing.scores_activos.map((a) => (
                <tr key={a.ticker}>
                  <td><strong>{a.ticker}</strong></td>
                  <td>{score(a.score)}</td>
                  <td>{score(a.tendencia)}</td>
                  <td>{score(a.contrarian)}</td>
                  <td className="neg">{pct(a.drawdown)}</td>
                  <td className={claseSigno(a.mom_12_1)}>{pct(a.mom_12_1)}</td>
                  <td>{num(a.rsi, 0)}</td>
                </tr>
              ))}
            </Table>
          </details>

          <MathBlock
            formulas={[
              "Score = 0.25·tendencia + 0.20·contrarian + 0.25·régimen + 0.20·estrés + 0.10·estacionalidad  (pesos-prior)",
              "Tendencia = ½[50 + 50·tanh((P/MA200 − 1)/0.10) + 50 + 50·tanh(momentum 12−1 / 0.20)]",
              "Contrarian = media de: drawdown desde máximo (escalado a 30%), 100 − RSI(14), extensión vs MA50 (z, tanh)",
              "Régimen: HMM gaussiano 3 estados; P(estado_t | datos ≤ t) por algoritmo forward (filtrada, nunca suavizada)",
              "Σ por régimen:  Σ_t = Σ_k p_k(t)·Σ_k ,  Σ_k ponderada por p filtradas históricas y encogida 50% a la Σ base",
              "Vol targeting:  s = min(1, σ_target/σ_p) con σ_target=10% ,  w = s·w_base + (1−s)·e_SHY  (inerte sobre el moderado en ablación)",
              "Estacionalidad encogida:  media_mes · n/(n + 24), solo con meses completos ≤ t",
            ]}
            archivo="src/regime.py · src/timing.py"
            codigo={`def probs_at(probs, date):
    # probabilidad filtrada vigente ANTES de date (sin look-ahead)
    past = probs[probs.index < date]
    return past.iloc[-1].values if len(past) else None

def vol_target_weights(w, cov, tickers, cfg, safe="SHY"):
    sigma_p = sqrt(w @ cov.values @ w)
    s = min(1.0, target / sigma_p)
    out = s * w; out[tickers.index(safe)] += 1 - s
    return out, s

def trend_score(price: pd.Series) -> pd.Series:
    ma200 = price.rolling(200).mean()
    dist = price / ma200 - 1
    mom121 = price.shift(21) / price.shift(252) - 1
    s_ma = 50 + 50 * np.tanh(dist / 0.10)
    s_mom = 50 + 50 * np.tanh(mom121 / 0.20)
    return (s_ma + s_mom) / 2

    def filtered_probs(self, X):
        """P(estado_t | datos <= t): solo forward, apto para señales."""
        alpha, _, _, _ = self._forward(self._log_emission(X))
        return alpha`}
            comoLeer="Tendencia y contrarian tiran en direcciones opuestas a propósito (seguir la tendencia vs comprar la caída); el score es el compromiso ponderado. Que el compromiso no ordene el futuro (IC ~0) es el resultado, no un bug."
            limitantes={[
              "Sin alfa fuera de muestra demostrada: IC ~0 o negativo y quintiles no monótonos; reducir exposición recorta drawdown pero cuesta CAGR.",
              "Las etiquetas de régimen HMM son inestables entre reentrenamientos y el número de estados (3) es una elección, no un descubrimiento.",
              "Estacionalidad con ~17 observaciones por mes: probablemente ruido; múltiples pruebas inflan los hallazgos aparentes.",
              "Los proxies geopolíticos son indirectos (precios, no eventos) y reaccionan a todo, no solo a geopolítica.",
              "Pesos del score = priors documentados, no óptimos; una sola fuente de datos, costos simplificados, sin impuestos.",
            ]}
          />
        </Section>

        {/* ---------------- Metodología ---------------- */}
        <Section
          id="metodologia"
          titulo="Metodología y limitaciones"
          intro={
            <p>
              Principios del sistema: robustez &gt; complejidad, sin
              look-ahead, costos reales, incertidumbre cuantificada,
              comparación permanente contra estrategias simples, ablación
              por fases con criterios pre-declarados y ninguna operación
              real automática. La complejidad v2 ya entró a examen —y en
              su mayoría no pasó a default—: ver Veredicto v2.
            </p>
          }
        >
          <h3>Pipeline</h3>
          <ol>
            <li>
              <strong>Datos:</strong> {meta.fuente_datos}. Dos universos
              semanales: combined ({meta.etfs.length} ETFs +{" "}
              {meta.stocks.length} acciones mega-cap/defensivas, comparable
              con v1 pero con sesgo de supervivencia) y etf_clean (18 ETFs
              sin acciones ni doble exposición SPY/QQQ↔mega-caps),
              benchmarks {meta.benchmarks.join(" y ")}. Ventana de
              estimación de 5 años para μ/Σ de la cartera actual.
            </li>
            <li>
              <strong>EDA y pruebas:</strong> ratios, drawdown y pruebas
              Jarque-Bera, ADF, KPSS, Ljung-Box y ARCH-LM por activo (apéndice).
            </li>
            <li>
              <strong>μ y Σ (defaults v1):</strong> rendimiento esperado
              encogido 70% hacia un ancla del 8% nominal + tilt de momentum
              12−1, techo 16%; Σ Ledoit-Wolf. Opciones v2 ablacionadas sin
              adopción: priors por clase, Black-Litterman con views de
              momentum, compresión tanh, Σ Marchenko-Pastur denoised e
              híbridos EWMA/GARCH + correlación denoised, diagnóstico PCA.
            </li>
            <li>
              <strong>Optimizadores y perfiles:</strong> mínima varianza,
              máximo Sharpe, risk parity, HRP (exento de min_weight),
              máxima diversificación, equal weight y perfiles por utilidad
              con entropía (SLSQP default); motores cvxpy con penalización
              de turnover/L2, robusto SOCP, mean-CVaR y NCO como columnas
              extra. Long-only, topes consolidados sector/clase y
              posición mínima 1% sin polvo en perfiles (script de
              verificación en cada corrida).
            </li>
            <li>
              <strong>Riesgo y Monte Carlo:</strong> VaR/CVaR histórico,
              paramétrico y EVT POT-GPD, backtest causal de VaR
              (Kupiec/Christoffersen), atribución por factores proxy,
              contribuciones al riesgo, estrés histórico y 50.000
              trayectorias por cuatro métodos (normal/t/bootstrap/FHS
              GARCH), semilla {int(meta.seed)}.
            </li>
            <li>
              <strong>Validación:</strong> walk-forward mensual sin
              look-ahead con costos de {num(meta.costos_bps, 0)} bps y
              no-trade τ={pct(meta.no_trade_tau, 0)}, en ambos universos
              (más solo-ETFs/solo-acciones combined) y ventanas rodante/
              expandible, contra SPY/QQQ y 1/N; IC95 block + estacionario,
              DSR con {int(meta.dsr_trials)} ensayos, breakeven de costos
              vs 1/N, series de pesos OOS e IC/ICIR del ranking.
            </li>
            <li>
              <strong>Regímenes:</strong> HMM multivariado filtrado
              (log-VIX, vol 21d, crédito, curva, absorción), Σ por régimen
              y vol targeting como opciones apagadas; score 0-100 legado
              de contexto, validado sin alfa demostrada.
            </li>
          </ol>

          <h3>Supuestos etiquetados</h3>
          <ul>
            <li>
              Capital de referencia <strong>ilustrativo</strong>:{" "}
              {usd(meta.capital_usd_ilustrativo)} (para montos y acciones
              estimadas; no es capital real de nadie).
            </li>
            <li>
              Tasa libre de riesgo: {meta.rf_label} ({pct(meta.rf, 2)}).
            </li>
            <li>Costos: {num(meta.costos_bps, 0)} bps por operación sobre Σ|Δw| vs pesos derivados (5 de costo + 5 de slippage); no-trade τ={pct(meta.no_trade_tau, 0)}.</li>
            <li>Ensayos para DSR: {int(meta.dsr_trials)} configuraciones evaluadas en la ablación v1/v2 (conteo documentado en config).</li>
            <li>Semilla aleatoria fija: {int(meta.seed)} (reproducibilidad, no verdad).</li>
            <li>Fuente única de datos, sin validación cruzada con una segunda fuente.</li>
          </ul>

          <h3>Limitaciones (léelas antes que cualquier cifra)</h3>
          <div className="limitantes">
            <ul>
              <li>
                <strong>Sesgo de supervivencia/selección:</strong> las acciones
                son mega-caps y defensivas conocidas hoy, elegidas con
                retrospectiva; todo backtest que las incluye es una cota
                optimista, y la variante solo-acciones está especialmente inflada.
              </li>
              <li>
                <strong>Doble exposición:</strong> SPY/QQQ y los ETFs
                sectoriales ya contienen a esas mega-caps.
              </li>
              <li>
                <strong>μ es el insumo más frágil:</strong> media histórica
                encogida + momentum; el pasado no predice el futuro y ningún
                rendimiento esperado está garantizado.
              </li>
              <li>
                <strong>Veredictos negativos incluidos:</strong> la
                complejidad v2 no venció a equal weight en Sharpe fuera de
                muestra en ningún universo, el score legado no aporta alfa
                y el IC del ranking es ~0; esta página los muestra en vez
                de esconderlos. Defaults cambiados solo con evidencia
                (HRP sin poda de polvo, no-trade τ=5%).
              </li>
              <li>Factores = proxies ETF (no Fama-French); GARCH univariado en FHS/híbridos (sin DCC); etiquetas de régimen HMM frágiles entre paneles; sin impuestos ni restricciones de bróker; costos simplificados.</li>
              <li>Una sola trayectoria histórica OOS: DSR/IC95 cuantifican selección y ruido, no un futuro con otro orden de regímenes.</li>
              <li>Datos gratuitos de una sola fuente ({meta.fuente_datos}), sin segunda fuente de contraste.</li>
              <li>
                Contenido educativo y de investigación: no es asesoría
                financiera personalizada ni una recomendación de compra/venta,
                y no se ejecutan operaciones reales automáticas.
              </li>
            </ul>
          </div>

          <MathBlock
            formulas={[
              "μ = 0.30·μ_histórica + 0.70·8% + clip(z_momentum·2 pp, −4 pp, +4 pp), acotada a [−2%, 16%]",
              "Σ_Ledoit-Wolf = (1 − δ)·Σ_muestral + δ·(traza(Σ)/p)·I ,  δ estimado óptimo en sentido Frobenius",
              "Diagnóstico: número de condición κ(Σ) = λ_máx/λ_mín — cuanto mayor, más inestable invertir Σ",
            ]}
            archivo="src/covariance.py"
            codigo={`    mu_hist = returns.mean() * TD
    # ancla de largo plazo 8% nominal: encoger solo hacia la media del
    # universo no corrige un quinquenio alcista completo
    mu = (1 - shrink) * mu_hist + shrink * 0.08
    if len(returns) > TD:
        mom = (1 + returns.iloc[-TD:-21]).prod() - 1  # 12-1 meses
        z = (mom - mom.mean()) / (mom.std() or 1)
        mu = mu + (z * momentum_weight).clip(-0.04, 0.04)
    # techo/piso prudentes: medias históricas de 5 años alcistas no son pronóstico
    return mu.clip(-0.02, 0.16)`}
            comoLeer="Encoger μ hacia un ancla sobria y estabilizar Σ con Ledoit-Wolf son defensas contra el error de estimación, no garantías: si el ancla o la ventana están mal, el sesgo entra igual, solo que más suave."
            limitantes={[
              "El ancla del 8%, el encogimiento del 70% y el techo del 16% son juicios documentados en config.yaml, no constantes de la naturaleza.",
              "Ledoit-Wolf asume una estructura de encogimiento hacia identidad escalada; en crisis las correlaciones reales se disparan de otra forma.",
              "La ventana de 5 años mezcla regímenes distintos como si fueran uno solo.",
            ]}
          />
        </Section>

        {/* ---------------- Apéndice ---------------- */}
        <Section
          id="apendice"
          titulo="Apéndice: covarianza y EDA"
          intro={
            <p>
              Diagnóstico de los estimadores de covarianza y resumen
              estadístico por activo. Jarque-Bera rechaza normalidad (p &lt;
              0.05) en{" "}
              {data.eda.filter((e) => e.jb_p != null && e.jb_p < 0.05).length} de{" "}
              {data.eda.length} activos: las colas pesadas son la norma, de ahí
              la t-Student y el bootstrap en Monte Carlo.
            </p>
          }
        >
          <Table
            caption="Estimadores de covarianza (anualizados)"
            headers={["Estimador", "Nº de condición", "Eigenvalor mín.", "Eigenvalor máx.", "Vol. media implícita"]}
          >
            {data.covarianza.map((c) => (
              <tr key={c.estimador}>
                <td><strong>{etiqueta(c.estimador)}</strong></td>
                <td>{int(c.condicion)}</td>
                <td>{num(c.eigen_min, 4)}</td>
                <td>{num(c.eigen_max)}</td>
                <td>{pct(c.vol_media_implicita)}</td>
              </tr>
            ))}
          </Table>
          <ChartNote>
            La covarianza muestral está mal condicionada (κ enorme): invertirla
            tal cual amplifica ruido. Ledoit-Wolf reduce κ en más de un orden
            de magnitud y sigue siendo el default; MP/EWMA-denoised (v2) se
            muestran como contraste y no pasaron la ablación a default.
          </ChartNote>
          <details className="plain">
            <summary>Ver EDA completo ({data.eda.length} activos)</summary>
            <Table
              headers={["Activo", "Obs.", "Ret. anual hist.", "Vol. anual", "Skew", "Kurtosis exc.", "Drawdown máx.", "Sharpe", "Sortino", "Calmar", "Omega", "Beta SPY", "Alfa anual", "JB p", "ADF p", "KPSS p", "Ljung-Box p", "ARCH-LM p"]}
            >
              {data.eda.map((e) => (
                <tr key={e.ticker}>
                  <td><strong>{e.ticker}</strong></td>
                  <td>{int(e.obs)}</td>
                  <td>{pct(e.ret_anual)}</td>
                  <td>{pct(e.vol_anual)}</td>
                  <td>{num(e.skew)}</td>
                  <td>{num(e.kurtosis_exceso, 1)}</td>
                  <td className="neg">{pct(e.max_drawdown)}</td>
                  <td>{num(e.sharpe)}</td>
                  <td>{num(e.sortino)}</td>
                  <td>{num(e.calmar)}</td>
                  <td>{num(e.omega)}</td>
                  <td>{num(e.beta_spy)}</td>
                  <td className={claseSigno(e.alpha_anual)}>{pct(e.alpha_anual)}</td>
                  <td>{num(e.jb_p, 3)}</td>
                  <td>{num(e.adf_p, 3)}</td>
                  <td>{num(e.kpss_p, 3)}</td>
                  <td>{num(e.ljungbox10_p, 3)}</td>
                  <td>{num(e.archlm5_p, 3)}</td>
                </tr>
              ))}
            </Table>
            <ChartNote>
              p-valores tal como salen del pipeline (0.000 = &lt; 0.0005, no
              cero exacto). ADF/KPSS se aplican a retornos; Ljung-Box y ARCH-LM
              detectan autocorrelación y heterocedasticidad que los modelos
              iid ignoran.
            </ChartNote>
          </details>
        </Section>
      </main>

      <footer>
        <div className="disclaimer" role="note">
          <p>
            <strong>Contenido educativo y de investigación. No es asesoría
            financiera personalizada</strong> ni una recomendación de compra o
            venta. Ningún rendimiento está garantizado; los rendimientos
            esperados y escenarios son estimaciones de modelo con
            incertidumbre alta. El capital de{" "}
            {usd(meta.capital_usd_ilustrativo)} es ilustrativo.
          </p>
        </div>
        <p>
          Fuente de datos: {meta.fuente_datos}. Corte de datos{" "}
          {fechaLarga(meta.as_of)}; regímenes al {fechaLarga(meta.timing_as_of)};
          datos generados el {meta.generated_at_utc.slice(0, 10)} (UTC).
          Semilla: {int(meta.seed)}. Costos modelados:{" "}
          {num(meta.costos_bps, 0)} bps por nocional operado, no-trade
          τ={pct(meta.no_trade_tau, 0)}, DSR con {int(meta.dsr_trials)} ensayos.
          {meta.config_sha256
            ? ` Hash de configuración: ${meta.config_sha256.slice(0, 12)}…`
            : ""}
        </p>
        <p>
          Código, informes y metodología completa:{" "}
          <a href="https://github.com/FerAmbriz/quant-portfolio">
            github.com/FerAmbriz/quant-portfolio
          </a>
          . Esta página solo renderiza <code>frontend/data/latest.json</code>,
          generado por el pipeline; ninguna cifra se escribe a mano aquí.
        </p>
      </footer>
    </>
  );
}
