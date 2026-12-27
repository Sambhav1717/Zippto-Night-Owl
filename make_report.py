"""Render the submission PDF from analysis outputs."""
from pathlib import Path
import json, html
import pandas as pd
import numpy as np
from reportlab.lib import colors
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.enums import TA_LEFT
from reportlab.lib.units import mm
from reportlab.lib.pagesizes import A4
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle, PageBreak, Image
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt

R=Path(__file__).resolve().parent
O=R/'outputs'; P=R/'report.pdf'
fontpath=Path('/usr/share/fonts/truetype/dejavu')
for name,file in [('DV','DejaVuSans.ttf'),('DV-B','DejaVuSans-Bold.ttf'),('DV-M','DejaVuSansMono.ttf')]:
    pdfmetrics.registerFont(TTFont(name,str(fontpath/file)))
pdfmetrics.registerFontFamily('DV',normal='DV',bold='DV-B',italic='DV',boldItalic='DV-B')
NAVY=colors.HexColor('#132A3B'); TEAL=colors.HexColor('#007D78'); GRAY=colors.HexColor('#4A5E6C'); RED=colors.HexColor('#AA3840'); LIGHT=colors.HexColor('#EDF5F3')
sty={
'title':ParagraphStyle('Title',fontName='DV-B',fontSize=24,leading=29,textColor=NAVY,spaceAfter=9),
'h1':ParagraphStyle('H1',fontName='DV-B',fontSize=18,leading=22,textColor=NAVY,spaceAfter=11),
'h2':ParagraphStyle('H2',fontName='DV-B',fontSize=12,leading=16,textColor=TEAL,spaceBefore=8,spaceAfter=5),
'body':ParagraphStyle('Body',fontName='DV',fontSize=9.5,leading=14,textColor=NAVY,spaceAfter=6),
'small':ParagraphStyle('Small',fontName='DV',fontSize=8,leading=11,textColor=GRAY,spaceAfter=4),
'cell':ParagraphStyle('Cell',fontName='DV',fontSize=8,leading=11,textColor=NAVY),
'head':ParagraphStyle('Head',fontName='DV-B',fontSize=8,leading=11,textColor=colors.white),
'code':ParagraphStyle('Code',fontName='DV-M',fontSize=7.15,leading=9.3,textColor=NAVY,wordWrap='CJK'),
'big':ParagraphStyle('Big',fontName='DV-B',fontSize=20,leading=25,textColor=RED,spaceAfter=4)
}
def p(s,style='body'):return Paragraph(s,sty[style])
def esc(s):return html.escape(str(s))
story=[]
def add(s,style='body'):story.append(p(s,style))
def table(rows,widths,header=True):
    processed=[]
    for i,row in enumerate(rows):
        processed.append([v if isinstance(v,Paragraph) else p(esc(v),'head' if i==0 and header else 'cell') for v in row])
    t=Table(processed,colWidths=widths,repeatRows=1 if header else 0,hAlign='LEFT')
    cmds=[('VALIGN',(0,0),(-1,-1),'TOP'),('LEFTPADDING',(0,0),(-1,-1),7),('RIGHTPADDING',(0,0),(-1,-1),7),('TOPPADDING',(0,0),(-1,-1),6),('BOTTOMPADDING',(0,0),(-1,-1),6),('LINEBELOW',(0,0),(-1,-1),.3,colors.HexColor('#D5E1E3'))]
    if header:cmds += [('BACKGROUND',(0,0),(-1,0),NAVY),('ROWBACKGROUNDS',(0,1),(-1,-1),[colors.white,LIGHT])]
    t.setStyle(TableStyle(cmds));story.append(t);story.append(Spacer(1,8))
def page(name):story.append(PageBreak());add(name,'h1')
def fmt(x):return f'{x:,.2f}'
audit=json.loads((O/'audit.json').read_text());a=json.loads((O/'answers.json').read_text())
u=pd.read_csv(O/'unit_economics.csv');g=u.groupby('hour_band').sum(numeric_only=True)
exp=pd.read_csv(O/'experiment.csv');checks=json.loads((O/'experiment_checks.json').read_text())
w=pd.read_csv(O/'experiment_weekly.csv');f=pd.read_csv(O/'forecast.csv');fc=json.loads((O/'forecast_checks.json').read_text())
width=180*mm

