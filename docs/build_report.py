# -*- coding: utf-8 -*-
"""把 实验34（Docker 三层架构 Web 应用）的内容写进教师模板。

用法：python build_report.py [--dry]
输出：覆盖 00-05-01-组号-计24X-学号-姓名-实验报告1v2026.docx（原模板先备份）
"""
import copy
import shutil
from pathlib import Path

import docx
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.opc.constants import RELATIONSHIP_TYPE as RT
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Cm, Pt, RGBColor

ROOT = Path(r"D:\college\00study\大三上学期\数据库原理（双语）")
DOCX = ROOT / "00-05-01-组号-计24X-学号-姓名-实验报告1v2026.docx"
BACKUP = ROOT / "_模板备份_实验报告1.docx"
FIGS = Path(r"D:\college\00study\大三上学期\数据库原理（双语）\opengauss-course\docs")

BODY_PT = 12
TABLE_PT = 10
CODE_PT = 9


# ---------------------------------------------------------------- 排版工具
def set_font(run, size=BODY_PT, bold=False, mono=False, color=None):
    run.font.size = Pt(size)
    run.font.bold = bold
    run.font.name = "Consolas" if mono else "Times New Roman"
    rPr = run._element.get_or_add_rPr()
    rFonts = rPr.find(qn("w:rFonts"))
    if rFonts is None:
        rFonts = OxmlElement("w:rFonts")
        rPr.append(rFonts)
    rFonts.set(qn("w:ascii"), "Consolas" if mono else "Times New Roman")
    rFonts.set(qn("w:hAnsi"), "Consolas" if mono else "Times New Roman")
    rFonts.set(qn("w:eastAsia"), "宋体")
    if color:
        run.font.color.rgb = RGBColor.from_string(color)


def shade(paragraph, fill="F4F5F7"):
    pPr = paragraph._p.get_or_add_pPr()
    shd = OxmlElement("w:shd")
    shd.set(qn("w:val"), "clear")
    shd.set(qn("w:color"), "auto")
    shd.set(qn("w:fill"), fill)
    pPr.append(shd)


def shade_cell(cell, fill="DCE6F1"):
    tcPr = cell._tc.get_or_add_tcPr()
    shd = OxmlElement("w:shd")
    shd.set(qn("w:val"), "clear")
    shd.set(qn("w:color"), "auto")
    shd.set(qn("w:fill"), fill)
    tcPr.append(shd)


def table_borders(table, sz=4, color="000000"):
    """表格外框与内线统一为黑色细线（黑白配色）。"""
    tblPr = table._tbl.tblPr
    old = tblPr.find(qn("w:tblBorders"))
    if old is not None:
        tblPr.remove(old)
    borders = OxmlElement("w:tblBorders")
    for edge in ("top", "left", "bottom", "right", "insideH", "insideV"):
        el = OxmlElement(f"w:{edge}")
        el.set(qn("w:val"), "single")
        el.set(qn("w:sz"), str(sz))
        el.set(qn("w:space"), "0")
        el.set(qn("w:color"), color)
        borders.append(el)
    tblPr.insert_element_before(borders, "w:shd", "w:tblLayout", "w:tblCellMar",
                                "w:tblLook", "w:tblCaption", "w:tblDescription")


def cell_bottom_border(cell, sz=12, color="000000"):
    """给表头单元格加一条粗的下框线，代替底纹做视觉分隔。"""
    tcPr = cell._tc.get_or_add_tcPr()
    old = tcPr.find(qn("w:tcBorders"))
    if old is not None:
        tcPr.remove(old)
    borders = OxmlElement("w:tcBorders")
    bottom = OxmlElement("w:bottom")
    bottom.set(qn("w:val"), "single")
    bottom.set(qn("w:sz"), str(sz))
    bottom.set(qn("w:space"), "0")
    bottom.set(qn("w:color"), color)
    borders.append(bottom)
    tcPr.insert_element_before(borders, "w:shd", "w:noWrap", "w:tcMar",
                                "w:textDirection", "w:tcFitText", "w:vAlign", "w:hideMark")


def no_snap(paragraph):
    """关闭“对齐到文档网格”，否则行距会被网格撑大。"""
    pPr = paragraph._p.get_or_add_pPr()
    el = OxmlElement("w:snapToGrid")
    el.set(qn("w:val"), "0")
    pPr.insert_element_before(el, "w:spacing", "w:ind", "w:jc",
                              "w:textDirection", "w:textAlignment", "w:rPr", "w:sectPr")




def add_link_para(anchor, prefix, url, link_text, suffix):
    """正文段落 + 可点击的蓝色超链接。"""
    p = anchor.insert_paragraph_before()
    pf = p.paragraph_format
    pf.first_line_indent = Pt(BODY_PT * 2)
    pf.space_before = Pt(0)
    pf.space_after = Pt(3)
    pf.line_spacing = Pt(20)
    pf.alignment = WD_ALIGN_PARAGRAPH.LEFT
    no_snap(p)
    if prefix:
        set_font(p.add_run(prefix), BODY_PT)

    r_id = p.part.relate_to(url, RT.HYPERLINK, is_external=True)
    hl = OxmlElement("w:hyperlink")
    hl.set(qn("r:id"), r_id)
    run = OxmlElement("w:r")
    rPr = OxmlElement("w:rPr")
    rFonts = OxmlElement("w:rFonts")
    rFonts.set(qn("w:ascii"), "Times New Roman")
    rFonts.set(qn("w:hAnsi"), "Times New Roman")
    rFonts.set(qn("w:eastAsia"), "宋体")
    rPr.append(rFonts)
    color = OxmlElement("w:color")
    color.set(qn("w:val"), "1155CC")
    rPr.append(color)
    sz = OxmlElement("w:sz")
    sz.set(qn("w:val"), str(BODY_PT * 2))
    rPr.append(sz)
    u = OxmlElement("w:u")
    u.set(qn("w:val"), "single")
    rPr.append(u)
    run.append(rPr)
    t = OxmlElement("w:t")
    t.set("{http://www.w3.org/XML/1998/namespace}space", "preserve")
    t.text = link_text
    run.append(t)
    hl.append(run)
    p._p.append(hl)

    if suffix:
        set_font(p.add_run(suffix), BODY_PT)
    return p

# ---------------------------------------------------------------- 块渲染
def add_body(anchor, text, indent=True):
    p = anchor.insert_paragraph_before()
    pf = p.paragraph_format
    if indent:
        pf.first_line_indent = Pt(BODY_PT * 2)
    pf.space_before = Pt(0)
    pf.space_after = Pt(3)
    pf.line_spacing = Pt(20)
    pf.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
    no_snap(p)
    set_font(p.add_run(text), BODY_PT)
    return p


def add_bullet(anchor, text):
    p = anchor.insert_paragraph_before()
    pf = p.paragraph_format
    pf.left_indent = Cm(0.9)
    pf.space_before = Pt(0)
    pf.space_after = Pt(2)
    pf.line_spacing = Pt(20)
    pf.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
    no_snap(p)
    prefix = "" if text[:1] in "（(①②③④⑤⑥" else "\u2022 "
    set_font(p.add_run(prefix + text), BODY_PT)
    return p


def add_sub(anchor, text):
    p = anchor.insert_paragraph_before()
    pf = p.paragraph_format
    pf.space_before = Pt(10)
    pf.space_after = Pt(4)
    pf.line_spacing = Pt(18)
    pf.keep_with_next = True
    no_snap(p)
    set_font(p.add_run(text), BODY_PT, bold=True)
    return p


def add_note(anchor, text, color="595959"):
    p = anchor.insert_paragraph_before()
    pf = p.paragraph_format
    pf.space_before = Pt(0)
    pf.space_after = Pt(4)
    pf.line_spacing = Pt(16)
    no_snap(p)
    set_font(p.add_run(text), 10.5, color=color)
    return p


def add_code(anchor, text):
    p = anchor.insert_paragraph_before()
    pf = p.paragraph_format
    pf.left_indent = Cm(0.25)
    pf.space_before = Pt(4)
    pf.space_after = Pt(8)
    pf.line_spacing = Pt(11.5)
    pf.keep_together = True
    no_snap(p)
    shade(p)
    set_font(p.add_run(text.rstrip("\n")), CODE_PT, mono=True)
    return p


