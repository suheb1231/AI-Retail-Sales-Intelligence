"""Superstore reporting v3. Keep the existing combined_api.py and /superstore route."""
from decimal import Decimal
from fastapi import FastAPI, HTTPException
import pandas as pd
from html import escape as esc
app=FastAPI()
@app.post('/superstore')
def report(payload:dict):
    d=pd.DataFrame(payload['lines'])
    required={'order_id','order_date','yr','region','category','subcategory','sales','profit','qty','discount','review'}
    if d.empty or not required.issubset(d.columns) or d[list(required)].isna().any().any():
        raise HTTPException(422,'Missing or empty Superstore data')
    for c in ['sales','profit','discount']:
        d[c]=d[c].map(lambda x: Decimal(str(x)))
    d['qty']=pd.to_numeric(d.qty,errors='raise')
    d['yr']=d.yr.astype(int)
    if (d.groupby('order_id').review.nunique()>1).any():
        raise HTTPException(422,'Inconsistent review status within an order')
    s=d.sales.sum();p=d.profit.sum();n=d.order_id.nunique()
    margin=lambda a,b:f'{100*a/b:.2f}%' if b else 'N/A'
    dates=f"{min(d.order_date)} to {max(d.order_date)}"
    a=d.groupby('order_id')[['sales','profit']].sum()
    flags=d[d.review=='Review'].order_id.nunique()
    def table(cols,rows):
        return '<table width="100%" cellspacing="0" cellpadding="8" style="font-size:13px;color:#17324a">'+''.join('<tr bgcolor="'+('#dcedef' if i==0 else '#f3f7fa' if i%2 else '#ffffff')+'">'+''.join('<td align="'+('right' if j else 'left')+'">'+esc(str(v))+'</td>' for j,v in enumerate(row))+'</tr>' for i,row in enumerate([cols]+rows))+'</table>'
    def group(k):return d.groupby(k)[['sales','profit']].sum().sort_values('profit',ascending=False)

    def breakdown(g,label):
        return table([label,'Sales','Profit','Margin'],[[k,f'{x.sales:,.2f}',f'{x.profit:,.2f}',margin(x.profit,x.sales)] for k,x in g.iterrows()])
    # The PostgreSQL view sets the same IQR flag on every line of an order.
    review=a.loc[d.loc[d.review.eq('Review'),'order_id'].unique()]
    positive=int((review.profit>0).sum())
    negative=int((review.profit<0).sum())
    zero=flags-positive-negative
    net=sum(review.profit,Decimal(0))
    flagged=[dict(order_id=str(k),sales=float(x.sales),profit=float(x.profit)) for k,x in review.iterrows()]
    years=group('yr').sort_index()
    regions=group('region')
    categories=group('category')
    sub=group('subcategory')
    weak,strong=sub.index[-1],sub.index[0]
    w=d[d.subcategory==weak]
    high=w[w.discount>=Decimal('0.30')]
    low=w[w.discount<Decimal('0.30')]
    facts=f"Highest sub-category profit: {strong} ({sub.profit.iloc[0]:,.2f}). Lowest: {weak} ({sub.profit.iloc[-1]:,.2f})."
    if len(low) and len(high):
        facts+=f" For {weak}, profit on lines discounted 30% or more was {high.profit.sum():,.2f}, compared with {low.profit.sum():,.2f} below 30%. Product mix and costs may differ. The comparison alone cannot establish cause."
    # Compare adjacent years only, using loaded totals. Never assume complete data.
    yearly=[]
    trend=''
    for y,x in years.iterrows():
        change='—'
        if y-1 in years.index:
            prev=years.loc[y-1]
            if prev.sales>0:
                change=f'{100*(x.sales-prev.sales)/prev.sales:+.2f}%'
                trend=f'{y} vs {y-1} in loaded records: sales change {change}. Profit moved from {prev.profit:,.2f} to {x.profit:,.2f}. Margin moved from {margin(prev.profit,prev.sales)} to {margin(x.profit,x.sales)}.'
        yearly.append([y,f'{x.sales:,.2f}',change,f'{x.profit:,.2f}',margin(x.profit,x.sales)])
    summary=f'{n:,} orders | Sales {s:,.2f} | Profit {p:,.2f} | Margin {margin(p,s)}'
    if n<5:
        risk='Fewer than five orders. IQR screening was skipped.'
    elif flags:
        risk=f'{flags:,} unusual order values ({margin(flags,n)}). Of these, {positive:,} were profitable, {negative:,} made a loss and {zero:,} broke even. Combined profit: {net:,.2f}. An IQR flag describes order size, not profitability.'
    else:
        risk='No order values fell outside the IQR fences. Check loss-making orders separately.'
    loss=a[a.profit<0].sort_values('profit').head(5)
    # The model can rank these actions, never author email facts or HTML.
    actions={
        'A':f'Review {weak} unit costs and realised prices by discount band. Compare similar products within each region before changing promotions.',
        'B':f'Compare {regions.index[-1]} with {regions.index[0]} by category mix and margin. Check whether volume or unit economics explain the profit gap.',
        'C':f'Review the {negative:,} loss-making flagged orders against invoices and discount approvals.' if negative else 'Check the largest orders against invoice quantities and unit prices.'}
    if len(regions)<2: actions['B']='Check the highest-volume products for changes in realised selling price.'
    prompt=('Select the two most relevant management actions, highest priority first. Return ONLY two different uppercase IDs separated by a comma, such as A,C. No prose, Markdown or numbers. '
            +dates+' '+summary+' '+trend+' '+facts+' '+risk+' '+' '.join(k+') '+v for k,v in actions.items()))
    body=f"""<div style="max-width:690px;margin:auto;font:15px/1.55 Arial;color:#17324a">
    <div style="background:#102b43;color:white;padding:24px"><small>SUPERSTORE &nbsp; / &nbsp; MANAGEMENT REPORT</small><h1 style="margin:8px 0;font-size:25px">Sales &amp; profitability</h1>{esc(dates)} · {len(years)} calendar year(s) represented</div>
    <div style="padding:20px;border:1px solid #dce5ed"><b>{summary}</b><p>Average order {s/n:,.2f} · Units {d.qty.sum():,} · Loss-making orders {(a.profit<0).sum():,}</p>
    <h3>Executive assessment</h3><p>{esc(trend)}</p><p>{esc(facts)}</p>
    <h3>Annual performance</h3>{table(['Year','Sales','Sales YoY','Profit','Margin'],yearly)}
    <h3>Regional performance</h3>{breakdown(regions,'Region')}
    <h3>Category performance</h3>{breakdown(categories,'Category')}
    <h3>Order review</h3><p>{esc(risk)}</p>
    <h3>Largest order losses · up to five</h3>{breakdown(loss,'Order ID') if len(loss) else 'No loss-making orders.'}
    <p style="font-size:12px;color:#596e7c">All loaded orders. Annual totals may cover partial years. Amounts in source units. Screening uses full order totals and 1.5 × IQR fences. Flags do not establish errors or fraud.</p>"""
    return dict(subject='Superstore | '+dates+' | Margin '+margin(p,s),body=body,footer='</div></div>',prompt=prompt,flagged=flagged,actions=actions,report_version='3.0')
