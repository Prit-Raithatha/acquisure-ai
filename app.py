import streamlit as st
import yfinance as yf
import pandas as pd
import numpy as np
from datetime import datetime,timezone
from html import escape
from engine import calculate,contradictions
from decision import enrich,screen,summary,scenario
st.set_page_config(page_title='AcquiSure AI',page_icon='🔎',layout='wide')
st.markdown("""<style>
.block-container {padding-top:2rem;max-width:1500px;}
[data-testid="stSidebar"] {background:#12243d;}
[data-testid="stSidebar"] [data-testid="stMarkdownContainer"] {color:#e8f1ff;}
[data-testid="stMetric"] {border-top:3px solid #38bdf8 !important;}
[data-testid="stHorizontalBlock"] > div:nth-child(2) [data-testid="stMetric"] {border-top-color:#a78bfa !important;}
[data-testid="stHorizontalBlock"] > div:nth-child(3) [data-testid="stMetric"] {border-top-color:#2dd4bf !important;}
[data-testid="stHorizontalBlock"] > div:nth-child(4) [data-testid="stMetric"] {border-top-color:#fbbf24 !important;}
div.stButton > button {border-radius:10px;min-height:44px;font-weight:600;}
div.stButton > button:hover {border-color:#38bdf8;color:#38bdf8;}
.acq-banner {background:linear-gradient(115deg,#164e63,#1e3a8a 60%,#5b21b6);padding:22px 25px;border-radius:16px;color:#fff;margin-bottom:16px;}
.acq-banner h2 {color:#fff;margin:0;font-size:1.8rem;}
.acq-banner p {color:#e0e7ff;margin:5px 0 0;}
.acq-section {border-left:5px solid var(--accent);padding:8px 12px;border-radius:5px;background:rgba(128,150,180,.08);font-weight:700;margin-bottom:8px;}
[data-testid="stMetric"] {background:rgba(120,145,160,.07);border:1px solid rgba(140,160,180,.23);border-radius:12px;padding:12px;}
[data-testid="stMetricValue"] {font-size:1.65rem;}
h1,h2,h3 {letter-spacing:-.025em;}
</style>""",unsafe_allow_html=True)
st.markdown('<div class="acq-banner"><h2>AcquiSure AI</h2><p>ACQUISITION INTELLIGENCE TERMINAL · Financial reality, forensic evidence &amp; deal strategy</p></div>',unsafe_allow_html=True)
st.caption('M&A due diligence • Ratio-driven forensic screening • Educational research')
@st.cache_data(ttl=900,show_spinner=False)
def load(symbol):
    t=yf.Ticker(symbol); errors=[]; data=[]
    for name,fn in [('Income',t.get_income_stmt),('Balance',t.get_balance_sheet),('Cash flow',t.get_cashflow),('Prices',lambda:t.history(period='1y',auto_adjust=False)),('Metadata',lambda:t.info)]:
        try:data.append(fn())
        except Exception as e:errors.append(f'{name}: {e}');data.append({} if name=='Metadata' else pd.DataFrame())
    return (*data,errors,datetime.now(timezone.utc).isoformat())
@st.cache_data(ttl=900,show_spinner=False)
def search_companies(query):
    return [q for q in yf.Search(query,max_results=12,news_count=0).quotes if q.get('quoteType')=='EQUITY' and q.get('symbol')]
def choose_company(label,key):
    mode=st.radio(label+' input method',['Company name','Ticker symbol'],horizontal=True,key=key+'_mode')
    if mode=='Ticker symbol':
        return st.text_input(label+' ticker',key=key+'_ticker').strip().upper()
    query=st.text_input('Search '+label.lower(),key=key+'_query',placeholder='e.g. Tata Motors or Microsoft')
    if not query.strip():return ''
    try: results=search_companies(query.strip())
    except Exception:
        st.warning('Search unavailable. Switch to ticker symbol.');return ''
    if not results:st.info('No listed equities found. Try a different name or enter a ticker.');return ''
    options={q['symbol']:f"{q.get('longname') or q.get('shortname') or q['symbol']} — {q['symbol']} ({q.get('exchDisp') or q.get('exchange','')})" for q in results}
    return st.selectbox('Select '+label.lower(),list(options),format_func=options.get,index=None,placeholder='Choose a search result',key=key+'_result') or ''