def add_image(anchor, filename, width_cm, caption):
    p = anchor.insert_paragraph_before()
    p.paragraph_format.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.space_before = Pt(6)
    p.paragraph_format.space_after = Pt(2)
    p.paragraph_format.keep_with_next = True   # 图片与图题不分页
    no_snap(p)
    p.add_run().add_picture(str(FIGS / filename), width=Cm(width_cm))
    cap = anchor.insert_paragraph_before()
    cap.paragraph_format.alignment = WD_ALIGN_PARAGRAPH.CENTER
    cap.paragraph_format.space_before = Pt(0)
    cap.paragraph_format.space_after = Pt(10)
    cap.paragraph_format.line_spacing = Pt(16)
    no_snap(cap)
    set_font(cap.add_run(caption), 10.5, bold=True)


def add_table(doc, anchor, headers, rows, widths, caption):
    cap = anchor.insert_paragraph_before()
    cap.paragraph_format.alignment = WD_ALIGN_PARAGRAPH.CENTER
    cap.paragraph_format.space_before = Pt(8)
    cap.paragraph_format.space_after = Pt(3)
    cap.paragraph_format.line_spacing = Pt(16)
    no_snap(cap)
    set_font(cap.add_run(caption), 10.5, bold=True)

    table = doc.add_table(rows=1, cols=len(headers))
    table.style = "Table Grid"
    table.alignment = WD_TABLE_ALIGNMENT.CENTER
    table.autofit = False

    # 把列宽按内容宽度等比缩放到正文宽度以内（正文可用宽度 14.65 cm）
    total = sum(widths)
    scale = 14.5 / total if total > 14.5 else 1.0
    widths = [w * scale for w in widths]

    def fill(cell, text, bold=False, center=False):
        para = cell.paragraphs[0]
        para.paragraph_format.space_before = Pt(1)
        para.paragraph_format.space_after = Pt(1)
        para.paragraph_format.line_spacing = Pt(13)
        para.alignment = (WD_ALIGN_PARAGRAPH.CENTER if center
                          else WD_ALIGN_PARAGRAPH.LEFT)
        no_snap(para)
        set_font(para.add_run(str(text)), TABLE_PT, bold=bold)

    hdr = table.rows[0]
    for i, h in enumerate(headers):
        fill(hdr.cells[i], h, bold=True, center=True)
    # 只有整列都是短内容（如编号、状态码、结论）时才居中，避免同一列忽左忽右
    col_center = [all(len(str(r[i]).strip()) <= 4 for r in rows)
                  for i in range(len(headers))]
    for row in rows:
        cells = table.add_row().cells
        for i, v in enumerate(row):
            fill(cells[i], v, center=col_center[i])

    for row in table.rows:
        for i, w in enumerate(widths):
            row.cells[i].width = Cm(w)
    for i, w in enumerate(widths):
        table.columns[i].width = Cm(w)

    # 黑白配色：黑色细线网格 + 表头粗下框线（不用彩色底纹）
    table_borders(table, sz=4)
    for cell in hdr.cells:
        cell_bottom_border(cell, sz=12)

    # 行内不跨页；首行为标题行，跨页时重复
    for idx, row in enumerate(table.rows):
        trPr = row._tr.get_or_add_trPr()
        trPr.append(OxmlElement("w:cantSplit"))
        if idx == 0:
            trPr.append(OxmlElement("w:tblHeader"))

    anchor._p.addprevious(table._tbl)

    tail = anchor.insert_paragraph_before()
    tail.paragraph_format.space_before = Pt(0)
    tail.paragraph_format.space_after = Pt(4)
    tail.paragraph_format.line_spacing = Pt(10)
    no_snap(tail)
    set_font(tail.add_run(""), 6)


# ---------------------------------------------------------------- 内容
P_ = lambda t: ("p", t)
B_ = lambda t: ("b", t)
H_ = lambda t: ("h", t)
C_ = lambda t: ("code", t)
N_ = lambda t: ("note", t)
L_ = lambda pre, url, txt, suf: ("link", pre, url, txt, suf)
IMG_ = lambda f, w, c: ("img", f, w, c)
T_ = lambda h, r, w, c: ("tbl", h, r, w, c)

S1 = [
    N_("（负责人：国林泉）"),
    P_("本项目为“基于 openGauss 的学生选课系统”，是《数据库系统原理》课程 Task 5 与实验 34 的小组作业。"
       "系统以浏览器为入口，业务层通过 psycopg2 访问国产数据库 openGauss，完成学生、课程、选课三类核心数据的"
       "维护、选课事务处理与统计分析；整个系统由 Docker Compose 编排为三个容器，一条命令即可完成部署。"),

    P_("项目围绕课程要求的三条主线展开：数据库设计（关系模式、完整性约束、索引）、数据库部署（openGauss 容器化、"
       "数据卷持久化、健康检查）、数据库访问（连接池、事务与并发控制）。三条主线分别落在第 4 章的数据层设计、容器化与部署设计、业务逻辑层设计三部分。"),
    P_("系统采用三层架构：表示层由 Nginx 承载静态页面，并把 /api 开头的请求反向代理到业务层；业务逻辑层由 FastAPI "
       "实现 REST 接口，负责参数校验、事务边界与规则判定；数据层由 openGauss 承载表结构、完整性约束与聚合计算。"
       "三层分别运行在独立容器中，通过两个自定义 Docker 网络连接，整体结构与部署拓扑如图 1 所示。"),
    IMG_("fig1_architecture.png", 14.4, "图 1 系统三层架构与部署拓扑"),
    P_("各层使用的技术及版本见表 1，版本号均为本项目实际运行版本。"),
    T_(["层次", "容器", "技术选型", "版本"],
       [["表示层", "web", "Nginx + HTML/CSS/原生 JavaScript", "1.27 / ES2020"],
        ["业务层", "app", "Python + FastAPI + uvicorn + psycopg2", "3.12 / 0.115 / 0.34 / 2.9.13"],
        ["数据层", "db", "openGauss（enmotech 官方镜像）", "5.0.1"],
        ["编排", "—", "Docker Engine + Docker Compose", "29.4.3 / v2"]],
       [2.0, 2.0, 6.6, 4.0], "表 1 技术栈与版本"),
    P_("项目规模：3 个容器、2 个自定义 bridge 网络、1 个命名数据卷、3 张数据表、13 个 REST 接口、"
       "1 套 27 项自动化冒烟测试，业务层与数据层代码合计约 1200 行。"),
    P_("小组分工见表 2。项目总体部分（项目概述、需求分析、总体设计、项目测试、项目部署）由全组共同完成；"
       "详细设计与项目实现按模块分工，各人只写自己负责的部分，避免组内内容重复。"),
    T_(["姓名", "学号", "负责模块", "主要工作（对应章节）", "占比"],
       [["国林泉", "", "数据层 + 容器化（组长）",
         "表结构、约束与索引设计；openGauss 容器、数据卷与健康检查；compose 编排与部署；第 4.1、4.3、5.1、5.3、5.5 节、第 7 章", "40%"],
        ["李欣瑶", "", "业务逻辑层 + 测试",
         "接口设计、选课事务与并发控制、统一错误模型；27 项冒烟测试与并发测试；第 4.2、5.2 节、第 6 章", "35%"],
        ["孙东民", "", "表示层 + 文档",
         "Nginx 反向代理与前端页面、交互；图表制作与报告排版；第 4.4、5.4 节与全文图表", "25%"]],
       [1.9, 1.6, 3.3, 6.3, 1.3], "表 2 小组分工与工作量"),
    N_("注：表 2 中学号列请按小组实际情况填写；若分工与表中不同，请相应调整各节负责人说明。"),
    L_("项目源码已托管在 GitHub 公开仓库：", "https://github.com/Oscoosky/opengauss-course-docker", "https://github.com/Oscoosky/opengauss-course-docker",
       "，仓库内含 Dockerfile、compose.yaml、前后端源码、冒烟测试与离线打包脚本，可直接克隆后重建整套环境。"),
]

