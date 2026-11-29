"""Rebuild the capstone PDF from saved results. Requires reportlab and Pillow."""
from pathlib import Path
from html import escape
import json
import pandas as pd
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle, PageBreak, Image, Preformatted
from reportlab.lib import colors
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.enums import TA_LEFT
from reportlab.graphics.shapes import Drawing, Line, String, PolyLine, Rect

ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/'results'
df=pd.read_csv(OUT/'clean_hours.csv.gz',parse_dates=['dteday','timestamp'])
runs=pd.read_csv(OUT/'experiments.csv')
quality=json.loads((OUT/'quality.json').read_text())
monthly=pd.read_csv(OUT/'monthly_test_errors.csv')
weather=pd.read_csv(OUT/'weather_summary.csv')
errors=pd.read_csv(OUT/'largest_errors.csv')
ink=colors.HexColor('#153637');teal=colors.HexColor('#237c70');amber=colors.HexColor('#b75126');pale=colors.HexColor('#eef3e7')
styles=getSampleStyleSheet()
styles.add(ParagraphStyle(name='TitleX',fontName='Helvetica-Bold',fontSize=39,leading=43,textColor=ink,spaceAfter=18))
styles.add(ParagraphStyle(name='SubX',fontName='Helvetica',fontSize=17,leading=23,textColor=teal,spaceAfter=20))
styles.add(ParagraphStyle(name='H1X',fontName='Helvetica-Bold',fontSize=25,leading=30,textColor=ink,spaceAfter=18))
styles.add(ParagraphStyle(name='H2X',fontName='Helvetica-Bold',fontSize=13,leading=18,textColor=teal,spaceBefore=14,spaceAfter=6))
styles.add(ParagraphStyle(name='BodyX',fontName='Helvetica',fontSize=10.3,leading=15,textColor=ink,spaceAfter=10))
styles.add(ParagraphStyle(name='SmallX',fontName='Helvetica',fontSize=8.4,leading=11.5,textColor=ink,spaceAfter=6))
styles.add(ParagraphStyle(name='CodeX',fontName='Courier',fontSize=8.6,leading=12,textColor=ink,backColor=pale,borderPadding=8,spaceAfter=10))
story=[]
def p(t,style='BodyX'):story.append(Paragraph(t,styles[style]))
def h(t):p(t,'H2X')
def page(title):story.append(PageBreak());p(title,'H1X')
def table(head,rows,widths):
    cells=[[Paragraph(escape(str(v)),styles['SmallX']) for v in row] for row in [head,*rows]]
    t=Table(cells,colWidths=widths,repeatRows=1,hAlign='LEFT')
    t.setStyle(TableStyle([('BACKGROUND',(0,0),(-1,0),pale),('VALIGN',(0,0),(-1,-1),'TOP'),('LINEBELOW',(0,0),(-1,0),1,teal),('LINEBELOW',(0,1),(-1,-1),.35,colors.HexColor('#d3dfd2')),('TOPPADDING',(0,0),(-1,-1),7),('BOTTOMPADDING',(0,0),(-1,-1),7)]))
    story.append(t);story.append(Spacer(1,10))
def plot(series,labels,maximum,ticks,title):
    d=Drawing(500,215);left=40;bottom=29;width=445;height=157
    d.add(String(0,204,title,fontName='Helvetica-Bold',fontSize=10,fillColor=ink))
    for v in ticks:
        y=bottom+height*v/maximum;d.add(Line(left,y,left+width,y,strokeColor=colors.HexColor('#d9e1d5'),strokeWidth=.6));d.add(String(left-8,y-3,str(v),fontSize=8,textAnchor='end',fillColor=ink))
    for i,label in labels:
        x=left+width*i/(len(series[0][0])-1);d.add(String(x,bottom-13,label,fontSize=8,textAnchor='middle',fillColor=ink))
    for values,color,name in series:
        pts=[]
        for i,v in enumerate(values):pts.extend([left+width*i/(len(values)-1),bottom+height*v/maximum])
        d.add(PolyLine(pts,strokeColor=color,strokeWidth=2))
    x=45
    for values,color,name in series:
        d.add(Line(x,3,x+15,3,strokeColor=color,strokeWidth=2));d.add(String(x+20,0,name,fontSize=8,fillColor=ink));x+=180
    story.append(d);story.append(Spacer(1,10))
