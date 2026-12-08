from artifact_tool import Workbook, SpreadsheetFile
from pathlib import Path
p=Path(__file__).parent
w=Workbook.create();s=w.worksheets.add('Projects');i=w.worksheets.add('Instructions')
s.get_range('A1:C1').values=[['project_id','status','weight']]
s.get_range('A1:C1').format={'fill':'#165D69','font':{'bold':True,'color':'#FFFFFF'},'row_height':26}
s.get_range('A:A').format.column_width=28;s.get_range('B:B').format.column_width=24;s.get_range('C:C').format.column_width=19
s.get_range('A2:A2001').set_number_format('@');s.get_range('C2:C2001').set_number_format('0.######')
s.get_range('B2:B2001').data_validation={'rule':{'type':'list','values':['success','not_success','unresolved']}}
s.freeze_panes.freeze_rows(1)
i.get_range('A1:B9').values=[['Project evidence template','قالب أدلة المشروعات'],['One row per original project, including absent projects.','صف لكل مشروع أصلي، بما فيه المشروعات المفقودة.'],['project_id: unique text ID (keep leading zeros).','معرّف نصي فريد مع الاحتفاظ بالأصفار الأولى.'],['status: success = admitted evidence supports event.','success = دليل مقبول يثبت الحدث.'],['not_success = admitted evidence supports non-success.','not_success = دليل مقبول يثبت عدم النجاح.'],['unresolved = missing, forecast-only or noncomparable evidence.','unresolved = أدلة مفقودة أو توقعية أو غير قابلة للمقارنة.'],['weight: optional documented fixed nonnegative weight.','وزن ثابت موثق وغير سالب، اختياري.'],['Paste values only into Projects. Do not add formulas or merge cells.','الصق القيم فقط في Projects. لا تضف معادلات أو خلايا مدمجة.'],['Use this template in VAPHA; do not treat it as an automatic raw-data classifier.','استخدم القالب في VAPHA؛ لا يصنف البيانات الخام تلقائيًا.']]
i.get_range('A1:B1').format={'fill':'#165D69','font':{'bold':True,'color':'#FFFFFF'},'row_height':28};i.get_range('A:A').format.column_width=68;i.get_range('B:B').format.column_width=68;i.get_range('A2:B9').format.wrap_text=True;i.get_range('A2:B9').format.row_height=44
print(w.inspect({'kind':'region','sheet_id':'Projects','range':'A1:C3','include':'values'}).ndjson)
SpreadsheetFile.export_xlsx(w).save(str(p/'project-evidence-template.xlsx'))
s.get_range('A2:C5').values=[['001','success',4.5],['002','not_success',3.5],['A, B',None,1.6],['U2','unresolved',0.4]]
SpreadsheetFile.export_xlsx(w).save(str(p/'test_real_excel.xlsx'))