# CFO memo is intentionally exactly page one.
add('ZIPPeTO / NIGHT OWL'.replace('ZIPPeTO','ZIPPTO'),'small')
add('Night demand is real.<br/>The economics are not.','title')
add('CFO decision memo | 27 December 2026 | 8-week launch readout','small')
add('−₹21.52 per night order','big')
add('Night orders generate ₹48.71 variable contribution before ₹70.23 of scheduled store cost per order. Across 29,343 night deliveries, the network lost ₹631,513 in contribution. Day contribution was ₹97.17 / order.')
add('Decision','h2')
add('<b>End the blanket free-delivery offer and run a constrained next test.</b> Keep a paid pilot in Bengaluru (closest to break-even); focus Mumbai on demand and shift efficiency. Reduce or renegotiate night capacity in Hyderabad and Gurugram, subject to service constraints. Do not expand at current economics.')
add('Three pieces of evidence','h2')
table([
['Evidence','Implication'],
['1. Unit economics','All cities are negative. Bengaluru −₹1.77; Hyderabad −₹52.14 per night order. Fixed overnight operations cost ₹20.61 lakh in the eight weeks.'],
['2. Randomized fee waiver','Night frequency +14.85% (p < 0.001), but conversion +0.35 percentage points (95% CI −0.43 to +1.14 pp). Variable margin per assigned user falls by ₹12.48.'],
['3. Habit / novelty','85.72% of night customers repeated, but treatment frequency uplift declined from 36.57% to −0.03% by week 16. Day order lift is not statistically established.']
],[43*mm,137*mm])
add('Risks and next decision','h2')
add('A closure could lose loyalty; the experiment identifies fee-waiver impact, not the causal value of launching nights. Test targeted incentives against a paid control with a 4-week minimum runtime, monitor on-time %, refunds and 28-day retained contribution. Reassess store costs and demand at the store-night level: Bengaluru currently averages 45 orders vs. about 47 required to break even under current mix. No change should rely on GMV alone.')
add('Source: supplied Zippto v1.1 dataset, cost sheet and assignment; cleaned delivered orders. Currency INR. Note: the cost-sheet margin definition excludes refunded GMV; sensitivity is reported on page 3.','small')
page('1 | Data quality and lineage')
add('Raw orders span 16 weeks (3 Aug–22 Nov 2026). Launch starts 28 Sep 00:00 IST; night is 00:00 ≤ time < 04:00 IST. Refund rows are linked to original delivery dates, not counted as new orders.')
table([
['Issue','Rows affected / evidence','Fix and result'],
['Duplicates','3,702 duplicate IDs (1,133 exact)','Normalize time/city first; validate no substantive differences within ID; keep one. 340,249 → 336,547.'],
['City aliases','102,359 raw rows noncanonical','Strip whitespace, lowercase, map Bangalore / BLR, Bombay, Gurgaon, Hyd and variants. Four canonical cities; 0 unmapped.'],
['UTC / IST','102,224 UTC; 238,025 IST','UTC Z / legacy_pos +05:30; app timestamps already IST. 10,423 raw dates and 17,710 night/day labels change; no UTC basis remains.'],
['Test orders','917 raw; 900 after dedup','Drop is_test=True; 336,547 → 335,647.'],
['Cancelled','8,793 raw; 8,661 after tests','Exclude cancelled rows from business denominators.'],
['Refunds','10,128 raw; 10,005 after dedup','Strip -R suffix, match original delivered order; 0 unmatched. Convert negative GMV to positive refund amount; subtract from gross GMV once.'],
['Missing values','259,991 clean delivered promo codes blank; delivery minutes missing 0','Blank promo means no recorded promo code; do not drop. Verify promised/delivered times and linked IDs.'],
['Final delivered','321,328 raw delivered','316,981 final; 173,726 post-launch, 29,343 night.']
],[36*mm,52*mm,92*mm])
add('Reconciliation','h2')
add('340,249 − 3,702 − 900 − 8,661 − 10,005 = <b>316,981</b> delivered. The 10,005 refunds are retained as linked attributes (₹3,374,553.45 total over 16 weeks). All customer/store/rider IDs match dimensions; all 42,000 assignments are unique and match customer IDs. No night delivery occurs before launch. Full counts and mappings are exported in audit.json and city_aliases.csv.')
add('Why cleaning changes business results','h2')
add('Deduplicating full rows misses cross-system copies. A UTC record at 20:00 may be 01:30 next day in IST; using source timestamps would misclassify night demand, costs and launch membership. The pipeline compares normalized rows before it deduplicates by order_id.')
page('2 | Unit economics')
add('Primary formula (cost sheet): revenue = 22% × (gross GMV − discount) + delivery fee; contribution = revenue − rider cost by IST hour − ₹7 packaging − scheduled night store costs. The supplied sheet does not specify refund deduction in contribution; net GMV and sensitivity use linked refunds separately.')
rows=[['Build-up (₹ / order)','Day','Night']]
for label,col in [('Gross GMV','gmv'),('Discount','discount'),('Delivery fee','fee'),('Net revenue','net_revenue'),('Rider cost','rider'),('Packaging','packaging'),('Night store cost','store'),('Contribution margin','margin'),('Refund-adjusted sensitivity','refund_adj')]:
    rows.append([label,*[fmt(g.loc[b,col]/g.loc[b,'orders']) for b in ('Day','Night')]])