def footer(c,doc):
    c.saveState();c.setStrokeColor(teal);c.line(44,45,551,45);c.setFont('Helvetica',8);c.setFillColor(ink);c.drawString(44,31,'VeloScope  |  AML001  |  Vivan Rajput');c.drawRightString(551,31,f'{doc.page}');c.restoreState()

p('AML001 / CAPSTONE PROJECT','SmallX');story.append(Spacer(1,35));p('VeloScope','TitleX');p('When the city rides.<br/>A reproducible data-engineering and visualization workflow','SubX')
p('<b>Student:</b> Vivan Rajput<br/><b>Course:</b> Data Handling, Visualization &amp; Feature Engineering, Section C<br/><b>Instructor:</b> Aarti Sharma')
h('Abstract')
p('This project analyzes hourly Capital Bikeshare rental demand in Washington, DC using the UCI Bike Sharing dataset. A reproducible Python workflow verifies the source snapshot, validates records, explores demand patterns, creates reusable features, compares three estimators and exports a portable model. An offline interactive dashboard presents filtered demand, rider mix and data-quality evidence.')
p(f'The verified hourly file contains <b>{len(df):,} observations</b> and <b>{int(df.cnt.sum()):,} rentals</b>. The selected weather-and-calendar ridge model records a held-out MAE of <b>61.27 rentals per hour</b>, compared with 97.71 for the hourly-median baseline. Results describe historical demand using observed weather; they do not establish causality or validate current operational forecasts.')
h('Research question')
p('How does network-wide rental demand change by time, day type and weather, and how accurately can calendar and weather inputs estimate demand during a later period?')
h('Deliverables')
p('Source code, attributed raw data, clean and ML-ready tables, experiment records, exported model, inference example, notebook, interactive dashboard, test evidence and this report.')

page('01 / Source and system design')
h('Data acquisition and provenance')
p('The project uses the official UCI hourly Bike Sharing archive, contributed by Hadi Fanaee-T in 2013. The included CSV preserves the source file. If it is missing, src/data.py downloads the official archive over HTTPS, reads hour.csv and verifies its SHA-256 digest before use. The normal rebuild is offline.')
p('Source: <link href="https://doi.org/10.24432/C5W894" color="#237c70">https://doi.org/10.24432/C5W894</link><br/>License: CC BY 4.0. Raw data and derived tables/charts are attributed in data/SOURCE.md. The actual CSV row count is used throughout this report; the catalog metadata currently displays a different instance count.','SmallX')
table(['Layer','Responsibility','Evidence'],[
('Source','Acquire and verify immutable hourly snapshot','data/hour.csv; data/UCI-Readme.txt'),
('Validation','Parse, deduplicate, validate and quarantine','src/data.py; results/quality.json'),
('Analysis','Profiles, statistics, correlations, error diagnostics','src/analyze.py; results/*.csv'),
('Model','Reusable features, train-only scaling, ridge fitting','src/model.py; results/model.json'),
('Orchestration','Time splits, model selection, tracking, artifact export','src/run.py; results/runs/'),
('Presentation','Local filters, charts, tables and CSV download','Dashboard.html; Explore.ipynb')],[76,237,190])
h('Flow of information')
p('Verified source &rarr; typed records &rarr; validation and quarantine &rarr; clean data &rarr; chronological split &rarr; feature transform and training &rarr; validation selection &rarr; holdout evaluation &rarr; dashboard, model and report.')
h('Useful fields')
table(['Fields','Meaning / treatment'],[('dteday, hr','Date and clock hour. One record is a network-wide hour, not an individual trip.'),('workingday, weathersit','Working day flag and source weather category (1 to 4).'),('temp, hum, windspeed','Normalized source values, all between 0 and 1; do not feed raw Celsius or percentages to the model.'),('cnt','Target: total rentals. casual + registered must equal cnt.'),('instant, casual, registered','Row identifier and target-revealing subtotals; excluded from predictor features.')],[151,352])