pages=['Executive Decision Centre','Contradictions','Ratio explorer','Liquidity lab','Forensic scores','Deal simulator','Evidence & exports','Peer comparison']
icons=['🏠','🚨','📊','💧','🔎','💰','📁','🏢']
def navigate(name):
    st.session_state['navigation']=name
with st.sidebar:
    st.header('Research workspace')
    if st.session_state.pop('reset_navigation',False):st.session_state['navigation']=pages[0]
    st.radio('Go to page',pages,key='navigation',format_func=lambda p:icons[pages.index(p)]+'  '+p)
    st.divider()
    candidate=choose_company('Acquisition target','target')
    if st.button('Analyse selected company',disabled=not candidate,type='primary'):
        if candidate!=st.session_state.get('active_symbol'):
            for k in list(st.session_state):
                if k.startswith('deal_'):del st.session_state[k]
        st.session_state['active_symbol']=candidate
        st.session_state['reset_navigation']=True
        st.rerun()
    symbol=st.session_state.get('active_symbol','')
    if symbol:st.caption('Active target: '+symbol)
    st.divider()
    st.subheader('Peer companies')
    peer=choose_company('Peer company','peer')
    peers=st.session_state.setdefault('peers',[])
    if st.button('Add peer',disabled=not peer):
        if peer not in peers:
            peers.append(peer);st.session_state.pop('peer_selection',None)
    manual=st.text_input('Or add multiple tickers (comma separated)',placeholder='INFY.NS, MSFT, AAPL')
    if st.button('Add tickers',disabled=not manual.strip()):
        for t in manual.split(','):
            t=t.strip().upper()
            if t and t not in peers:
                peers.append(t);st.session_state.pop('peer_selection',None)
    selected_peers=st.multiselect('Peers to compare',peers,default=peers,key='peer_selection') if peers else []
    if st.button('Clear peer list'):
        st.session_state['peers']=[];st.rerun()
    if st.button('Refresh source data'):st.cache_data.clear()
    use_tax=st.checkbox('Allow normalized tax fallback',value=False)
    tax_assumption=st.number_input('Normalized tax assumption (%)',min_value=0.,max_value=100.,value=25.,disabled=not use_tax)/100 if use_tax else None
    st.caption('Use .NS for NSE or .BO for BSE. Non-financial companies only.')
    if symbol:st.link_button('Yahoo Finance source','https://finance.yahoo.com/quote/'+symbol+'/')
if not symbol:
    st.info('Search for any listed company or enter its ticker in the sidebar, then select Analyse selected company.')
    st.stop()
with st.spinner('Retrieving reported financials and market history…'):
    i,b,c,h,info,errors,stamp=load(symbol)
st.caption('Retrieved UTC: '+stamp+' | Market data may be delayed; annual statements are not live.')
for e in errors:st.warning(e)

raw,m=calculate(i,b,c,tax_assumption)
if m.empty:st.error('No aligned annual statements available. Try another ticker or refresh later. No synthetic fallback is used.');st.stop()
if info.get('sector')=='Financial Services':st.warning('Models are not designed for financial institutions.');st.stop()
st.subheader(info.get('longName',symbol));st.caption('Financial currency: '+str(info.get('financialCurrency','Unverified'))+' | Fiscal period: '+str(m.index[-1].date()))
m=enrich(raw,m)
a=m.iloc[-1]; x=raw.iloc[-1]; flags=contradictions(raw,m)
queue=screen(raw,m)
index,coverage_weight=summary(queue)
page=st.session_state['navigation']
st.caption('Workspace / '+page+'  ·  '+symbol)
def navigation_bar(prefix):
    cols=st.columns(4)
    for j,p in enumerate(pages):
        with cols[j%4]:
            st.button(icons[j]+' '+p,key=prefix+str(j),on_click=navigate,args=(p,),type='primary' if p==page else 'secondary',use_container_width=True)
navigation_bar('topnav')
st.divider()
restructure=symbol in ('TMPV.NS','TMPV.BO','TATAMOTORS.NS','TATAMOTORS.BO')
if restructure:
    st.warning('Corporate restructuring: verify comparable reporting periods against filings before interpreting historical trends.')
def fmt(v,suffix='',scale=1):
    try:return f'{float(v)/scale:,.2f}{suffix}' if pd.notna(v) and np.isfinite(float(v)) else 'N/A'
    except (ValueError,TypeError):return 'N/A'
