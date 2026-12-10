import pandas as pd
import plotly.graph_objects as go
import analysis as a
types=['All','Sedan/Wagon','Car SUV','Truck SUV','Pickup','Minivan/Van']
def fuel_table():
    raw=pd.read_csv(a.DATA/'summary.csv',na_values='-')
    raw['Model Year']=pd.to_numeric(raw['Model Year'],errors='coerce')
    return raw.loc[raw['Model Year'].between(1975,2024)].pivot(index='Model Year',columns='Vehicle Type',values='Real-World MPG')[types]
def gallons(year,miles):
    if miles<=0: raise ValueError('Distance must be positive')
    mpg=fuel_table().loc[year].dropna()
    return (miles/mpg[mpg>0]).sort_values()
def plot(year,kind,miles):
    values=gallons(year,miles)
    if kind not in values:return None
    f=go.Figure(go.Bar(x=values.tolist(),y=[('★ ' if k==kind else '')+('Overall average' if k=='All' else k) for k in values.index],orientation='h',text=[f'{x:.2f}' for x in values],textposition='outside',marker_color=['#A43F16' if k==kind else '#195875' for k in values.index],hovertemplate='%{y} · %{x:.2f} gallons<extra></extra>'))
    f.update_layout(title=f'{year} model year · {miles:,.1f} miles',xaxis_title='Estimated gallons',xaxis_range=[0,values.max()*1.26],yaxis_autorange='reversed',height=410)
    return f
def show():
    import streamlit as st
    st.subheader('How much gas would your trip take?')
    a1,b,c=st.columns(3)
    year=a1.selectbox('Model year',list(range(2024,1974,-1)))
    kind=b.selectbox('Vehicle type',types,format_func=lambda x:'Overall average' if x=='All' else x)
    miles=c.number_input('Total trip distance (miles)',min_value=0.1,value=100.0,step=10.0,format='%.1f')
    mpg=fuel_table().loc[year,kind]
    if not pd.notna(mpg) or mpg<=0:
        st.warning('EPA has no MPG for that combination. Choose another year or type.')
        return
    x,y=st.columns(2)
    x.metric('Estimated fuel',f'{miles/mpg:,.2f} gallons')
    y.metric('EPA average',f'{mpg:.2f} MPG')
    st.plotly_chart(plot(year,kind,miles),width='stretch')
    st.caption('★ marks your choice. Miles divided by unrounded EPA real-world MPG. Overall average uses the EPA All row. These are new-vehicle category averages. Actual fuel use varies by model, powertrain, age and driving conditions. Unavailable types are omitted.')
