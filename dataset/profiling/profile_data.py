"""N1 Superstore profiling. Python 3 standard library only; never modifies source CSV."""
import argparse
import csv
import hashlib
import io
from collections import Counter, defaultdict
from datetime import datetime
from decimal import Decimal, InvalidOperation, ROUND_HALF_UP
from pathlib import Path

COLUMNS = ['Row ID','Order ID','Order Date','Ship Date','Ship Mode','Customer ID','Customer Name','Segment','Country','City','State','Postal Code','Region','Product ID','Category','Sub-Category','Product Name','Sales','Quantity','Discount','Profit']
EXPECTED = {'Total Sales Lines':9994,'Total Orders':5009,'Unique Customers':793,'Total Sales':Decimal('2297200.8603'),'Total Profit':Decimal('286397.0217'),'Total Quantity':37873,'Loss Lines':1871,'Loss Rate (%)':Decimal('18.72'),'Profit Margin (%)':Decimal('12.47'),'Average Order Value':Decimal('458.6147'),'Average Discount (%)':Decimal('15.62'),'Product IDs with multiple mappings':32}
SPLITS = {'Train':(4095,774),'Validation':(2587,477),'Test':(3312,620)}

def rounded(x, places):
    return x.quantize(Decimal(1).scaleb(-places), rounding=ROUND_HALF_UP)

def write_csv(path, headers, rows):
    with path.open('w', encoding='utf-8-sig', newline='') as f:
        w=csv.writer(f); w.writerow(headers); w.writerows(rows)