page('02 / Cleaning and quality controls')
table(['Check','Observed result','Policy'],[
('Input rows',quality['input_rows'],'Validate all source observations'),('Missing source cells',quality['missing_source_cells'],'Reject malformed or missing required values'),('Exact duplicate rows',quality['duplicate_rows'],'Remove exact duplicates once'),('Invalid/conflicting rows',quality['rejected_rows'],'Write quarantined rows to rejected.csv'),('Valid rows',quality['clean_rows'],'Sort by date and hour'),('Unrecorded hourly slots',quality['missing_hour_slots'],'Audit; never replace with zero demand')],[155,90,258])
h('Rules implemented')
p('Required columns must exist. Numeric category fields must be whole numbers in their allowed ranges; normalized weather values must be in [0, 1]. Counts must be nonnegative and consistent with their subtotals. Month, year and weekday must agree with the date. Working-day flags must agree with weekends and holiday flags. Conflicting duplicate timestamps are quarantined conservatively.')
h('Missing data and outliers')
p('The date range contains 17,544 possible hourly slots but only 17,379 recorded hours (99.06% coverage). The absence of a record does not establish zero demand. Aggregations divide total rentals by the number of observed hours, not a fixed calendar denominator. No source rows required imputation in this snapshot.')
p('High but valid rental counts are retained: peak demand is the phenomenon being studied. Arbitrary outlier deletion would remove important operating conditions. Injected invalid examples in the automated tests demonstrate the cleaning behavior even though the source snapshot itself passes all implemented row-level checks.')
h('Inference validation added during review')
p('New predictions reject invalid dates, missing predictors, fractional hours, invalid weather categories, nonfinite values and out-of-range normalized inputs. Weekend rows cannot claim to be workdays. Dates outside the study period produce an explicit extrapolation warning. Inputs are checked before feature construction, preventing silent fractional-hour truncation or missing-value propagation.')
p('Evidence: tests/test_workflow.py; results/test_results.txt; src/predict.py.','SmallX')

page('03 / Exploratory analysis')
profile=df.groupby(['workingday','hr']).cnt.mean().unstack(0)
plot([(profile[1].tolist(),teal,'Workday'),(profile[0].tolist(),amber,'Weekend / holiday')],[(i,f'{i:02}') for i in [0,4,8,12,16,20,23]],600,[0,200,400,600],'Mean rentals per observed hour / clock hour')
p(f'Workday demand peaks at <b>{profile[1].idxmax():02}:00</b> ({profile[1].max():.1f} rentals per observed hour). Days off peak at <b>{profile[0].idxmax():02}:00</b> ({profile[0].max():.1f}). The two schedules suggest different times for system-wide capacity reviews.')
names=['Clear / few clouds','Mist / cloudy','Light rain / snow','Severe weather']
table(['Weather category','Hours','Mean rentals','Median rentals'],[(names[int(r.weathersit)-1],int(r.hours),f'{r.mean_rentals:.1f}',f'{r.median_rentals:.1f}') for r in weather.itertuples()],[221,74,104,104])
p('The severe-weather category has only three observations. Its low average is too weakly supported to use as a general operating rule. The dashboard displays a caution whenever fewer than 30 observed hours match the selected filters; this threshold is a practical warning, not a statistical confidence guarantee.')
h('Interpretation and confounding')
p('Rental totals rose from 1,243,103 in 2011 to 2,049,576 in 2012. This describes the observed network, not the causal effect of weather or any single intervention. Temperature, season, system growth and commuter patterns may vary together. Pearson correlations are exported as descriptive evidence, without causal claims.')
p('Evidence: results/descriptive_statistics.csv, correlations.csv, weather_summary.csv and hourly_profile.csv.','SmallX')

page('04 / Dashboard and interaction evidence')
p('The browser dashboard requires no server or external chart library. Both charts and the rider mix update together when year and weather change. Model errors remain attached to the same fixed test quarter.')
shot=ROOT/'docs/dashboard-review.png'
if shot.exists():
    from PIL import Image as PILImage
    with PILImage.open(shot) as im:w,hh=im.size
    story.append(Image(str(shot),width=503,height=503*hh/w))
p('Figure: actual local browser review of Dashboard.html. The complete interactive version provides readable charts and exact values in expandable tables.','SmallX')
table(['Action checked','Observed result'],[('Both years / all weather','3,292,679 rentals; 17,379 recorded hours'),('2011 / all weather','1,243,103 rentals; 8,645 recorded hours'),('2011 / severe weather','36 rentals from one observed hour; sparse-sample caution shown'),('Monthly table and CSV export','12 months exported; January has 1 hour and 36 rentals; unobserved month means are blank'),('Reset filters','Returns to the complete dataset; model MAE remains fixed')],[170,333])
p('Charts use a shared zero baseline within each chart. The mean is weighted by observations. Unobserved groups have missing means and do not create invented zero-demand points.','SmallX')