S2 = [
    N_("（负责人：李欣瑶）"),
    H_("2.1 用户角色与典型用例"),
    P_("系统面向三类使用者。本期以教学演示为目标，未实现身份认证，角色通过使用场景区分，见表 3。"),
    T_(["角色", "典型用例", "说明"],
       [["学生", "查看课程、选课、退课、查看成绩单", "关注自己的选课结果与成绩"],
        ["教师", "查看选课名单、录入成绩、查看课程统计", "以课程为单位操作"],
        ["管理员", "维护学生与课程基础数据", "通过接口或页面完成，本期未单独设角色"]],
       [2.4, 7.2, 5.0], "表 3 用户角色与用例"),
    H_("2.2 功能需求"),
    P_("按业务对象归纳为五组功能需求："),
    B_("FR1 学生管理：新增、查询、删除学生；学号为 6~20 位数字且全局唯一。"),
    B_("FR2 课程管理：新增、查询、删除课程；课程号形如 C01（1~6 位大写字母加 2~4 位数字），容量 1~500，学分 0~10。"),
    B_("FR3 选课管理：学生选课、退课；同一学生同一课程不可重复选择；选课人数不得超过课程容量。"),
    B_("FR4 成绩管理：为选课记录录入或清空成绩，取值范围 0~100。"),
    B_("FR5 查询与统计：按课程统计已选人数、满员率、平均分、最低分、最高分与及格人数；按学生生成成绩单与加权平均分。"),
    H_("2.3 非功能需求"),
    P_("非功能需求是本项目区别于普通 CRUD 练习的重点，见表 4，均作为验收标准。"),
    T_(["编号", "需求", "验收标准"],
       [["NFR1", "国产数据库", "数据层必须为 openGauss / KingbaseES / OceanBase 之一，本项目选 openGauss"],
        ["NFR2", "一键部署", "docker compose up -d 即可从零拉起整套系统，无需手工建库"],
        ["NFR3", "启动顺序", "数据库未就绪时业务层不启动；业务层不健康时表示层不启动"],
        ["NFR4", "数据持久化", "容器重建、compose down 不丢数据"],
        ["NFR5", "网络隔离", "表示层不能直连数据库，也无法解析数据库主机名"],
        ["NFR6", "最小权限", "业务层与表示层容器均以非 root 用户运行"],
        ["NFR7", "可重复初始化", "重复部署不产生重复的种子数据"],
        ["NFR8", "可测试", "提供自动化冒烟测试，覆盖正常与异常路径"]],
       [1.8, 3.4, 9.4], "表 4 非功能需求与验收标准"),
    H_("2.4 数据需求与完整性约束"),
    P_("系统需保存学生、课程、选课三类数据。学生与课程之间是多对多关系，选课是该联系的具体化，并携带“成绩”"
       "与“选课时间”两个联系属性。数据完整性采用“数据库约束 + 业务校验”双层实现，分工见表 5。"),
    P_("总原则是：能用数据库约束表达的规则一定写进数据库；数据库不便表达的跨行规则（如容量）由业务层用事务保证。"
       "这样即使出现新的写入入口，也不会破坏数据一致性。"),
    T_(["业务规则", "数据库层实现", "业务层实现", "为什么这样分工"],
       [["学号唯一", "UNIQUE(student_no)", "插入前格式校验，捕获唯一冲突转 409", "唯一性是数据本身的属性，交给数据库最可靠"],
        ["同一课程不可重复选", "UNIQUE(student_id, course_id)", "事务内先查重，捕获唯一冲突转 409", "双保险：并发下唯一约束是最后防线"],
        ["选课人数不超容量", "无法用单表约束表达", "事务内 SELECT ... FOR UPDATE 后统计", "跨行聚合规则，必须由事务保证"],
        ["成绩 0~100", "CHECK(score BETWEEN 0 AND 100)", "pydantic Field(ge=0, le=100)", "接口层早失败，数据库兜底"],
        ["删除学生/课程清理选课", "ON DELETE CASCADE", "无需处理", "级联是参照完整性的自然结果"]],
       [3.4, 4.2, 4.2, 3.2], "表 5 业务规则在两层中的分工"),
    H_("2.5 约束与假设"),
    B_("数据规模为教学级别（学生、课程均在千级以内），单机单实例部署即可满足性能要求。"),
    B_("openGauss 5.0.1 兼容 PostgreSQL 通信协议，业务层可直接使用 psycopg2 驱动，无需引入专用 JDBC 中间件。"),
    B_("本期不实现登录与权限控制，接口默认对局域网开放，安全性依赖部署边界，相关改进列入第 8 章。"),
]

S3 = [
    N_("（负责人：孙东民）"),
    H_("3.1 分层结构与调用路径"),
    P_("三层之间的调用严格单向：浏览器只与 Nginx 通信；Nginx 只把 /api 前缀的请求转发给业务层；业务层是唯一能访问"
       "数据库的进程（见图 1）。这种“只允许一个进程碰数据库”的约束由网络配置强制，而不是靠编码约定。"),
    P_("以一次选课请求为例，完整路径为：浏览器发出 POST /api/enrollments；Nginx 依据 location 规则把请求代理到 "
       "http://app:8000；FastAPI 先用 pydantic 校验请求体；service 层开启事务、锁定课程行、校验重复与容量后插入记录；"
       "repository 层执行 SQL；事务提交后把 JSON 结果沿原路返回。整条链路上，表示层只做转发，数据层只做存储，"
       "业务规则集中在业务层。"),
    T_(["层次", "输入", "输出", "职责", "禁止事项"],
       [["表示层", "HTTP 请求", "静态文件 / 代理响应", "页面渲染、静态缓存、反向代理", "拼接 SQL、判断业务规则"],
        ["业务层", "JSON 请求体", "JSON 响应 + 状态码", "参数校验、事务、规则判定、错误映射", "返回 HTML、直接暴露端口"],
        ["数据层", "SQL 语句", "结果集", "存储、约束、聚合", "业务判断、拼接动态逻辑"]],
       [2.0, 3.2, 3.6, 2.9, 2.9], "表 6 三层职责与禁止事项"),
    H_("3.2 部署单元与网络划分"),
    P_("三个服务分别构建为独立容器，端口、网络与数据卷的分配见表 7。数据库容器不加入 frontend 网络，"
       "因此在 web 容器内无法解析 db 主机名，表示层无法绕过业务层直连数据库。"),
    T_(["服务", "镜像", "宿主机端口", "容器端口", "所在网络", "数据卷"],
       [["web", "nginxinc/nginx-unprivileged:1.27-alpine", "8080", "8080", "frontend", "—"],
        ["app", "本地构建（python:3.12-slim）", "不发布", "8000", "frontend + backend", "—"],
        ["db", "enmotech/opengauss:5.0.1", "15432（仅调试）", "5432", "backend", "opengauss_course_data"]],
       [1.6, 5.4, 2.8, 2.2, 3.0, 3.6], "表 7 部署单元、端口与网络"),
    H_("3.3 技术选型"),
    P_("选型以“贴合课程要求、便于在本机复现、依赖尽量少”为原则，见表 8。"),
    T_(["组件", "最终选型", "备选方案", "选择理由"],
       [["数据库", "openGauss 5.0.1", "KingbaseES、OceanBase", "课程要求国产数据库；兼容 PostgreSQL 协议，psycopg2 与 DBeaver 可直接复用；镜像体积与启动时间在三个候选中最小"],
        ["业务框架", "FastAPI 0.115", "Spring Boot、Express", "代码量小、启动快，自带 OpenAPI 文档便于测试；异步框架适配 I/O 密集的数据库访问"],
        ["数据访问", "psycopg2 + 手写 SQL", "SQLAlchemy ORM", "openGauss 5.0 基于 PostgreSQL 9.2 内核，ORM 自动生成的 SQL 存在兼容风险；手写 SQL 也更贴合课程对 SQL 能力的要求"],
        ["表示层", "Nginx + 原生 JS", "Vue 3 / React + Vite", "无前端构建步骤，镜像只含静态文件（73.7 MB），构建与启动最快；Nginx 同时承担反向代理与静态缓存"],
        ["编排", "Docker Compose", "Kubernetes", "单机教学环境，一条命令完成编排，学习与维护成本最低"]],
       [2.2, 3.2, 3.4, 5.8], "表 8 技术选型与理由"),
    H_("3.4 关键设计决策"),
    B_("（1）用健康检查串联启动顺序。compose 中 app 依赖 db 的 service_healthy、web 依赖 app 的 service_healthy，"
       "避免“应用先于数据库就绪”导致的启动失败与无意义重试。"),
    B_("（2）两个网络而不是一个。web 只加入 frontend，db 只加入 backend，app 同时加入两者，实现最小连通。"),
    B_("（3）建表与应用同生命周期。应用启动时幂等执行建表脚本，并仅在空库时导入种子数据，既省去独立的 migrate "
       "容器，也保证首次部署即可用。"),
    B_("（4）配置外置并强校验。密码、端口写在 .env，compose 使用 ${DB_PASSWORD:?...}，缺少变量时直接报错，"
       "而不是静默使用弱口令。"),
]

