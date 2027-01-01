// Única fuente de cifras de la página: data/latest.json, generado por el
// pipeline Python (scripts/export_frontend_data.py). Nada se calcula ni se
// inventa aquí más allá de reordenar/etiquetar lo que ya viene en el JSON.
import raw from "../data/latest.json";

export type Num = number | null;

export interface Peso { ticker: string; peso: number }
export interface Cartera {
  id: string;
  ret_esperado_anual: Num;
  vol_anual: Num;
  sharpe_esperado: Num;
  pesos: Peso[];
  n_posiciones_1pct: Num;
}
export interface Asignacion {
  ticker: string; peso: Num; capital_usd: Num; precio: Num;
  acciones_est: Num; ret_esperado: Num; vol: Num; contrib_riesgo: Num; tipo: string;
}
export interface MonteCarlo {
  metodo: string; horizonte: string;
  p5: Num; p10: Num; p25: Num; p50: Num; p75: Num; p90: Num; p95: Num;
  media: Num; prob_perdida: Num; prob_superar_spy: Num;
  var95: Num; cvar95: Num; var99: Num; cvar99: Num;
  mediana_usd: Num; p5_usd: Num; p95_usd: Num;
  // Aditivo Fase 0 v3 (opcionales: JSON viejos degradan)
  p5_ic95_lo?: Num; p5_ic95_hi?: Num; p50_ic95_lo?: Num; p50_ic95_hi?: Num;
  prob_perdida_se?: Num; prob_perdida_ic95_lo?: Num;
  prob_perdida_ic95_hi?: Num; n_trayectorias?: Num;
  vol_portafolio_anual_objetivo?: Num;
  vol_historica_portafolio_anual?: Num; base_vol?: string;
}
export interface BacktestRow {
  estrategia: string; cagr: Num; vol: Num; sharpe: Num; sortino: Num;
  max_drawdown: Num; calmar: Num; ret_acumulado: Num;
  rotacion_mensual_media: Num; estabilidad_pesos: Num;
  turnover_anual?: Num; pct_rebalanceos_sin_operar?: Num;
  sharpe_diff_vs_ew?: Num; ic95_lo?: Num; ic95_hi?: Num;
}
export interface RankingRow {
  ticker: string; ret_esperado: Num; sharpe_hist: Num; vol: Num; max_dd: Num;
  momentum_12_1: Num; beta_spy: Num; corr_portafolio: Num; score: Num; categoria: string;
}
export interface EdaRow {
  ticker: string; obs: Num; ret_anual: Num; vol_anual: Num; skew: Num;
  kurtosis_exceso: Num; max_drawdown: Num; sharpe: Num; sortino: Num;
  calmar: Num; omega: Num; beta_spy: Num; alpha_anual: Num;
  jb_p: Num; adf_p: Num; kpss_p: Num; ljungbox10_p: Num; archlm5_p: Num;
  [k: string]: unknown;
}
export interface ScoreActivo {
  ticker: string; score: Num; tendencia: Num; contrarian: Num;
  drawdown: Num; mom_12_1: Num; rsi: Num;
}

