(Chap_UBI)=
# Universal Basic Income (UBI)

OG-Core models a universal basic income (UBI) policy directly in its theory and code, on which `OG-PHL` is built. UBI enters the household budget constraint, described in the [Budget Constraint](https://pslmodels.github.io/OG-Core/content/theory/households.html#budget-constraint) section of the households chapter of the [OG-Core documentation](https://pslmodels.github.io/OG-Core/). **The `OG-PHL` baseline has no UBI**: `ubi_nom_017`, `ubi_nom_1864` and `ubi_nom_65p` are zero in the packaged parameters. This chapter describes how a UBI reform would be specified.

(SecUBIcalc)=
## Calculating UBI

  OG-Core calculates the time series of UBI transfers to each household in model units, $ubi_{j,s,t}$, and total UBI spending, $UBI_t$, from five parameters (`ubi_growthadj`, `ubi_nom_017`, `ubi_nom_1864`, `ubi_nom_65p` and `ubi_nom_max`) and three $S\times J$ matrices of household composition by lifetime-income group $j$ and age $s$ of the household head: `ubi_num_017_mat`, `ubi_num_1864_mat` and `ubi_num_65p_mat`, the number of children aged 0–17, adults aged 18–64 and seniors aged 65 and over per household. OG-Core fixes these matrices at 1.1, 0.85 and 0.15 for every age and group; they are not parameters `OG-PHL` sets.

  The transfer to each household in the first period, in pesos, $ubi^{\$}_{j,s,t=0}$, follows from these. `ubi_nom_017` is the transfer per child aged 17 and under, `ubi_nom_1864` per adult aged 18–64, `ubi_nom_65p` per senior aged 65 and over, and `ubi_nom_max` the maximum per household (₱40,000, OG-Core's default, which is also the largest value its parameter validation accepts).

  ```{math}
  :label: EqUBIubi_dol_jst0
    \begin{split}
      ubi^{\$}_{j,s,t=0} = \min\Bigl(&\texttt{ubi_nom_max}, \\
      &\texttt{ubi_nom_017} * \texttt{ubi_num_017_mat}_{j,s} + \\
      &\texttt{ubi_nom_1864} * \texttt{ubi_num_1864_mat}_{j,s} + \\
      &\texttt{ubi_nom_65p} * \texttt{ubi_num_65p_mat}_{j,s}\Bigr) \quad\forall j,s
    \end{split}
  ```

  The rest of the time periods of the household UBI transfer and the respective steady-states are determined by whether the UBI is growth adjusted or not as given in the `ubi_growthadj` Boolean parameter. The following two sections cover these two cases.


(SecUBI_NonGrowthAdj)=
## UBI specification not adjusted for economic growth

  A non-growth adjusted UBI (`ubi_growthadj = False`) is one in which the initial nonstationary peso-valued $t=0$ UBI matrix $ubi^{\$}_{j,s,t=0}$ does not grow, while the economy's long-run growth rate is $g_y$ for the most common parameterization where the long-run growth rate is positive $g_y>0$.

  ```{math}
  :label: EqUBIubi_dol_NonGrwAdj_jst
    ubi^{\$}_{j,s,t} = ubi^{\$}_{j,s,t=0} \quad\forall j,s,t
  ```

  As described in the [OG-Core chapter on stationarization](https://pslmodels.github.io/OG-Core/content/theory/stationarization.html), the stationarized UBI transfer to each household $\hat{ubi}_{j,s,t}$ is the nonstationary transfer divided by $e^{g_y t}$, the growth of productivity since the initial period, and by the factor that converts pesos to model units. When the long-run economic growth rate is positive $g_y>0$ and the UBI specification is not growth-adjusted the steady-state stationary UBI household transfer is zero $\overline{ubi}_{j,s}=0$ for all lifetime income groups $j$ and ages $s$ as time periods $t$ go to infinity. OG-Core instead sets the stationarized steady-state UBI transfer matrix to its stationarized value in period $T$.

  ```{math}
  :label: EqUBIubi_mod_NonGrwAdj_SS
    \overline{ubi}_{j,s} = ubi_{j,s,t=T} \quad\forall j,s
  ```

  Note that in non-growth-adjusted case, if $g_y<0$, then the stationary value of $\hat{ubi}_{j,s,t}$ is going to infinity as $t$ goes to infinity. Therefore, a UBI specification must be growth adjusted for any assumed negative long run growth $g_y<0$.[^GrowthAdj_note]


(SecUBI_GrowthAdj)=
## UBI specification adjusted for economic growth

  A growth-adjusted UBI (`ubi_growthadj = True`) grows with the economy's productivity, so its stationarized value is constant: $\hat{ubi}_{j,s,t}$ is $ubi^{\$}_{j,s,t=0}$ divided by the peso factor for every $t$, and the steady state carries the same matrix.



[^GrowthAdj_note]: OG-Core's parameter validation accepts only `ubi_growthadj = True` when `g_y_annual < 0` (OG-Core's `default_parameters.json`). `OG-PHL`'s $g_y$ is positive.