S4 = [
    N_("（负责人：国林泉。本章分工：4.1、4.3 由国林泉撰写，4.2 由李欣瑶撰写，4.4 由孙东民撰写）"),
    H_("4.1 数据层设计（国林泉）"),
    H_("4.1.1 概念模型"),
    P_("系统包含学生、课程两个实体与一个“选课”联系，E-R 模型如图 2。学生与课程之间是多对多联系，选课表即该联系的"
       "具体化，并携带成绩属性；一名学生可选多门课，一门课可被多名学生选。"),
    IMG_("fig2_er.png", 14.2, "图 2 学生选课系统 E-R 模型"),
    H_("4.1.2 关系模式与规范化"),
    P_("将 E-R 模型转换为三个关系模式（下划线表示主键，此处用文字说明）："),
    C_("students    (id, student_no, name, major, grade, created_at)\n"
       "courses     (id, code, title, teacher, credits, capacity, created_at)\n"
       "enrollments (id, student_id, course_id, score, enrolled_at)"),
    P_("三个关系均满足第三范式：每个非主属性完全函数依赖于主属性，且不存在传递依赖——学生的专业与年级互不决定，"
       "课程的教师、学分、容量之间也无函数依赖关系。选课表中 student_id、course_id 为外键，非主属性 score、"
       "enrolled_at 完全依赖于候选键 (student_id, course_id)，因此不存在部分依赖。"),
    H_("4.1.3 表结构与完整性约束"),
    P_("建表脚本如下（app/sql/schema.sql，为节省篇幅删去注释）："),
    C_("""CREATE TABLE IF NOT EXISTS students (
    id          SERIAL PRIMARY KEY,
    student_no  VARCHAR(20)  NOT NULL UNIQUE,
    name        VARCHAR(50)  NOT NULL,
    major       VARCHAR(80)  NOT NULL,
    grade       INTEGER      NOT NULL,
    created_at  TIMESTAMP    NOT NULL DEFAULT CURRENT_TIMESTAMP
);"""),
    C_("""CREATE TABLE IF NOT EXISTS courses (
    id          SERIAL PRIMARY KEY,
    code        VARCHAR(20)   NOT NULL UNIQUE,
    title       VARCHAR(120)  NOT NULL,
    teacher     VARCHAR(50)   NOT NULL,
    credits     NUMERIC(3, 1) NOT NULL,
    capacity    INTEGER       NOT NULL,
    created_at  TIMESTAMP     NOT NULL DEFAULT CURRENT_TIMESTAMP,
    CONSTRAINT ck_courses_credits  CHECK (credits > 0 AND credits <= 10),
    CONSTRAINT ck_courses_capacity CHECK (capacity > 0 AND capacity <= 500)
);"""),
    C_("""CREATE TABLE IF NOT EXISTS enrollments (
    id          SERIAL PRIMARY KEY,
    student_id  INTEGER   NOT NULL REFERENCES students (id) ON DELETE CASCADE,
    course_id   INTEGER   NOT NULL REFERENCES courses  (id) ON DELETE CASCADE,
    score       NUMERIC(5, 2),
    enrolled_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    CONSTRAINT uq_enrollment UNIQUE (student_id, course_id),
    CONSTRAINT ck_enrollment_score
        CHECK (score IS NULL OR (score >= 0 AND score <= 100))
);"""),
    P_("各约束的作用与缺失后的后果见表 9。约束尽量下沉到数据库，是“数据正确性不依赖某一段代码”的前提。"),
    T_(["约束", "所在表", "作用", "若缺失的后果"],
       [["PRIMARY KEY", "三张表", "唯一标识元组，自动建立唯一索引", "无法唯一定位记录，更新与级联删除都不可靠"],
        ["UNIQUE(student_no)", "students", "学号全局唯一", "可能录入重复学生，统计口径失真"],
        ["UNIQUE(code)", "courses", "课程号全局唯一", "同一门课出现多条记录"],
        ["FOREIGN KEY ... CASCADE", "enrollments", "保证选课指向存在的学生与课程；删除父记录时级联清理", "出现孤儿记录，或删除父记录时报错"],
        ["UNIQUE(student_id, course_id)", "enrollments", "同一学生同一课程只能选一次", "重复选课，成绩与学分重复统计"],
        ["CHECK(score 0~100)", "enrollments", "成绩取值范围", "出现负分或超过 100 的成绩"],
        ["CHECK(credits/capacity)", "courses", "学分与容量取值合理", "出现 0 学分课程或负容量，选课逻辑失效"]],
       [4.2, 2.6, 4.0, 3.7], "表 9 完整性约束及其作用"),
    H_("4.1.4 索引设计"),
    B_("主键索引：三张表的 id 为主键，openGauss 自动建立唯一索引，支撑按主键的点查与级联删除。"),
    B_("唯一索引：students.student_no、courses.code 上的 UNIQUE 约束自带唯一索引，既保证唯一性，也加速按学号、"
       "课程号的查询。"),
    B_("联合唯一索引：UNIQUE(student_id, course_id) 既防止重复选课，又能支撑“按学生查其全部选课”的查询，"
       "避免为同一目的再建索引。"),
    B_("外键列索引：额外为 enrollments(course_id) 建立普通索引。外键列若无索引，按课程统计人数、查询名单都要全表扫描，"
       "父表删除时的级联检查也会变慢。教学数据量下收益不明显，但符合“外键列必建索引”的通用规范。"),
    H_("4.2 业务逻辑层设计（李欣瑶）"),
    H_("4.2.1 分层与依赖方向"),
    P_("业务层内部再分四层，依赖方向严格单向，禁止跨层调用，见表 10。这样接口层改动不影响 SQL，SQL 改动不影响"
       "接口契约，也便于单元测试。"),
    T_(["模块", "职责", "典型函数", "依赖"],
       [["main.py", "HTTP 接口：解析请求、调用 service、异常映射", "get_students / post_enrollment", "service"],
        ["service.py", "业务规则：校验、事务边界、领域异常", "enroll / set_score / course_stats", "repository, db"],
        ["repository.py", "仓储：只写 SQL，返回字典结构", "list_courses / create_enrollment", "db"],
        ["db.py", "基础设施：连接池、事务上下文、健康检查", "init_pool / transaction / fetch_all", "psycopg2"]],
       [2.6, 5.4, 4.4, 3.2], "表 10 业务层内部模块划分"),
    H_("4.2.2 选课事务设计"),
    P_("选课是本系统唯一需要并发保护的操作，其执行流程为："),
    B_("① 开启事务；② 校验学生是否存在，不存在返回 404；"),
    B_("③ 对目标课程执行 SELECT ... FOR UPDATE，取得该行的排他锁；"),
    B_("④ 查询该学生是否已选该课，已选返回 409；"),
    B_("⑤ 统计该课程当前选课人数，达到容量则返回 409；"),
    B_("⑥ 插入选课记录并提交事务；任何一步失败则整体回滚。"),
    P_("关键在于第 ③ 步的行锁。若不加锁，两个并发事务可能同时读到“已选 capacity-1 人”，各自判断“未满”后都插入，"
       "导致超选。加锁后，后到的事务会阻塞到先到者提交，再读到最新人数，从而正确地放弃。数据库的联合唯一约束是"
       "第二道防线：即使将来新增绕过 service 的批量导入入口，重复选课仍会被数据库拒绝。"),
    P_("隔离级别沿用 openGauss 默认的 READ COMMITTED。该级别下事务只能读到已提交数据，配合行级排他锁足以保证"
       "容量不被突破；无需提升到 SERIALIZABLE，以免引入不必要的冲突与重试开销。并发正确性已在第 6.5 节实测验证。"),
    H_("4.2.3 接口设计"),
    P_("业务层对外暴露 13 个 REST 接口，统一以 /api 为前缀，请求与响应均为 JSON，见表 11。"),
    T_(["方法", "路径", "语义", "成功", "异常"],
       [["GET", "/api/health", "服务与数据库健康检查", "200", "503"],
        ["GET", "/api/summary", "规模概览（学生数、课程数、库版本）", "200", "—"],
        ["GET", "/api/students", "学生列表（含选课门数）", "200", "—"],
        ["POST", "/api/students", "新增学生", "201", "409 / 422"],
        ["DELETE", "/api/students/{id}", "删除学生（级联删选课）", "204", "404"],
        ["GET", "/api/students/{id}/courses", "某学生的选课列表", "200", "404"],
        ["GET", "/api/students/{id}/transcript", "成绩单与加权平均", "200", "404"],
        ["GET", "/api/courses", "课程列表（含已选人数）", "200", "—"],
        ["POST", "/api/courses", "新增课程", "201", "409 / 422"],
        ["DELETE", "/api/courses/{id}", "删除课程", "204", "404"],
        ["GET", "/api/courses/{id}/enrollments", "课程选课名单", "200", "404"],
        ["POST", "/api/enrollments", "选课（事务 + 容量校验）", "201", "404 / 409"],
        ["PATCH", "/api/enrollments/{id}", "录入或清空成绩", "200", "404 / 422"],
        ["GET", "/api/stats/courses", "课程维度统计", "200", "—"]],
       [2.0, 6.6, 4.2, 1.4, 2.2], "表 11 REST 接口一览"),
    H_("4.2.4 统一错误模型"),
    P_("业务层定义 DomainError 异常族，每个异常携带 HTTP 状态码，由 FastAPI 的异常处理器统一转换为 "
       "{\"detail\": \"...\"}。这样接口实现里只抛领域异常，不必到处写 HTTPException，错误语义也保持一致，见表 12。"),
    T_(["异常类", "触发场景", "状态码", "前端表现"],
       [["InvalidInput", "参数格式或取值不合法（学号格式、成绩越界、学分超范围）", "422", "提示具体字段错误"],
        ["NotFound", "学生、课程或选课记录不存在", "404", "提示记录不存在并刷新列表"],
        ["Conflict", "学号/课程号重复、重复选课、课程已满", "409", "提示冲突原因，阻止重复提交"]],
       [3.0, 7.2, 1.8, 4.4], "表 12 领域异常与 HTTP 状态码映射"),
    H_("4.3 容器化与部署设计（国林泉）"),
    H_("4.3.1 镜像分层与构建缓存"),
    P_("业务层镜像采用“先依赖、后代码”的拷贝顺序：先 COPY requirements.txt 并安装依赖，再 COPY 源码。"
       "这样修改业务代码时只有最后一层失效，实测重建耗时 3 秒；依赖层不变，不会重复下载。"),
    H_("4.3.2 健康检查与启动依赖"),
    P_("三个服务都配置了健康检查，参数取值见表 13。这些参数决定了“容器是否真的可用”，而不是“进程是否还活着”。"),
    T_(["服务", "检查方式", "间隔", "超时", "重试", "start_period"],
       [["db", "gsql 执行 select 1", "10s", "5s", "12", "90s"],
        ["app", "HTTP GET /health（会访问数据库）", "10s", "5s", "6", "30s"],
        ["web", "HTTP GET /healthz", "10s", "5s", "5", "10s"]],
       [1.8, 7.0, 1.8, 1.6, 1.4, 2.4], "表 13 健康检查参数"),
    P_("db 的 start_period 取 90 秒，是因为 openGauss 首次启动需要执行 initdb，实测约 30~60 秒；若沿用默认的 0 秒，"
       "健康检查会在初始化期间连续失败，容器被提前判定为 unhealthy，导致 app 无法启动。"),
    H_("4.3.3 安全设计"),
    B_("非 root 运行：业务层使用自建用户 uid=10001，表示层使用 nginx-unprivileged 镜像（uid=101，容器内监听 8080），"
       "两个容器都不具备 root 权限。"),
    B_("数据库不对外发布端口：compose 仅把 5432 映射到宿主机 15432 供本机调试，正式部署应删除该映射。"),
    B_("口令不落盘：密码只通过环境变量注入，仓库中只有 .env.example，实际 .env 被 .gitignore 排除。"),
    B_("最小镜像：业务层镜像只安装运行期依赖（不含编译工具链），镜像 250 MB；表示层镜像仅 73.7 MB。"),
    # ---------------------------------------------------------- 4.4 表示层设计（孙东民）
    H_("4.4 表示层设计（孙东民）"),
    H_("4.4.1 职责边界"),
    P_("表示层只承担两件事：把静态页面交给浏览器，把 /api 开头的请求原样转给业务层。页面里没有任何业务判断——"
       "“课程是否已满”不是前端算出来的，而是业务层返回 409 后由前端展示提示。这样规则只有一处实现，"
       "改规则不需要动前端代码。"),
    P_("与之对应，前端不直连数据库、不拼 SQL，也不做权限判断（本期未实现鉴权）。页面上所有数字都来自接口，"
       "前端只负责排版与交互。"),
    H_("4.4.2 页面结构与信息架构"),
    P_("页面在一屏内分四个区域，前三块同屏可见，避免来回跳转；统计表横跨整行，便于课程之间横向对比。"),
    B_("学生区：学号、姓名、专业、已选门数，行内提供“成绩单”与“删除”两个操作。"),
    B_("课程区：课程号、课程名、教师、学分、已选/容量，行内提供“名单”与“删除”两个操作。"),
    B_("选课与详情区：学生、课程两个下拉框加“确认选课”按钮；点“成绩单”或“名单”时，详情区切换为对应的表格。"),
    B_("统计区：课程号、课程名、学分、已选/容量、满员率、平均分、最低分、最高分、及格数，全部由一条聚合查询返回。"),
    H_("4.4.3 反向代理与同源策略"),
    P_("前端与接口同源：浏览器只访问 8080 端口，Nginx 按 location 规则把 /api、/docs、/redoc、/openapi.json "
       "代理到 app:8000。同源带来两个直接好处——不需要配置 CORS，也不会产生预检请求；前端 fetch 只需拼 "
       "/api 前缀，不必关心主机和端口。"),
    P_("代理层同时设置连接超时 5 秒、读超时 30 秒，超时直接返回 504，避免浏览器长时间挂起；"
       "静态资源按扩展名设置 7 天缓存，HTML 走单页应用回退（try_files → index.html）。"),
    H_("4.4.4 交互与错误反馈"),
    P_("业务层返回的 404、409、422 由前端统一捕获，用右下角浮层显示具体原因（例如“《数据库系统原理》已满（5/5）”），"
       "不弹系统对话框、不整页刷新。成绩录入采用表格内联编辑：每行一个输入框加“保存”按钮，留空表示清空成绩。"),
    P_("页面每 30 秒轮询一次 /api/health，右上角状态指示点随之变色，演示时可以直观看出数据库是否在线。"),
    H_("4.4.5 样式与打印适配"),
    P_("整站只有一个 CSS 文件，用 CSS 变量统一色板、圆角与间距，卡片式布局；窗口宽度小于 1100px 时三栏自动折叠为单列，"
       "投影仪与笔记本都能完整显示。配色全部为黑白灰，截图可直接用于黑白打印的实验报告。"),
    B_("交互反馈统一：操作成功为深色浮层，失败为红色浮层，约 2.6 秒自动消失（失败停留 5 秒）。"),
    B_("表格区域限高 376px 并单独滚动，长名单不会把整页撑长。"),
    B_("所有输入框给出格式提示（如“学号 20230109”），减少因格式不符产生的 422。"),
]