export interface Latest {
  meta: {
    as_of: string; timing_as_of: string; generated_at_utc: string;
    capital_usd_ilustrativo: number; seed: number; rf: Num; rf_label: string;
    config_sha256?: string; mc_df_t?: Num;
    etfs: string[]; stocks: string[]; benchmarks: string[];
    costos_bps: Num; fuente_datos: string;
    universe_mode?: string; weekly_universes?: string[];
    no_trade_tau?: Num; dsr_trials?: Num; dsr_trials_legacy?: Num;
    turnover_definicion?: string;
    fetched_at_utc?: string;
    data_sources?: Record<string, number> | null;
    cache_fallback_tickers?: string[] | null;
  };
  perfiles: Cartera[];
  optimizadores: Cartera[];
  asignacion_moderado: Asignacion[];
  riesgo: {
    var95_hist_1d: Num; cvar95_hist_1d: Num; var99_hist_1d: Num; cvar99_hist_1d: Num;
    var95_param_1d: Num; cvar95_param_1d: Num; var99_param_1d: Num; cvar99_param_1d: Num;
    ulcer_index: Num; downside_dev_anual: Num; tracking_error_vs_spy: Num; beta_vs_spy: Num;
    estres: { escenario: string; retorno_periodo: Num; max_drawdown: Num; peor_dia: Num; dias: Num }[];
  };
  montecarlo: MonteCarlo[];
  backtest: Record<string, BacktestRow[]>;
  equity_oos: {
    fechas: string[];
    series: Record<string, (number | null)[]>;
    drawdown: Record<string, (number | null)[]>;
  };
  ranking: RankingRow[];
  eda: EdaRow[];
  covarianza: { estimador: string; condicion: Num; eigen_min: Num; eigen_max: Num; vol_media_implicita: Num }[];
  timing: {
    resumen: {
      as_of: string; score: Num; percentil_historico: Num;
      componentes: Record<string, Num>;
      probs: Record<string, Num>;
      hmm: { mu_ann: Num[]; vol_ann: Num[]; transicion: Num[][]; n_train: Num };
      ic_spearman: Record<string, Num>;
      series_omitidas?: string[];
      top_activos: ScoreActivo[]; bottom_activos: ScoreActivo[];
    };
    validacion: {
      regla: string; cagr: Num; vol: Num; sharpe: Num; maxdd: Num;
      retorno_total: Num; rotacion_mensual: Num; pct_invertido: Num;
      aportado: Num; valor_final: Num;
    }[];
    estacionalidad: {
      mes: number; n: Num; media: Num; mediana: Num;
      pct_positivo: Num; t_stat: Num; media_encogida: Num;
    }[];
    scores_activos: ScoreActivo[];
    subsenales_estres: {
      ultimo: Record<string, Num>; ultima_fecha: string;
      mensual: { fechas: string[]; series: Record<string, (number | null)[]> };
    };
    historia: {
      fechas: string[]; score: (number | null)[];
      p_calma: (number | null)[]; p_transicion: (number | null)[];
      p_estres: (number | null)[]; spy: (number | null)[];
    };
  };
  v2?: BloqueV2;
}

