from pathlib import Path
import pandas as pd
import plotly.express as px
import streamlit as st
from analysis import loan_payment
base=Path(__file__).resolve().parent
import plotly.graph_objects as go

def show_priorities():
    data = pd.read_csv(base/'survey.csv',index_col='Year')
    df = data.drop(columns='Unsure')
    st.subheader('What mattered most to car buyers?')
    st.write('Fuel economy led in 1980 (42%) and again in 2011 (29%). Dependability led in 2015 (31%).')
    year = st.select_slider('Survey year',options=df.index.tolist(),value=2015)
    row = df.loc[year]
    winners = ' and '.join(row.index[row == row.max()])
    st.write(f'**{year} · {winners}** ranked first ({row.max()}% each).' if (row==row.max()).sum()>1 else f'**{year} · {winners}** ranked first ({row.max()}%).')
    fig = go.Figure()
    for col,color,dash,symbol in zip(df,['#007471','#B54A14','#414D99','#932958','#687126'],
            ['solid','dash','dot','dashdot','longdash'],['circle','square','diamond','triangle-up','cross']):
        fig.add_scatter(x=df.index,y=df[col],name=col,mode='lines+markers',
            line=dict(color=color,dash=dash,width=3),marker=dict(symbol=symbol,size=8),
            hovertemplate='%{y}%<extra></extra>')
    fig.add_vline(x=year,line_color='gray',line_dash='dot',layer='below')
    fig.update_layout(hovermode='x unified',legend=dict(orientation='h',y=1.15),
        yaxis=dict(title='Share ranking each feature first',ticksuffix='%',range=[0,50]),
        xaxis=dict(title='Survey year',dtick=5),height=510)
    st.plotly_chart(fig,width='stretch')
    st.caption('Click a legend label to hide a line. Points mark 19 survey years. Lines connect available responses across gaps. The survey measures stated priorities, not purchases.')
    st.markdown('[Source · DOE and NREL vehicle surveys](https://www.energy.gov/sites/prod/files/2015/10/f27/QAR_2015Q2_September%202015.pdf#page=44)')
    with st.expander('Survey data including unsure responses'):
        st.dataframe(data)
        st.download_button('Download survey CSV',data.to_csv(),'survey.csv')

def read(name):
    return pd.read_csv(base/(name+'.csv'),index_col=0)
def chart(df,title,unit):
    fig=px.line(df,markers=True,title=title,labels={'value':unit,'variable':''},
                color_discrete_sequence=['#0072B2','#D55E00','#75549E','#555555'])
    for trace,dash in zip(fig.data,['solid','dash','dot','dashdot']):
        trace.line.dash=dash
    fig.update_layout(hovermode='x unified',legend=dict(orientation='h',y=-.22))
    st.plotly_chart(fig,width='stretch')
st.set_page_config(page_title='The American car',layout='wide',initial_sidebar_state='expanded')
st.title('What happened to the American car?')
st.caption('Michael Odemena   /   CS 7510   /   U.S. new light vehicles, 1975–2024')
page=st.sidebar.radio('Explore',['Trip calculator','Presentation','Showroom','Buyer priorities','Fuel economy','Purchase price','Loan calculator','Forecast','Dataset sources'])
v=read('annual_vehicles')
c=read('transaction_and_financing')
if page=='Presentation':
    import presentation
    @st.cache_data
    def load_slides(source_stamp):
        return presentation.views()
    slides=load_slides([(p.name,p.stat().st_mtime_ns) for p in sorted((base).glob('*.csv'))])
    slides=dict(list(slides.items())[:2]+[('6A',('Buyer priorities',))]+list(slides.items())[2:])
    n=st.selectbox('Choose a PowerPoint chart',list(slides),format_func=lambda k:f'Slide {k} — {slides[k][0]}')
    if n=='6A':
        show_priorities()
        st.sidebar.download_button('Download offline dashboard',(base/'Auto_Financing.html').read_bytes(),'Auto_Financing.html')
        st.stop()
    title,unit,frame,note=slides[n]
    st.subheader(title)
    st.plotly_chart(presentation.figure(n,unit,frame),width='stretch')
    st.write(note)
    with st.expander('Chart data'):
        st.dataframe(frame*100 if n in (15,17) else frame)
        st.download_button('Download chart data',(frame*100 if n in (15,17) else frame).to_csv(),f'slide_{n}.csv')
    if n==10:
        import trip
        trip.show()
    if n==13:
        import analysis
        st.subheader('What about larger vehicles?')
        st.caption('Only autos and light trucks are available separately, starting in 2002. These are group averages, with no separate SUV or pickup price.')
        cp=analysis.load_affordability()[0]['All_Items_CPI']
        real=c[['Autos','Light trucks']].mul(cp.loc[2024]/cp.reindex(c.index),axis=0)
        chart(real,'Annual spending by vehicle group','2024 dollars')
    if n==18:
        st.markdown('[Original Federal Reserve G.19 historical table](https://www.federalreserve.gov/Releases/G19/hist/HIST/cc_hist_tc.html)')
        import history
        old,new=history.sources()
        st.subheader('Did lower rates make up for borrowing more?')
        st.caption('Compare December observations, 1975–2010. Annual CPI-U converts each financed amount to 2024 dollars. These illustrative payments hold the term at 48 months and use the financed balance directly.')
        table=history.borrowing()
        year=st.slider('Comparison year',1976,2010,2005)
        st.dataframe(table.loc[[1975,year]].round(2))
        first,now=table.loc[1975],table.loc[year]
        saving=now.iloc[4]-now.iloc[3]
        st.write(f"At the {year} balance, the {year} rate changes the monthly payment by ${-saving:+,.2f} versus the 1975 rate. The net change from the 1975 payment is ${now.iloc[3]-first.iloc[3]:+,.2f} per month.")
        with st.expander('Browse and download the original observations'):
            for name,frame in [('Fed_G19_Historical_1971_2011.csv',old),('Fed_New_Car_Terms_2008_2024.csv',new)]:
                st.download_button(name,(base/name).read_bytes(),name)
                st.dataframe(frame)
    if n==17:
        st.subheader('What went into the monthly bill?')
        rates=pd.read_csv(base/'historical_rates.csv')
        rates=rates.groupby(rates.Month.str[:4].astype(int)).Rate.mean()
        rates.loc[2024]=c.loc[2024,'Finance rate']
        prices=read('historical_auto_expenditures')['Nominal dollars']
        h=pd.DataFrame({'Bank rate (%)':rates,'Passenger car ($)':prices.reindex(rates.index)})
        h['Monthly bill ($)']=loan_payment(h['Passenger car ($)'],.20,h['Bank rate (%)'])
        h['Income share (%)']=frame.set_axis(frame.index.astype(int)).iloc[:,0]*100
        st.dataframe(h.round(2))
        st.caption('Bank rates start in 1972. Spending data start in 1976. Dollar figures here use each year’s dollars. All rates cover new cars as a group.')
        st.caption('For production percentages by vehicle type, see the separate EPA table below. These percentages describe manufacturing, not borrowing costs.')
        st.dataframe(read('annual_production_share').loc[1975:1980].round(2))
