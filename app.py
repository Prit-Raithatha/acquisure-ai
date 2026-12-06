import streamlit as st
import yfinance as yf
import pandas as pd
import numpy as np
from datetime import datetime,timezone
from engine import calculate,contradictions
st.set_page_config(page_title='AcquiSure AI',page_icon='🔎',layout='wide')
st.title('AcquiSure AI | Financial reality intelligence')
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
with st.sidebar:
    st.header('Research workspace')
    candidate=choose_company('Acquisition target','target')
    if st.button('Analyse selected company',disabled=not candidate):st.session_state['active_symbol']=candidate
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
if not h.empty:st.line_chart(h['Close']);st.caption('Daily closing prices • '+str(h.index[-1]))
raw,m=calculate(i,b,c,tax_assumption)
if m.empty:st.error('No aligned annual statements available. Try another ticker or refresh later. No synthetic fallback is used.');st.stop()
if info.get('sector')=='Financial Services':st.warning('Models are not designed for financial institutions.');st.stop()
st.subheader(info.get('longName',symbol));st.caption('Financial currency: '+str(info.get('financialCurrency','Unverified'))+' | Fiscal period: '+str(m.index[-1].date()))
a=m.iloc[-1]; x=raw.iloc[-1]; flags=contradictions(raw,m)
for col,k in zip(st.columns(4),['Current ratio','Cash conversion %','ROIC %','Sloan %']):col.metric(k,'N/A' if pd.isna(a[k]) else f'{a[k]:.2f}')
if symbol in ('TMPV.NS','TMPV.BO','TATAMOTORS.NS','TATAMOTORS.BO'):
    st.warning('Corporate restructuring: verify the reporting perimeter and comparable periods against company filings before interpreting ROIC or ROIIC.')
with st.expander('ROIC calculation details',expanded=pd.isna(a['ROIC %'])):
    st.write(str(x.roic_diagnostic))
    st.dataframe(raw[['ebit','ebit_source','tax_rate','tax_source','nopat','ic','ic_source','roic_denominator','roic_diagnostic']],use_container_width=True)
    st.caption('ROIC = NOPAT / average invested capital. Ending capital proxy is separately labelled and is not substituted for average-capital ROIC. Tax assumptions are optional and not reported facts.')
    proxy=a['ROIC ending capital proxy %']
    st.metric('Ending capital ROIC proxy','N/A' if pd.isna(proxy) else f'{proxy:.2f}%')
tabs=st.tabs(['Contradictions','Ratio explorer','Liquidity lab','Forensic scores','Deal simulator','Evidence & exports','Peer comparison'])
with tabs[0]:
    st.subheader('Financial contradiction engine');st.dataframe(flags,hide_index=True,use_container_width=True)
    valid=flags.Status.isin(['Flag','Clear']).sum(); hits=(flags.Status=='Flag').sum()
    st.metric('Unweighted contradiction rate',f'{100*hits/valid:.0f}%' if valid else 'N/A');st.caption(f'{valid} of {len(flags)} rules evaluable. Prototype rate, not validated FCI or fraud probability.')
with tabs[1]:
    k=st.selectbox('Explore a ratio',m.columns);st.line_chart(m[k]);st.dataframe(m.T,use_container_width=True);st.caption('Annual ratios use average balances where indicated by the engine; DPO uses cost of revenue as a proxy for purchases. Missing data stays missing.')
with tabs[2]:
    st.subheader('Liquidity illusion detector');rw=st.slider('Receivable recoverability',0,100,80)/100;iw=st.slider('Inventory recoverability',0,100,40)/100;ow=st.slider('Other current asset recoverability',0,100,0)/100
    other=x.ca-x.cash-x.receivables-x.inventory
    if np.isfinite(other) and other>=0 and x.cl>0:
        recover=x.cash+rw*x.receivables+iw*x.inventory+ow*other;st.metric('Weighted current ratio',f'{recover/x.cl:.2f}');st.metric('Potential asset haircut (statement currency)',f'{x.ca-recover:,.0f}')
    else:st.warning('Insufficient or inconsistent current asset breakdown.')
    st.caption('Scenario assumptions only; not verified impairment. TACR and DIR require additional inputs.')