export interface FilaAblacion {
  etapa: string; estrategia: string; sharpe: Num; cagr: Num; vol: Num;
  max_dd: Num; calmar: Num; turnover_anual: Num;
  pos_gt_1pct_ultimo: Num; ic95_lo: Num; ic95_hi: Num;
  dsr?: Num; breakeven_bps_vs_ew?: Num;
  [k: string]: unknown;
}
export interface BloqueUniverso {
  as_of: string | null;
  fetched_at_utc?: string | null;
  data_sources?: Record<string, number> | null;
  cache_fallback_tickers?: string[] | null;
  perfiles: Cartera[]; optimizadores: Cartera[]; motores: Cartera[];
  backtest_rolling: BacktestRow[];
  backtest_expanding?: BacktestRow[];
  factores?: Record<string, Num | string>[];
  riesgo: Record<string, unknown> | null;
  montecarlo: MonteCarlo[];
  validacion: {
    dsr_trials?: Num;
    dsr?: Record<string, Num | string>[];
    stationary_vs_ew?: Record<string, Num | string>[];
    breakeven_vs_ew?: Record<string, Record<string, Num | string>>;
    var_backtest_oos_moderado?: Record<string, Num | string>[];
    evt_oos_moderado?: Record<string, Num | string>;
    evt_pot_ventana_moderado?: Record<string, Num | string>;
    factores_por_perfil?: Record<string, {
      alfa_anual: Num; r2: Num; vol_anual: Num; n_dias: Num;
      factores: Record<string, { beta: Num; share_varianza: Num }>;
      pca_var_explicada_cum?: Num[];
    }>;
    ranking_ic?: Record<string, Num | string>;
    pesos_oos_resumen?: Record<string, Record<string, Num>>;
    validacion_avanzada?: {
      estado?: string; nota?: string;
      pbo_cscv?: { pbo?: Num; n_combinaciones?: Num; n_estrategias?: Num;
        sharpe_is_elegida_media?: Num; sharpe_oos_elegida_media?: Num;
        degradacion_pendiente_oos_sobre_is?: Num;
        frecuencia_seleccion_is?: Record<string, Num> };
      purged_cv?: { n_splits?: Num };
      cpcv?: { n_splits?: Num; n_caminos?: Num };
      nested_tau_perfil_moderado?: {
        nested?: Record<string, Num>;
        oraculo_expost_inalcanzable?: Record<string, Num>;
        fijas?: Record<string, Record<string, Num>>;
        frecuencia_seleccion?: Record<string, Num>;
        folds?: { ano_externo: number; elegida_inner: string;
          sharpe_externo_elegida: Num }[];
      };
    } | null;
    no_trade_tau?: Num;
    [k: string]: unknown;
  } | null;
  regimen: {
    enabled?: boolean; vol_target_enabled?: boolean;
    probs?: Record<string, Num>; features?: string[];
    features_omitidas?: string[]; sigma_target?: Num; error?: string;
    [k: string]: unknown;
  } | null;
  ranking_ic: Record<string, Num | string> | null;
  // Aditivo rediseno D3 (todo opcional: JSON viejos degradan sin romper)
  asignacion_moderado?: Asignacion[];
  equity_oos?: {
    fechas: string[];
    series: Record<string, (number | null)[]>;
    drawdown: Record<string, (number | null)[]>;
  } | null;
  pesos_oos?: Record<string, {
    fechas: string[]; series: Record<string, (number | null)[]>;
  }> | null;
  ranking_ic_serie?: {
    fechas: string[]; ic: (number | null)[]; n_activos: (number | null)[];
  } | null;
  retornos_oos_moderado?: {
    n: number; desde: string; hasta: string;
    media_diaria: Num; sigma_diaria: Num;
    bordes: number[]; conteos: number[];
  } | null;
}
export interface BloqueV2 {
  defaults: Record<string, unknown>;
  universos: { combined: BloqueUniverso | null; etf_clean: BloqueUniverso | null };
  ablacion: { filas: FilaAblacion[]; resumen_fase5: unknown };
  registro?: {
    n_entradas?: Num; n_ensayos?: Num;
    entradas_por_origen?: Record<string, Num>;
    regla_conteo?: string;
    [k: string]: unknown;
  } | null;
  definiciones?: Record<string, string>;
  registro_entradas?: {
    id: string; fecha: string; fuente: string; origen: string;
    etapa: string; estrategia: string; universo: string; ventana: string;
    estado: string; semilla: Num; nota: string;
    hiperparams: Record<string, unknown>;
    metricas: Record<string, Num>; git_sha: string | null;
  }[];
  human?: {
    schema_version?: Num; repo_notes_path?: string;
    dimensiones_cualitativas?: string[]; almacenamiento?: string;
    efecto_en_pesos?: string;
  };
  mapa_sectores?: Record<string, string>;
  mapa_clases?: Record<string, string>;
  topes?: {
    sector_cap?: Num;
    asset_class_caps?: Record<string, Num> | null;
  } | null;
}

export const data = raw as unknown as Latest;

