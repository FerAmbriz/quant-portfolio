# Comparación mu: ancla fija 8% vs CAPM rf+beta·prima (tarea 5, branch B)

Misma descarga de datos para ambos métodos (snapshot precios hasta
2026-12-29, rf serie ^IRX histórica, costos con deriva 10 bps por nocional).
Prima de mercado 5% y shrinkage 0.7 desde `config.yaml`; beta solo con
ventana de entrenamiento; rf anterior a cada rebalanceo. Solo estrategias
sensibles a mu (max_sharpe y perfiles); las demás no usan mu.

**Veredicto: no activar.** ΔSharpe CAPM−ancla positivo en la mayoría de
celdas pero el IC95 pareado incluye 0 en 24/24
combinaciones universo×ventana×estrategia. Además CAPM sube volatilidad y
empeora drawdown en combinado/solo-ETFs (p. ej. max_sharpe combinado
rodante: maxDD −11.5%→−18.3%, rotación mensual 9.8%→20.3%) a cambio de
más CAGR: es cargar más beta, no evidencia de mejor mu. La opción queda
`method: ancla` por defecto.

| universo      | ventana   | estrategia         | metodo   |   cagr |    vol |   sharpe |   max_drawdown |   rotacion |   dsharpe_vs_ancla |   ic95_lo |   ic95_hi |
|:--------------|:----------|:-------------------|:---------|-------:|-------:|---------:|---------------:|-----------:|-------------------:|----------:|----------:|
| combinado     | rolling   | max_sharpe         | ancla    | 0.0704 | 0.0683 |   0.6939 |        -0.1152 |     0.0977 |           nan      |  nan      |  nan      |
| combinado     | rolling   | perfil_conservador | ancla    | 0.0781 | 0.0741 |   0.7416 |        -0.1473 |     0.0535 |           nan      |  nan      |  nan      |
| combinado     | rolling   | perfil_moderado    | ancla    | 0.1053 | 0.1057 |   0.7827 |        -0.2066 |     0.0745 |           nan      |  nan      |  nan      |
| combinado     | rolling   | perfil_agresivo    | ancla    | 0.1395 | 0.1398 |   0.8398 |        -0.2625 |     0.0893 |           nan      |  nan      |  nan      |
| combinado     | rolling   | max_sharpe         | capm     | 0.1131 | 0.1308 |   0.7085 |        -0.1825 |     0.2033 |             0.0146 |   -0.2719 |    0.3476 |
| combinado     | rolling   | perfil_conservador | capm     | 0.0836 | 0.081  |   0.7474 |        -0.1669 |     0.0564 |             0.0058 |   -0.0424 |    0.0686 |
| combinado     | rolling   | perfil_moderado    | capm     | 0.1151 | 0.119  |   0.7822 |        -0.2385 |     0.0772 |            -0.0005 |   -0.0586 |    0.0725 |
| combinado     | rolling   | perfil_agresivo    | capm     | 0.1561 | 0.157  |   0.8559 |        -0.289  |     0.09   |             0.0162 |   -0.0455 |    0.0788 |
| combinado     | expanding | max_sharpe         | ancla    | 0.0726 | 0.0665 |   0.7409 |        -0.1215 |     0.0962 |           nan      |  nan      |  nan      |
| combinado     | expanding | perfil_conservador | ancla    | 0.0832 | 0.077  |   0.7771 |        -0.1488 |     0.0432 |           nan      |  nan      |  nan      |
| combinado     | expanding | perfil_moderado    | ancla    | 0.1198 | 0.1126 |   0.8563 |        -0.2208 |     0.0595 |           nan      |  nan      |  nan      |
| combinado     | expanding | perfil_agresivo    | ancla    | 0.1646 | 0.1523 |   0.9259 |        -0.2825 |     0.0714 |           nan      |  nan      |  nan      |
| combinado     | expanding | max_sharpe         | capm     | 0.1303 | 0.1475 |   0.7479 |        -0.2252 |     0.1998 |             0.007  |   -0.3061 |    0.3235 |
| combinado     | expanding | perfil_conservador | capm     | 0.0913 | 0.0847 |   0.8023 |        -0.172  |     0.045  |             0.0252 |   -0.0225 |    0.0895 |
| combinado     | expanding | perfil_moderado    | capm     | 0.134  | 0.1275 |   0.8695 |        -0.255  |     0.0618 |             0.0132 |   -0.0401 |    0.0797 |
| combinado     | expanding | perfil_agresivo    | capm     | 0.1821 | 0.1689 |   0.9391 |        -0.3059 |     0.0713 |             0.0132 |   -0.0384 |    0.0622 |
| solo_etfs     | rolling   | max_sharpe         | ancla    | 0.0579 | 0.0642 |   0.6259 |        -0.1102 |     0.0839 |           nan      |  nan      |  nan      |
| solo_etfs     | rolling   | perfil_conservador | ancla    | 0.0591 | 0.0654 |   0.6323 |        -0.1392 |     0.0493 |           nan      |  nan      |  nan      |
| solo_etfs     | rolling   | perfil_moderado    | ancla    | 0.0757 | 0.0898 |   0.6547 |        -0.1788 |     0.0679 |           nan      |  nan      |  nan      |
| solo_etfs     | rolling   | perfil_agresivo    | ancla    | 0.0909 | 0.1159 |   0.6523 |        -0.2236 |     0.0831 |           nan      |  nan      |  nan      |
| solo_etfs     | rolling   | max_sharpe         | capm     | 0.0881 | 0.1197 |   0.6134 |        -0.203  |     0.186  |            -0.0125 |   -0.2743 |    0.2433 |
| solo_etfs     | rolling   | perfil_conservador | capm     | 0.0629 | 0.0715 |   0.6355 |        -0.1553 |     0.0508 |             0.0032 |   -0.0553 |    0.0652 |
| solo_etfs     | rolling   | perfil_moderado    | capm     | 0.0832 | 0.1028 |   0.6524 |        -0.2119 |     0.0699 |            -0.0023 |   -0.0734 |    0.0755 |
| solo_etfs     | rolling   | perfil_agresivo    | capm     | 0.1036 | 0.1352 |   0.6627 |        -0.2691 |     0.0828 |             0.0104 |   -0.0629 |    0.09   |
| solo_etfs     | expanding | max_sharpe         | ancla    | 0.0556 | 0.0647 |   0.5883 |        -0.1158 |     0.0878 |           nan      |  nan      |  nan      |
| solo_etfs     | expanding | perfil_conservador | ancla    | 0.0589 | 0.0644 |   0.6382 |        -0.1426 |     0.0444 |           nan      |  nan      |  nan      |
| solo_etfs     | expanding | perfil_moderado    | ancla    | 0.0772 | 0.0866 |   0.6921 |        -0.1638 |     0.0596 |           nan      |  nan      |  nan      |
| solo_etfs     | expanding | perfil_agresivo    | ancla    | 0.0958 | 0.1117 |   0.7129 |        -0.2202 |     0.0745 |           nan      |  nan      |  nan      |
| solo_etfs     | expanding | max_sharpe         | capm     | 0.0959 | 0.1248 |   0.6509 |        -0.2164 |     0.1899 |             0.0626 |   -0.2137 |    0.3214 |
| solo_etfs     | expanding | perfil_conservador | capm     | 0.0637 | 0.0692 |   0.6642 |        -0.1442 |     0.0458 |             0.026  |   -0.0272 |    0.0841 |
| solo_etfs     | expanding | perfil_moderado    | capm     | 0.0861 | 0.0977 |   0.709  |        -0.199  |     0.0611 |             0.0169 |   -0.0589 |    0.0969 |
| solo_etfs     | expanding | perfil_agresivo    | capm     | 0.1091 | 0.1327 |   0.7101 |        -0.2723 |     0.0751 |            -0.0029 |   -0.0887 |    0.0862 |
| solo_acciones | rolling   | max_sharpe         | ancla    | 0.1455 | 0.1649 |   0.767  |        -0.3039 |     0.1775 |           nan      |  nan      |  nan      |
| solo_acciones | rolling   | perfil_conservador | ancla    | 0.1385 | 0.1439 |   0.8138 |        -0.293  |     0.0594 |           nan      |  nan      |  nan      |
| solo_acciones | rolling   | perfil_moderado    | ancla    | 0.153  | 0.1514 |   0.8643 |        -0.2878 |     0.0753 |           nan      |  nan      |  nan      |
| solo_acciones | rolling   | perfil_agresivo    | ancla    | 0.1758 | 0.1651 |   0.924  |        -0.2931 |     0.0875 |           nan      |  nan      |  nan      |
| solo_acciones | rolling   | max_sharpe         | capm     | 0.1666 | 0.1792 |   0.8215 |        -0.2931 |     0.1829 |             0.0545 |   -0.0796 |    0.1724 |
| solo_acciones | rolling   | perfil_conservador | capm     | 0.1406 | 0.1449 |   0.8218 |        -0.2925 |     0.06   |             0.008  |   -0.017  |    0.0321 |
| solo_acciones | rolling   | perfil_moderado    | capm     | 0.1579 | 0.1548 |   0.8758 |        -0.2918 |     0.0756 |             0.0115 |   -0.0269 |    0.0493 |
| solo_acciones | rolling   | perfil_agresivo    | capm     | 0.1848 | 0.1725 |   0.936  |        -0.2997 |     0.0872 |             0.012  |   -0.0448 |    0.0603 |
| solo_acciones | expanding | max_sharpe         | ancla    | 0.1729 | 0.1736 |   0.8732 |        -0.2863 |     0.1531 |           nan      |  nan      |  nan      |
| solo_acciones | expanding | perfil_conservador | ancla    | 0.1599 | 0.1463 |   0.9302 |        -0.2841 |     0.0447 |           nan      |  nan      |  nan      |
| solo_acciones | expanding | perfil_moderado    | ancla    | 0.1743 | 0.1556 |   0.9631 |        -0.2905 |     0.0586 |           nan      |  nan      |  nan      |
| solo_acciones | expanding | perfil_agresivo    | ancla    | 0.1993 | 0.1721 |   1.0092 |        -0.303  |     0.0679 |           nan      |  nan      |  nan      |
| solo_acciones | expanding | max_sharpe         | capm     | 0.1764 | 0.1871 |   0.8393 |        -0.2905 |     0.1597 |            -0.0339 |   -0.1635 |    0.0871 |
| solo_acciones | expanding | perfil_conservador | capm     | 0.1628 | 0.1474 |   0.9409 |        -0.2852 |     0.0455 |             0.0107 |   -0.0091 |    0.0338 |
| solo_acciones | expanding | perfil_moderado    | capm     | 0.1797 | 0.1594 |   0.9722 |        -0.2964 |     0.0595 |             0.0091 |   -0.0266 |    0.0467 |
| solo_acciones | expanding | perfil_agresivo    | capm     | 0.2069 | 0.1795 |   1.0099 |        -0.3106 |     0.0679 |             0.0007 |   -0.0476 |    0.0443 |
