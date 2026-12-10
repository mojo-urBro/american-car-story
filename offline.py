import trip,json
from plotly.offline import get_plotlyjs
from pathlib import Path
from html import escape
import presentation
def build():
    sections=[]
    for n,(title,unit,df,note) in presentation.views().items():
        plot=presentation.figure(n,unit,df).to_html(full_html=False,include_plotlyjs=False,config={'displaylogo':False})
        sections.append(f'<section><small>SLIDE {n:02}</small><h2>{escape(title)}</h2>{plot}<p>{escape(note)}</p></section>')
        if n==10: sections.insert(0,Path(__file__).with_name('calculator.html').read_text(encoding='utf8').replace('DATA_HERE',json.dumps({int(y):r.to_dict() for y,r in trip.fuel_table().iterrows()})))
    Path(__file__).with_name('Auto_Financing.html').write_text('<!doctype html><meta charset=utf-8><title>Two visits</title><style>body{font:18px/1.5 Arial;color:#282823;max-width:1050px;margin:auto;padding:3%}small{color:#9b4327;font-weight:bold}section{padding:32px 0;border-top:1px solid #ddd}h2{margin:5px 0}</style><script>'+get_plotlyjs()+'</script><h1>What happened to the American car?</h1><p>Michael Odemena / CS 7510</p>'+''.join(sections),encoding='utf8')
if __name__=='__main__':build()