S5 = [
    N_("（负责人：国林泉。本章分工：5.1、5.3、5.5 由国林泉撰写，5.2 由李欣瑶撰写，5.4 由孙东民撰写）"),
    H_("5.1 数据层实现（国林泉）"),
    P_("建表与种子数据由应用在启动时执行，脚本全部使用 IF NOT EXISTS，可重复执行。bootstrap.py 的核心逻辑如下，"
       "它先建表，再判断库是否为空，仅在空库时导入种子数据，因此重复部署不会造成数据重复。"),
    C_("""SQL_DIR = Path(__file__).parent / "sql"

def init_database():
    db.run_script((SQL_DIR / "schema.sql").read_text(encoding="utf-8"))
    try:
        db.run_script("CREATE INDEX IF NOT EXISTS idx_enrollments_course "
                      "ON enrollments (course_id);")
    except Exception as exc:
        log.warning("创建选课表索引失败（可忽略）：%s", exc)
    row = db.fetch_one("SELECT COUNT(*) AS n FROM students")
    if row and int(row["n"]) == 0:
        db.run_script((SQL_DIR / "seed.sql").read_text(encoding="utf-8"))
        log.info("种子数据已导入")
    else:
        log.info("已有数据，跳过种子导入")"""),
    P_("选择“应用启动时建表”而不是独立的 migrate 容器，原因是单机教学环境不需要版本化迁移，而应用与表结构本就"
       "同生命周期；建表失败时应用会启动失败，比悄悄带病运行更容易定位问题。"),
    P_("建表与灌数完成后，在数据库容器内用 gsql 核对三张表的行数如图 3 所示，与种子数据的设计一致"
       "（20 名学生、11 门课程、36 条选课记录）。"),
    IMG_("term_gsql.png", 13.2, "图 3 数据库表数据量核对"),
    H_("5.2 业务逻辑层实现（李欣瑶）"),
    P_("连接池在启动时建立，并带重试：数据库容器刚启动时可能尚未接受连接，重试可以避免无意义的容器重启。"
       "事务由上下文管理器统一提交或回滚，业务代码只关心“成功路径”。"),
    C_("""def init_pool(retries=40, delay=1.5):
    global _pool
    if _pool is not None:
        return
    for attempt in range(1, retries + 1):
        try:
            p = pool.ThreadedConnectionPool(1, 8, **DB_PARAMS)
            conn = p.getconn()
            conn.cursor().execute("SELECT 1")
            conn.commit()
            p.putconn(conn)
            _pool = p
            return
        except Exception as exc:
            log.warning("连接数据库失败（第 %s 次）：%s", attempt, exc)
            time.sleep(delay)
    raise RuntimeError("数据库不可用")

@contextmanager
def transaction():
    with connection() as conn:
        try:
            yield conn
            conn.commit()
        except Exception:
            conn.rollback()
            raise"""),
    P_("选课事务的真实实现如下，与 4.2.2 的设计一一对应：先锁课程行，再查重、查容量，最后插入。"),
    C_("""def enroll(student_id, course_id):
    with db.transaction() as conn:
        cur = conn.cursor(cursor_factory=RealDictCursor)
        cur.execute("SELECT id, name FROM students WHERE id = %s",
                    (student_id,))
        student = cur.fetchone()
        if not student:
            raise NotFound(f"学生 {student_id} 不存在")

        cur.execute("SELECT id, title, capacity FROM courses "
                    "WHERE id = %s FOR UPDATE", (course_id,))
        course = cur.fetchone()
        if not course:
            raise NotFound(f"课程 {course_id} 不存在")

        cur.execute("SELECT id FROM enrollments "
                    "WHERE student_id = %s AND course_id = %s",
                    (student_id, course_id))
        if cur.fetchone():
            raise Conflict(f"{student['name']} 已经选过该课程")

        cur.execute("SELECT COUNT(*) AS n FROM enrollments "
                    "WHERE course_id = %s", (course_id,))
        if int(cur.fetchone()["n"]) >= int(course["capacity"]):
            raise Conflict(f"《{course['title']}》已满")

        cur.execute("INSERT INTO enrollments (student_id, course_id) "
                    "VALUES (%s, %s) RETURNING id",
                    (student_id, course_id))
        enrollment_id = int(cur.fetchone()["id"])
    return repo.get_enrollment(enrollment_id)"""),
    P_("注意 RETURNING id 的用法：openGauss 支持在 INSERT 后直接返回自增主键，省去再查一次序列值。"),
    H_("5.3 容器编排实现（国林泉）"),
    P_("业务层镜像（app/Dockerfile）：先装依赖再拷代码，最后切换为非 root 用户。"),
    C_("""FROM python:3.12-slim
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1
WORKDIR /srv
COPY requirements.txt ./
RUN pip install -r requirements.txt
COPY --chown=10001:10001 . .
RUN useradd --uid 10001 --create-home app
USER 10001
EXPOSE 8000
CMD ["uvicorn", "main:app", "--host", "0.0.0.0", "--port", "8000"]"""),
    P_("数据库服务的健康检查需要显式设置库路径，否则 gsql 会因找不到 libxml2.so.2 而退出。compose 中写成 "
       "CMD-SHELL 的单行形式，其实际执行的命令等价于："),
    C_("""LD_LIBRARY_PATH=/usr/local/opengauss/lib \\
/usr/local/opengauss/bin/gsql -d postgres -U gaussdb \\
-W "$GS_PASSWORD" -c 'select 1'"""),
    P_("此外，openGauss 容器必须启用 privileged 并显式设置共享内存大小，否则会在启动阶段直接失败，"
       "原因与现象见第 5.5 节表 14。"),
    H_("5.4 表示层实现（孙东民）"),
    P_("表示层只做两件事：托管静态文件、把 /api 转发给业务层。Nginx 的关键配置如下（同时把 /docs 也代理出去，"
       "便于在浏览器里直接调试接口）。"),
    C_("""location ~ ^/(api|docs|redoc|openapi\\.json)(/|$) {
    proxy_pass         http://app:8000;
    proxy_http_version 1.1;
    proxy_set_header   Host              $host;
    proxy_set_header   X-Forwarded-For   $proxy_add_x_forwarded_for;
    proxy_read_timeout 30s;
}"""),
    P_("前端用原生 JavaScript，只封装了一个 fetch 函数，负责统一拼接前缀、处理 204 与错误信息："),
    C_("""async function api(path, options = {}) {
  const res = await fetch(`/api${path}`, {
    headers: { "Content-Type": "application/json" }, ...options });
  if (res.status === 204) return null;
  const data = await res.json();
  if (!res.ok) throw new Error(data.detail || res.status);
  return data;
}"""),
    P_("系统运行界面如图 3，左侧为学生列表，中间为课程列表，右侧为选课与详情区，底部为课程统计。"),
    IMG_("fig3_ui_bw.png", 14.4, "图 4 系统运行界面"),
    H_("5.5 实现过程中遇到的问题（国林泉）"),
    P_("三个容器从零到可用并非一次成功，主要问题、原因与解决办法见表 14，这些问题也是本实验最耗时的部分。"),
    T_(["现象", "原因", "解决方法"],
       [["数据库容器反复重启，日志报 could not start server，退出码 0", "openGauss 启动时要读取 cgroup 配置，并默认预留超过 3 GB 共享内存，容器权限与 /dev/shm 不足", "为 db 服务增加 privileged: true 与 shm_size: \"1gb\""],
        ["启动时报 ERROR: role \"gaussdb\" already exists，退出码 3", "镜像默认就会创建 gaussdb 用户，compose 里又显式设置了 GS_USERNAME=gaussdb，导致重复建角色", "删除 GS_USERNAME，沿用镜像默认用户"],
        ["健康检查始终失败，退出码 127", "gsql 不在容器默认 PATH 中，且缺少 LD_LIBRARY_PATH，报 libxml2.so.2 找不到", "使用 gsql 绝对路径并显式设置 LD_LIBRARY_PATH"],
        ["docker pull 长时间无响应", "Docker Hub 直连不可用", "配置国内镜像加速地址"],
        ["Windows PowerShell 执行 .ps1 报语法错误", "PowerShell 5.1 把无 BOM 的 UTF-8 脚本按 GBK 解析，中文字符串破坏了引号配对", "脚本另存为 UTF-8 with BOM"],
        ["compose up 时 app 先于 db 启动，日志刷连接失败", "只写 depends_on 不写 condition，仅保证容器启动顺序而非就绪顺序", "改为 condition: service_healthy，并给 db 设置 start_period"]],
       [4.6, 5.4, 4.6], "表 14 实现过程中的主要问题与解决"),
]