def delta(k):
    if len(m)<2 or not np.isfinite(a[k]) or not np.isfinite(m.iloc[-2][k]):return None
    return f'{a[k]-m.iloc[-2][k]:+.2f} vs prior FY'
def jump(label,destination):
    st.button(label,on_click=navigate,args=(destination,),use_container_width=True,key='jump_'+destination)
def contradiction_panel():
    st.subheader('🚨 Financial contradictions | priority alerts')
    active=flags[flags.Status=='Flag']
    unavailable=flags[flags.Status=='Unavailable']
    st.caption(f'{len(active)} triggered · {len(unavailable)} unavailable · {len(flags)} contradiction rules evaluated or attempted')
    evidence={
        'Profit vs cash':['Net income','Operating cash flow'],
        'Growth vs collections':['Revenue growth %','Receivable growth %'],
        'Liquidity vs cash':['Current ratio','OCF ratio'],
        'ROE vs leverage':['ROE %','ROIC %','Equity multiplier']}
    if active.empty:
        st.info('No contradiction triggered by available evidence. This does not establish financial integrity.')
    for _,r in active.iterrows():
        with st.container(border=True):
            st.error('CONTRADICTION DETECTED · '+r.Signal)
            names=evidence.get(r.Signal,[])
            cols=st.columns(max(1,len(names)))
            for col,k in zip(cols,names):
                series=raw['pat']/1e6 if k=='Net income' else raw['cfo']/1e6 if k=='Operating cash flow' else m[k]
                latest=series.iloc[-1]; prior=series.iloc[-2] if len(series)>1 else np.nan
                col.metric(k+(' (millions)' if k in ['Net income','Operating cash flow'] else ''),fmt(latest),fmt(latest-prior) if pd.notna(prior) else None,delta_color='off')
                col.caption('Prior FY: '+fmt(prior))
            st.markdown('**Required investigation:** '+r.Investigation)
    if not unavailable.empty:
        with st.expander('Contradictions requiring missing evidence'):
            st.dataframe(unavailable,hide_index=True,use_container_width=True)
    st.caption('Contradictions are investigation signals, not proof of manipulation. Check reporting comparability.')
def page_alerts(dimensions):
    subset=queue[queue.Dimension.isin(dimensions)]
    st.markdown('#### Alert centre')
    for _,r in subset[subset.Status=='Review'].sort_values('Weight',ascending=False).iterrows():
        st.error(r.Signal+' | '+r.Evidence+' | Action: '+r.Action)
    missing=subset[subset.Status=='Unavailable']
    if not missing.empty:
        st.warning('Missing evidence: '+', '.join(missing.Signal))
    if not subset.empty and (subset.Status=='No trigger').all():
        st.success('No configured screening trigger in this section. Verify against filings.')
    st.caption('Screening alerts are not findings of fraud or insolvency.')
