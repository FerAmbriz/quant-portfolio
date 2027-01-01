"use client";
// Publicación interactiva de investigación cuantitativa.
// Única fuente de cifras: frontend/data/latest.json (pipeline Python).
// Aquí no se calculan modelos: solo se ordena, etiqueta y visualiza.
import { useEffect, useMemo, useState } from "react";
import { data, etiqueta, type BacktestRow, type BloqueUniverso } from "../lib/data";
import { fechaLarga, int, num, pct, score as fmtScore, usd } from "../lib/format";
import {
  Accordion, AnchorButton, CodeBlock, DataTable, Segmented, Sparkbar,
} from "../components/ui";
import { ForestPlot, FrontierScatter, RiskDumbbell, TurnoverScatter } from "../components/charts/ablation";
import { FactorBars, MonteCarloFan, ReturnDistribution, VarBacktestPanel, WealthDrawdown } from "../components/charts/risk";
import { RankingIc, RegimePanel, TurnoverDsrBreakeven, WeightsStack } from "../components/charts/series";
import { C, EmptyState, fmtNum, fmtPct, fmtSigned, isNum } from "../components/charts/infra";
import { AssetModule } from "../components/asset-module";
import { ContrastSection } from "../components/contrast";
import { EstimationSection, RegistrySection } from "../components/registry";
import { AlgoFichas, VarTip } from "../components/explain";
import { DisplayMath } from "../components/math";
import { PboChart } from "../components/charts/asset";

type Universe = "etf_clean" | "combined";
const SECTIONS = [
  ["resumen", "00 Resumen ejecutivo"],
  ["construccion", "01 Construcción"],
  ["estimacion", "02 Estimación"],
  ["riesgo", "03 Riesgo"],
  ["montecarlo", "04 Monte Carlo"],
  ["oos", "05 Fuera de muestra"],
  ["validacion", "06 Validación"],
  ["regimenes", "07 Regímenes"],
  ["activo", "08 Asset-Level Research"],
  ["contraste", "08b Contraste: activo vs portafolio"],
  ["registro", "09 Registro"],
  ["apendice", "10 Apéndice"],
] as const;

function SectionHead({ no, id, title }: { no: string; id: string; title: string }) {
  return (
    <div className="section-head">
      <span className="sec-no">{no}</span>
      <h2>{title}</h2>
      <AnchorButton id={id} />
    </div>
  );
}

function MathAccordion({ children }: { children: React.ReactNode }) {
  return <Accordion title="Matemáticas, código y limitantes">{children}</Accordion>;
}
function Limits({ children }: { children: React.ReactNode }) {
  return (
    <div className="limit-box">
      <strong>Limitantes.</strong> {children}
    </div>
  );
}