table(rows,[84*mm,48*mm,48*mm])
add('City and hour band','h2')
rows=[['City','Day orders','Day CM/order','Night orders','Night CM/order','Night CM total']]
for city in ['Bengaluru','Mumbai','Gurugram','Hyderabad']:
    day=u[(u.city==city)&(u.hour_band=='Day')].iloc[0];n=u[(u.city==city)&(u.hour_band=='Night')].iloc[0]
    rows.append([city,f'{day.orders:,}',fmt(day.margin_per_order),f'{n.orders:,}',fmt(n.margin_per_order),fmt(n.margin)])
table(rows,[34*mm,29*mm,29*mm,29*mm,29*mm,30*mm])
add('16 enabled stores × 56 nights × ₹2,300 = ₹2,060,800. A full store-date spine counts all 896 store-nights (0 without orders here). Active night costs are distributed across that store-night; idle cost, if present, remains in a separate ledger, not discarded. Day orders incur no night fixed cost. Hour-level breakdown: hourly_economics.csv.')
add('At current mix, contribution before store costs is positive. Required average orders/store-night to cover ₹2,300: Bengaluru 46.6 vs actual 45.0; Mumbai 47.9 vs 40.1; Gurugram 48.2 vs 23.4; Hyderabad 46.3 vs 22.6. These are static thresholds, not demand forecasts.','small')

# 12 answer/query table with exact SQL, split over three pages.
sql=(R/'queries.sql').read_text()
queries={}
for chunk in sql.split('-- Q')[1:]:
    key=int(chunk.split('\n',1)[0].split('.')[0]);queries[key]=chunk.split('\n',1)[1].strip()
qs=[
('Delivered orders (all 16 weeks)','316,981'),
('Net GMV since launch, ranked','1. Bengaluru ₹32,123,771.74<br/>2. Mumbai ₹29,164,027.49<br/>3. Gurugram ₹17,017,372.66<br/>4. Hyderabad ₹16,815,852.52'),
('Night order share','16.8904% (29,343 / 173,726)'),
('Gross AOV by band','Day ₹575.30<br/>Night ₹475.08'),
('On-time % by band','Day 66.5840%<br/>Night 80.3122%'),
('Contribution margin / order','Day ₹97.1743<br/>Night −₹21.5218'),
('Most negative night CM city','Hyderabad: −₹52.1431 / order'),
('Night repeat rate','85.7159% (7,687 / 8,968)'),
('Refund rate (GMV %)','Day 1.8104%<br/>Night 2.7188%'),
('Duplicate order rows removed','3,702'),
('Raw UTC rows','102,224'),
('Experiment frequency and lift','Free 0.746706<br/>Control 0.650129<br/>Lift +14.8550%')]
# Split based on length.
for inds in [range(1,6),range(6,10),range(10,13)]:
    page(f'3 | Business answers — Q{min(inds)}–Q{max(inds)}')
    add('Queries are executable SQLite against the cleaned orders table, store-night spine, assignment and audit tables created by analysis.py. Values are rounded only after aggregation.','small')
    rows=[['Question and answer','Exact SQL query']]
    for i in inds:
        q,ans=qs[i-1]
        rows.append([p(f'<b>Q{i}. {esc(q)}</b><br/>{ans}','cell'),p(esc(queries[i]).replace('\n','<br/>'),'code')])
    table(rows,[68*mm,112*mm])
    if min(inds)==10:
        add('Denominators and interpretation','h2')
        add('AOV = gross GMV / delivered orders. Net GMV = gross GMV − linked refund amount. On-time = delivered_minutes ≤ promised_minutes. Repeat rate uses distinct night customers, not orders. Experiment frequency uses every assigned user, including users with zero night orders. The full analysis uses IST date, not the refund event date, to identify launch and band.')