if page==pages[0]:
    st.header('Executive Decision Centre')
    valid=int(flags.Status.isin(['Flag','Clear']).sum());hits=int((flags.Status=='Flag').sum())
    keys=['Current ratio','Cash conversion %','ROIC %','Sloan %','Interest coverage','Net debt/EBITDA','Springate','Zmijewski']
    coverage=int(a[keys].notna().sum())
    hits=int((queue.Status=='Review').sum());valid=int((queue.Status!='Unavailable').sum())
    if hits or restructure:
        st.warning('Decision gate: enhanced due diligence before valuation or approval.')
    elif valid<len(queue) or valid==0 or coverage<len(keys):
        st.warning('Decision gate: obtain missing evidence before proceeding.')
    else:
        st.success('Decision gate: proceed to detailed diligence. No clearance or acquisition approval is implied.')
    st.caption('Rule-based triage, not a validated risk score, fraud finding or investment recommendation.')
    for col,(label,value) in zip(st.columns(4),[('Financial Red Flags',f'{hits}/{valid}' if valid else 'N/A'),('Weighted rule coverage',fmt(coverage_weight,'%')),('Revenue growth',fmt(a['Revenue growth %'],'%')),('ROIC',fmt(a['ROIC %'],'%'))]):
        col.metric(label,value,help='Triggered screening rules divided by evaluable rules. Missing rules are excluded from the denominator. Flags require investigation and do not establish fraud.' if label=='Financial Red Flags' else None)
    st.caption(f'Financial Red Flags: {hits} triggered · {valid-hits} no trigger · {len(queue)-valid} unavailable · {len(queue)} total rules.')
    with st.expander('What do Financial Red Flags mean?'):
        st.write('Each red flag represents a configured financial risk or contradiction requiring investigation. The denominator includes only rules with sufficient evidence. The weighted screening index is a separate measure of triggered rule weight, not a fraud probability.')
        st.dataframe(queue[['Dimension','Signal','Status','Evidence','Action']],hide_index=True,use_container_width=True)
    st.button('View all financial red flags',key='red_flags_detail',on_click=navigate,args=(pages[1],),use_container_width=True)
    st.caption('Weighted screening index: '+fmt(index,'%')+' of evaluable rule weight triggered. Unvalidated educational heuristic; includes risk screens and contradictions, not a fraud probability.')
    top=queue[queue.Status=='Review'].sort_values('Weight',ascending=False)
    if not top.empty:
        st.markdown('**Top decision drivers**')
        for _,r in top.head(3).iterrows():st.write('• '+r.Signal+' — '+r.Action)
    contradiction_panel()
    st.button('Investigate all contradictions →',key='priority_contradictions',on_click=navigate,args=(pages[1],),type='primary',use_container_width=True)
    st.subheader('Risk map | where to investigate')
    st.caption('Red = review trigger · Teal = no trigger · Grey = unavailable. No trigger does not establish safety.')
    risk=queue.groupby(['Dimension','Status']).size().unstack(fill_value=0).reindex(columns=['Review','No trigger','Unavailable'],fill_value=0)
    st.bar_chart(risk,color=['#ef6461','#2dd4bf','#94a3b8'],horizontal=True,stack=True)
    st.subheader('Financial snapshot')
    currency=str(info.get('financialCurrency') or 'Unverified')
    st.caption('Amounts in millions of '+currency+'; latest available annual period.')
    for col,(label,v) in zip(st.columns(4),[('Revenue',x.revenue),('EBITDA',x.ebitda),('Net income',x.pat),('Operating cash flow',x.cfo)]):col.metric(label,fmt(v,scale=1e6))
    for col,(label,v) in zip(st.columns(4),[('Free cash flow',a['FCF']),('Total debt',x.debt),('Cash & short-term investments',x.cash),('Net debt proxy',x.debt-x.cash)]):col.metric(label,fmt(v,scale=1e6))
    st.subheader('Financial health | ratio scorecard')
    groups={'Profitability & returns':['Net margin %','ROE %','ROIC %','ROIIC %'],'Liquidity & working capital':['Current ratio','Quick ratio','OCF ratio','CCC days','Weighted current ratio (scenario)','Defensive interval proxy days'],'Earnings quality':['CFO/PAT','Cash conversion %','Sloan %','BS accrual %'],'Debt & forensic risk':['Debt/equity','Interest coverage','Net debt/EBITDA','Beneish M (proxy inputs)','Springate','Zmijewski','Altman Z double prime (book equity)']}
    cols=st.columns(2)
    for j,(group,metrics) in enumerate(groups.items()):
        with cols[j%2]:
            with st.container(border=True):
                accent=['#a78bfa','#38bdf8','#2dd4bf','#fbbf24'][j]
                st.markdown(f'<div class="acq-section" style="--accent:{accent}">{escape(group)}</div>',unsafe_allow_html=True)
                records=[]
                for k in metrics:
                    v=a[k]; prior=m.iloc[-2][k] if len(m)>1 else np.nan
                    records.append({'Metric':k,'Latest':fmt(v),'Prior FY':fmt(prior),'Change':fmt(v-prior) if pd.notna(v) and pd.notna(prior) else 'N/A'})
                st.dataframe(pd.DataFrame(records),hide_index=True,use_container_width=True)
    st.caption('Changes are arithmetic differences, not automatically good or bad. Forensic scores are screening proxies; validate against filings.')
    left,right=st.columns(2)
    with left:
        st.subheader('Earnings versus cash')
        st.line_chart(raw[['pat','cfo']].rename(columns={'pat':'Net income','cfo':'Operating cash flow'})/1e6,color=['#a78bfa','#2dd4bf'])
        st.caption('Millions of '+currency)
    with right:
        st.subheader('Growth and operating returns')
        st.line_chart(m[['Net margin %','ROIC %','Revenue growth %']],color=['#38bdf8','#2dd4bf','#fbbf24'])
        st.caption('Annual percentages; missing observations remain missing.')
    st.subheader('Priority investigation queue')
    st.dataframe(queue.sort_values(['Status','Weight'],key=lambda v:v.map({'Review':0,'Unavailable':1,'No trigger':2}) if v.name=='Status' else -v).style.apply(lambda row:['background-color: #7f1d1d; color: #ffffff' if row.Status=='Review' else 'background-color: #475569; color: #ffffff' if row.Status=='Unavailable' else '' for _ in row],axis=1),hide_index=True,use_container_width=True)
    st.caption('Thresholds are heuristic screening triggers, not industry-adjusted conclusions. Weighted liquidity assumes 80% receivables, 40% inventory and zero other current assets.')
    if pd.isna(a['ROIC %']):st.info('ROIC unavailable: '+str(x.roic_diagnostic)+' | Ending capital proxy: '+fmt(a['ROIC ending capital proxy %'],'%'))
    st.subheader('Market intelligence')
    for col,(label,v) in zip(st.columns(4),[('Market cap (quote currency millions)',info.get('marketCap')),('Trailing P/E',info.get('trailingPE')),('EV/EBITDA (provider)',info.get('enterpriseToEbitda')),('Price/book (provider)',info.get('priceToBook'))]):col.metric(label,fmt(v,scale=1e6 if label.startswith('Market cap') else 1))
    st.caption('Provider multiples may use trailing periods rather than the annual statement date. Quote currency: '+str(info.get('currency') or 'Unverified'))
    with st.expander('Market price history'):
        if not h.empty:st.line_chart(h['Close']);st.caption('Daily closing prices • '+str(h.index[-1]))
        else:st.info('Market history unavailable.')
    st.subheader('Deal readiness | indicative valuation')
    unit=1e7
    with st.expander('Set acquisition assumptions',expanded=True):
        l,r=st.columns(2)
        with l:
            adj=st.number_input('EBITDA reduction (crore of statement currency)',min_value=0.,value=0.,key='deal_adj')
            mult=st.number_input('Assumed EV/EBITDA',min_value=0.,value=8.,key='deal_mult')
        with r:
            extra=st.number_input('Additional debt-like liabilities (crore)',min_value=0.,value=0.,key='deal_extra')
            ask=st.number_input('Seller asking price (crore; zero = unspecified)',min_value=0.,value=0.,key='deal_ask')
    base=scenario(x.ebitda/unit,(x.debt-x.cash)/unit,0,mult,0)
    val=scenario(x.ebitda/unit,(x.debt-x.cash)/unit,adj,mult,extra)
    for col,(label,v) in zip(st.columns(3),[('Unadjusted scenario equity',base),('Adjusted scenario equity',val),('Asking price less adjusted equity',ask-val if ask>0 else np.nan)]):col.metric(label,fmt(v))
    st.caption('Assumption-based scenarios only. No valuation if EBITDA is nonpositive or required inputs are missing. Net debt uses cash and short-term investments proxy.')
    st.write('Before a binding offer, reconcile flagged accounts, verify audited statements and reporting perimeter, assess debt-like items, and model acquisition price and financing.')
    st.caption('Valuation and debt capacity require analyst assumptions; no default transaction price is presented as a recommendation.')
    st.subheader('Explore the evidence')
    destinations=[('Investigate contradictions','Contradictions'),('Explore all ratios','Ratio explorer'),('Stress-test liquidity','Liquidity lab'),('Review forensic models','Forensic scores'),('Model acquisition','Deal simulator'),('Inspect source statements','Evidence & exports'),('Compare peers','Peer comparison')]
    cols=st.columns(3)
    for j,(label,dest) in enumerate(destinations):
        with cols[j%3]:jump(label,dest)
    st.download_button('Download executive ratio snapshot',m.tail(2).T.to_csv(),'executive_ratios.csv')
    memo='AcquiSure due diligence brief\\n'+symbol+' | '+str(m.index[-1].date())+'\\nRetrieved '+stamp+'\\nScreening index '+fmt(index,'%')+' | Coverage '+fmt(coverage_weight,'%')+'\\n'+queue.to_csv(index=False)+'\\nScenario equity (crore): '+fmt(val)+'\\nVerify filings and assumptions before any decision.'
    st.download_button('Download decision brief',memo,'decision_brief.txt')