page('05 / Feature engineering and evaluation')
table(['Stage','Date range','Hours'],[('Training','2011-01-01 to 2012-06-30','13,003'),('Validation / selection','2012-07-01 to 2012-09-30','2,208'),('Final holdout','2012-10-01 to 2012-12-31','2,168')],[158,260,85])
h('Three estimators')
p('<b>Hourly median:</b> predicts the training median for each clock hour. <b>Calendar ridge:</b> uses hour indicators, working-day-by-hour interactions, a linear time trend and annual sine/cosine features. <b>Weather + calendar ridge:</b> adds normalized temperature, humidity, wind speed, weather categories, hour-specific temperature/growth effects and selected weather/growth interactions.')
h('Preprocessing and learning')
p('Numeric feature means and population standard deviations are learned from training rows only. Constant columns use scale 1. The intercept stays uncentered and unpenalized. Ridge regression solves the penalized least-squares system with alpha = 4.0; this fixed penalty is recorded, not described as a tuned optimum. Predictions below zero are clipped to zero.')
p('The variant with the smallest validation MAE is selected. It is refitted using training plus validation rows through September 2012, then evaluated on the last quarter. The final model JSON carries feature names, offsets, scales and coefficients. The ML-ready development table uses training-only scaling and includes split labels and a separate target column.')
h('Leakage prevention')
p('Predictors exclude cnt, casual, registered and instant. Altering target-derived fields leaves the generated predictors unchanged, which is checked automatically. Chronological splits prevent future rows from entering earlier fitting periods. The test period does not choose the variant.')
h('Experiment tracking')
p('Each experiment records variant, fixed penalty, split sizes, fitting boundary, MAE, RMSE, R-squared, source checksum and code hash. results/experiments.csv is the latest summary; results/runs/ retains snapshots. Identical code/data reruns reuse the same snapshot. This is lightweight file-based tracking, not a claim that an MLflow service is running.')

page('06 / Measured model results')
table(['Stage','Estimator','MAE','RMSE','R-squared'],[(r.stage.title(),r.variant,f'{r.mae:.2f}',f'{r.rmse:.2f}',f'{r.r2:.3f}') for r in runs.itertuples()],[72,185,76,76,94])
p('MAE measures the average absolute error in rentals per hour. RMSE gives larger misses more weight. R-squared compares squared error with variation around the evaluation-period mean; it is not a classification accuracy percentage.')
selected=runs[(runs.stage=='test') & (runs.variant=='Weather + calendar')].iloc[0]
base=runs[(runs.stage=='test') & (runs.variant=='Hourly median')].iloc[0]
p(f'The weather-and-calendar model reduces test MAE by <b>{100*(1-selected.mae/base.mae):.1f}%</b> relative to the hourly-median benchmark. Its test MAE is {selected.mae:.2f}, RMSE {selected.rmse:.2f} and R-squared {selected.r2:.3f}. This supports a useful historical association while leaving substantial errors.')
h('Error varies within the holdout')
table(['Month','Hours','Actual mean','Predicted mean','MAE','RMSE'],[(r.month,r.hours,f'{r.actual_mean:.1f}',f'{r.predicted_mean:.1f}',f'{r.mae:.1f}',f'{r.rmse:.1f}') for r in monthly.itertuples()],[83,52,93,105,85,85])
r=errors.iloc[0]
p(f'The largest absolute miss is {r.timestamp}: observed {r.cnt:.0f}, predicted {r.prediction:.0f}, absolute error {r.absolute_error:.0f} rentals. The Christmas Eve morning example exposes an important weakness: a generic working-day flag misses holiday-adjacent changes to commuting.')
h('Limits of the evidence')
p('There is one final-quarter holdout from one network. No repeated random split or confidence interval is presented as a guarantee of future performance. The fixed feature choices should be evaluated again on new data before deployment. Weather inputs are observations; prospective forecasting requires forecast-weather evaluation and monitoring.')