elif page=='Trip calculator':
    import trip
    trip.show()
elif page=='Buyer priorities':
    show_priorities()
elif page=='Showroom':
    a,b=st.slider('Model years',1975,2024,(1975,2024))
    chart(read('annual_production_share').loc[a:b],'Which vehicles did manufacturers build?','Production share (%)')
    chart(read('annual_sales').loc[a:b,['Autos','Light trucks']],'What sold in those calendar years?','Millions of vehicles')
    st.caption('EPA production and BEA sales use different categories. Light trucks include pickups and vans. Sales begin in 1976.')
elif page=='Fuel economy':
    yr=st.slider('Use this year’s production shares',1975,2024,1975)
    mpg=read('mix_scenarios').loc[yr].iloc[0]
    st.metric('2024 efficiency with selected mix',f'{mpg:.2f} MPG',f'{mpg-v.loc[2024,"MPG"]:+.2f} MPG vs. actual 2024')
    st.write('Each body style keeps its 2024 fuel economy. We average gallons per mile using the selected shares, then invert.')
    chart(v[['MPG']],'What actually happened?','Miles per gallon')
    st.caption('EPA Automotive Trends, five body styles.')
elif page=='Purchase price':
    basis=st.radio('Passenger car dollars',['2024 dollars','Nominal dollars'],horizontal=True)
    chart(read('historical_auto_expenditures')[[basis]],'Passenger cars since 1976','Dollars')
    st.caption('BEA monthly spending weighted by units sold. BLS CPI-U adjusts purchasing power.')
elif page=='Loan calculator':
    y=st.slider('Purchase year',2002,2024,2024)
    group=st.selectbox('Vehicle group',['All new light vehicles','Autos','Light trucks'])
    down=st.slider('Down payment (%)',0,50,20)
    income=st.number_input('Annual gross household income ($)',min_value=1,value=int(c.loc[y,'Median income']),key=str(y))
    price=c.loc[y,group]
    rates={48:c.loc[y,'Finance rate']}
    if y>=2020:
        rates.update(read('loan_terms').loc[[y]].set_index('Months')['Rate (%)'].to_dict())
    term=st.radio('Months',list(rates),horizontal=True)
    st.write(f'Average expenditure ${price:,.0f} with ${price*down/100:,.0f} down. Bank rate {rates[term]:.2f}%.')
    pay=loan_payment(price,down/100,rates[term],term)
    for col,label,x in zip(st.columns(3),['Monthly payment','Total interest','Share of gross income'],[f'${pay:,.0f}',f'${pay*term-price*(1-down/100):,.0f}',f'{1200*pay/income:.2f}%']):
        col.metric(label,x)
    st.caption('BEA, Federal Reserve G.19 and Census. Longer terms available from 2020. Excludes fees, taxes, insurance and running costs. The chart below always uses the standard scenario.')
    chart(c[['Payment share of monthly income']],'All vehicles, 20% down, 48 months','Gross median household income (%)')
elif page=='Dataset sources':
    st.markdown((base/'DATASETS.md').read_text(encoding='utf8'))
else:
    st.write('The regression uses last year’s MPG, horsepower, weight and SUV share. The baseline repeats last year’s MPG. Training targets span 1976–2014.')
    chart(read('model_test_predictions'),'One-year forecasts for 2015–2024','MPG')
    st.dataframe(read('model_test_metrics').round(3))
    st.write('Both missed by about 0.35 MPG on average. Regression had a lower root mean squared error, which gives larger misses extra weight.')
st.sidebar.download_button('Download offline dashboard',(base/'Auto_Financing.html').read_bytes(),'Auto_Financing.html')