if page==pages[1]:
    contradiction_panel()
    st.subheader('Explainable financial screening');st.dataframe(queue,hide_index=True,use_container_width=True)
    st.metric('Weighted screening index',fmt(index,'%'));st.caption('Weighted coverage '+fmt(coverage_weight,'%')+'; unvalidated heuristic.')
    st.subheader('Original contradiction rules');st.dataframe(flags,hide_index=True,use_container_width=True)
    valid=flags.Status.isin(['Flag','Clear']).sum(); hits=(flags.Status=='Flag').sum()
    st.metric('Unweighted contradiction rate',f'{100*hits/valid:.0f}%' if valid else 'N/A');st.caption(f'{valid} of {len(flags)} rules evaluable. Prototype rate, not validated FCI or fraud probability.')
if page==pages[2]:
    page_alerts(['Capital','Earnings'])
    with st.expander('ROIC calculation details',expanded=pd.isna(a['ROIC %'])):
        st.write(str(x.roic_diagnostic))
        st.dataframe(raw[['ebit','ebit_source','tax_rate','tax_source','nopat','ic','ic_source','roic_denominator','roic_diagnostic']],use_container_width=True)
        st.caption('ROIC = NOPAT / average invested capital. Ending capital proxy is separately labelled and is not substituted for average-capital ROIC. Tax assumptions are optional and not reported facts.')
        proxy=a['ROIC ending capital proxy %']
        st.metric('Ending capital ROIC proxy','N/A' if pd.isna(proxy) else f'{proxy:.2f}%')
    k=st.selectbox('Explore a ratio',m.columns);st.line_chart(m[k]);st.dataframe(m.T,use_container_width=True);st.caption('Annual ratios use average balances where indicated by the engine; DPO uses cost of revenue as a proxy for purchases. Missing data stays missing.')
