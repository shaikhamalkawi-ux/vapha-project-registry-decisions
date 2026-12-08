from pathlib import Path
from artifact_tool import Workbook, SpreadsheetFile
import json
p=Path(__file__).parent;data=json.loads((p/'scenario_data.json').read_text());rows=data['doe']['FY2025_Q4'];labels={'P':'success','N':'not_success','U':'unresolved'}
w=Workbook.create();s=w.worksheets.add('Projects');i=w.worksheets.add('Instructions')
s.get_range('A1:C1').values=[['project_id','status','weight']];s.get_range('A2:A14').set_number_format('@');s.get_range('A2:C14').values=[[r['id'],labels[r['label']],1] for r in rows];s.get_range('A1:C1').format={'fill':'#165D69','font':{'bold':True,'color':'#FFFFFF'},'row_height':26};s.get_range('A:A').format.column_width=20;s.get_range('B:B').format.column_width=24;s.get_range('C:C').format.column_width=12;s.get_range('B2:B14').data_validation={'rule':{'type':'list','values':['success','not_success','unresolved']}};s.freeze_panes.freeze_rows(1)
i.get_range('A1:B7').values=[['DOE real worked example','مثال حكومي حقيقي'],['Fixed FY2025 Q1 roster, observed in FY2025 Q4','المجموعة الأصلية للربع الأول، قراءة الربع الرابع'],['Target 90% by project count','الهدف 90% بحسب العدد'],['Metric 1: original scope and cost within 110% of CD-2, unqualified statements only','تعريف النجاح: النطاق الأصلي والتكلفة ضمن 110% من CD-2 بإفادة غير توقعية'],['11 success, 1 not_success, 1 unresolved. Bounds 84.62–92.31%.','11 نجاح، 1 عدم نجاح، 1 غير محسوم. المجال 84.62–92.31%'],['ID 1191 is absent, not a failure. Retain the row.','المشروع 1191 غائب، وليس فاشلًا. احتفظ بالصف.'],['Source: DOE Project Management Performance Metrics, FY2025 Q4, p. 2. Pinned R56 archive.','المصدر: تقارير أداء إدارة المشروعات DOE، الربع الرابع 2025، ص 2.']]
i.get_range('A1:B1').format={'fill':'#165D69','font':{'bold':True,'color':'#FFFFFF'},'row_height':26};i.get_range('A:B').format.column_width=55;i.get_range('A2:B7').format.wrap_text=True;i.get_range('A2:B7').format.row_height=56
print(w.inspect({'kind':'region','sheet_id':'Projects','range':'A1:C14','include':'values'}).ndjson)
w.render({'sheet_name':'Projects','range':'A1:C14','scale':1}).save(str(p/'xlsx_preview.png'))
SpreadsheetFile.export_xlsx(w).save(str(p/'DOE_Q4_example.xlsx'))
