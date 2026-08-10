from pathlib import Path

from docx import Document
from docx.enum.section import WD_SECTION
from docx.enum.table import WD_CELL_VERTICAL_ALIGNMENT, WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Inches, Pt, RGBColor

ROOT = Path(__file__).resolve().parent
OUT = ROOT / "代码项目优化报告.docx"
BLUE = "2E74B5"
DARK = "1F4D78"
LIGHT = "F2F4F7"
MUTED = "666666"


def set_font(run, size=11, bold=False, color="000000", name="Microsoft YaHei"):
    run.font.name = name
    run._element.get_or_add_rPr().rFonts.set(qn("w:eastAsia"), name)
    run.font.size = Pt(size)
    run.bold = bold
    run.font.color.rgb = RGBColor.from_string(color)


def shade(cell, fill):
    tc_pr = cell._tc.get_or_add_tcPr()
    shd = OxmlElement("w:shd")
    shd.set(qn("w:fill"), fill)
    tc_pr.append(shd)


def margins(cell, top=80, start=120, bottom=80, end=120):
    tc_pr = cell._tc.get_or_add_tcPr()
    tc_mar = tc_pr.first_child_found_in("w:tcMar")
    if tc_mar is None:
        tc_mar = OxmlElement("w:tcMar")
        tc_pr.append(tc_mar)
    for side, value in (("top", top), ("start", start), ("bottom", bottom), ("end", end)):
        node = OxmlElement(f"w:{side}")
        node.set(qn("w:w"), str(value))
        node.set(qn("w:type"), "dxa")
        tc_mar.append(node)


def set_table_geometry(table, widths):
    table.autofit = False
    table.alignment = WD_TABLE_ALIGNMENT.LEFT
    tbl_pr = table._tbl.tblPr
    tbl_w = tbl_pr.first_child_found_in("w:tblW")
    tbl_w.set(qn("w:w"), str(sum(widths)))
    tbl_w.set(qn("w:type"), "dxa")
    tbl_ind = OxmlElement("w:tblInd")
    tbl_ind.set(qn("w:w"), "120")
    tbl_ind.set(qn("w:type"), "dxa")
    tbl_pr.append(tbl_ind)
    grid = table._tbl.tblGrid
    for child in list(grid):
        grid.remove(child)
    for width in widths:
        col = OxmlElement("w:gridCol")
        col.set(qn("w:w"), str(width))
        grid.append(col)
    for row in table.rows:
        for idx, cell in enumerate(row.cells):
            tc_w = cell._tc.get_or_add_tcPr().first_child_found_in("w:tcW")
            tc_w.set(qn("w:w"), str(widths[idx]))
            tc_w.set(qn("w:type"), "dxa")
            margins(cell)
            cell.vertical_alignment = WD_CELL_VERTICAL_ALIGNMENT.CENTER


def add_table(doc, headers, rows, widths):
    table = doc.add_table(rows=1, cols=len(headers))
    table.style = "Table Grid"
    for i, text in enumerate(headers):
        shade(table.rows[0].cells[i], LIGHT)
        p = table.rows[0].cells[i].paragraphs[0]
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        set_font(p.add_run(text), 9.5, True, DARK)
    for row in rows:
        cells = table.add_row().cells
        for i, value in enumerate(row):
            p = cells[i].paragraphs[0]
            p.alignment = WD_ALIGN_PARAGRAPH.CENTER if i == 0 or len(str(value)) < 22 else WD_ALIGN_PARAGRAPH.LEFT
            set_font(p.add_run(str(value)), 9.2)
    set_table_geometry(table, widths)
    doc.add_paragraph().paragraph_format.space_after = Pt(2)
    return table


def add_bullet(doc, text):
    p = doc.add_paragraph(style="List Bullet")
    p.paragraph_format.left_indent = Inches(0.5)
    p.paragraph_format.first_line_indent = Inches(-0.25)
    p.paragraph_format.space_after = Pt(5)
    p.paragraph_format.line_spacing = 1.1
    set_font(p.add_run(text))


doc = Document()
section = doc.sections[0]
section.page_width, section.page_height = Inches(8.5), Inches(11)
section.top_margin = section.bottom_margin = Inches(1)
section.left_margin = section.right_margin = Inches(1)
section.header_distance = section.footer_distance = Inches(0.492)

styles = doc.styles
normal = styles["Normal"]
normal.font.name = "Microsoft YaHei"
normal._element.rPr.rFonts.set(qn("w:eastAsia"), "Microsoft YaHei")
normal.font.size = Pt(11)
normal.paragraph_format.space_after = Pt(6)
normal.paragraph_format.line_spacing = 1.1
for style_name, size, color, before, after in (
    ("Heading 1", 16, BLUE, 16, 8),
    ("Heading 2", 13, BLUE, 12, 6),
    ("Heading 3", 12, DARK, 8, 4),
):
    style = styles[style_name]
    style.font.name = "Microsoft YaHei"
    style._element.rPr.rFonts.set(qn("w:eastAsia"), "Microsoft YaHei")
    style.font.size = Pt(size)
    style.font.bold = True
    style.font.color.rgb = RGBColor.from_string(color)
    style.paragraph_format.space_before = Pt(before)
    style.paragraph_format.space_after = Pt(after)