if page==pages[3]:
    page_alerts(['Liquidity'])
    st.subheader('Liquidity illusion detector');rw=st.slider('Receivable recoverability',0,100,80)/100;iw=st.slider('Inventory recoverability',0,100,40)/100;ow=st.slider('Other current asset recoverability',0,100,0)/100
    other=x.ca-x.cash-x.receivables-x.inventory
    if np.isfinite(other) and other>=0 and x.cl>0:
        recover=x.cash+rw*x.receivables+iw*x.inventory+ow*other;st.metric('Weighted current ratio',f'{recover/x.cl:.2f}');st.metric('Potential asset haircut (statement currency)',f'{x.ca-recover:,.0f}')
        if recover<x.cl:st.error('Scenario alert: recoverable current assets fall below current liabilities. Review funding gap.')
    else:st.warning('Insufficient or inconsistent current asset breakdown.')
    st.caption('Scenario assumptions only; not verified impairment. TACR and DIR require additional inputs.')
if page==pages[4]:
    st.header('Forensic intelligence | model alerts')
    models=[
        ('Beneish M (proxy inputs)',lambda v:v>-2.22,lambda v:False,'Above -2.22','Potential earnings manipulation signal; inspect accruals, receivables and accounting policies. Proxy inputs require verification.'),
        ('Springate',lambda v:v<0.862,lambda v:False,'Below 0.862','Financial distress screening signal; examine liquidity, earnings and debt maturities.'),
        ('Zmijewski',lambda v:v>0,lambda v:False,'Above 0','Financial distress screening signal; review leverage, profitability and liquidity.'),
        ('Altman Z double prime (book equity)',lambda v:v<1.1,lambda v:1.1<=v<=2.6,'Below 1.1 distress; 1.1–2.6 grey zone','Review solvency and model applicability; confirm book equity and retained earnings.')]
    statuses={}
    cols=st.columns(2)
    for j,(name,trigger,caution,threshold,action) in enumerate(models):
        v=pd.to_numeric(a.get(name,np.nan),errors='coerce')
        status='Unavailable' if not np.isfinite(v) else 'Review' if trigger(v) else 'Caution' if caution(v) else 'No trigger'
        statuses[name]=status
        with cols[j%2]:
            with st.container(border=True):
                st.metric(name,fmt(v))
                st.caption('Screening threshold: '+threshold)
                if status=='Review':st.error('RED FLAG | '+action)
                elif status=='Caution':st.warning('GREY ZONE | '+action)
                elif status=='Unavailable':st.info('N/A | Model output unavailable; do not infer safety.')
                else:st.success('No model threshold triggered.')
    st.caption('Latest available annual period. Models are screening tools, not fraud findings or calibrated default probabilities.')
    st.subheader('Beneish component diagnostics')
    components={'DSRI':'Receivables relative to sales','GMI':'Gross margin deterioration','AQI':'Asset quality change','SGI':'Sales growth','DEPI':'Depreciation rate change','SGAI':'SG&A relative to sales','LVGI':'Leverage change'}
    for name,meaning in components.items():
        v=pd.to_numeric(a.get(name,np.nan),errors='coerce')
        if np.isfinite(v) and v>1:
            st.warning(f'{name}: {v:.2f} | {meaning}. Above 1 indicates an increase in the defined index, not a standalone manipulation threshold; inspect the underlying inputs.')
    tata=pd.to_numeric(a.get('TATA',np.nan),errors='coerce')
    if np.isfinite(tata) and tata>0:st.warning(f'TATA: {tata:.3f} | Positive accruals; reconcile earnings and cash flow.')
    page_alerts(['Forensic','Earnings'])
    keys=[name for name,_,_,_,_ in models]+list(components)+['TATA']
    st.subheader('Historical forensic scores')
    history=m.reindex(columns=keys).T
    def forensic_style(row):
        model=next((z for z in models if z[0]==row.name),None)
        return ['background-color:#7f1d1d;color:white' if model and pd.notna(v) and np.isfinite(v) and model[1](v) else 'background-color:#854d0e;color:white' if model and pd.notna(v) and np.isfinite(v) and model[2](v) else '' for v in row]
    st.dataframe(history.style.apply(forensic_style,axis=1),use_container_width=True)
    st.caption('Red and amber cells identify historical threshold breaches. Beneish uses proxy inputs; other course models remain pending.')