S6 = [
    N_("（负责人：李欣瑶）"),
    H_("6.1 测试环境"),
    P_("测试在单台笔记本上完成，环境见表 15。测试数据为内置的 20 名学生、11 门课程与 36 条选课记录（学号 20240001 起，姓名统一为 U+学号），"
       "覆盖已出分、未出分、不及格等情形。"),
    T_(["项目", "配置"],
       [["处理器", "Intel Core Ultra 9 185H（16 核 22 线程）"],
        ["内存 / 磁盘", "31.4 GB / 剩余 39.1 GB"],
        ["操作系统", "Windows 11 家庭版 10.0.26300"],
        ["运行时", "Docker Desktop，Docker 29.4.3，Compose v5.1.3"],
        ["被测镜像", "opengauss-course-app（250 MB）、opengauss-course-web（73.7 MB）、enmotech/opengauss:5.0.1（736 MB）"]],
       [3.0, 11.6], "表 15 测试环境"),
    H_("6.2 测试策略"),
    P_("测试分四层：接口级用例覆盖正常与异常路径；端到端冒烟测试串起三层链路；并发用例验证容量控制；"
       "部署回归验证重启后数据是否保留。四层结合，既验证功能，也验证非功能需求 NFR2~NFR7。"),
    H_("6.3 功能测试用例与结果"),
    P_("主要用例及执行结果见表 16，“实际”列记录了接口返回的状态码或数据。"),
    T_(["编号", "用例", "预期", "实际", "结论"],
       [["TC01", "访问首页 http://localhost:8080", "200，渲染选课界面", "200，页面正常", "通过"],
        ["TC02", "访问 /docs（反向代理）", "200，显示 OpenAPI 文档", "200", "通过"],
        ["TC03", "健康检查 /api/health", "200，status=ok", "200，openGauss 5.0.1", "通过"],
        ["TC04", "查询学生列表", "20 条，中文字段正常", "20 条，无乱码", "通过"],
        ["TC05", "查询课程列表", "11 条，含已选人数", "11 条", "通过"],
        ["TC06", "新增合法学生", "201，返回新记录", "201", "通过"],
        ["TC07", "新增重复学号", "409，提示已存在", "409", "通过"],
        ["TC08", "新增非法学号（abc）", "422", "422", "通过"],
        ["TC09", "重复选课（20240001 选 C01）", "409，提示已选过", "409", "通过"],
        ["TC10", "容量=1 的课程第 2 人选课", "409，提示已满", "409", "通过"],
        ["TC11", "选不存在学生（id=999999）", "404", "404", "通过"],
        ["TC12", "录入成绩 88", "200，score=88", "200，88", "通过"],
        ["TC13", "录入越界成绩 150", "422", "422", "通过"],
        ["TC14", "查询学生成绩单", "200，含加权平均", "200，加权平均 74.68", "通过"],
        ["TC15", "查询课程统计", "200，含平均分与满员率", "200，字段完整", "通过"],
        ["TC16", "退课", "204", "204", "通过"],
        ["TC17", "删除课程（含选课记录）", "204，选课级联删除", "204", "通过"],
        ["TC18", "删除学生", "204，选课级联删除", "204", "通过"],
        ["TC19", "compose down 后重新 up", "数据保留，种子不重复", "学生数仍为 20", "通过"],
        ["TC20", "单独重建业务层镜像", "3 秒内完成，服务自动恢复", "3 秒，20 秒内 healthy", "通过"]],
       [1.4, 5.6, 4.0, 3.2, 1.6], "表 16 功能测试用例与结果"),
    H_("6.4 自动化冒烟测试"),
    P_("把上述用例中可自动化的部分写成脚本 scripts/smoke.ps1，覆盖表示层、业务层、数据层与全部异常路径，"
       "执行一条命令即可回归。运行结果如图 5 所示，27 项全部通过。"),
    IMG_("term_smoke.png", 14.2, "图 5 自动化冒烟测试输出"),
    H_("6.5 并发选课测试"),
    P_("容量控制是本项目最关键的正确性要求，因此单独做并发验证：构造容量为 1 的课程，用 8 个线程同时为 8 名不同"
       "学生发起选课请求。若缺少行锁，多个请求会同时通过“未满”判断而超选。实测结果如图 6 所示。"),
    IMG_("term_concurrency.png", 14.0, "图 6 并发选课测试输出"),
    P_("8 个并发请求中只有 1 个成功，其余 7 个被正确拒绝，名单人数与数据库统计均为 1，未出现超选，"
       "说明第 4.2.2 节的事务设计有效。"),
    H_("6.6 缺陷记录"),
    P_("开发与测试过程中发现并修复的主要缺陷见表 17。"),
    T_(["编号", "缺陷描述", "严重程度", "修复方式"],
       [["BUG01", "并发选课可超选（早期版本未加行锁）", "高", "改为事务内 SELECT ... FOR UPDATE 并统计人数"],
        ["BUG02", "删除课程时 select 名单接口返回 500", "中", "先校验课程存在，不存在返回 404"],
        ["BUG03", "成绩录入为空字符串时报 422 而非清空成绩", "中", "前端将空串转为 null，接口允许 null"],
        ["BUG04", "统计接口在无人选课时平均分显示为空", "低", "平均分字段允许 null，前端显示为“—"],
        ["BUG05", "重启后重复导入种子数据", "中", "导入前判断 students 表是否为空"]],
       [1.6, 6.6, 1.8, 4.6], "表 17 缺陷记录与修复"),
]

