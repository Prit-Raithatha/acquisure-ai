import numpy as np
import pandas as pd

def finite(*values):
    return all(pd.notna(v) and np.isfinite(v) for v in values)

def ratio(a,b):
    return a/b if finite(a,b) and b!=0 else np.nan

def enrich(raw,m):
    m=m.copy()
    for d,x in raw.iterrows():
        a=m.loc[d]
        m.loc[d,'EBITDA margin %']=100*ratio(x.ebitda,x.revenue)
        m.loc[d,'FCF margin %']=100*ratio(a['FCF'],x.revenue)
        m.loc[d,'Working capital']=x.ca-x.cl
        m.loc[d,'Defensive interval proxy days']=365*ratio(x.cash+x.receivables,x.cogs+x.sga-x.dep) if finite(x.cogs,x.sga,x.dep) and x.cogs+x.sga-x.dep>0 else np.nan
        m.loc[d,'Cash runway months']=12*ratio(x.cash,-x.cfo) if x.cfo<0 and x.cash>=0 else np.nan
        m.loc[d,'Weighted current ratio (scenario)']=ratio(x.cash+.8*x.receivables+.4*x.inventory,x.cl) if finite(x.ca,x.cash,x.receivables,x.inventory,x.cl) and x.ca>=x.cash+x.receivables+x.inventory and min(x.cash,x.receivables,x.inventory)>=0 and x.cl>0 else np.nan
        m.loc[d,'DuPont ROE %']=a['Net margin %']*a['Asset turnover']*a['Equity multiplier']
        m.loc[d,'Modified DuPont ROE %']=a['EBIT margin %']*a['Interest burden']*a['Tax burden']*a['Asset turnover']*a['Equity multiplier']
        m.loc[d,'Altman Z double prime (book equity)']=6.56*ratio(x.ca-x.cl,x.assets)+3.26*ratio(x.retained,x.assets)+6.72*ratio(x.ebit,x.assets)+1.05*ratio(x.equity,x.liabilities)
    return m

def screen(raw,m):
    x=raw.iloc[-1]; a=m.iloc[-1]
    p=m.iloc[-2] if len(m)>1 else pd.Series(np.nan,index=m.columns)
    y=raw.iloc[-2] if len(raw)>1 else pd.Series(np.nan,index=raw.columns)
    rows=[]
    def add(group,name,values,hit,evidence,action,weight=1):
        status='Unavailable' if not finite(*values) else 'Review' if hit else 'No trigger'
        rows.append(dict(Dimension=group,Signal=name,Status=status,Evidence=evidence,Action=action,Weight=weight))
    def f(v):return f'{v:.2f}' if finite(v) else 'N/A'
    add('Liquidity','Current liabilities exceed current assets',[x.ca,x.cl],x.ca<x.cl,f'Current ratio {f(a["Current ratio"])}','Obtain working capital schedule',2)
    add('Liquidity','Reported vs recoverable liquidity',[a['Current ratio'],a['Weighted current ratio (scenario)']],a['Current ratio']>=1 and a['Weighted current ratio (scenario)']<1,f'Current {f(a["Current ratio"])} vs scenario {f(a["Weighted current ratio (scenario)"])}','Test receivable ageing and inventory realization',2)
    add('Earnings','Profit growth with falling operating cash',[x.pat,y.pat,x.cfo,y.cfo],x.pat>y.pat and x.cfo<y.cfo,'Compare annual PAT and CFO','Reconcile cash conversion',3)
    add('Earnings','Positive earnings with negative cash',[x.pat,x.cfo],x.pat>0 and x.cfo<0,f'PAT {f(x.pat/1e6)}, CFO {f(x.cfo/1e6)} (millions)','Investigate accruals and collections',3)
    add('Earnings','Receivables outpace positive revenue growth',[a['Revenue growth %'],a['Receivable growth %']],a['Revenue growth %']>0 and a['Receivable growth %']>a['Revenue growth %']+10,f'Revenue {f(a["Revenue growth %"])}%, receivables {f(a["Receivable growth %"])}%','Check revenue recognition and credit terms',2)
    add('Earnings','High positive Sloan accruals',[a['Sloan %']],a['Sloan %']>10,f'Sloan {f(a["Sloan %"])}%','Reconcile noncash earnings',2)
    add('Capital','ROE rises while ROIC falls and leverage rises',[a['ROE %'],p['ROE %'],a['ROIC %'],p['ROIC %'],a['Equity multiplier'],p['Equity multiplier']],a['ROE %']>p['ROE %'] and a['ROIC %']<p['ROIC %'] and a['Equity multiplier']>p['Equity multiplier'],'DuPont vs operating returns','Separate leverage effects',2)
    add('Capital','Positive earnings with negative free cash flow',[x.pat,a['FCF']],x.pat>0 and a['FCF']<0,f'FCF {f(a["FCF"]/1e6)} million','Distinguish growth capex from cash stress',1)
    add('Debt','Interest coverage below one',[a['Interest coverage'],x.interest],x.interest>0 and a['Interest coverage']<1,f'Coverage {f(a["Interest coverage"])}x','Review refinancing and covenants',3)
    add('Debt','Positive EBITDA with elevated net leverage',[x.ebitda,a['Net debt/EBITDA']],x.ebitda>0 and a['Net debt/EBITDA']>4,f'Net leverage {f(a["Net debt/EBITDA"])}x','Stress test debt service',2)
    add('Forensic','Beneish proxy exceeds screening threshold',[a['Beneish M (proxy inputs)']],a['Beneish M (proxy inputs)']>-2.22,f'M {f(a["Beneish M (proxy inputs)"])}','Validate model inputs and accounting policies',2)
    add('Forensic','Springate distress screen',[a['Springate']],a['Springate']<.862,f'S {f(a["Springate"])}','Assess liquidity and profitability',2)
    add('Forensic','Zmijewski distress screen',[a['Zmijewski']],a['Zmijewski']>0,f'X {f(a["Zmijewski"])}','Assess solvency and going concern',2)
    return pd.DataFrame(rows)

def summary(queue):
    valid=queue.Status!='Unavailable'
    total=queue.Weight.sum()
    covered=queue.loc[valid,'Weight'].sum()
    hit=queue.loc[queue.Status=='Review','Weight'].sum()
    return (100*hit/covered if covered else np.nan,100*covered/total if total else 0)

def scenario(ebitda,netdebt,adjustment,multiple,extra):
    if not finite(ebitda,netdebt,adjustment,multiple,extra):return np.nan
    if ebitda-adjustment<=0:return np.nan
    return (ebitda-adjustment)*multiple-netdebt-extra