page('4 | Experiment: free delivery vs control')
add('Intent-to-treat analysis (ITT): 21,098 free-delivery users and 20,902 control users, assigned 28 Sep. Randomization unit = customer. Include all assigned customers, including non-buyers. No sample-ratio mismatch (50/50 chi-square p=0.339); city balance p=0.492. Pre-launch orders/user 3.408 vs 3.414 (p=0.826); pre-launch GMV/user ₹1,961.78 vs ₹1,972.91 (p=0.534). All free-group night orders had zero delivery fee; no control night orders did.')
labels={'Night conversion':'Conversion (%)','Night orders / assigned user':'Orders / user','Night margin / assigned user':'Night CM / user (₹)','Night variable margin / assigned user':'Night variable CM / user (₹)','Day orders / assigned user':'Day orders / user','Total margin / assigned user':'Total CM / user (₹)','Night AOV':'Night AOV (₹)','Night margin / order':'Night CM / order (₹)'}
rows=[['Metric','Free','Control','Difference (95% CI)','p-value']]
for _,r in exp.iterrows():
    if r.metric not in labels:continue
    scale=100 if r.metric=='Night conversion' else 1
    dec=3 if 'orders /' in r.metric else 2
    z=lambda v:f'{v*scale:,.{dec}f}'
    pp='<0.001' if r.p_value<.001 else f'{r.p_value:.3f}'
    rows.append([labels[r.metric],z(r.free),z(r.control),f'{z(r.difference)} [{z(r.ci_low)}, {z(r.ci_high)}]',pp])
