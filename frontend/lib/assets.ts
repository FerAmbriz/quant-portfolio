// Tipos del contrato assets.json (fases C-G). Se carga bajo demanda
// (dynamic import) para no inflar el First Load: latest.json sigue
// siendo la fuente de las secciones 00-07/09-10.
import type { Num } from "./data";

export interface FactorProxyRow {
  factor: string; coef: Num; coef_anualizado: Num;
  error_estandar: Num; ic95_lo: Num; ic95_hi: Num;
  t_stat: Num; p_valor: Num; r2: Num; n_obs: Num;
  ventana_desde: string; ventana_hasta: string;
}

export interface ContraMetricas {
  ret_esperado_anual?: Num; vol_anual?: Num; sharpe_esperado?: Num;
  cvar95_hist_1d?: Num; max_drawdown_ventana_pesos_fijos?: Num;
  ratio_diversificacion?: Num; n_posiciones_1pct?: Num;
  turnover_cambio_una_via?: Num; error?: string;
}

export interface FichaActivo {
  identidad: {
    ticker: string; nombre: string | null; nombre_estado: string;
    tipo: string; clase_activo: string; sector: string | null;
    industria: null; industria_estado: string;
    market_cap: null; market_cap_estado: string;
    universo: string; fecha_corte: string;
    precio_cierre: Num; precio_fecha: string | null;
    adv_21d_acciones: Num; adv_21d_usd: Num;
    adv_63d_acciones: Num; adv_63d_usd: Num;
    obs_ventana: Num; obs_historico: Num; disponibilidad: string;
  };
  retorno_esperado: {
    media_hist_anual_ventana: Num;
    retorno_geometrico_anual_historico: Num;
    momentum_12_1: Num; momentum_6_1: Num; momentum_3_1: Num;
    descomposicion_anchor8: {
      componente_media: Num; componente_ancla_8pct: Num;
      tilt_momentum: Num; mu_pre_clip: Num; mu_esperado_activo: Num;
      shrinkage_coef: Num; shrinkage_target: Num;
      momentum_weight: Num; nota: string;
    };
    estimadores_alternativos_no_aditivos: {
      prior_clase_rf_mas_prima: Num;
      black_litterman_pi: Num;
      black_litterman_posterior_views_momentum: Num;
      capm_rf_beta_prima_experimental: Num;
      estado: string;
      posterior_bayesiano_intervalos_creibles: null;
      posterior_estado: string;
    };
  };
  riesgo: {
    vol_hist_anual_ventana: Num; vol_ewma_anual: Num;
    vol_garch_anual: Num; beta_spy_ventana: Num;
    corr_spy_ventana: Num; downside_dev_anual: Num;
    var95_hist_1d: Num; cvar95_hist_1d: Num;
    var99_hist_1d: Num; cvar99_hist_1d: Num;
    evt_pot_gpd: Record<string, Num | string>;
    max_drawdown_historico: Num; skew_ventana: Num;
    kurtosis_exceso_ventana: Num; corr_portafolio_moderado: Num;
    contrib_riesgo_moderado: Num; contrib_cvar95_moderado: Num;
    portafolio_moderado_referencia: {
      vol_anual: Num; var95_hist_1d: Num; cvar95_hist_1d: Num;
    };
  };
  factores_proxy: {
    estado: string; filas: FactorProxyRow[]; no_disponibles: string[];
  };
  posicion: {
    peso_moderado: Num; peso_minimo: Num;
    peso_minimo_si_se_mantiene: Num; peso_maximo_tope: Num;
    contrib_retorno_esperado: Num;
    contrib_riesgo_por_perfil: Record<string, Num>;
    pesos_por_estrategia: Record<string, Num>;
    correlaciones_top: { ticker: string; corr: Num }[];
    nota_peso_actual: string;
  };
  contrafactual: {
    base_moderado: ContraMetricas;
    eliminacion_directa: ContraMetricas;
    reoptimizado_sin_activo: ContraMetricas;
    nota: string;
  };
}

export interface ContrasteActivo {
  ticker: string; nombre: string | null; tipo: string | null;
  clase_activo: string | null; sector: string | null;
  n_obs: Num; cobertura_ventana: Num;
  sharpe: Num; cagr: Num; vol: Num; max_drawdown: Num;
  sortino: Num; calmar: Num; ret_acumulado: Num;
  cvar95_hist_1d: Num; turnover_anual: Num;
  peso_moderado: Num; contrib_riesgo_moderado: Num;
  delta_sharpe_reopt_sin_activo_insample: Num;
  delta_vol_reopt_sin_activo_insample: Num;
}

export interface ContrasteReferencia {
  etiqueta: string; estrategia: string;
  sharpe: Num; cagr: Num; vol: Num; max_drawdown: Num;
  sortino: Num; calmar: Num; ret_acumulado: Num;
  turnover_anual: Num;
}

export interface ContrasteBloque {
  universo: string;
  ventana: { desde: string | null; hasta: string | null; n_dias: Num; fuente: string };
  rf_descripcion: string;
  activos: ContrasteActivo[];
  referencias: {
    moderado?: ContrasteReferencia;
    equal_weight?: ContrasteReferencia;
    spy?: ContrasteReferencia;
  };
  notas: string[];
  caveats: string[];
}

export interface BloqueActivos {
  universo: string; fecha_corte: string; rf: Num;
  ventana_estimacion: { desde: string; hasta: string; n_dias: Num; anos: Num };
  activos: Record<string, FichaActivo>;
  rolling: {
    fechas: string[]; ventana_dias: Num;
    series: Record<string, Record<string, (number | null)[]>>;
  };
  correlacion: { tickers: string[]; matriz: (number | null)[][] };
  espectro: {
    eigenvalues_corr: (number | null)[]; lambda_plus_mp: Num;
    n_activos: Num; t_obs: Num; var_explicada_pc1: Num;
  };
  contraste?: ContrasteBloque | null;
  evaluacion_pronostico_vol: {
    filas: {
      fecha: string; realizada_media: Num; pron_hist_media: Num;
      pron_ewma_media: Num; rmse_hist: Num; rmse_ewma: Num;
    }[];
    rmse_hist_medio?: Num; rmse_ewma_medio?: Num; nota: string;
  };
}

export interface AssetsData {
  meta: {
    as_of: string | null; generated_at_utc?: string; fuente?: string;
    contrato_variable?: string; unidades?: Record<string, string>;
    no_disponible?: string[]; error?: string;
  };
  universos: { combined: BloqueActivos | null; etf_clean: BloqueActivos | null };
  regimen_mercado: {
    fechas: string[]; p_calma: (number | null)[];
    p_transicion: (number | null)[]; p_estres: (number | null)[];
    spy: (number | null)[]; nota: string;
  } | null;
}

let cache: Promise<AssetsData | null> | null = null;

/** Carga diferida: chunk separado, solo al abrir Asset-Level/Estimación. */
export function loadAssets(): Promise<AssetsData | null> {
  if (!cache) {
    cache = import("../data/assets.json")
      .then((m) => (m.default ?? m) as unknown as AssetsData)
      .catch(() => null);
  }
  return cache;
}
