# Auto financing extracts

The CSVs under data/ use ISO months. Rates are percentages and maturity is the average number of months specified in new-car contracts. It does not measure actual payoff time.

- [Federal Reserve historical G.19 table](https://www.federalreserve.gov/Releases/G19/hist/HIST/cc_hist_tc.html) supplied Fed_G19_Historical_1971_2011.csv. All 476 months and all 9 columns are retained, with short headers. NA means unavailable, never zero. The first four numeric fields describe bank loans (48-month new car, 24-month personal, all credit card accounts, and cards assessed interest). The last four describe new-car loans at auto finance companies (rate, maturity, loan-to-value percentage, nominal dollars financed). The original credit-card series carries a respondent-panel warning for November 1994.
- [Federal Reserve via FRED, DTCTLVENMNM](https://fred.stlouisfed.org/data/DTCTLVENMNM) supplied Fed_New_Car_Terms_2008_2024.csv. The 68 nonmissing quarterly observations from March 2008 through December 2024 are weighted by the amount financed. Months without reported observations are omitted.

Slide 18 takes December 1975, 1985, 1995 and 2005 from the archive and December 2015 and 2024 from the newer series. The sources overlap and can differ in measurement. Use the snapshots as a historical comparison, not a continuous harmonized series. The bars represent selected years. Individual borrowers may have different terms.

The additional Streamlit calculation uses December 1975–2010 from the archive and annual all-items CPI-U from the project. Real balance equals the nominal amount financed times 2024 CPI divided by that year's CPI. Payment estimates assume 48 monthly installments, no extra down payment on an already financed balance, and no fees. The alternative fixes the rate at December 1975. These are illustrations using aggregate data, not observed monthly payments. Slide 19 instead uses a purchase price with 20% down and term-specific bank rates.