header = section.header.paragraphs[0]
header.alignment = WD_ALIGN_PARAGRAPH.RIGHT
set_font(header.add_run("EV Charging Demand Forecasting | Technical Report"), 8.5, color=MUTED)
footer = section.footer.paragraphs[0]
footer.alignment = WD_ALIGN_PARAGRAPH.RIGHT
set_font(footer.add_run("项目优化报告  |  "), 8.5, color=MUTED)
field = OxmlElement("w:fldSimple")
field.set(qn("w:instr"), "PAGE")
footer._p.append(field)

doc.add_paragraph().paragraph_format.space_after = Pt(72)
p = doc.add_paragraph()
p.alignment = WD_ALIGN_PARAGRAPH.CENTER
set_font(p.add_run("代码项目优化报告"), 28, True, DARK)
p.paragraph_format.space_after = Pt(10)
p = doc.add_paragraph()
p.alignment = WD_ALIGN_PARAGRAPH.CENTER
set_font(p.add_run("EV 充电需求预测项目 · Baseline / GRU / LSTM"), 14, color=BLUE)
p.paragraph_format.space_after = Pt(30)
p = doc.add_paragraph()
p.alignment = WD_ALIGN_PARAGRAPH.CENTER
set_font(p.add_run("版本：1.0\n日期：2026 年 8 月 5 日\n项目目录：Group7project"), 10.5, color=MUTED)

doc.add_page_break()
doc.add_heading("1. 执行摘要", level=1)
p = doc.add_paragraph()
set_font(p.add_run("本轮优化已将原本依赖本机路径、输出分散且难以复现的实验代码，整理为具备统一路径、参数化运行、数据校验和集中输出能力的项目。"))
p = doc.add_paragraph()
set_font(p.add_run("关键结论："), bold=True, color=DARK)
set_font(p.add_run(" baseline 已完成端到端运行验证；GRU 已完成代码结构、语法与命令行入口验证。模型比较结果显示，在当前 22 个月时间顺序验证集上，持久性基线优于线性回归，因此后续深度学习模型至少应稳定超过持久性基线才具备实际价值。"))

doc.add_heading("2. 优化范围与目标", level=1)
add_bullet(doc, "消除硬编码绝对路径，使脚本可在不同计算机和工作目录中运行。")
add_bullet(doc, "修复验证数据参与缩放器拟合所导致的数据泄漏风险。")
add_bullet(doc, "统一输入校验、命令行参数、输出目录和结果命名。")
add_bullet(doc, "建立可复现的训练配置，并为深度学习训练加入提前停止机制。")
add_bullet(doc, "补充依赖说明、运行文档和版本控制忽略规则。")

doc.add_heading("3. 优化前问题诊断", level=1)
add_table(doc, ["类别", "原有问题", "潜在影响"], [
    ("可移植性", "GRU 读取 D 盘绝对路径", "换设备或目录后直接失败"),
    ("正确性", "缩放器在完整数据上拟合", "验证集信息泄漏，指标偏乐观"),
    ("可执行性", "baseline 缺少主执行入口", "运行脚本不会产生完整评估结果"),
    ("可维护性", "参数、路径与输出名散落", "调整实验时容易引入不一致"),
    ("可复现性", "缺少随机种子和依赖清单", "重复训练结果和环境难以复现"),
    ("实验管理", "notebook 存在重复单元及失效文件名", "执行顺序依赖强，难以作为正式流水线"),
], [1500, 3900, 3960])

doc.add_page_break()
doc.add_heading("4. 已实施的代码优化", level=1)
doc.add_heading("4.1 项目结构与运行方式", level=2)
add_table(doc, ["文件/目录", "作用"], [
    ("README.md", "项目结构、环境安装、运行命令与建模注意事项"),
    ("requirements.txt", "明确 pandas、NumPy、scikit-learn、matplotlib 与 TensorFlow 依赖范围"),
    (".gitignore", "忽略虚拟环境、缓存及运行产物"),
    ("outputs/baseline", "集中保存 baseline 指标、预测结果和图表"),
    ("outputs/gru", "集中保存 GRU 验证预测、未来预测和图表"),
], [2400, 6960])