S7 = [
    N_("（负责人：国林泉）"),
    H_("7.1 硬件环境"),
    T_(["项目", "配置"],
       [["主机", "HUAWEI VGHH-XX"],
        ["处理器", "Intel Core Ultra 9 185H，16 核 22 线程"],
        ["内存", "32 GB（31.4 GB 可用）"],
        ["磁盘", "系统盘剩余 39.1 GB（三个镜像合计约 1.06 GB，数据卷随数据增长）"],
        ["网络", "可访问本机 8080、15432 端口"]],
       [3.0, 11.6], "表 18 硬件环境"),
    H_("7.2 软件环境"),
    T_(["软件", "版本", "说明"],
       [["Windows 11 家庭版", "10.0.26300", "宿主机操作系统"],
        ["Docker Desktop", "29.4.3", "启用 WSL2 后端"],
        ["Docker Compose", "v5.1.3", "编排三个服务"],
        ["openGauss", "5.0.1", "enmotech/opengauss 镜像，容器内运行"],
        ["Python / FastAPI", "3.12 / 0.115", "业务层运行时"],
        ["Nginx", "1.27-alpine", "表示层，非 root 镜像"],
        ["psql 客户端 / DBeaver", "可选", "通过 15432 端口连接数据库调试"]],
       [4.2, 3.4, 7.0], "表 19 软件环境"),
    H_("7.3 部署步骤"),
    P_("前置条件：已安装 Docker Desktop（Windows）或 Docker Engine 与 Compose（Linux），并确认 Docker 守护进程正在运行。"
       "部署共 4 步："),
    C_("""# 1. 准备环境变量（把模板复制为 .env 并按需修改端口与口令）
copy .env.example .env

# 2. 构建并启动三个容器（首次会自动拉取 openGauss 镜像）
docker compose up -d --build

# 3. 等待全部 healthy（约 60~120 秒，首次含 initdb）
docker compose ps

# 4. 打开应用与接口文档
start http://localhost:8080
start http://localhost:8080/docs"""),
    P_("首次部署需要拉取 736 MB 的 openGauss 镜像并执行数据库初始化，实测 1~3 分钟；之后启动约 15 秒。"
       "部署脚本已把“建表 + 种子数据”内置到应用启动流程，因此无需手工执行任何 SQL。"),
    P_("若改为从源码构建，克隆第 1 章给出的 GitHub 仓库后，在仓库根目录执行 "
       "docker compose up -d --build 即可重新构建镜像并启动，首次构建约 3 分钟。"),
    H_("7.4 部署验证"),
    P_("三个容器的状态如图 7 所示，均应为 healthy；镜像总占用约 1.06 GB，其中数据库镜像 736 MB。"),
    IMG_("term_ps.png", 14.2, "图 7 部署后的容器状态与镜像"),
    P_("健康检查接口返回数据库版本，说明业务层与数据层的链路已经打通："),
    C_("""{"status": "ok",
 "db": {"ok": true,
        "version": "(openGauss 5.0.1 build 33b035fd) compiled at 2023-12-15"}}"""),
    H_("7.5 日常运维命令"),
    T_(["目的", "命令"],
       [["查看状态", "docker compose ps"],
        ["查看业务层日志", "docker compose logs -f app"],
        ["只重建业务层", "docker compose up -d --build app"],
        ["重启业务层", "docker compose restart app"],
        ["进入数据库容器", "docker exec -it course-db bash"],
        ["停止并保留数据", "docker compose down"],
        ["停止并清空数据", "docker compose down -v"],
        ["回归测试", "powershell -File scripts/smoke.ps1"]],
       [4.4, 10.2], "表 20 日常运维命令"),
    H_("7.6 常见故障与处理"),
    T_(["现象", "原因", "处理"],
       [["db 容器反复重启", "未启用 privileged 或 /dev/shm 不足", "检查 compose 中 privileged 与 shm_size"],
        ["app 一直 unhealthy", "数据库未就绪或口令错误", "docker logs course-app 查看连接异常"],
        ["8080 端口被占用", "本机已有其他服务", "修改 .env 中 WEB_PORT 后重新 up"],
        ["首次拉镜像很慢", "直连 Docker Hub 超时", "配置国内镜像加速"],
        ["中文显示为乱码", "客户端按 Latin-1 解码", "用浏览器访问或按 UTF-8 解码响应"]],
       [4.4, 5.2, 5.0], "表 21 常见故障与处理"),
]