export default function Page() {
  const [universe, setUniverse] = useState<Universe>("etf_clean");
  const [perfilId, setPerfilId] = useState("perfil_moderado");
  const [navOpen, setNavOpen] = useState(false);
  const [activeSection, setActiveSection] = useState("resumen");

  useEffect(() => {
    const obs = new IntersectionObserver(
      (entries) => {
        for (const e of entries) if (e.isIntersecting) setActiveSection(e.target.id);
      },
      { rootMargin: "-25% 0px -65% 0px" },
    );
    for (const [id] of SECTIONS) {
      const el = document.getElementById(id);
      if (el) obs.observe(el);
    }
    return () => obs.disconnect();
  }, []);

  const v2 = data.v2;
  const uni: BloqueUniverso | null = v2?.universos?.[universe] ?? null;
  const combined: BloqueUniverso | null = v2?.universos?.combined ?? null;
  const etfClean: BloqueUniverso | null = v2?.universos?.etf_clean ?? null;

  const perfiles = uni?.perfiles ?? data.perfiles;
  const optimizadores = uni?.optimizadores ?? data.optimizadores;
  const motores = uni?.motores ?? [];
  const backtest: BacktestRow[] = uni?.backtest_rolling
    ?? data.backtest.combinado_rolling ?? [];
  const asignacion = uni?.asignacion_moderado?.length
    ? uni.asignacion_moderado : data.asignacion_moderado;
  const riesgo = (uni?.riesgo ?? data.riesgo) as Record<string, unknown> | null;
  const montecarlo = uni?.montecarlo?.length ? uni.montecarlo : data.montecarlo;
  const equity = uni?.equity_oos ?? (universe === "combined" ? data.equity_oos : null);
  const validacion = uni?.validacion ?? null;
  const factores = (uni?.factores ?? []) as Record<string, number | string | null>[];

  const bt = (rows: BacktestRow[] | undefined, id: string) =>
    rows?.find((r) => r.estrategia === id);
  const ewC = bt(combined?.backtest_rolling, "equal_weight");
  const modC = bt(combined?.backtest_rolling, "perfil_moderado");
  const ewE = bt(etfClean?.backtest_rolling, "equal_weight");
  const modE = bt(etfClean?.backtest_rolling, "perfil_moderado");
  const spyC = bt(combined?.backtest_rolling, "SPY_buy_hold");
  const perfilSel = perfiles.find((p) => p.id === perfilId) ?? perfiles[1] ?? perfiles[0];
  const maxPeso = Math.max(0.01, ...asignacion.map((a) => a.peso ?? 0));
  const maxContrib = Math.max(0.01, ...asignacion.map((a) => a.contrib_riesgo ?? 0));
  const timing = data.timing;
  const probs = timing.resumen.probs ?? {};
  const regimenDominante = Object.entries(probs)
    .sort((a, b) => (b[1] ?? 0) - (a[1] ?? 0))[0];

  const nav = (
    <nav className={`sidenav${navOpen ? " open" : ""}`} aria-label="Secciones">
      <div className="brand">Sistema Cuantitativo de Portafolios</div>
      <div className="brand-sub">Investigación · no asesoría</div>
      {SECTIONS.map(([id, label]) => (
        <a key={id} href={`#${id}`}
          className={activeSection === id ? "active" : undefined}
          onClick={() => setNavOpen(false)}>
          {label}
        </a>
      ))}
      <div className="nav-meta">
        Corte <span className="mono">{data.meta.as_of}</span><br />
        Semilla <span className="mono">{data.meta.seed}</span><br />
        Config <span className="mono">{(data.meta.config_sha256 ?? "").slice(0, 10)}…</span>
      </div>
    </nav>
  );

  return (
    <div className="shell">
      {nav}
      <div className="main">
        <div className="topbar">
          <button className="icon-btn" aria-label="Abrir navegación"
            onClick={() => setNavOpen(!navOpen)}>☰</button>
          <span className="brand">Sistema Cuantitativo</span>
        </div>

        <div className="meta-bar">
          <span>Corte de datos <b className="mono">{fechaLarga(data.meta.as_of)}</b></span>
          <span>^IRX <b className="mono">{pct(data.meta.rf, 2)}</b></span>
          <span>no-trade τ <b className="mono">{pct(data.meta.no_trade_tau ?? 0.05, 0)}</b></span>
          <span>DSR N (registro) <b className="mono">{int(data.meta.dsr_trials ?? 35)}</b></span>
          <span>Costos <b className="mono">{int(data.meta.costos_bps)} bps/op.</b></span>
          <span>
            Series frescas Yahoo{" "}
            <b className="mono">
              {data.meta.data_sources
                ? `${data.meta.data_sources.yahoo_fresh ?? 0} frescas · ${data.meta.data_sources.cache ?? 0} caché`
                : "—"}
            </b>
          </span>
          <span className="spacer" />
          <Segmented ariaLabel="Universo" value={universe} onChange={setUniverse}
            options={[
              { value: "etf_clean", label: "etf_clean (limpio)" },
              { value: "combined", label: "combined (v1)" },
            ]} />
        </div>

        <section id="resumen" style={{ paddingTop: 8 }}>
          <SectionHead no="00" id="resumen" title="Research Executive Summary" />
        <header className="hero">
          <div className="kicker">Quantitative research · ablación fuera de muestra</div>
          <h1>Lo simple le ganó a lo complejo. Esto es la evidencia.</h1>
          <p className="lede">
            Pipeline reproducible de optimización de portafolios con validación
            walk-forward, costos reales y comparación permanente contra equal
            weight (1/N). La v2 añadió universo limpio, Black-Litterman,
            Marchenko-Pastur, motor cvxpy, HMM multivariado y validación
            estadística — y documentó, fase por fase, qué no superó a lo simple.
          </p>
        </header>

        <div className="verdict" id="veredicto-card">
          <h2>Veredicto v2</h2>
          <p>
            En <strong>etf_clean</strong> (18 ETFs, sin sesgo de supervivencia de
            mega-caps) 1/N marca Sharpe OOS <strong className="mono">{num(ewE?.sharpe, 3)}</strong> contra{" "}
            <strong className="mono">{num(modE?.sharpe, 3)}</strong> del perfil moderado; en{" "}
            <strong>combined</strong>, 1/N <strong className="mono">{num(ewC?.sharpe, 3)}</strong> contra{" "}
            <strong className="mono">{num(modC?.sharpe, 3)}</strong>. Ningún ΔSharpe contra 1/N es
            significativo al 95% salvo SPY, peor. Los optimizadores sí recortan
            drawdown —moderado {pct(modE?.max_drawdown, 1)} vs 1/N {pct(ewE?.max_drawdown, 1)} en
            etf_clean— a costa de CAGR. Ese intercambio es el producto; alfa, no hay evidencia.
          </p>
          <p>
            Validación avanzada: <VarTip id="pbo">PBO</VarTip> etf_clean{" "}
            <strong className="mono">0,894</strong>, combined{" "}
            <strong className="mono">0,508</strong>;{" "}
            <VarTip id="dsr">DSR</VarTip> con N honesto del registro: ninguno
            ≥0,95. Único default nuevo adoptado con evidencia:{" "}
            <strong>bandas de no-operación τ=5%</strong>, que partieron el turnover
            del moderado sin perder Sharpe. Black-Litterman, cvxpy y el HMM de
            riesgo quedaron implementados y <strong>apagados por defecto</strong>:
            mejoran el punto, no el intervalo.
          </p>
        </div>

        <div className="kpi-strip" aria-label="Indicadores clave">
          <div className="kpi">
            <div className="kpi-label">Sharpe 1/N · etf_clean</div>
            <div className="kpi-value">{num(ewE?.sharpe, 3)}</div>
            <div className="kpi-note">CAGR {pct(ewE?.cagr, 1)} · MaxDD {pct(ewE?.max_drawdown, 1)}</div>
          </div>
          <div className="kpi">
            <div className="kpi-label">Sharpe moderado · etf_clean</div>
            <div className="kpi-value">{num(modE?.sharpe, 3)}</div>
            <div className="kpi-note">CAGR {pct(modE?.cagr, 1)} · MaxDD {pct(modE?.max_drawdown, 1)}</div>
          </div>
          <div className="kpi">
            <div className="kpi-label">Sharpe 1/N · combined</div>
            <div className="kpi-value">{num(ewC?.sharpe, 3)}</div>
            <div className="kpi-note">CAGR {pct(ewC?.cagr, 1)} · sesgo de supervivencia</div>
          </div>
          <div className="kpi">
            <div className="kpi-label">Turnover moderado (una vía)</div>
            <div className="kpi-value">{num(modC?.turnover_anual, 2)}×</div>
            <div className="kpi-note">anual una vía (1/2)Σ|Δw|, combined, tras τ=5%</div>
          </div>
          <div className="kpi">
            <div className="kpi-label">Régimen HMM</div>
            <div className="kpi-value">{regimenDominante ? etiqueta(regimenDominante[0]) : "—"}</div>
            <div className="kpi-note">
              P = {pct(regimenDominante?.[1], 1)} filtrada · defaults de riesgo apagados
            </div>
          </div>
        </div>

        <p className="disclaimer">
          Contenido educativo y de investigación. Capital ilustrativo de{" "}
          {usd(data.meta.capital_usd_ilustrativo)}; ningún retorno esperado o
          simulado es garantía. Datos Yahoo Finance (adjclose), sin segunda
          fuente. No es asesoría financiera personalizada ni recomendación de
          compra o venta.
        </p>
          <div className="verdict" id="contraste-resumen">
            <h2>¿Un solo activo o el portafolio complejo?</h2>
            <p>
              La pregunta contraria también merece evidencia: cada ETF y cada
              acción individual, en buy-and-hold sobre la misma ventana fuera
              de muestra, contra el perfil moderado, contra 1/N y contra SPY.
              En combined, 34 de 46 activos ganaron al moderado en CAGR y solo
              9 en Sharpe —uno solo, NVDA, superó a 1/N—, pero 45 de 46
              sufrieron un drawdown peor y casi todos fueron más volátiles:
              el activo individual gana retorno concentrando riesgo; el
              portafolio cobra su complejidad en turnover y la devuelve en
              caídas menores. En etf_clean el patrón se repite en pequeño.
            </p>
            <p>
              <a href="#contraste">
                <strong>Ver el contraste activo por activo →</strong>
              </a>{" "}
              (sección 08b: scatter volatilidad–Sharpe, tabla ordenable de los
              46 + 18 activos y enlace a cada ficha; buy-and-hold sin costos
              de rebalanceo, sesgo de supervivencia declarado en combined).
            </p>
          </div>
          <h3 className="subhead">Ablación: qué entró y qué no</h3>
          <p className="verdict-line">
            <strong>Casi todos los intervalos cruzan el cero.</strong> Por eso los
            defaults se quedaron en v1 y solo entró lo que demostró efecto:
            no-trade τ=5% y la exención de polvo para HRP.
          </p>
          <MathAccordion>
            <h4>Regla epistemológica</h4>
            <p>
              Ningún modelo nuevo reemplaza al baseline sin evidencia en ablación
              fuera de muestra con la misma descarga de datos. El criterio no es
              el Sharpe puntual: es el intervalo.
            </p>
            <div className="formula"><DisplayMath tex={String.raw`\Delta\operatorname{Sharpe}=\operatorname{Sharpe}(\text{estrategia})-\operatorname{Sharpe}(1/N)`} label="Delta Sharpe" /><p className="formula-note">IC95 por bootstrap pareado de bloques sobre retornos OOS diarios.</p></div>
            <h4>Qué entró y qué no</h4>
            <p>
              <span className="tag adopted">Adoptado</span> no-trade τ=5% ·{" "}
              <span className="tag candidate">Candidato</span> cvxpy γ=0,02 y NCO ·{" "}
              <span className="tag off">Apagado</span> Black-Litterman, Σ por régimen,
              vol targeting, CAPM para μ (PR aparte, IC95 incluye 0 en 24/24 celdas).
            </p>
            <Limits>
              Una sola trayectoria histórica; el OOS semanal no es comparable entre
              universos con distinta historia; etf_clean también fue elegido con
              retrospectiva, aunque sin acciones individuales.
            </Limits>
          </MathAccordion>
        </section>


        {/* 01 Construcción: perfiles */}
        <section id="construccion">
          <SectionHead no="01" id="construccion" title="Portfolio Construction" />
          <h3 className="subhead">Perfiles por utilidad</h3>
          <p className="verdict-line">
            <strong>El perfil moderado no es una recomendación:</strong> es el punto
            λ=8 de una familia de utilidad, con topes consolidados y sin
            posiciones polvo menores al 1%.
          </p>
          <div className="control-row">
            <span className="control-label">Perfil</span>
            <Segmented ariaLabel="Perfil" value={perfilId} onChange={setPerfilId}
              options={[
                { value: "perfil_conservador", label: "Conservador λ=20" },
                { value: "perfil_moderado", label: "Moderado λ=8" },
                { value: "perfil_agresivo", label: "Agresivo λ=3" },
              ]} />
            {perfilSel && (
              <span className="note">
                μ esperado {pct(perfilSel.ret_esperado_anual, 1)} · vol {pct(perfilSel.vol_anual, 1)} ·
                Sharpe esperado {num(perfilSel.sharpe_esperado, 2)} ·{" "}
                {int(perfilSel.n_posiciones_1pct)} posiciones &gt;1%
              </span>
            )}
          </div>
          <RiskDumbbell
            asignacion={asignacion} perfiles={perfiles} perfilId={perfilId}
            mapaSectores={v2?.mapa_sectores} mapaClases={v2?.mapa_clases}
            sectorCap={v2?.topes?.sector_cap ?? 0.4}
            classCaps={v2?.topes?.asset_class_caps ?? null}
          />
          <DataTable
            columns={[
              { key: "ticker", label: "Activo", value: (a) => a.ticker,
                render: (a) => <span className="ticker">{a.ticker}</span> },
              { key: "tipo", label: "Tipo", value: (a) => a.tipo },
              { key: "peso", label: "Peso", value: (a) => a.peso,
                render: (a) => (<><Sparkbar value={a.peso ?? 0} max={maxPeso} color={C.accent} />{pct(a.peso, 2)}</>) },
              { key: "contrib", label: "Contrib. riesgo", value: (a) => a.contrib_riesgo,
                render: (a) => (<><Sparkbar value={a.contrib_riesgo ?? 0} max={maxContrib} color={C.risk} />{pct(a.contrib_riesgo, 2)}</>) },
              { key: "capital", label: "Capital ilustrativo", value: (a) => a.capital_usd,
                render: (a) => usd(a.capital_usd) },
              { key: "precio", label: "Precio", value: (a) => a.precio, render: (a) => num(a.precio, 2) },
              { key: "ret", label: "μ esperado", value: (a) => a.ret_esperado, render: (a) => pct(a.ret_esperado, 1) },
              { key: "vol", label: "Vol", value: (a) => a.vol, render: (a) => pct(a.vol, 1) },
            ]}
            rows={[...asignacion].sort((a, b) => (b.peso ?? 0) - (a.peso ?? 0))}
            rowKey={(a) => a.ticker}
            searchable={(a) => `${a.ticker} ${a.tipo} ${v2?.mapa_sectores?.[a.ticker] ?? ""}`}
            searchPlaceholder="Buscar ticker o sector…"
            maxHeight={520}
          />
          <p className="note">
            Tabla del perfil moderado en {universe} (la contribución al riesgo solo
            existe para ese perfil en el pipeline). Capital ilustrativo{" "}
            {usd(data.meta.capital_usd_ilustrativo)}.
          </p>
          <MathAccordion>
            <h4>Utilidad regularizada</h4>
            <div className="formula"><DisplayMath tex={String.raw`\max_w\;\; w^{\top}\mu-\frac{\lambda}{2}w^{\top}\Sigma w-\gamma_{L2}\lVert w\rVert^2-\gamma_{\text{turn}}\lVert w-w_{t-1}\rVert_1\qquad\text{s.t.}\ \sum_i w_i=1,\ w\ge0`} label="Utilidad cvxpy" /><p className="formula-note">Topes activo/sector/clase.</p></div>
            <p>
              μ: media 5 años encogida 70% hacia ancla 8% + tilt momentum 12-1
              (default v1; Black-Litterman con priors por clase quedó apagado tras
              ablación). Σ: Ledoit-Wolf. Posición mínima 1% si se mantiene.
            </p>
            <CodeBlock code={`# src/optimize.py (extracto conceptual)
def utility(w, mu, Sigma, lam, w_prev=None, gamma_turn=0.0):
    u = w @ mu - 0.5 * lam * w @ Sigma @ w
    if w_prev is not None:
        u -= gamma_turn * np.abs(w - w_prev).sum()
    return u`} />
            <Limits>
              μ histórico encogido no es una predicción; el ancla uniforme distorsiona
              bonos y el techo de μ genera empates. Por eso el veredicto se apoya en
              OOS contra 1/N, no en el Sharpe esperado de esta tabla.
            </Limits>
          </MathAccordion>
        {/* 01 Construcción: optimizadores */}
          <h3 className="subhead">Optimizadores y motores</h3>
          <p className="verdict-line">
            <strong>Máximo Sharpe es el campeón in-sample y un perdedor OOS:</strong>{" "}
            optimiza el error de estimación de μ. Min-varianza y HRP recortan
            volatilidad de verdad, cobrando CAGR.
          </p>
          <FrontierScatter
            perfiles={perfiles} optimizadores={optimizadores} motores={motores}
            backtest={backtest} rf={data.meta.rf}
          />
          <DataTable
            columns={[
              { key: "id", label: "Cartera", value: (p) => etiqueta(p.id), render: (p) => etiqueta(p.id) },
              { key: "ret", label: "μ esperado", value: (p) => p.ret_esperado_anual, render: (p) => pct(p.ret_esperado_anual, 1) },
              { key: "vol", label: "Vol esperada", value: (p) => p.vol_anual, render: (p) => pct(p.vol_anual, 1) },
              { key: "sharpe", label: "Sharpe esperado", value: (p) => p.sharpe_esperado, render: (p) => num(p.sharpe_esperado, 2) },
              { key: "npos", label: "Pos. >1%", value: (p) => p.n_posiciones_1pct, render: (p) => int(p.n_posiciones_1pct) },
              { key: "top", label: "Mayor posición", value: (p) => p.pesos[0]?.peso ?? null,
                render: (p) => p.pesos[0] ? `${p.pesos[0].ticker} ${pct(p.pesos[0].peso, 1)}` : "—" },
            ]}
            rows={[...perfiles, ...optimizadores, ...motores]}
            rowKey={(p) => p.id}
            highlight={(p) => p.id === "perfil_moderado" || p.id === "equal_weight"}
          />
          <MathAccordion>
            <h4>Motores v2 (implementados, default SLSQP)</h4>
            <div className="formula"><DisplayMath tex={String.raw`\begin{aligned}\text{Robusto SOCP:}&\ \max_w w^{\top}\mu-\frac{\lambda}{2}w^{\top}\Sigma w-\kappa\big\lVert\Sigma_{\mu}^{1/2}w\big\rVert_2\\ \text{Mean-CVaR:}&\ \min\operatorname{CVaR}_{95}\ \text{(Rockafellar--Uryasev)}\\ \text{NCO:}&\ \text{clusters por correlación, optimizar intra/inter}\end{aligned}`} label="Robusto, mean-CVaR, NCO" /></div>
            <p>
              El motor cvxpy con penalización L1 de turnover recortó rotación 4–5×
              sin perder Sharpe puntual, pero el IC95 incluyó 0: queda candidato,
              no default. Risk parity minimiza la dispersión de contribuciones
              normalizadas; HRP agrupa por correlación y está exento del mínimo
              de 1% porque podar su polvo destruyó Sharpe en la fase 1.
            </p>
            <Limits>
              Todo optimizador que usa μ hereda su error; los que solo usan Σ
              (min-var, risk parity, HRP) son más estables y aun así no le ganan
              significativamente a 1/N en Sharpe.
            </Limits>
          </MathAccordion>
          <AlgoFichas ids={["utilidad", "optimizadores", "cvxpy", "robusto-cvar-nco", "no-trade"]} />
        </section>

        {/* 02 Estimación estadística */}
        <section id="estimacion">
          <SectionHead no="02" id="estimacion" title="Statistical Estimation" />
          <p className="verdict-line">
            <strong>Estimar μ es el problema; Σ es el compromiso.</strong> Aquí
            viven los estimadores, su estructura de correlación y si la
            volatilidad se puede pronosticar mejor que con su media histórica.
          </p>
          <EstimationSection universe={universe} />
        </section>

        {/* 04 Riesgo */}
        <section id="riesgo">
          <SectionHead no="03" id="riesgo" title="Risk Intelligence" />
          <p className="verdict-line">
            <strong>La cola es paretiana (ξ &gt; 0) y las violaciones de VaR se
            agrupan:</strong> el riesgo no llega como lluvia independiente, llega
            en tormentas.
          </p>
          <ReturnDistribution hist={uni?.retornos_oos_moderado} riesgo={riesgo} />
          <div className="two-col">
            <FactorBars factores={factores} />
            <VarBacktestPanel
              rows={(validacion?.var_backtest_oos_moderado ?? []) as Record<string, number | string | null>[]}
            />
          </div>
          <MathAccordion>
            <h4>EVT peaks-over-threshold (GPD)</h4>
            <div className="formula"><DisplayMath tex={String.raw`P(X-u>y\mid X>u)\approx\left(1+\frac{\xi y}{\beta}\right)^{-1/\xi}`} label="EVT GPD" /><p className="formula-note">VaR₉₉ y CVaR₉₉ de cola extrema con ξ, β estimados sobre excedencias.</p></div>
            <h4>Backtesting de VaR</h4>
            <p>
              Kupiec (POF) prueba cobertura incondicional; Christoffersen prueba
              independencia de rachas. Pasar el primero y fallar el segundo es la
              firma clásica de volatilidad agrupada (ARCH).
            </p>
            <Limits>
              EVT extrapola con pocas excedencias: ξ es inestable entre ventanas.
              La atribución por factores es regresión descriptiva, no causalidad.
            </Limits>
          </MathAccordion>
          <AlgoFichas ids={["var-cvar", "evt", "kupiec-christoffersen", "factores-proxy"]} />
        </section>

        {/* 05 Monte Carlo */}
        <section id="montecarlo">
          <SectionHead no="04" id="montecarlo" title="Monte Carlo & Scenario Analysis" />
          <p className="verdict-line">
            <strong>Cuatro motores, un mismo μ y una misma vol:</strong> las
            diferencias que ves son forma de cola, no optimismo escondido ni
            diferencia de volatilidad (Fase 0: bootstrap/FHS se escalan a la
            vol del modelo; antes usaban la histórica). El bootstrap
            recentrado dejó de heredar el quinquenio alcista.
          </p>
          <p>
            <strong>Qué hace Monte Carlo, en concreto:</strong> genera
            variaciones aleatorias acumuladas. Cada simulación sortea un
            shock de retorno, lo compone con el siguiente y con el siguiente,
            construyendo una trayectoria completa de riqueza hasta el
            horizonte; luego repite el proceso 50.000 veces, cada serie con
            una secuencia distinta de ruido. Ninguna trayectoria individual
            es «el futuro»: lo estadísticamente robusto es el patrón
            acumulado de todas —la distribución—, del que salen la mediana
            (p50), el abanico p5–p95 y la probabilidad de pérdida. Si el
            patrón se repite con motores distintos (normal, t-Student,
            bootstrap, FHS), la conclusión no depende de un solo supuesto de
            cola; si cambia, esa diferencia también es información. La ficha
            completa del modelo, con mecanismo paso a paso y errores comunes
            de lectura, está al final de esta sección.
          </p>
          <MonteCarloFan montecarlo={montecarlo} />
          <DataTable
            columns={[
              { key: "metodo", label: "Motor", value: (r) => etiqueta(r.metodo), render: (r) => etiqueta(r.metodo) },
              { key: "horizonte", label: "Horizonte", value: (r) => etiqueta(r.horizonte), render: (r) => etiqueta(r.horizonte) },
              { key: "p5", label: "p5 [IC95 MC]", value: (r) => r.p5, render: (r) => r.p5_ic95_lo != null ? `${pct(r.p5, 1)} [${pct(r.p5_ic95_lo, 1)}, ${pct(r.p5_ic95_hi, 1)}]` : pct(r.p5, 1) },
              { key: "p50", label: "Mediana", value: (r) => r.p50, render: (r) => pct(r.p50, 1) },
              { key: "basevol", label: "Base de vol", value: (r) => r.base_vol ?? null, render: (r) => r.base_vol ?? "—" },
              { key: "p95", label: "p95", value: (r) => r.p95, render: (r) => pct(r.p95, 1) },
              { key: "ploss", label: "Prob. pérdida ±IC95 MC", value: (r) => r.prob_perdida, render: (r) => r.prob_perdida_se != null ? `${pct(r.prob_perdida, 1)} ±${pct(1.96 * r.prob_perdida_se, 2)}` : pct(r.prob_perdida, 1) },
              { key: "pspy", label: "Prob. superar SPY", value: (r) => r.prob_superar_spy, render: (r) => pct(r.prob_superar_spy, 1) },
            ]}
            rows={montecarlo.filter((r) => r.horizonte === "12_meses")}
            rowKey={(r) => `${r.metodo}-${r.horizonte}`}
          />
          <MathAccordion>
            <h4>Filtered Historical Simulation</h4>
            <div className="formula"><DisplayMath tex={String.raw`z_t=\frac{\varepsilon_t}{\sigma_t}\quad\text{(GARCH/EWMA)}`} label="FHS residuos estandarizados" /><p className="formula-note">Bootstrap en bloques sobre z_t, reconstruir con σ condicional dinámica, recentrar al μ del modelo.</p></div>
            <p>
              50.000 simulaciones, semilla fija {data.meta.seed}. Normal y t-Student
              (ν ≈ {num(data.meta.mc_df_t, 1)}) son paramétricos; block bootstrap y
              FHS preservan dependencia y agrupamiento de volatilidad.
            </p>
            <Limits>
              Ningún motor conoce el futuro: todos reciclan la forma del pasado con
              el μ del modelo. Si μ está mal, el abanico entero se desplaza.
            </Limits>
          </MathAccordion>
          <AlgoFichas ids={["montecarlo"]} />
        </section>

        {/* 05 OOS */}
        <section id="oos">
          <SectionHead no="05" id="oos" title="Out-of-Sample Performance" />
          <p className="verdict-line">
            <strong>1/N gana en Sharpe; los optimizadores ganan en drawdown.</strong>{" "}
            Con costos, deriva de pesos y rf histórica causal en cada rebalanceo.
          </p>
          <WealthDrawdown
            equity={equity}
            spyMonthly={{ fechas: timing.historia.fechas, spy: timing.historia.spy }}
          />
          <WeightsStack pesosOos={uni?.pesos_oos} />
          <DataTable
            columns={[
              { key: "estrategia", label: "Estrategia", value: (b) => etiqueta(b.estrategia),
                render: (b) => (b.estrategia === "equal_weight" ? "1/N (equal weight)" : etiqueta(b.estrategia)) },
              { key: "sharpe", label: "Sharpe OOS", value: (b) => b.sharpe, render: (b) => num(b.sharpe, 3) },
              { key: "cagr", label: "CAGR", value: (b) => b.cagr, render: (b) => pct(b.cagr, 1) },
              { key: "vol", label: "Vol", value: (b) => b.vol, render: (b) => pct(b.vol, 1) },
              { key: "dd", label: "MaxDD", value: (b) => b.max_drawdown, render: (b) => pct(b.max_drawdown, 1) },
              { key: "calmar", label: "Calmar", value: (b) => b.calmar, render: (b) => num(b.calmar, 2) },
              { key: "turn", label: "Turnover anual (una vía)", value: (b) => b.turnover_anual, render: (b) => num(b.turnover_anual, 3) },
              { key: "ic", label: "IC95 ΔSharpe vs 1/N", value: (b) => b.ic95_lo,
                render: (b) => b.estrategia === "equal_weight" ? "—"
                  : `[${fmtSigned(b.ic95_lo, 2)}, ${fmtSigned(b.ic95_hi, 2)}]` },
            ]}
            rows={[...backtest].sort((a, b) => (b.sharpe ?? -9) - (a.sharpe ?? -9))}
            rowKey={(b) => b.estrategia}
            highlight={(b) => b.estrategia === "equal_weight" || b.estrategia === "perfil_moderado"}
          />
          <MathAccordion>
            <h4>Protocolo causal</h4>
            <div className="formula"><DisplayMath tex={String.raw`\begin{aligned}&\text{En cada rebalanceo }t:\ \mu,\Sigma,r_f\text{ y pesos usan solo datos}\le t\\ &\text{costo}=\sum_i\big|w_{\text{objetivo},i}-w_{\text{derivado},i}\big|\times10\,\text{bps}\\ &\text{no operar si}\ \big\lVert w_{\text{derivado}}-w_{\text{objetivo}}\big\rVert_{\infty}\le\tau=5\%\end{aligned}`} label="Walk-forward causal y no-trade" /></div>
            <p>
              Sharpe/Sortino OOS sobre exceso diario con la serie histórica de ^IRX.
              Test de truncamiento: correr hasta t₀ o hasta t₁ &gt; t₀ produce los
              mismos pesos y probabilidades filtradas en t₀.
            </p>
            <CodeBlock code={`# src/backtest.py (extracto conceptual)
for fecha in rebalanceos:
    train = retornos.loc[:fecha]          # estrictamente causal
    rf_t = irx.loc[:fecha].iloc[-1]       # ^IRX anterior, sin look-ahead
    w_obj = optimizar(train, rf_t)
    if np.abs(w_obj - w_derivado).max() > tau:
        costo = np.abs(w_obj - w_derivado).sum() * 0.0010`} />
            <Limits>
              combined carga sesgo de supervivencia (mega-caps elegidas hoy);
              etf_clean es la referencia científica. Una trayectoria no es una
              distribución de futuros.
            </Limits>
          </MathAccordion>
          <p className="verdict-line">
            ¿Y contra cada activo suelto? El{" "}
            <a href="#contraste"><strong>contraste buy-and-hold activo por
            activo</strong></a>{" "}usa esta misma ventana OOS para decidir si
            vale más un ETF/acción individual o el portafolio complejo.
          </p>
          <AlgoFichas ids={["walk-forward", "no-trade"]} />
        </section>

        {/* 06 Validación estadística */}
        <section id="validacion">
          <SectionHead no="06" id="validacion" title="Statistical Validation" />
          <p className="verdict-line">
            <strong>La selección retrospectiva no predice en etf_clean
            (PBO 0,894) y ningún DSR honesto llega a 0,95.</strong> Esta
            sección es la compuerta: lo que no la pasa, no se adopta.
          </p>
          {v2?.ablacion?.filas?.length ? (
            <>
              <ForestPlot filas={v2.ablacion.filas} universe={universe} />
              <TurnoverScatter filas={v2.ablacion.filas} universe={universe} />
            </>
          ) : (
            <EmptyState>
              Este latest.json no trae bloque v2/ablación: la página degrada a
              las secciones v1 sin romperse.
            </EmptyState>
          )}
          <TurnoverDsrBreakeven
            backtest={backtest}
            dsr={(validacion?.dsr ?? []) as Record<string, number | string | null>[]}
            breakeven={validacion?.breakeven_vs_ew as Record<string, Record<string, number | string | null>> | undefined}
          />
          <PboChart pbo={validacion?.validacion_avanzada?.pbo_cscv} />
          {validacion?.validacion_avanzada?.pbo_cscv && (
            <>
              <p className="verdict-line">
                <strong>Validación avanzada (experimental, diagnóstico):</strong>{" "}
                PBO/CSCV = {num(validacion.validacion_avanzada.pbo_cscv.pbo, 3)} sobre{" "}
                {int(validacion.validacion_avanzada.pbo_cscv.n_estrategias)} estrategias
                ({int(validacion.validacion_avanzada.pbo_cscv.n_combinaciones)} combinaciones
                IS/OOS): la mejor estrategia en una mitad tiende a quedar bajo la mediana
                en la otra. Sharpe medio de la elegida: {num(validacion.validacion_avanzada.pbo_cscv.sharpe_is_elegida_media, 2)} IS
                → {num(validacion.validacion_avanzada.pbo_cscv.sharpe_oos_elegida_media, 2)} OOS.
                CPCV: {int(validacion.validacion_avanzada.cpcv?.n_splits)} splits,{" "}
                {int(validacion.validacion_avanzada.cpcv?.n_caminos)} caminos (estabilidad,
                no sustituye el walk-forward cronológico).
              </p>
              {validacion.validacion_avanzada.nested_tau_perfil_moderado && (
                <DataTable
                  columns={[
                    { key: "metodo", label: "Selección de τ (perfil moderado)", value: (r) => r.metodo },
                    { key: "sharpe", label: "Sharpe externo", value: (r) => r.sharpe, render: (r) => num(typeof r.sharpe === "number" ? r.sharpe : null, 3) },
                    { key: "cagr", label: "CAGR externo", value: (r) => r.cagr, render: (r) => pct(typeof r.cagr === "number" ? r.cagr : null, 1) },
                    { key: "dd", label: "MaxDD externo", value: (r) => r.max_drawdown, render: (r) => pct(typeof r.max_drawdown === "number" ? r.max_drawdown : null, 1) },
                  ]}
                  rows={[
                    { metodo: "Nested (elige τ solo con años previos)", ...validacion.validacion_avanzada.nested_tau_perfil_moderado.nested },
                    ...Object.entries(validacion.validacion_avanzada.nested_tau_perfil_moderado.fijas ?? {})
                      .map(([k, v]) => ({ metodo: `Fijo ${k.replace("_", "=")}`, ...v })),
                    { metodo: "Oráculo ex-post (inalcanzable)", ...validacion.validacion_avanzada.nested_tau_perfil_moderado.oraculo_expost_inalcanzable },
                  ] as Record<string, number | string | null>[]}
                  rowKey={(r) => String(r.metodo)}
                />
              )}
            </>
          )}
          <h3 className="subhead">Ranking: IC cross-sectional</h3>
          <p className="verdict-line">
            <strong>El ranking describe, no predice:</strong> su IC cross-sectional
            fuera de muestra ronda cero en ambos universos.
          </p>
          <RankingIc serie={uni?.ranking_ic_serie} resumen={uni?.ranking_ic} />
          <DataTable
            columns={[
              { key: "ticker", label: "Activo", value: (r) => r.ticker,
                render: (r) => <span className="ticker">{r.ticker}</span> },
              { key: "score", label: "Score", value: (r) => r.score, render: (r) => num(r.score, 3) },
              { key: "cat", label: "Categoría", value: (r) => etiqueta(r.categoria), render: (r) => etiqueta(r.categoria) },
              { key: "mu", label: "μ esperado", value: (r) => r.ret_esperado, render: (r) => pct(r.ret_esperado, 1) },
              { key: "mom", label: "Momentum 12-1", value: (r) => r.momentum_12_1, render: (r) => pct(r.momentum_12_1, 1) },
              { key: "beta", label: "Beta SPY", value: (r) => r.beta_spy, render: (r) => num(r.beta_spy, 2) },
              { key: "vol", label: "Vol", value: (r) => r.vol, render: (r) => pct(r.vol, 1) },
            ]}
            rows={[...data.ranking].sort((a, b) => (b.score ?? 0) - (a.score ?? 0))}
            rowKey={(r) => r.ticker}
            searchable={(r) => `${r.ticker} ${etiqueta(r.categoria)}`}
            searchPlaceholder="Buscar ticker o categoría…"
            maxHeight={460}
          />
          <p className="note">
            Ranking del universo combined (v1) con fines descriptivos; la validación
            IC de arriba corresponde al universo seleccionado ({universe}).
          </p>
          <MathAccordion>
            <h4>IC e ICIR</h4>
            <div className="formula"><DisplayMath tex={String.raw`\begin{aligned}IC_t&=\operatorname{Spearman}\big(\text{score}_t,\ \text{retorno}_{t+1}\big)\ \text{cross-sectional}\\ ICIR&=\frac{\text{media}(IC)}{\sigma(IC)}\ \text{anualizado},\qquad t=\frac{\text{media}}{\sigma/\sqrt{n}}\end{aligned}`} label="IC e ICIR" /></div>
            <Limits>
              Un score que mezcla μ, momentum y correlación con el portafolio hereda
              el ruido de μ. Sin IC significativo no hay señal que explotar, y
              decirlo es parte del resultado.
            </Limits>
          </MathAccordion>
          <AlgoFichas ids={["dsr", "pbo-cpcv", "ranking-ic", "registro"]} />
        </section>

        {/* 08 Regímenes */}
        <section id="regimenes">
          <SectionHead no="07" id="regimenes" title="Market Regimes" />
          <p className="verdict-line">
            <strong>El HMM detecta estrés; no genera alfa.</strong> Su valor probado
            fue recortar drawdown, y ni eso cumplió los umbrales predefinidos para
            encenderlo por defecto.
          </p>
          <RegimePanel
            historia={timing.historia}
            subsenales={timing.subsenales_estres.mensual}
          />
          <div className="two-col">
            <div>
              <h3 style={{ fontFamily: "var(--font-serif)", fontSize: 20, margin: "18px 0 6px" }}>
                Contexto, no señal de compra
              </h3>
              <p className="body">
                Tendencia {fmtScore(timing.resumen.componentes.tendencia)} y contrarian{" "}
                {fmtScore(timing.resumen.componentes.contrarian)} se reportan por
                separado: promediarlos en un solo score los hacía cancelarse. El
                score legado 0–100 vale hoy{" "}
                <strong className="mono">{fmtScore(timing.resumen.score)}</strong>{" "}
                (percentil histórico {fmtScore(timing.resumen.percentil_historico)}),
                etiquetado como contexto histórico.
              </p>
              <DataTable
                columns={[
                  { key: "regla", label: "Regla de timing (validación)", value: (r) => etiqueta(r.regla), render: (r) => etiqueta(r.regla) },
                  { key: "cagr", label: "CAGR", value: (r) => r.cagr, render: (r) => pct(typeof r.cagr === "number" ? r.cagr : null, 1) },
                  { key: "sharpe", label: "Sharpe", value: (r) => r.sharpe, render: (r) => num(r.sharpe, 2) },
                  { key: "dd", label: "MaxDD", value: (r) => r.maxdd, render: (r) => pct(r.maxdd, 1) },
                ]}
                rows={timing.validacion}
                rowKey={(r) => r.regla}
                highlight={(r) => r.regla === "buy_hold"}
              />
            </div>
            <div>
              <h3 style={{ fontFamily: "var(--font-serif)", fontSize: 20, margin: "18px 0 6px" }}>
                Mecanismos evaluados en ablación
              </h3>
              <p className="body">
                <strong>Σ condicionada por régimen</strong>{" "}
                Σ_t = Σ_k p_t,k Σ_k con probabilidades filtradas, y{" "}
                <strong>volatility targeting</strong> s_t = min(1, σ_target/σ̂_p,t)
                con el resto en SHY. Ambos mejoraron drawdown sin cumplir los
                umbrales predefinidos; el vol target de 10% resultó inerte sobre el
                perfil moderado. Defaults: apagados.
              </p>
              <p className="body">
                Estados estimados: μ anual por estado{" "}
                <span className="mono">{timing.resumen.hmm.mu_ann.map((v) => pct(v, 0)).join(" · ")}</span>,
                vol anual{" "}
                <span className="mono">{timing.resumen.hmm.vol_ann.map((v) => pct(v, 0)).join(" · ")}</span>{" "}
                (calma · transición · estrés), persistencia ≈0,97.
              </p>
            </div>
          </div>
          <MathAccordion>
            <h4>HMM multivariado, solo filtrado</h4>
            <div className="formula"><DisplayMath tex={String.raw`p_{t,k}=P\big(\text{estado}_t=k\mid x_1,\dots,x_t\big)\qquad\text{nunca suavizado }P\big(\text{estado}_t\mid x_1,\dots,x_T\big)`} label="Probabilidades filtradas HMM" /><p className="formula-note">Features: log-VIX, vol21 SPY, HYG/IEF, TNX−IRX, absorption ratio.</p></div>
            <p>
              EM propio, 3 estados, refit trimestral con ventana expandible. El
              absorption ratio de Kritzman mide cuánta varianza explican los
              primeros eigenvectores: fragilidad sistémica cuando todo se mueve junto.
            </p>
            <Limits>
              Etiquetas de estado frágiles entre refits; 138 meses mensuales son
              pocas crisis para estimar transiciones. Detectar el régimen de ayer
              no es predecir el de mañana.
            </Limits>
          </MathAccordion>
          <AlgoFichas ids={["hmm"]} />
        </section>

        {/* 08 Asset-Level Research */}
        <section id="activo">
          <SectionHead no="08" id="activo" title="Asset-Level Research" />
          <p className="verdict-line">
            <strong>Ficha de investigación por activo:</strong> todas las
            variables que intervienen en su evaluación, con criterio humano
            trazable y separado del cuantitativo. Enlace directo:{" "}
            <span className="mono">#activo/KO</span>.
          </p>
          <div id="contraste">
            <h3 className="subhead">
              08b · Contraste: ¿activo individual o portafolio complejo?
            </h3>
            <ContrastSection universe={universe} />
          </div>
          <h3 className="subhead">Ficha individual por activo</h3>
          <AssetModule universe={universe} />
        </section>

        {/* 09 Registro de experimentos */}
        <section id="registro">
          <SectionHead no="09" id="registro" title="Experiment Registry" />
          <p className="verdict-line">
            <strong>Todo ensayo cuenta, incluidos fallidos y descartados.</strong>{" "}
            Sin este registro, el DSR y cualquier afirmación de mejora serían
            inauditables.
          </p>
          <RegistrySection
            entradas={v2?.registro_entradas ?? []}
            resumen={v2?.registro} />
        </section>

        {/* 10 Apéndice: metodología */}
        <section id="apendice">
          <SectionHead no="10" id="apendice" title="Research Appendix" />
          <h3 className="subhead">Metodología y defaults</h3>
          <p className="verdict-line">
            <strong>Todo parámetro vive en config.yaml</strong> con semilla fija y
            hash en run_meta.json. Lo que está apagado, está apagado por evidencia,
            no por olvido.
          </p>
          <DataTable
            columns={[
              { key: "k", label: "Parámetro", value: (r) => r[0], render: (r) => <span className="mono">{r[0]}</span> },
              { key: "v", label: "Valor vigente", value: (r) => r[1], render: (r) => r[1] },
              { key: "estado", label: "Estado", value: (r) => r[2],
                render: (r) => <span className={`tag ${r[2] === "Adoptado" ? "adopted" : r[2] === "Candidato" ? "candidate" : "off"}`}>{r[2]}</span> },
            ]}
            rows={[
              ["universe_mode", String(v2?.defaults.universe_mode ?? "combined"), "Adoptado"],
              ["weekly_universes", "combined + etf_clean", "Adoptado"],
              ["mu_method", String(v2?.defaults.mu_method ?? "anchor8"), "Adoptado"],
              ["cov_method", String(v2?.defaults.cov_method ?? "ledoit_wolf"), "Adoptado"],
              ["optimizer_engine", String(v2?.defaults.optimizer_engine ?? "slsqp"), "Adoptado"],
              ["gamma_turnover (cvxpy)", num(v2?.defaults.gamma_turnover as number, 3), "Candidato"],
              ["no_trade_tau", pct(v2?.defaults.no_trade_tau as number, 0), "Adoptado"],
              ["min_weight", pct(v2?.defaults.min_weight as number, 0), "Adoptado"],
              ["hrp_min_weight_exempt", String(v2?.defaults.hrp_min_weight_exempt ?? true), "Adoptado"],
              ["regime_enabled (Σ HMM)", String(v2?.defaults.regime_enabled ?? false), "Apagado"],
              ["vol_target_enabled", String(v2?.defaults.vol_target_enabled ?? false), "Apagado"],
              ["dsr_trials (registro, honesto)", int(v2?.defaults.dsr_trials as number), "Adoptado"],
              ["dsr_trials_legacy (antes)", int(v2?.defaults.dsr_trials_legacy as number), "Apagado"],
              ["seed", String(data.meta.seed), "Adoptado"],
              ["config_sha256", `${(data.meta.config_sha256 ?? "").slice(0, 16)}…`, "Adoptado"],
            ] as [string, string, string][]}
            rowKey={(r) => r[0]}
          />
          <p className="body">
            Corrida semanal automática en GitHub Actions (viernes 22:30 UTC):
            pipeline de ambos universos, timing, smoke tests, exportación a{" "}
            <span className="mono">frontend/data/latest.json</span> y redespliegue.
            Esta página es exportación estática: cero llamadas a APIs en runtime.
          </p>
          <MathAccordion>
            <h4>Principios</h4>
            <p>
              Sin operaciones reales automáticas. Sin asumir normalidad ni que el
              pasado predice el futuro. Sin información futura en entrenamiento o
              validación. Ningún modelo elegido solo por Sharpe histórico. Costos
              reales, incertidumbre cuantificada, concentración y cola penalizadas,
              comparación permanente contra estrategias simples.
            </p>
            <Limits>
              Yahoo Finance sin segunda fuente; precios adjclose pueden revisarse.
              El pipeline semanal depende de que Yahoo no limite las IPs de GitHub.
            </Limits>
          </MathAccordion>
        {/* 10 Apéndice: EDA */}
          <h3 className="subhead">EDA y covarianza</h3>
          <p className="verdict-line">
            <strong>Los retornos diarios no son normales</strong> (JB rechaza, curtosis
            alta, ARCH presente): por eso VaR histórico/EVT y bootstrap, no solo
            paramétrico.
          </p>
          <DataTable
            columns={[
              { key: "ticker", label: "Activo", value: (r) => r.ticker, render: (r) => <span className="ticker">{r.ticker}</span> },
              { key: "ret", label: "Retorno anual", value: (r) => r.ret_anual, render: (r) => pct(r.ret_anual, 1) },
              { key: "vol", label: "Vol anual", value: (r) => r.vol_anual, render: (r) => pct(r.vol_anual, 1) },
              { key: "skew", label: "Asimetría", value: (r) => r.skew, render: (r) => num(r.skew, 2) },
              { key: "kurt", label: "Curtosis exc.", value: (r) => r.kurtosis_exceso, render: (r) => num(r.kurtosis_exceso, 1) },
              { key: "dd", label: "MaxDD hist.", value: (r) => r.max_drawdown, render: (r) => pct(typeof r.max_drawdown === "number" ? r.max_drawdown : null, 1) },
              { key: "sharpe", label: "Sharpe hist.", value: (r) => r.sharpe, render: (r) => num(r.sharpe, 2) },
            ]}
            rows={data.eda}
            rowKey={(r) => r.ticker}
            searchable={(r) => r.ticker}
            searchPlaceholder="Buscar ticker…"
            maxHeight={440}
          />
          <DataTable
            columns={[
              { key: "est", label: "Estimador Σ", value: (r) => etiqueta(r.estimador), render: (r) => etiqueta(r.estimador) },
              { key: "cond", label: "Nº condición", value: (r) => r.condicion, render: (r) => int(r.condicion) },
              { key: "emin", label: "λ mín", value: (r) => r.eigen_min, render: (r) => num(r.eigen_min, 4) },
              { key: "emax", label: "λ máx", value: (r) => r.eigen_max, render: (r) => num(r.eigen_max, 3) },
              { key: "vol", label: "Vol media implícita", value: (r) => r.vol_media_implicita, render: (r) => pct(r.vol_media_implicita, 1) },
            ]}
            rows={data.covarianza}
            rowKey={(r) => r.estimador}
          />
          <MathAccordion>
            <h4>Marchenko-Pastur denoising</h4>
            <div className="formula"><DisplayMath tex={String.raw`\begin{aligned}\lambda_+&=\sigma^2\big(1+\sqrt{N/T}\,\big)^2\\ \Sigma&=D\,C_{\text{denoised}}\,D\end{aligned}`} label="Marchenko-Pastur" /><p className="formula-note">Eigenvalores ≤ λ₊ se reemplazan por su promedio preservando la traza.</p></div>
            <p>
              Implementado y ablado en la fase 2 junto a EWMA/GARCH-diagonal y
              descomposición por factores PCA. No reemplazó a Ledoit-Wolf por
              defecto: la mejora no fue significativa.
            </p>
            <Limits>
              Con N=46 activos y ventanas de 3 años, N/T no es despreciable: la Σ
              muestral es ruidosa y cualquier estimador es un compromiso sesgo-varianza.
            </Limits>
          </MathAccordion>
          <AlgoFichas ids={["futuro", "humano"]} />
        </section>

        <footer>
          Sistema Cuantitativo de Portafolios · corte {fechaLarga(data.meta.as_of)} ·
          generado {data.meta.generated_at_utc?.slice(0, 10)} · Investigación
          educativa, no asesoría financiera. Código y ablación completos en el
          repositorio FerAmbriz/quant-portfolio.
        </footer>
      </div>
    </div>
  );
}