def main():
    root=Path(__file__).resolve().parents[2]
    ap=argparse.ArgumentParser(); ap.add_argument('--csv',type=Path); ap.add_argument('--encoding',default='cp1252'); args=ap.parse_args()
    source=args.csv or root/'dataset'/'raw'/'Superstore.csv'
    if not source.exists() and args.csv is None:
        source=root/'dataset'/'raw'/'Sample - Superstore.csv'
    if not source.is_file():
        raise SystemExit(f'CSV not found: {source}. Put Superstore.csv in dataset/raw.')
    raw=source.read_bytes(); encoding='utf-8-sig' if raw.startswith(b'\xef\xbb\xbf') else args.encoding
    text=raw.decode(encoding)
    reader=csv.reader(io.StringIO(text,newline=''), delimiter=',', strict=True)
    header=[x.strip() for x in next(reader)]
    if len(header)!=21 or set(header)!=set(COLUMNS):
        raise SystemExit(f'Unexpected CSV header: {header}')
    evidence=root/'dataset'/'profiling'; quality=root/'dataset'/'quality_logs'; docs=root/'docs'
    for folder in (evidence, quality, docs): folder.mkdir(exist_ok=True,parents=True)
    issues=[]; records=[]; valid=[]; counts=Counter(); missing=Counter(); distinct=defaultdict(set); seen=set(); seen_ids=set(); prod=defaultdict(set); cust=defaultdict(set); states=defaultdict(set); split_orders=defaultdict(set); order_dates=defaultdict(set); dates=[]; ship_dates=[]; discounts=Counter()
    def issue(rowid, field, code, detail, severity='ERROR'):
        issues.append([rowid,field,code,detail,severity])
    for line_no, vals in enumerate(reader,2):
        counts['read']+=1
        if len(vals)!=21:
            issue(f'line:{line_no}','*','COLUMN_COUNT',str(len(vals))); continue
        r=dict(zip(header,vals)); records.append(r); rid=r['Row ID']; before=len(issues)
        for c,v in r.items():
            if not v.strip():
                missing[c]+=1
                issue(rid,c,'EMPTY','Blank value','WARN' if c=='Postal Code' else 'ERROR')
            else: distinct[c].add(v)
        key=tuple(vals)
        if key in seen: issue(rid,'*','DUPLICATE_ROW','Exact source row repeated')
        seen.add(key)
        try:
            row_id=int(rid)
            if not 0<row_id<=2147483647: raise ValueError()
            if row_id in seen_ids: issue(rid,'Row ID','DUPLICATE_ID','Repeated Row ID')
            seen_ids.add(row_id)
        except ValueError: issue(rid,'Row ID','INVALID_ID','Expected positive INT')
        ds={}; nums={}
        for c in ('Order Date','Ship Date'):
            try: ds[c]=datetime.strptime(r[c],'%m/%d/%Y').date()
            except ValueError: issue(rid,c,'INVALID_DATE',r[c])
        if len(ds)==2 and ds['Ship Date']<ds['Order Date']: issue(rid,'Ship Date','DATE_ORDER','Ship Date before Order Date')
        for c in ('Sales','Profit','Quantity','Discount'):
            try:
                x=Decimal(r[c]);
                if not x.is_finite(): raise InvalidOperation()
                nums[c]=x
                if c in ('Sales','Profit') and (abs(x)>=Decimal('1000000000000000') or x!=rounded(x,4)): issue(rid,c,'DECIMAL_RANGE','Does not fit DECIMAL(19,4) exactly')
                if c=='Sales' and x<0: issue(rid,c,'NEGATIVE_SALES',str(x))
                if c=='Quantity' and (x!=x.to_integral_value() or not 0<x<=2147483647): issue(rid,c,'INVALID_QUANTITY',str(x))
                if c=='Discount' and (not 0<=x<=1 or x!=rounded(x,2)): issue(rid,c,'INVALID_DISCOUNT',str(x))
            except (InvalidOperation,ValueError): issue(rid,c,'INVALID_NUMBER',r[c])
        if any(i[-1]=='ERROR' for i in issues[before:]): continue
        valid.append((r,ds,nums)); dates.append(ds['Order Date']); ship_dates.append(ds['Ship Date'])
        prod[r['Product ID']].add((r['Product Name'],r['Category'],r['Sub-Category']))
        cust[r['Customer ID']].add((r['Customer Name'],r['Segment']))
        states[(r['Country'],r['State'])].add(r['Region'])
        order_dates[r['Order ID']].add(ds['Order Date'])
        discounts[nums['Discount']]+=1
    product_conflicts={k:v for k,v in prod.items() if len(v)>1}
    customer_conflicts={k:v for k,v in cust.items() if len(v)>1}
    for k,v in customer_conflicts.items(): issue('', 'Customer ID','CUSTOMER_MAPPING',f'{k}: {len(v)} mappings','WARN')
    for k,v in states.items():
        if len(v)>1: issue('', 'State','GEOGRAPHY_MAPPING',f'{k}: {sorted(v)}','WARN')
    for k,v in order_dates.items():
        if len(v)>1: issue('', 'Order ID','ORDER_DATE_MAPPING',f'{k}: {len(v)} dates','WARN')
    n=len(valid); orders=len({r['Order ID'] for r,d,m in valid}); customers=len(cust)
    sales=sum((m['Sales'] for r,d,m in valid),Decimal(0)); profit=sum((m['Profit'] for r,d,m in valid),Decimal(0)); quantity=sum((m['Quantity'] for r,d,m in valid),Decimal(0)); loss=sum(m['Profit']<0 for r,d,m in valid); discount=sum((m['Discount'] for r,d,m in valid),Decimal(0))
    metrics={'Total Sales Lines':n,'Total Orders':orders,'Unique Customers':customers,'Total Sales':rounded(sales,4),'Total Profit':rounded(profit,4),'Total Quantity':quantity,'Loss Lines':loss,'Loss Rate (%)':rounded(Decimal(loss)*100/n,2) if n else None,'Profit Margin (%)':rounded(profit*100/sales,2) if sales else None,'Average Order Value':rounded(sales/orders,4) if orders else None,'Average Discount (%)':rounded(discount*100/n,2) if n else None,'Product IDs with multiple mappings':len(product_conflicts)}
    metric_rows=[[k,e,metrics[k],'PASS' if metrics[k]==e else 'FAIL'] for k,e in EXPECTED.items()]
    splits=defaultdict(Counter)
    for r,d,m in valid:
        y=d['Order Date'].year; s='Train' if y in (2014,2015) else 'Validation' if y==2016 else 'Test' if y==2017 else 'Outside'
        splits[s]['rows']+=1; splits[s]['loss']+=m['Profit']<0; split_orders[s].add(r['Order ID'])
    split_rows=[]
    for s,(er,el) in SPLITS.items():
        a,b=splits[s]['rows'],splits[s]['loss']; split_rows.append([s,er,a,el,b,'PASS' if (er,el)==(a,b) else 'FAIL'])
    overlap=set()
    names=list(SPLITS)
    for i,a in enumerate(names):
        for b in names[i+1:]: overlap|=split_orders[a]&split_orders[b]
    if overlap: issue('','Order ID','SPLIT_OVERLAP',f'{len(overlap)} orders in multiple sets')
    if splits['Outside']['rows']: issue('','Order Date','OUTSIDE_SPLIT',str(splits['Outside']['rows']))
    write_csv(evidence/'N1_column_profile.csv',['Column','Missing','Distinct nonblank','Max text length','Proposed source type'],[[c,missing[c],len(distinct[c]),max((len(v) for v in distinct[c]),default=0),'DATE' if c.endswith(' Date') else 'INT' if c in ('Row ID','Quantity') else 'DECIMAL(19,4)' if c in ('Sales','Profit') else 'DECIMAL(5,2)' if c=='Discount' else 'TEXT'] for c in header])
    write_csv(quality/'N1_data_quality_issues.csv',['RowID','Column','Code','Detail','Severity'],issues)
    write_csv(evidence/'N1_metrics_validation.csv',['Metric','Expected','Actual valid rows','Status'],metric_rows)
    write_csv(evidence/'N1_product_key_conflicts.csv',['ProductID','ProductName','Category','SubCategory'],[[k,*v] for k,vs in sorted(product_conflicts.items()) for v in sorted(vs)])
    write_csv(evidence/'N1_customer_key_conflicts.csv',['CustomerID','CustomerName','Segment'],[[k,*v] for k,vs in sorted(customer_conflicts.items()) for v in sorted(vs)])
    write_csv(evidence/'N1_ml_split_validation.csv',['Split','Expected rows','Actual rows','Expected loss','Actual loss','Status'],split_rows)
    write_csv(evidence/'N1_discount_values.csv',['Discount','Group','Sales lines'],[[d,'0%' if d==0 else '(0%,20%]' if d<=Decimal('.2') else '(20%,40%]' if d<=Decimal('.4') else '>40%',c] for d,c in sorted(discounts.items())])
    errors=sum(i[-1]=='ERROR' for i in issues); warns=sum(i[-1]=='WARN' for i in issues)
    fail=any(r[-1]=='FAIL' for r in metric_rows+split_rows) or errors or counts['read']!=9994 or counts['read']!=n
    status='FAIL' if fail else 'PARTIAL' if warns else 'PASS'
    summary=['=== N1 DATA PROFILING ===',f'Source: {source.name}',f'SHA256: {hashlib.sha256(raw).hexdigest()}',f'Encoding: {encoding}; delimiter: comma; date: MM/dd/yyyy',f'Columns: {len(header)}',f'Rows read: {counts["read"]}',f'Valid rows: {n}',f'Invalid rows (not written or deleted): {counts["read"]-n}',f'Order date range: {min(dates) if dates else None} to {max(dates) if dates else None}',f'Ship date range: {min(ship_dates) if ship_dates else None} to {max(ship_dates) if ship_dates else None}',f'Errors: {errors}; warnings: {warns}',f'Customer IDs with multiple mappings: {len(customer_conflicts)}',f'Order IDs overlapping splits: {len(overlap)}','', 'METRICS (valid rows only):']
    summary += [f'{k}: {a} | expected {e} | {s}' for k,e,a,s in metric_rows]
    summary += ['', 'ML SPLITS:']+[f'{s}: {a}/{er} rows, {b}/{el} loss | {v}' for s,er,a,el,b,v in split_rows]
    summary += ['',f'N1 STATUS: {status}', 'Product mapping conflicts are expected; use composite lookup and surrogate keys.','Review all errors/warnings before N2. No source data modified; no ML trained.']
    output='\n'.join(summary)+'\n'; (evidence/'N1_profiling.txt').write_text(output,encoding='utf-8'); (docs/'N1_DATA_PROFILING.md').write_text('# N1 — Data Profiling\n\n```text\n'+output+'```\n\nSee dataset/profiling and dataset/quality_logs for detailed checks.\n',encoding='utf-8'); print(output)
    if fail: raise SystemExit(1)

if __name__=='__main__': main()
