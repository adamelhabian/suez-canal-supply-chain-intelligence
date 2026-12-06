import datetime, pathlib, pandas as pd, requests
from sqlalchemy import create_engine
g = pathlib.Path('12_Dashboard_Design')
now = datetime.datetime.now().strftime('%Y-%m-%d %H:%M:%S')
rows = []
inds = ['IS.SHP.GOOD.TU','LP.LPI.OVRL.XQ','LP.LPI.CUST.XQ','LP.LPI.INFR.XQ','LP.LPI.ITRN.XQ','LP.LPI.LOGS.XQ','LP.LPI.TIME.XQ','LP.LPI.TRAC.XQ','NE.EXP.GNFS.CD','NE.IMP.GNFS.CD','TX.VAL.MRCH.CD.WT','TM.VAL.MRCH.CD.WT','NY.GDP.MKTP.CD','NY.GDP.PCAP.CD','FI.RES.TOTL.CD','EN.ATM.CO2E.KT']
for i in inds:
    try:
        js = requests.get(f'https://api.worldbank.org/v2/country/all/indicator/{i}', params={'format':'json','per_page':10000,'date':'2000:2026'}, timeout=35).json()
        if isinstance(js, list) and len(js) > 1:
            for it in js[1]:
                if it.get('value') is not None:
                    rows.append({'source_group':'worldbank_2000_2026','indicator_code':i,'indicator_name':it.get('indicator',{}).get('value'),'country':it.get('country',{}).get('value'),'iso3':it.get('countryiso3code'),'year':pd.to_numeric(it.get('date'),errors='coerce'),'value':it.get('value'),'fetched_at':now})
    except Exception:
        pass
add = pd.DataFrame(rows).drop_duplicates()
base = pd.read_csv(g/'all_sources_daily.csv', low_memory=False)
m = pd.concat([base, add], ignore_index=True).drop_duplicates()
m.to_csv(g/'all_sources_daily.csv', index=False)
wb_old = pd.read_csv(g/'worldbank_macro_yearly.csv', low_memory=False)
wb = pd.concat([wb_old, add[['source_group','indicator_code','indicator_name','country','iso3','year','value','fetched_at']]], ignore_index=True).drop_duplicates()
wb.to_csv(g/'worldbank_macro_yearly.csv', index=False)
eng = create_engine('postgresql+psycopg2://postgres:postgres@localhost:5432/shipping_db')
m.to_sql('all_sources_daily', eng, if_exists='replace', index=False, chunksize=4000)
wb.to_sql('worldbank_macro_yearly', eng, if_exists='replace', index=False, chunksize=4000)
print('DONE -> ADDED:', len(add), 'DAILY:', len(m), 'WB:', len(wb))