page('07 / Verification and reproducibility')
log=(OUT/'test_results.txt').read_text();assert 'Ran 13 tests' in log and 'OK' in log
p('<b>13 automated tests passed</b> on the reviewed project. The raw checksum, count totals, cleaning edge cases, schema failures, duplicate-hour handling, temporal splits, train-only scaling, leakage invariance, model reload consistency and prediction-input validation were checked.')
table(['Area','Evidence'],[('Data quality','Synthetic invalid dates, humidity, target totals and duplicate timestamps are rejected or quarantined.'),('Temporal evaluation','Training precedes validation; validation precedes test. Exported features are finite.'),('Model export','Predictions loaded from model.json match the saved holdout output.'),('Input robustness','Missing values, infinities, fractional hours, invalid categories and impossible weekend flags are rejected.'),('UI review','Year/weather selection, warning, monthly table, reset and CSV export checked in Brave.')],[124,379])
h('Rebuild the project')
story.append(Preformatted('python3 -m venv .venv\nsource .venv/bin/activate\npython -m pip install -r requirements.txt\npython src/run.py\npython -m unittest discover -s tests -v\npython src/predict.py data/example_hours.csv\npython -m pip install -r requirements-report.txt\npython src/build_report.py',styles['CodeX']))
p('Windows activation: .venv\\Scripts\\activate. Open Dashboard.html directly after the run. Explore.ipynb provides an analysis walkthrough; use a Jupyter environment with the project requirements installed.')
h('Reproduction boundaries')
p('The original CSV and its checksum are bundled, so analysis can run offline. Package versions affect floating-point results slightly; requirements-tested.txt records the versions used in review. Browser evidence is an observed desktop check; a dedicated mobile-device review was not performed during this revision. Report screenshots are stored in docs/.')

page('08 / Conclusions and requirement coverage')
p('The workflow produces traceable data, accessible visual evidence and a reloadable model. Workday evening and day-off midday peaks differ, and a weather/calendar model improves historical test MAE over a simple hourly benchmark. These findings support system-level planning discussions, not station-level bike allocation or causal weather conclusions.')
h('Next steps')
p('Add station-level availability and trip endpoints, test holiday-adjacent indicators, collect newer periods, compare additional models with rolling time validation, and evaluate forecast weather. Preserve the existing holdout evidence instead of repeatedly tuning to it.')
table(['Capstone requirement','Delivered evidence'],[('Acquisition, cleaning, validation','src/data.py; raw CSV; quality audit; rejected-row file'),('EDA and visualization','Statistics, correlations, profiles; interactive Dashboard.html'),('Feature engineering / reusable pipeline','src/model.py and run.py; ML-ready export'),('Experiment tracking / exported model','results/experiments.csv; results/runs/; model.json'),('Testing and implementation evidence','13-test log; notebook; dashboard screenshot; example predictions'),('Document and organized project','This report; README; source/data/results/tests/docs folders'),('GitHub/project link','https://github.com/vivan-rajput/veloscope-data-visualization-capstone')],[190,313])
h('Project repository')
p('<link href="https://github.com/vivan-rajput/veloscope-data-visualization-capstone" color="#237c70">https://github.com/vivan-rajput/veloscope-data-visualization-capstone</link>','SmallX')
h('References')
p('1. Fanaee-T, H. (2013). <i>Bike Sharing</i> [Dataset]. UCI Machine Learning Repository. <link href="https://doi.org/10.24432/C5W894" color="#237c70">doi:10.24432/C5W894</link>. CC BY 4.0. Publisher dictionary included as data/UCI-Readme.txt.','SmallX')
p('2. K.R. Mangalam University, Zosima AML001 lab portal: capstone description and submission instructions reviewed for this project. Requires a GitHub/project link and a PDF document with design, implementation, evidence, testing and conclusions.','SmallX')
p('3. Project evidence: results/quality.json, experiments.csv, test_predictions.csv, monthly_test_errors.csv, largest_errors.csv and test_results.txt. All numerical results in this report are derived from the bundled source snapshot or current pipeline outputs.','SmallX')
SimpleDocTemplate(str(ROOT/'Capstone-Report.pdf'),pagesize=(595,842),rightMargin=44,leftMargin=44,topMargin=48,bottomMargin=60,title='VeloScope - Data Visualization Capstone',author='Vivan Rajput').build(story,onFirstPage=footer,onLaterPages=footer)
print('Built Capstone-Report.pdf')