with tabs[3]:
    keys=['Beneish M (proxy inputs)','Springate','Zmijewski','DSRI','GMI','AQI','SGI','DEPI','SGAI','LVGI','TATA'];st.dataframe(m[keys].T,use_container_width=True);st.caption('Screening models only. Beneish uses available Yahoo proxies; verify inputs against filings. Other course models are pending.')
with tabs[4]:
    st.subheader('Forensic valuation bridge');unit=1e7;st.caption('All amounts in crore of statement currency; user assumptions, not a fair value opinion.')
    e=st.number_input('Reported EBITDA',value=float(x.ebitda/unit) if pd.notna(x.ebitda) else 0.);adj=st.number_input('Reviewed EBITDA downward adjustment',min_value=0.,value=0.);mult=st.number_input('EV/EBITDA multiple',min_value=0.,value=8.);debt=st.number_input('Net debt',value=float((x.debt-x.cash)/unit) if pd.notna(x.debt-x.cash) else 0.);extra=st.number_input('Additional debt-like liabilities',min_value=0.,value=0.);ask=st.number_input('Seller asking price',min_value=0.,value=0.);val=(e-adj)*mult-debt-extra
    st.metric('Scenario equity value',f'{val:,.2f}');st.metric('Asking price less scenario value',f'{ask-val:,.2f}');st.caption('Check all prefilled inputs; missing values default to editable zero in this simulator only. Avoid double counting liabilities.')
    st.subheader('Debt sizing');cfads=st.number_input('Annual projected CFADS',min_value=0.,value=0.);existing=st.number_input('Annual existing debt service',min_value=0.,value=0.);rate=st.slider('Interest %',1.,25.,10.)/100;years=st.slider('Years',1,20,5);target=st.number_input('Target DSCR',min_value=1.,value=1.5);stress=st.slider('CFADS reduction %',0,80,20)/100;capacity=max(0,cfads*(1-stress)/target-existing)*(1-(1+rate)**-years)/rate;st.metric('Indicative additional debt capacity',f'{capacity:,.2f}')
with tabs[5]:
    for name,frame in [('Income statement',i),('Balance sheet',b),('Cash flow',c),('Mapped inputs',raw)]:
        with st.expander(name):st.dataframe(frame);st.download_button('Download '+name,frame.to_csv(),file_name=name+'.csv')
    st.download_button('Download calculated ratios',m.to_csv(),'ratios.csv');st.download_button('Download investigation queue',flags.to_csv(index=False),'investigations.csv');st.info('Verify against annual reports. Audit opinions, transaction-level Benford, REM regressions, causal models and AI copilot are not implemented in this release.')
with tabs[6]:
    st.subheader('Cross-company ratio benchmarking')
    st.caption('Latest available annual period for each company; periods may differ. Dimensionless ratios only. Compare similar industries and accounting policies.')
    keys=['Current ratio','OCF ratio','Cash conversion %','Sloan %','ROE %','ROIC %','ROIIC %','CCC days','Debt/equity','Interest coverage','Springate','Zmijewski']
    rows=[{'Ticker':symbol,'Fiscal period':str(m.index[-1].date()),**a[keys].to_dict()}]
    for ticker in selected_peers:
        if ticker==symbol:continue
        with st.spinner('Loading '+ticker):
            pi,pb,pc,ph,pinfo,pe,ps=load(ticker)
            pr,pm=calculate(pi,pb,pc,tax_assumption)
        if pm.empty or pinfo.get('sector')=='Financial Services':
            st.warning(ticker+': unavailable or financial institution; excluded.');continue
        rows.append({'Ticker':ticker,'Fiscal period':str(pm.index[-1].date()),**pm.iloc[-1][keys].to_dict()})
    comparison=pd.DataFrame(rows).set_index('Ticker')
    st.dataframe(comparison,use_container_width=True)
    metric=st.selectbox('Compare metric',keys,key='peer_metric')
    st.bar_chart(comparison[metric].dropna())
    st.download_button('Download peer comparison',comparison.to_csv(),'peer_comparison.csv')