S8 = [
    N_("（负责人：孙东民）"),
    H_("8.1 项目优点"),
    B_("架构约束由部署保证：通过两个网络把数据库与表示层隔开，表示层在物理上无法访问数据库，"
       "“三层”不是靠自觉维护，而是靠网络配置强制。"),
    B_("一键部署与幂等初始化：从零到可用只需一条命令，重复部署不会产生脏数据，便于教师验收与小组协作。"),
    B_("并发正确性有实测支撑：容量控制由行锁与唯一约束双重保证，8 个并发请求抢 1 个名额，仅 1 个成功。"),
    B_("可观测性较好：三层各自带健康检查，出问题能快速定位到具体层次，而不是笼统地“打不开”。"),
    B_("全链路自动化测试：27 项用例覆盖正常与异常路径，一条命令完成回归，改代码后能立刻验证。"),
    H_("8.2 存在的问题"),
    T_(["问题", "影响", "优先级"],
       [["无登录与鉴权", "任何访问者都能改数据，不能真实模拟“学生只能看自己的成绩”", "高"],
        ["单机单实例，数据库无备份", "宿主机故障即数据丢失，无法演示恢复流程", "高"],
        ["数据库容器需要 privileged", "权限过大，不适合生产环境", "中"],
        ["统计查询未做缓存", "数据量增大后聚合查询变慢", "中"],
        ["表示层为原生 JS，页面逻辑与视图耦合", "功能扩展时维护成本上升", "低"],
        ["未接入 CI，测试需手工执行", "回归依赖人工，容易遗漏", "低"]],
       [5.2, 7.2, 2.2], "表 22 现存问题与优先级"),
    H_("8.3 改进方向"),
    P_("短期（1~2 周）可完成的工作："),
    B_("引入 JWT 登录与角色鉴权，把“学生只能查看自己的成绩”“教师只能改自己课程的成绩”落实到接口层。"),
    B_("增加基于 gs_dump 的定时备份容器，并演练一次“删库—从备份恢复”的完整流程。"),
    B_("用 pytest 为 service 层补单元测试，把冒烟脚本纳入 GitHub Actions，实现提交即回归。"),
    P_("中期可以考虑："),
    B_("表示层改为 Vue 3 + Vite 多阶段构建，Nginx 只做静态托管与网关，前后端彻底解耦。"),
    B_("引入 Redis 缓存课程统计结果，降低高频聚合查询对数据库的压力。"),
    B_("利用 openGauss 的 statement_history 与慢 SQL 日志做性能分析，为高频查询补索引。"),
    P_("长期方向："),
    B_("由单机 Compose 演进到 openGauss 一主一备的高可用部署，验证主备切换与读写分离。"),
    B_("把数据访问改为 ORM 加版本化迁移（Alembic），支持表结构的持续演进与回滚。"),
    B_("若迁移到 Kubernetes，可用 StatefulSet 管理数据库、Deployment 管理无状态服务，并配置存活与就绪探针。"),
]

SECTIONS = [
    ("1、项目概述", S1),
    ("2、项目的需求分析", S2),
    ("3、项目的总体设计", S3),
    ("4、项目的详细设计", S4),
    ("5、项目的实现", S5),
    ("6、项目的测试", S6),
    ("7、项目的部署", S7),
    ("8、项目的进一步改进", S8),
]


# ---------------------------------------------------------------- 主流程
def main():
    if not BACKUP.exists():
        shutil.copy2(DOCX, BACKUP)
        print(f"已备份原模板 -> {BACKUP.name}")

    doc = docx.Document(str(DOCX))
    paras = doc.paragraphs

    for title, blocks in SECTIONS:
        # 找到本节标题
        start = next(i for i, p in enumerate(paras) if p.text.strip().startswith(title))
        # 下一节标题（任意 Heading 级别）
        nxt = next((i for i in range(start + 1, len(paras))
                    if paras[i].style.name.startswith("Heading")), len(paras))
        anchor = paras[nxt] if nxt < len(paras) else None

        # 删除占位内容（标题与下一标题之间的全部段落）
        for p in paras[start + 1:nxt]:
            p._p.getparent().remove(p._p)

        # 标题与正文不分页
        paras[start].paragraph_format.keep_with_next = True

        if anchor is None:
            from docx.enum.text import WD_BREAK
            anchor = paras[start]
            for kind, *rest in blocks:
                pass
            raise SystemExit("未找到下一节标题，无法定位插入点")

        for block in blocks:
            kind = block[0]
            if kind == "p":
                add_body(anchor, block[1])
            elif kind == "b":
                add_bullet(anchor, block[1])
            elif kind == "h":
                add_sub(anchor, block[1])
            elif kind == "code":
                add_code(anchor, block[1])
            elif kind == "note":
                add_note(anchor, block[1])
            elif kind == "link":
                add_link_para(anchor, block[1], block[2], block[3], block[4])
            elif kind == "img":
                add_image(anchor, block[1], block[2], block[3])
            elif kind == "tbl":
                add_table(doc, anchor, block[1], block[2], block[3], block[4])
            else:
                raise ValueError(kind)

        # 段落列表已变化，重新读取
        paras = doc.paragraphs
        print(f"已写入：{title}（{len(blocks)} 个块）")

    doc.save(str(DOCX))
    print(f"已保存 -> {DOCX.name}（{DOCX.stat().st_size // 1024} KB）")


if __name__ == "__main__":
    main()
