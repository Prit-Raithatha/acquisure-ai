import numpy as np
import pandas as pd
N=np.nan
def div(a,b):
    return a/b if np.isfinite(a) and np.isfinite(b) and b!=0 else N
def calculate(i,b,c,normalized_tax=None):
    dates=sorted(set(i.columns)&set(b.columns))
    def get(frame,d,*names):
        for n in names:
            if n in frame.index and d in frame.columns:
                v=frame.loc[n,d]
                if pd.notna(v): return float(v)
        return N
    rows=[]
    for d in dates:
        I=lambda *n:get(i,d,*n); B=lambda *n:get(b,d,*n); C=lambda *n:get(c,d,*n)
        r=dict(revenue=I('TotalRevenue'),pat=I('NetIncome'),ebit=I('EBIT'),ebitda=I('EBITDA'),pbt=I('PretaxIncome'),gross=I('GrossProfit'),cogs=I('CostOfRevenue'),interest=I('InterestExpense'),assets=B('TotalAssets'),equity=B('StockholdersEquity'),ca=B('CurrentAssets'),cl=B('CurrentLiabilities'),cash=B('CashCashEquivalentsAndShortTermInvestments'),inventory=B('Inventory'),receivables=B('AccountsReceivable'),payables=B('AccountsPayable'),debt=B('TotalDebt'),liabilities=B('TotalLiabilitiesNetMinorityInterest'),ppe=B('NetPPE'),retained=B('RetainedEarnings'),ic=B('InvestedCapital'),cfo=C('OperatingCashFlow'),cfi=C('InvestingCashFlow'),capex=C('CapitalExpenditure'),dividends=C('CashDividendsPaid'),dep=C('DepreciationAndAmortization'),sga=I('SellingGeneralAndAdministration'),tax=I('TaxProvision'))
        r['ebit_source']='Reported EBIT'
        if not np.isfinite(r['ebit']):
            r['ebit']=I('OperatingIncome','TotalOperatingIncomeAsReported')
            r['ebit_source']='Operating income proxy'
        if not np.isfinite(r['ebit']):
            r['ebit']=r['pbt']+r['interest']
            r['ebit_source']='Pretax income + interest expense proxy'
        r['ic_source']='Reported invested capital'
        if not np.isfinite(r['ic']):
            r['ic']=r['debt']+r['equity']
            r['ic_source']='Debt + stockholders equity (gross capital proxy)'
        r['tax_rate']=div(r['tax'],r['pbt']) if r['pbt']>0 else N
        r['tax_source']='Reported effective tax'
        if not 0<=r['tax_rate']<=1:
            r['tax_rate']=I('TaxRateForCalcs')
            r['tax_source']='Yahoo TaxRateForCalcs'
        if not 0<=r['tax_rate']<=1:
            r['tax_rate']=normalized_tax if normalized_tax is not None and 0<=normalized_tax<=1 else N
            r['tax_source']='User normalized tax assumption' if np.isfinite(r['tax_rate']) else 'Unavailable'
        r['date']=d; rows.append(r)
    if not rows:return pd.DataFrame(),pd.DataFrame()
    raw=pd.DataFrame(rows).set_index('date'); out=[]
    for j,(d,x) in enumerate(raw.iterrows()):
        p=raw.iloc[j-1] if j else pd.Series(N,index=raw.columns)
        avg=lambda k:(x[k]+p[k])/2
        q=div
        tax=x.tax_rate
        nopat=x.ebit*(1-tax) if 0<=tax<=1 else N
        prevtax=p.tax_rate
        pn=p.ebit*(1-prevtax) if 0<=prevtax<=1 else N
        noa=x.assets-x.cash-(x.liabilities-x.debt); pnoa=p.assets-p.cash-(p.liabilities-p.debt)
        wc=x.ca-x.cl
        dso=365*q(avg('receivables'),x.revenue); dio=365*q(avg('inventory'),x.cogs); dpo=365*q(avg('payables'),x.cogs)
        m={'Current ratio':q(x.ca,x.cl),'Quick ratio':q(x.ca-x.inventory,x.cl),'Cash ratio':q(x.cash,x.cl),'OCF ratio':q(x.cfo,x.cl),'Cash conversion %':100*q(x.cfo,x.ebitda),'CFO/PAT':q(x.cfo,x.pat),'Sloan %':100*q(x.pat-x.cfo,avg('assets')),'BS accrual %':100*q(noa-pnoa,(noa+pnoa)/2),'CF accrual %':100*q(x.pat-x.cfo-x.cfi,(noa+pnoa)/2),'ROE %':100*q(x.pat,avg('equity')),'ROA %':100*q(x.pat,avg('assets')),'Net margin %':100*q(x.pat,x.revenue),'EBIT margin %':100*q(x.ebit,x.revenue),'Asset turnover':q(x.revenue,avg('assets')),'Equity multiplier':q(avg('assets'),avg('equity')),'Interest burden':q(x.pbt,x.ebit),'Tax burden':q(x.pat,x.pbt),'ROIC %':100*q(nopat,avg('ic')),'ROIIC %':100*q(nopat-pn,x.ic-p.ic),'Debt/equity':q(x.debt,x.equity),'Debt/assets':q(x.debt,x.assets),'Interest coverage':q(x.ebit,x.interest),'Net debt/EBITDA':q(x.debt-x.cash,x.ebitda),'DSO days':dso,'DIO days':dio,'DPO days (COGS proxy)':dpo,'CCC days':dso+dio-dpo,'WC days':365*q(wc,x.revenue),'FCF':x.cfo+x.capex,'Payout %':-100*q(x.dividends,x.pat),'Retention %':100+100*q(x.dividends,x.pat),'Revenue growth %':100*(q(x.revenue,p.revenue)-1),'Receivable growth %':100*(q(x.receivables,p.receivables)-1),'Springate':1.03*q(wc,x.assets)+3.07*q(x.ebit,x.assets)+.66*q(x.pbt,x.cl)+.4*q(x.revenue,x.assets),'Zmijewski':-4.336-4.513*q(x.pat,x.assets)+5.679*q(x.liabilities,x.assets)+.004*q(x.ca,x.cl)}
        dsri=q(q(x.receivables,x.revenue),q(p.receivables,p.revenue)); gmi=q(q(p.gross,p.revenue),q(x.gross,x.revenue)); aqi=q(1-q(x.ca+x.ppe,x.assets),1-q(p.ca+p.ppe,p.assets)); sgi=q(x.revenue,p.revenue); depi=q(q(p.dep,p.dep+p.ppe),q(x.dep,x.dep+x.ppe)); sgai=q(q(x.sga,x.revenue),q(p.sga,p.revenue)); tata=q(x.pat-x.cfo,x.assets)
        ltd=get(b,d,'LongTermDebt'); pltd=get(b,dates[j-1],'LongTermDebt') if j else N
        lvgi=q(q(x.cl+ltd,x.assets),q(p.cl+pltd,p.assets))
        m.update({'DSRI':dsri,'GMI':gmi,'AQI':aqi,'SGI':sgi,'DEPI':depi,'SGAI':sgai,'LVGI':lvgi,'TATA':tata,'Beneish M (proxy inputs)':-4.84+.92*dsri+.528*gmi+.404*aqi+.892*sgi+.115*depi-.172*sgai+4.679*tata-.327*lvgi})
        same_basis=j>0 and x.ic_source==p.ic_source and x.ebit_source==p.ebit_source and x.tax_source==p.tax_source and 300<=(d-raw.index[j-1]).days<=430
        denom=avg('ic') if same_basis and x.ic>0 and p.ic>0 else N
        m['ROIC %']=100*q(nopat,denom)
        m['ROIC ending capital proxy %']=100*q(nopat,x.ic) if x.ic>0 else N
        m['ROIIC %']=100*q(nopat-pn,x.ic-p.ic) if same_basis and x.ic>0 and p.ic>0 and x.ic!=p.ic else N
        raw.loc[d,'nopat']=nopat
        raw.loc[d,'roic_denominator']=denom
        raw.loc[d,'roic_diagnostic']='; '.join([reason for condition,reason in [(not np.isfinite(x.ebit),'EBIT unavailable'),(not np.isfinite(tax),'Tax rate unavailable'),(not np.isfinite(x.ic) or x.ic<=0,'Positive invested capital unavailable'),(not same_basis,'Prior comparable period or calculation basis unavailable'),(same_basis and not np.isfinite(denom),'Average positive capital unavailable')] if condition]) or 'Calculated; verify comparability against filings'
        out.append(m)
    return raw,pd.DataFrame(out,index=raw.index)