table(rows,[57*mm,25*mm,25*mm,52*mm,21*mm])
add('Methods and inference','h2')
add('Conversion = customer has ≥1 night order; frequency = night orders / assigned user. Mean differences use Welch t tests and 95% confidence intervals on independent user-level aggregates, including conversion indicators. AOV and CM/order are ratios of group totals; clustered delta-method CI uses per-user influence (Y − ratio × N) / mean(N). Tests are two-sided, nominal; multiple secondary metrics are exploratory.')
add('AOV is conditional on order mix: it is not a customer-level causal AOV effect for identical shoppers. Fixed-cost allocation varies with demand and group mix; variable contribution/user is the cleaner direct incremental effect. Total CM/user includes day + night costs. High statistical significance does not make the waiver economically desirable.')
add('Decision metric: frequency increases 0.0966 orders/user while night variable CM declines ₹12.48/user (95% CI −₹14.16 to −₹10.80). Night CM/user falls ₹19.17 and total CM/user falls ₹14.16. No evidence of meaningful conversion or AOV change at the 5% level.','small')
page('5 | Novelty, habit, and forecast')
# chart
fig,ax=plt.subplots(figsize=(8.2,3.0));fig.patch.set_facecolor('white')
ax.errorbar(w.week,w.difference,yerr=[w.difference-w.ci_low,w.ci_high-w.difference],fmt='o-',color='#007D78',capsize=3,label='Free − control')
ax.axhline(0,color='#6A7B88',lw=1,ls='--');ax.set(xlabel='Dataset week (launch = 9)',ylabel='Extra night orders / assigned user',xticks=range(9,17));ax.grid(axis='y',alpha=.2);ax.spines[['top','right']].set_visible(False);fig.tight_layout()
chart=O/'novelty.png';fig.savefig(chart,dpi=180);plt.close(fig);story.append(Image(str(chart),width=176*mm,height=64.4*mm))
add('Week 9 frequency lift 36.57%; week 16 −0.03%. The late (weeks 15–16) minus early (9–10) weekly treatment difference is −0.0222 orders/user/week (95% CI −0.0279 to −0.0165; p < 0.001), computed from paired within-user early/late averages then compared across groups. This supports a fading novelty effect, not durable incremental habit.')
add('Bonus: daytime spillover','h2')
add('Night adopters average 3.439 post-launch day orders vs 3.437 for non-adopters (association, not causal). Randomized free delivery increases day frequency by 0.0326 per assigned user (95% CI −0.0260 to +0.0912, p=0.275). We cannot establish daytime spillover.')
add('Bonus: four-week demand forecast','h2')
add('Eight weekly observations only: 3,946 → 3,538 night orders. Train on first 6, validate on last 2: last-value baseline MAE 84.5 beats linear trend MAE 127.3. Prefer a stable baseline of 3,538 per week; show trend as a downside sensitivity, not a superior model.')
rows=[['Week','Baseline (preferred)','Linear sensitivity','95% trend prediction interval']]
for _,r in f.iterrows():rows.append([f'{int(r.week)}','3,538',f'{r.forecast:,.0f}',f'{r.low95:,.0f} – {r.high95:,.0f}'])
table(rows,[25*mm,52*mm,50*mm,53*mm])
add('Forecast assumes unchanged operations, prices and policy; removal of fee waiver, holidays, store closures and a short time series make extrapolation uncertain. Prediction intervals are linear-model estimates, not guaranteed bounds.','small')
page('6 | Dashboard, audit, and AI judgment')
add('Dashboard and reproduction','h2')
add('Streamlit app.py reads compressed cleaned orders and the idle store-night ledger. The sidebar filters city, day/night, absolute week 9–16 and assignment group. KPI row reports order count, gross GMV, AOV, contribution/order, night repeat and on-time %. Chart views compare city and weekly demand; drill-down supports city, hour, week, store and group with CSV export. A separate full-population experiment tab preserves correct ITT denominators regardless of filters.')
add('Rebuild: install requirements; run python analysis.py --data /path/to/extracted_dataset. This regenerates clean data, all 12 SQL answers, city/hour metrics, audit, experiment and forecasts. Run streamlit run app.py. Run python make_report.py for this PDF. Publish a new public GitHub repo with these sources and report; deploy app.py through Streamlit Community Cloud. The package contains the generated clean dashboard data so deployment need not re-download the source.')
add('AI use and verification','h2')
table([['AI contribution','Verification / correction'],
['Code and query drafting','AI helped generate pandas cleanup, SQLite queries, test code, charts and report structure. Reconciled raw counts independently, checked duplicate IDs after canonicalization, validated dimension cardinality, refund matches and cost ledger.'],
['A place AI was wrong','The initial generated city map used lowercase only; the validation assertion failed on 11,624 Bengaluru variants and 9,041 Hyderabad variants with trailing whitespace. Inspected unmapped values and corrected with strip() before lowercase/map; re-ran and passed uniqueness and mapping assertions.'],
['Experiment judgment','User-level tests and ratio CI were calculated from the actual dataset, not guessed. Cross-checked all-assigned denominator against 42,000; identified significant frequency but non-significant conversion and declining lift.'],
['Cost judgment','Independently reconciled 896 × ₹2,300 = ₹2,060,800 against order allocations plus idle cost. Refund treatment follows the given cost-sheet formula; sensitivity removes 22% of refund GMV from revenue.']
],[49*mm,131*mm])
add('Limitations and walkthrough','h2')
add('Synthetic challenge dataset; no evidence of lifetime value or long-run retention beyond eight weeks. No randomized no-night control, so cannot infer causal value of the launch. ITT fee-waiver results may differ in future weeks; subgroup tests can be noisy. No direct estimate of store closure or delivery fee elasticity outside the two tested levels. Allocation of shared fixed costs is descriptive, not a causal marginal cost.')
add('Walkthrough prompts: (1) Why normalize before dedup? Cross-system duplicate IDs carry city and UTC/IST differences. (2) How is margin built? 22% of GMV less discount + fee, then rider / packaging / scheduled store nights. (3) Could experiment be wrong? Imbalance checks are reassuring but do not prove randomization; user randomization, time decay, conditional ratios, and cost allocations matter.')
add('Input provenance: Zippto Night Owl v1.1 (orders, customers, stores, riders, assignment, rider-hour costs, cost sheet and questions). This submission reports findings from supplied data only.','small')
def footer(canvas,doc):
    W,H=A4; canvas.setStrokeColor(colors.HexColor('#D5E1E3'));canvas.line(15*mm,14*mm,W-15*mm,14*mm)
    canvas.setFont('DV',7.5);canvas.setFillColor(GRAY);canvas.drawString(15*mm,9*mm,'ZIPPTO  /  NIGHT OWL  •  DATA ANALYSIS');canvas.drawRightString(W-15*mm,9*mm,f'{doc.page}')
doc=SimpleDocTemplate(str(P),pagesize=A4,rightMargin=15*mm,leftMargin=15*mm,topMargin=15*mm,bottomMargin=19*mm,title='Zippto Night Owl – Data Analysis',author='Kumar Sambhav')
doc.build(story,onFirstPage=footer,onLaterPages=footer)
print(P)
