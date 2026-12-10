## Dataset sources

| Source | File | Period used | Rows × columns | Project use |
|---|---|---|---|---|
| [Federal Reserve G.19 historical credit](https://www.federalreserve.gov/Releases/G19/hist/HIST/cc_hist_tc.html) | Fed_G19_Historical_1971_2011.csv | Jun 1971–Jan 2011 | 476 × 9 | Slide 18 and Streamlit. Loan terms, rates, amounts financed and inflation-adjusted payment scenarios. |
| [Federal Reserve via FRED](https://fred.stlouisfed.org/data/DTCTLVENMNM) | Fed_New_Car_Terms_2008_2024.csv | Mar 2008–Dec 2024 | 68 × 2 | Slide 18. Amount-weighted new car loan terms. |
| [Federal Reserve via FRED](https://fred.stlouisfed.org/data/TERMCBAUTO48NS) | historical_rates.csv | 1972–1980 | 36 × 2 | Slide 17. Historical 48-month bank rates. |
| [Federal Reserve via FRED](https://fred.stlouisfed.org/series/TERMCBAUTO48NS) | fed_48_month_rates.csv | 2002–2024 | 92 × 2 | Slides 16–17 and 19. Bank rates on 48-month loans. |
| [Federal Reserve G.19](https://www.federalreserve.gov/releases/g19/20250207/) | fed_long_terms.csv | 2020–2024 | 5 × 3 | Slide 19. Bank rates for 60 and 72 months. |
| [EPA Automotive Trends](https://www.epa.gov/automotive-trends/explore-automotive-trends-data) | summary.csv | 1975–2024 | 408 × 10 | Slides 5–6 and 9–11. Production, MPG and forecasting. |
| [EPA Automotive Trends](https://www.epa.gov/automotive-trends/explore-automotive-trends-data) | detail.csv | 1975–2024 | 5,661 × 57 | Manufacturer and vehicle category checks. |
| [BEA via FRED](https://fred.stlouisfed.org/series/LAUTONSA) · [Link 2](https://fred.stlouisfed.org/series/LTOTALNSA) | sales.csv | 1976–2024 | 588 × 3 | Showroom dashboard. Monthly auto and total light vehicle sales. |
| [BEA Table 7.2.5S](https://apps.bea.gov/iTable/?categories=underlying&isuri=1&nipa_table_list=2017&reqid=19&step=3) | bea_autos_1976_2001.csv | 1976–2001 | 312 × 3 | Historical passenger car spending and sales weights. |
| [BEA Table 7.2.5S](https://apps.bea.gov/iTable/?categories=underlying&isuri=1&nipa_table_list=2017&reqid=19&step=3) · [Link 2](https://db.nomics.world/BEA/NIUnderlyingDetail-U70205S) | bea_transactions_monthly.csv | 2002–2024 | 276 × 6 | Passenger car and light truck spending. |
| [Census H-5 and BLS](https://www.census.gov/data/tables/time-series/demo/income-poverty/historical-income-households.html) · [Link 2](https://data.bls.gov/timeseries/CUUR0000SETA01) · [Link 3](https://data.bls.gov/timeseries/CUUR0000SA0) | affordability_national_1975_2024.csv | 1975–2024 | 50 × 9 | National income and inflation adjustments. |
| [Census H-6](https://www.census.gov/data/tables/time-series/demo/income-poverty/historical-income-households.html) | affordability_regions_1975_2024.csv | 1975–2024 | 250 × 4 | Slide 15. Regional income growth. |
| [BLS CPI-U](https://www.bls.gov/news.release/archives/cpi_11102026.htm) | cpi_reference.csv | Oct 2026 | 1 × 2 | Supplementary purchasing power reference. |
| [DOE Alternative Fuels Data Center](https://afdc.energy.gov/data) | gas.csv | 1975–2024 | 50 × 3 | Gasoline prices in nominal and real dollars. |
| [DOE and NREL](https://www.energy.gov/sites/prod/files/2015/10/f27/QAR_2015Q2_September%202015.pdf#page=44) | survey.csv | 1980–2015 | 19 × 7 | Buyer priorities across 19 survey years. |

Dimensions count original CSV rows excluding headers. EPA files include preliminary 2025 data, excluded from analysis. Slide 18 uses December 1975–2005 snapshots from historical G.19 and December 2015 and 2024 from the newer series.