// ---- Etiquetas en español para los ids del pipeline ----
export const ETIQUETAS: Record<string, string> = {
  perfil_conservador: "Conservador",
  perfil_moderado: "Moderado",
  perfil_agresivo: "Agresivo",
  min_varianza: "Mínima varianza",
  max_sharpe: "Máximo Sharpe",
  risk_parity: "Risk parity",
  hrp: "HRP (López de Prado)",
  max_diversificacion: "Máxima diversificación",
  equal_weight: "Equal weight (1/N)",
  SPY_buy_hold: "SPY buy & hold",
  QQQ_buy_hold: "QQQ buy & hold",
  normal: "Normal",
  t_student: "t-Student",
  block_bootstrap: "Block bootstrap",
  "1_mes": "1 mes",
  "3_meses": "3 meses",
  "6_meses": "6 meses",
  "12_meses": "12 meses",
  combinado_rolling: "Combinado · ventana rodante 3 años",
  combinado_expanding: "Combinado · ventana expandible",
  solo_etfs_rolling: "Solo ETFs · rodante",
  solo_acciones_rolling: "Solo acciones · rodante",
  buen_ajustado_por_riesgo: "Buen ajuste por riesgo",
  defensivo: "Defensivo",
  alto_retorno_esperado: "Alto retorno esperado",
  diversificador: "Diversificador",
  especulativo_riesgo_alto: "Especulativo / riesgo alto",
  neutral: "Neutral",
  COVID_mar_2020: "COVID (marzo 2020)",
  Bear_2022: "Mercado bajista 2022",
  Caida_2018Q4: "Caída 2018-Q4",
  buy_hold: "Buy & hold SPY",
  escala_score: "Exposición ∝ score",
  binaria_score: "Binaria por score",
  tendencia_200ma: "Tendencia MA200",
  dca_fijo: "DCA fijo mensual",
  dca_score: "DCA ∝ score",
  tendencia: "Tendencia",
  contrarian: "Contrarian (extensión)",
  regimen: "Régimen HMM",
  estres: "Estrés macro/geo (proxies)",
  estacionalidad: "Estacionalidad",
  calma: "Calma",
  transicion: "Transición",
  vix_nivel: "VIX (nivel)",
  vix_estructura: "VIX (estructura temporal)",
  credito_hyg_lqd: "Crédito HYG/LQD",
  oro_vs_spy: "Oro vs SPY",
  petroleo_shock: "Shock petrolero",
  dolar: "Dólar",
  curva_10a_3m: "Curva 10 años − 3 meses",
  fhs_garch: "FHS (GARCH)",
  equity: "Renta variable",
  bonds: "Bonos",
  long_bonds: "Bonos largos",
  gold_commod: "Oro / commodities",
  Otros: "Otros",
  perfil_moderado_cvxpy: "Moderado cvxpy (γ turnover)",
  robusto_moderado: "Robusto SOCP (κ=1)",
  mean_cvar: "Mean-CVaR 95%",
  nco: "NCO (clusters)",
  perfil_moderado_regime: "Moderado + Σ régimen",
  perfil_moderado_voltarget: "Moderado + vol targeting",
  perfil_moderado_regime_voltarget: "Moderado + régimen + vol target",
  etf_clean_rolling: "etf_clean · rodante",
  mercado_equity: "Mercado equity (SPY)",
  duracion_bonos: "Duración bonos (IEF/TLT)",
  commodities_energia: "Commodities/energía (DBC/XLE)",
  defensivos: "Defensivos (XLP/XLU)",
  idiosincratico_residuo: "Idiosincrásico (residuo)",
  historico: "Histórico",
  parametrico_normal: "Paramétrico normal",
  mp_denoised: "Marchenko-Pastur denoised",
  ewma_denoised: "EWMA + correlación denoised",
  garch_denoised: "GARCH + correlación denoised",
  cvxpy_g0: "Moderado cvxpy γ=0",
  cvxpy_g005: "Moderado cvxpy γ=0.005",
  cvxpy_g02: "Moderado cvxpy γ=0.02",
  muestral: "Muestral",
  ledoit_wolf: "Ledoit-Wolf",
  ewma: "EWMA (vida media 60 días)",
  alfa_proxy: "Alfa proxy",
  fhs_ewma: "FHS (EWMA)",
};

export const etiqueta = (id: string): string => ETIQUETAS[id] ?? id;
