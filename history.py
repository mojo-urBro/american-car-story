"""Federal Reserve finance-company loan terms. No interpolation or pooling."""
import pandas as pd
from analysis import DATA,loan_payment
def sources():
    old=pd.read_csv(DATA/'Fed_G19_Historical_1971_2011.csv',index_col='Month')
    recent=pd.read_csv(DATA/'Fed_New_Car_Terms_2008_2024.csv',index_col='Month')
    assert old.shape==(476,8) and recent.shape==(68,1)
    assert all(x.index.is_unique and x.MaturityMonths.gt(0).all() for x in [old,recent])
    return old,recent

def comparison():
    old,recent=sources()
    series=pd.concat([old.loc[['1975-12','1985-12','1995-12','2005-12'],'MaturityMonths'], recent.loc[['2015-12','2024-12'],'MaturityMonths']])
    return series.rename(index=lambda m:m[:4]).to_frame('Average loan term (months)')

def borrowing():
    old,_=sources()
    cpi=pd.read_csv(DATA/'affordability_national_1975_2024.csv',index_col='Year').All_Items_CPI
    d=old.loc[[f'{y}-12' for y in range(1975,2011)]].copy()
    d.index=d.index.str[:4].astype(int)
    amount=d.AmountFinancedUSD*cpi[2024]/cpi.loc[d.index]
    apr=d.AutoFinanceRatePct
    return pd.DataFrame({'Amount financed (2024 $)':amount,'Rate (%)':apr,'Term (months)':d.MaturityMonths,
    '48-month payment (2024 $)':loan_payment(amount,0,apr),
    '48-month payment at 1975 rate (2024 $)':loan_payment(amount,0,apr.iloc[0])})