if page==pages[5]:
    page_alerts(['Debt','Capital'])
    st.subheader('Forensic valuation bridge');unit=1e7;st.caption('All amounts in crore of statement currency; user assumptions, not a fair value opinion.')
    e=st.number_input('Reported EBITDA',value=float(x.ebitda/unit) if pd.notna(x.ebitda) else 0.);adj=st.number_input('Reviewed EBITDA downward adjustment',min_value=0.,value=0.);mult=st.number_input('EV/EBITDA multiple',min_value=0.,value=8.);debt=st.number_input('Net debt',value=float((x.debt-x.cash)/unit) if pd.notna(x.debt-x.cash) else 0.);extra=st.number_input('Additional debt-like liabilities',min_value=0.,value=0.);ask=st.number_input('Seller asking price',min_value=0.,value=0.);val=(e-adj)*mult-debt-extra
    st.metric('Scenario equity value',f'{val:,.2f}');st.metric('Asking price less scenario value',f'{ask-val:,.2f}')
    if ask>0 and ask>val:st.warning('Seller asking price exceeds scenario equity value; review assumptions and negotiate if supported.')
    if e-adj<=0:st.error('Adjusted EBITDA is nonpositive; EBITDA multiple valuation is not meaningful.')
    if pd.isna(x.ebitda) or pd.isna(x.debt-x.cash):st.warning('Source valuation inputs missing; confirm editable inputs before relying on outputs.');st.caption('Check all prefilled inputs; missing values default to editable zero in this simulator only. Avoid double counting liabilities.')
    st.subheader('Debt sizing');cfads=st.number_input('Annual projected CFADS',min_value=0.,value=0.);existing=st.number_input('Annual existing debt service',min_value=0.,value=0.);rate=st.slider('Interest %',1.,25.,10.)/100;years=st.slider('Years',1,20,5);target=st.number_input('Target DSCR',min_value=1.,value=1.5);stress=st.slider('CFADS reduction %',0,80,20)/100;capacity=max(0,cfads*(1-stress)/target-existing)*(1-(1+rate)**-years)/rate;st.metric('Indicative additional debt capacity',f'{capacity:,.2f}')
    if cfads<=0:st.warning('Enter projected CFADS before interpreting financing capacity.')
    elif cfads*(1-stress)<target*existing:st.error('Stressed CFADS cannot support existing debt service at target DSCR.')