def contradictions(raw,m):
    if len(m)<2:return pd.DataFrame(columns=['Signal','Status','Investigation'])
    a,b=m.iloc[-2],m.iloc[-1]; x,y=raw.iloc[-2],raw.iloc[-1]
    rules=[('Profit vs cash',[x.pat,y.pat,x.cfo,y.cfo],y.pat>x.pat and y.cfo<x.cfo,'Reconcile collections and accruals'),('Growth vs collections',[b['Revenue growth %'],b['Receivable growth %']],b['Revenue growth %']>0 and b['Receivable growth %']>b['Revenue growth %'],'Review receivable ageing'),('Liquidity vs cash',[a['Current ratio'],b['Current ratio'],a['OCF ratio'],b['OCF ratio']],b['Current ratio']>a['Current ratio'] and b['OCF ratio']<a['OCF ratio'],'Review asset realizability'),('ROE vs leverage',[a['ROE %'],b['ROE %'],a['Equity multiplier'],b['Equity multiplier'],a['ROIC %'],b['ROIC %']],b['ROE %']>a['ROE %'] and b['Equity multiplier']>a['Equity multiplier'] and b['ROIC %']<a['ROIC %'],'Separate leverage from operations')]
    return pd.DataFrame([(n,'Flag' if hit else 'Clear' if np.all(np.isfinite(vals)) else 'Unavailable',why) if np.all(np.isfinite(vals)) else (n,'Unavailable',why) for n,vals,hit,why in rules],columns=['Signal','Status','Investigation'])
