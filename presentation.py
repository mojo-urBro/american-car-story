"""Default presentation views, calculated from the project CSVs."""
import pandas as pd
import plotly.graph_objects as go
import analysis as a

def views():
    _,summary,_,mix,v,sc=a.load_epa()

    national,_,regional=a.load_affordability()
    recent=a.load_transaction_months('bea_transactions_monthly.csv',2002,2024)
    history,_=a.historical_auto_prices(national,recent)
    c=a.transactions(national,recent,history)
    _,pred,scores=a.forecast(v)
    mpg=summary.pivot(index='Vehicle Type',columns='Model Year',values='Real-World MPG').loc[
        ['Car SUV','Sedan/Wagon','Minivan/Van','Truck SUV','Pickup'],[1975,2024]]
    power=v[['MPG','Horsepower']]
    power=(100*power/power.loc[1975]).round(5).rename(columns={'MPG':'Fuel economy (MPG)'})
    comparison=sc.loc[[1975,2024]].rename(index=lambda y:f'{y} mix').to_frame('MPG with 2024 efficiency')
    growth=(regional.loc[2024]-100).round(1)
    regions=(growth.drop('United States').sort_values(ascending=False)/100).to_frame('Real median income growth (%)')
    rates=pd.read_csv(a.DATA/'fed_long_terms.csv',index_col=0).loc[2024]
    price=c.loc[2024,'All new light vehicles']
    rates={'48':c.loc[2024,'Finance rate'],**rates.to_dict()}
    loan=pd.DataFrame({'Payment':[a.loan_payment(price,.20,rates[t],int(t)) for t in ['48','60','72']]},index=['48 months','60 months','72 months'])
    trip=100/v.MPG
    # Compare the same passenger-car population and use the same annual CPI for both lines.
    income=national['Income_Current_Dollars']*national.loc[2024,'All_Items_CPI']/national['All_Items_CPI']
    trends=pd.DataFrame({'Median household income':income.reindex(history.index),'Average spending per car':history['2024 dollars']})
    then=history.loc[[1976,2024],['2024 dollars']].rename(columns={'2024 dollars':'Average spending per car'})
    then.index=then.index.astype(str)
    change=then.iloc[1,0]-then.iloc[0,0]
    share=history['Share of median annual income (%)']
    import trip as calculator
    fuel=calculator.gallons(2024,100).drop('All').to_frame('Gallons')
    errors=scores[['MAE (MPG)']]
    rate=pd.read_csv(a.DATA/'historical_rates.csv')
    rate=rate.groupby(rate.Month.str[:4]).Rate.mean().div(100).to_frame('48-month loan rate')
    rate.loc['2024']=c.loc[2024,'Finance rate']/100
    years=[1976,1977,1978,1979,1980,2024]
    payments=pd.DataFrame(index=years)
    payments['48-month bank rate (%)']=rate.iloc[:,0].reindex(list(map(str,years))).values*100
    payments['Average passenger car ($)']=history['Nominal dollars']
    payments['Median household income ($)']=national['Income_Current_Dollars']
    payments['Monthly bill ($)']=a.loan_payment(payments['Average passenger car ($)'],.2,payments['48-month bank rate (%)'])
    burden=(payments['Monthly bill ($)']*12/payments['Median household income ($)']).to_frame('Payment share of gross income')
    burden.index=burden.index.astype(str)
    data={
    4:('Production by body style','Production share (%)',mix,'EPA production shares combine both SUV categories.'),
    8:('Fuel economy by vehicle type','Real-world MPG',mpg,f'Overall MPG rose from {v.MPG[1975]:.2f} to {v.MPG[2024]:.2f}. A 100-mile trip took {trip[1975]:.1f} gallons in 1975 and {trip[2024]:.1f} in 2024, a {100*(1-trip[2024]/trip[1975]):.0f}% reduction. Overall MPG comes from the EPA All row.'),
    5:('Power and fuel economy','Index (1975 = 100)',power,'EPA annual national averages. A value of 200 means twice the 1975 level.'),
    9:('Same trip, different vehicles','Gallons per 100 miles',fuel,'2024 EPA averages. Try the Trip calculator in the sidebar to change the distance, model year and vehicle type.'),
    10:('Does regression beat last year’s MPG?','Mean absolute error (MPG)',errors,'Lower is better. Both forecasts missed by about 0.35 MPG on average across 2015–2024.'),
    12:('Were cars cheaper in 1976?','2024 dollars',then,f'Average passenger car spending rose by ${change:,.0f} ({100*change/then.iloc[0,0]:.1f}%) after inflation. BEA spending weighted by sales and adjusted with BLS CPI-U.'),
    13:('Car spending and household income','2024 dollars',trends,f'Average passenger car spending represented {share[1976]:.1f}% of annual median household income in 1976 and {share[2024]:.1f}% in 2024. Both series use BLS all-items CPI-U.'),
    14:('Income growth by region','Real income growth, 1975–2024',regions,f"U.S. growth was {growth['United States']:.1f}%. Census H-5 and H-6. National vehicle prices do not measure regional affordability."),
    15:('How much of every $100 goes to the loan?','Gross monthly median household income (%)',c[['Payment share of monthly income']],'At 20% down over 48 months, the estimated bill took $13.22 of every $100 of gross median income in 2002 and $13.37 in 2024.'),
    16:('Were passenger cars easier to finance in 1976?','Share of gross monthly median income',burden,'Passenger cars only. With 20% down for 48 months, the estimated bill took 10.61% of median income in 1976 and 9.44% in 2024. The last bar jumps to 2024.'),
    17:('How long did buyers agree to pay?', 'Average scheduled term (months)', __import__('history').comparison(),'December snapshots from auto finance companies. Historical G.19 through 2005 in this chart. The 2015 and 2024 observations use the newer amount-weighted series. Contract terms can differ from actual payoff time.'),
    18:('Monthly payments by loan term','Monthly payment ($)',loan,'2024 average purchase price, 20% down and term-specific Federal Reserve rates. Explore alternatives in Loan calculator.')}
    return {k+1:v for k,v in sorted(data.items())}

def figure(n,unit,df):
    n -= 1  # Chart styles use the original numbering before the dashboard slide.
    fig=go.Figure()
    for j,col in enumerate(df):
        args=dict(x=df.index.tolist(),y=df[col].tolist(),name=str(col))
        if n in (8,9,10,12,14,16,17,18):
            fmt={8:'.1f',9:'.2f',10:'.3f',12:',.0f',14:'.1%',16:'.2%',17:'.1f',18:',.0f'}[n]
            labels=[('$' if n in (12,18) else '')+format(v,fmt) for v in df[col]]
            fig.add_bar(**args,text=labels,textposition='outside',cliponaxis=False,marker_color=('#A6B5BD' if n==8 and j==0 else '#145577'))
        else:
            fig.add_scatter(**args,mode='lines+markers' if n==10 else 'lines',line=dict(width=3,color=['#195875','#B14E23','#625674','#424242'][j],dash=['solid','dash','dot','dashdot'][j]))
    fig.update_layout(height=490,barmode='group',hovermode='x unified',yaxis_title=unit,legend=dict(orientation='h',y=1.16),margin=dict(t=70,b=60),template='plotly_white')
    if n in (8,9,10,12,14,16,17,18):
        fig.update_yaxes(range=[0,df.max().max()*1.22])
    elif n!=10:
        fig.update_yaxes(rangemode='tozero')
    if n in (14,16):fig.update_yaxes(tickformat='.0%')
    if n in (12,16,17):fig.update_xaxes(type='category')
    return fig