if page==pages[6]:
    st.markdown('#### Evidence quality alerts')
    if errors:
        for error in errors:st.warning(error)
    missing=raw.select_dtypes(include='number').iloc[-1].isna()
    if missing.any():st.warning('Missing mapped inputs: '+', '.join(missing[missing].index))
    if not errors and not missing.any():st.success('No missing latest-period numeric mapped inputs detected; source accuracy still requires verification.')
    if 'proxy' in str(x.ic_source).lower() or 'proxy' in str(x.ebit_source).lower():st.warning('ROIC uses proxy inputs: '+str(x.ic_source)+'; '+str(x.ebit_source))
    if 'assumption' in str(x.tax_source).lower():st.warning('ROIC uses an analyst tax assumption.')
    st.info('Yahoo Finance is a secondary source. Reconcile figures with audited filings and verify audit opinions separately.')
    for name,frame in [('Income statement',i),('Balance sheet',b),('Cash flow',c),('Mapped inputs',raw)]:
        with st.expander(name):st.dataframe(frame);st.download_button('Download '+name,frame.to_csv(),file_name=name+'.csv')
    st.download_button('Download calculated ratios',m.to_csv(),'ratios.csv');st.download_button('Download investigation queue',queue.to_csv(index=False),'investigations.csv');st.info('Verify against annual reports. Audit opinions, transaction-level Benford, REM regressions, causal models and AI copilot are not implemented in this release.')
if page==pages[7]:
    st.markdown('#### Benchmarking alerts')
    if not selected_peers:st.warning('No peers selected. Relative performance cannot be assessed.')
    st.info('Compare fiscal dates, business models and accounting policies before interpreting peer gaps.')
    st.subheader('Cross-company ratio benchmarking')
    st.caption('Latest available annual period for each company; periods may differ. Dimensionless ratios only. Compare similar industries and accounting policies.')
    keys=['Current ratio','OCF ratio','Cash conversion %','Sloan %','ROE %','ROIC %','ROIIC %','CCC days','Debt/equity','Interest coverage','Net debt/EBITDA','Springate','Zmijewski']
    rows=[{'Ticker':symbol,'Fiscal period':str(m.index[-1].date()),**a.reindex(keys).to_dict()}]
    for ticker in selected_peers:
        if ticker==symbol:continue
        with st.spinner('Loading '+ticker):
            try:
                pi,pb,pc,ph,pinfo,pe,ps=load(ticker)
                pr,pm=calculate(pi,pb,pc,tax_assumption)
            except Exception:
                st.warning(ticker+': financial data could not be processed; excluded.');continue
        if pm.empty or pinfo.get('sector')=='Financial Services':
            st.warning(ticker+': unavailable or financial institution; excluded.');continue
        rows.append({'Ticker':ticker,'Fiscal period':str(pm.index[-1].date()),**pm.iloc[-1].reindex(keys).to_dict()})
    comparison=pd.DataFrame(rows).set_index('Ticker')
    if len(comparison)>1:
        if comparison['Fiscal period'].nunique()>1:st.warning('Peer fiscal periods differ; comparisons may be affected by timing.')
        for k,lower in [('ROIC %',True),('Interest coverage',True),('Cash conversion %',True),('Net debt/EBITDA',False)]:
            if k not in comparison.columns:continue
            peers_valid=pd.to_numeric(comparison[k].iloc[1:],errors='coerce').replace([np.inf,-np.inf],np.nan).dropna()
            target_value=comparison[k].iloc[0]
            if pd.notna(target_value) and len(peers_valid)>=2:
                median=peers_valid.median()
                if (target_value<median if lower else target_value>median):
                    st.warning(f'{k}: target {target_value:.2f} vs selected peer median {median:.2f}. Investigate relative weakness; not an industry benchmark.')
        if comparison[keys].isna().any().any():st.warning('Some peer ratios are unavailable; review coverage before drawing conclusions.')

    st.dataframe(comparison,use_container_width=True)
    metric=st.selectbox('Compare metric',keys,key='peer_metric')
    chart_values=pd.to_numeric(comparison[metric],errors='coerce').replace([np.inf,-np.inf],np.nan).dropna()
    if chart_values.empty:st.info('No available values for this metric.')
    else:st.bar_chart(chart_values)
    st.download_button('Download peer comparison',comparison.to_csv(),'peer_comparison.csv')


st.divider()
st.caption('QUICK NAVIGATION · Your selected company stays active across pages.')
navigation_bar('bottomnav')