doc.add_heading("4.2 Baseline 流程", level=2)
add_bullet(doc, "增加 argparse 命令行接口，可配置数据文件、输出位置、测试集长度和预测期数。")
add_bullet(doc, "采用最后 22 个月作为时间顺序验证集，避免随机切分破坏时间关系。")
add_bullet(doc, "同时输出 metrics.csv、validation_predictions.csv、future_predictions.csv 和验证图。")
add_bullet(doc, "对日期、目标列和测试集长度执行显式校验，异常信息更清晰。")

doc.add_heading("4.3 GRU 流程", level=2)
add_bullet(doc, "使用项目相对路径，删除对特定磁盘和文件位置的依赖。")
add_bullet(doc, "仅使用训练阶段数据拟合 MinMaxScaler，消除验证泄漏。")
add_bullet(doc, "加入随机种子、验证集监控和 EarlyStopping，减少训练波动与无效迭代。")
add_bullet(doc, "使用无界面绘图后端并自动关闭图形，支持服务器和批处理环境。")
add_bullet(doc, "未来递归预测中明确记录协变量保持最新观测值的假设。")

doc.add_page_break()
doc.add_heading("5. 验证方法", level=1)
add_table(doc, ["检查项", "结果", "说明"], [
    ("Python 语法编译", "通过", "baseline 与 GRU 均通过 py_compile"),
    ("Baseline 端到端执行", "通过", "成功生成指标、预测 CSV 和 PNG 图表"),
    ("GRU 参数入口", "通过", "--help 正常显示全部配置项"),
    ("GRU 完整训练", "待运行", "需要安装 TensorFlow 并执行实际训练"),
], [2500, 1500, 5360])

doc.add_heading("6. Baseline 产出结果", level=1)
add_table(doc, ["模型", "RMSE", "MAE"], [
    ("Persistence", "47,824,357.34", "42,592,824.55"),
    ("Linear Regression", "54,143,065.47", "52,221,685.46"),
], [3120, 3120, 3120])
p = doc.add_paragraph()
set_font(p.add_run("结果解读："), bold=True, color=DARK)
set_font(p.add_run(" Persistence 的 RMSE 比线性回归低约 11.7%，MAE 低约 18.4%。这说明当前序列可能包含较强的近期水平延续性，而简单全局线性趋势不足以刻画后段变化。此结果不是最终模型优劣结论，但建立了深度学习模型必须超过的最低基准。"))

chart = ROOT / "outputs" / "baseline" / "validation_plot.png"
if chart.exists():
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.add_run().add_picture(str(chart), width=Inches(6.1))
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    set_font(p.add_run("图 1  Baseline 在最后 22 个月验证集上的预测表现"), 9, color=MUTED)

doc.add_page_break()
doc.add_heading("7. 限制与风险", level=1)
add_bullet(doc, "当前数据只有 106 条月度记录，深度模型参数量相对样本数偏大，存在过拟合风险。")
add_bullet(doc, "未来 EV_count 与 residential_load 未知；目前递归预测采用固定协变量假设，长期预测解释应保持谨慎。")
add_bullet(doc, "LSTM notebook 仍作为历史实验记录保留，包含重复单元和旧文件名，不建议直接作为生产入口。")
add_bullet(doc, "GRU 与 LSTM 的最终比较必须在相同验证区间、相同指标与相同数据预处理条件下完成。")

doc.add_heading("8. 后续优化建议", level=1)
add_table(doc, ["优先级", "建议", "预期收益"], [
    ("P0", "安装锁定依赖并实际运行 GRU，保存训练日志和指标", "完成结果闭环，确认是否优于基线"),
    ("P0", "将 LSTM notebook 整理为可重复运行的脚本", "消除单元顺序依赖，支持公平比较"),
    ("P1", "使用滚动窗口或扩展窗口时间序列交叉验证", "降低单次切分带来的偶然性"),
    ("P1", "为未来协变量建立独立预测或情景输入", "提升长期预测的可信度"),
    ("P2", "增加 MAPE/SMAPE、残差图和朴素季节基线", "形成更完整的误差诊断体系"),
    ("P2", "增加自动化测试与统一模型比较入口", "降低后续修改造成回归问题的风险"),
], [1100, 5200, 3060])

doc.add_heading("9. 验收结论", level=1)
p = doc.add_paragraph()
set_font(p.add_run("本轮代码优化达到“可理解、可配置、可执行、可验证”的阶段目标。"), bold=True, color=DARK)
set_font(p.add_run(" baseline 已验证完成并形成标准化产物；GRU 已消除主要路径和数据泄漏问题，可在 TensorFlow 环境准备完成后直接训练。建议下一阶段优先完成 GRU/LSTM 的统一实测与滚动验证，再据此确定最终模型。"))

doc.core_properties.title = "代码项目优化报告"
doc.core_properties.subject = "EV 充电需求预测项目代码优化与验证结果"
doc.core_properties.author = "Group 7"
doc.save(OUT)
print(OUT)
