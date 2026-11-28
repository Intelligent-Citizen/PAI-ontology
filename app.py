# -*- coding: utf-8 -*-
"""
Ontology Map System - Flask + SQLite backend
Data model: department -> responsibility -> task (with description, outputs, resources, predecessors)
API exposes a flat row view to emulate an Excel-like editing experience.
"""
import os
import json
import sqlite3
from flask import Flask, jsonify, request, send_from_directory

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DB_PATH = os.path.join(BASE_DIR, "ontology.db")

app = Flask(__name__, static_folder="static", template_folder="templates")


# ---------------------------------------------------------------- DB helpers
def db():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


def init_db():
    conn = db()
    conn.executescript("""
    CREATE TABLE IF NOT EXISTS departments (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        name TEXT NOT NULL UNIQUE,
        sort_order INTEGER NOT NULL DEFAULT 0
    );
    CREATE TABLE IF NOT EXISTS responsibilities (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        dept_id INTEGER NOT NULL REFERENCES departments(id) ON DELETE CASCADE,
        name TEXT NOT NULL,
        sort_order INTEGER NOT NULL DEFAULT 0,
        UNIQUE(dept_id, name)
    );
    CREATE TABLE IF NOT EXISTS tasks (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        resp_id INTEGER NOT NULL REFERENCES responsibilities(id) ON DELETE CASCADE,
        name TEXT NOT NULL,
        description TEXT NOT NULL DEFAULT '',
        outputs TEXT NOT NULL DEFAULT '',
        resources TEXT NOT NULL DEFAULT '',
        predecessors TEXT NOT NULL DEFAULT '[]',
        sort_order INTEGER NOT NULL DEFAULT 0,
        UNIQUE(resp_id, name)
    );
    """)
    conn.commit()

    # Seed demo data only when the database is empty.
    if conn.execute("SELECT COUNT(*) FROM tasks").fetchone()[0] == 0:
        seed(conn)
    conn.close()


def seed(conn):
    """Engineering grouting operations company - 3 departments, 17 tasks."""
    data = [
        ("市场经营部", [
            ("项目开发与投标", [
                ("项目线索收集与筛选",
                 "从政府招标平台、设计院与既有客户处收集灌浆工程项目信息，评估项目规模、地质条件与预算，筛除与公司能力不匹配的项目。",
                 "项目线索清单；初审意见",
                 "招标信息平台账号；市场专员；项目评估表", []),
                ("投标文件编制",
                 "依据招标文件与现场踏勘结果，编制技术标与商务标，明确灌浆工艺方案、设备投入与报价。",
                 "技术标书；商务标书；报价单",
                 "招标文件；踏勘报告；造价软件；投标专员", ["项目线索收集与筛选"]),
            ]),
            ("合同与结算管理", [
                ("合同签订与交底",
                 "中标后组织合同评审，明确工程范围、工期、付款节点与质量责任，并向执行团队进行合同交底。",
                 "已签合同；合同交底记录",
                 "中标通知书；法务支持；合同模板", ["投标文件编制"]),
                ("进度款与结算办理",
                 "依据施工进度与签证记录向业主提交进度款申请，竣工后办理最终结算与尾款回收。",
                 "进度款申请单；竣工结算书",
                 "工程量签证单；结算编制人员；业主对账", ["施工记录归档"]),
                ("客户关系维护",
                 "竣工后定期回访业主与设计院，收集履约反馈，维护长期合作关系并争取后续项目机会。",
                 "客户回访记录；履约评价",
                 "客户档案；客户经理", ["进度款与结算办理"]),
            ]),
        ]),
        ("工程技术部", [
            ("勘察与方案设计", [
                ("现场地质踏勘",
                 "赴项目现场核查地层条件、地下水位与周边环境，采集岩芯样本，为灌浆方案设计提供依据。",
                 "踏勘报告；地质剖面图",
                 "钻探设备；地质工程师；测量仪器", ["合同签订与交底"]),
                ("灌浆试验与参数确定",
                 "在现场选取代表性试验区进行灌浆试验，确定浆液配比、灌浆压力、段长与结束标准等关键参数。",
                 "试验报告；灌浆参数表",
                 "灌浆泵；浆液搅拌站；检测设备；试验工程师", ["现场地质踏勘"]),
                ("施工方案编制与审批",
                 "依据试验参数编制详细施工组织设计与专项灌浆方案，报监理与业主审批后作为施工依据。",
                 "施工组织设计；专项施工方案",
                 "试验报告；设计规范；技术负责人", ["灌浆试验与参数确定"]),
                ("技术交底与培训",
                 "向施工班组讲解灌浆参数、工艺要点与质量标准，并进行现场示范操作，确保方案被正确执行。",
                 "技术交底记录；培训签到表",
                 "施工方案；技术负责人；现场样板段", ["施工方案编制与审批"]),
            ]),
            ("质量检验与控制", [
                ("施工过程质量抽检",
                 "对灌浆压力、浆液密度、注入量等关键指标进行旁站监督与抽样检测，发现偏差立即纠正。",
                 "质量检查记录；不合格项整改单",
                 "检测仪器；质检员；施工记录", ["灌浆施工作业"]),
                ("成果报告与验收",
                 "汇总施工记录与检测数据，编制灌浆成果分析报告，配合业主与监理完成竣工验收。",
                 "灌浆成果报告；验收签证",
                 "质量检测数据；施工记录；报告编制人员", ["施工过程质量抽检"]),
            ]),
        ]),
        ("施工运营部", [
            ("设备与材料管理", [
                ("设备调遣与维护",
                 "根据项目计划调配灌浆泵、钻机与搅拌设备，进场前完成检修与标定，确保设备状态满足施工要求。",
                 "设备进场清单；设备标定记录",
                 "灌浆设备；维修技师；运输车辆", ["施工方案编制与审批"]),
                ("浆材采购与验收",
                 "按试验确定的配比采购水泥、外加剂等灌浆材料，进场时进行质量检验与批次登记。",
                 "材料验收单；材料台账",
                 "合格供应商；材料员；检测设备", ["灌浆试验与参数确定"]),
            ]),
            ("现场施工作业", [
                ("钻孔造孔作业",
                 "按设计孔位与孔深进行钻孔，控制孔斜与孔深偏差，完成孔口管埋设与压水试验准备。",
                 "钻孔记录；孔位验收单",
                 "钻机；钻探班组；测量放样数据", ["设备调遣与维护"]),
                ("灌浆施工作业",
                 "按分段灌浆工艺进行压水试验与浆液灌注，实时记录压力、流量与注入量，达到结束标准后封孔。",
                 "灌浆施工记录；注浆量统计表",
                 "灌浆泵；浆液搅拌站；灌浆班组；浆材", ["钻孔造孔作业", "浆材采购与验收"]),
                ("现场安全与环保管理",
                 "落实施工现场安全交底与环保措施，管理浆液废浆处置与噪声控制，确保合规施工。",
                 "安全检查记录；废浆处置台账",
                 "安全员；环保设施；防护用品", ["设备调遣与维护"]),
                ("施工记录归档",
                 "整理钻孔与灌浆原始记录，形成完整施工档案，移交质量检验与结算环节使用。",
                 "施工档案；原始记录汇编",
                 "施工记录；资料员；档案管理系统", ["灌浆施工作业"]),
            ]),
        ]),
    ]

    d_order = r_order = t_order = 0
    for d_name, resps in data:
        d_order += 1
        conn.execute("INSERT INTO departments(name, sort_order) VALUES(?,?)", (d_name, d_order))
        d_id = conn.execute("SELECT id FROM departments WHERE name=?", (d_name,)).fetchone()[0]
        for r_name, tasks in resps:
            r_order += 1
            conn.execute("INSERT INTO responsibilities(dept_id, name, sort_order) VALUES(?,?,?)",
                         (d_id, r_name, r_order))
            r_id = conn.execute(
                "SELECT id FROM responsibilities WHERE dept_id=? AND name=?", (d_id, r_name)
            ).fetchone()[0]
            for t_name, desc, outputs, resources, preds in tasks:
                t_order += 1
                conn.execute(
                    "INSERT INTO tasks(resp_id,name,description,outputs,resources,predecessors,sort_order) "
                    "VALUES(?,?,?,?,?,?,?)",
                    (r_id, t_name, desc, outputs, resources, json.dumps(preds, ensure_ascii=False), t_order),
                )
    conn.commit()


# --------------------------------------------------------------- Data access
def fetch_rows(conn):
    """Flat rows, one per task, ordered by hierarchy."""
    q = """
    SELECT t.id AS task_id, t.name AS task, t.description, t.outputs, t.resources, t.predecessors,
           r.id AS resp_id, r.name AS responsibility,
           d.id AS dept_id, d.name AS department
    FROM tasks t
    JOIN responsibilities r ON r.id = t.resp_id
    JOIN departments d ON d.id = r.dept_id
    ORDER BY d.sort_order, r.sort_order, t.sort_order, t.id
    """
    rows = []
    for x in conn.execute(q).fetchall():
        y = dict(x)
        try:
            y["predecessors"] = json.loads(y["predecessors"])
        except (ValueError, TypeError):
            y["predecessors"] = []
        rows.append(y)
    return rows


def fetch_tree(conn):
    """Hierarchical view for the graph page."""
    depts = []
    for d in conn.execute("SELECT * FROM departments ORDER BY sort_order, id"):
        node = {"id": d["id"], "name": d["name"], "responsibilities": []}
        for r in conn.execute(
            "SELECT * FROM responsibilities WHERE dept_id=? ORDER BY sort_order, id", (d["id"],)
        ):
            rnode = {"id": r["id"], "name": r["name"], "tasks": []}
            for t in conn.execute(
                "SELECT * FROM tasks WHERE resp_id=? ORDER BY sort_order, id", (r["id"],)
            ):
                try:
                    preds = json.loads(t["predecessors"])
                except (ValueError, TypeError):
                    preds = []
                rnode["tasks"].append({
                    "id": t["id"], "name": t["name"], "description": t["description"],
                    "outputs": t["outputs"], "resources": t["resources"],
                    "predecessors": preds,
                })
            node["responsibilities"].append(rnode)
        depts.append(node)
    return depts


def ensure_resp(conn, dept_name, resp_name):
    d = conn.execute("SELECT id FROM departments WHERE name=?", (dept_name,)).fetchone()
    if not d:
        nxt = conn.execute("SELECT COALESCE(MAX(sort_order),0)+1 FROM departments").fetchone()[0]
        conn.execute("INSERT INTO departments(name,sort_order) VALUES(?,?)", (dept_name, nxt))
        d_id = conn.execute("SELECT id FROM departments WHERE name=?", (dept_name,)).fetchone()[0]
    else:
        d_id = d["id"]
    r = conn.execute(
        "SELECT id FROM responsibilities WHERE dept_id=? AND name=?", (d_id, resp_name)
    ).fetchone()
    if not r:
        nxt = conn.execute(
            "SELECT COALESCE(MAX(sort_order),0)+1 FROM responsibilities WHERE dept_id=?", (d_id,)
        ).fetchone()[0]
        conn.execute("INSERT INTO responsibilities(dept_id,name,sort_order) VALUES(?,?,?)",
                     (d_id, resp_name, nxt))
        r_id = conn.execute(
            "SELECT id FROM responsibilities WHERE dept_id=? AND name=?", (d_id, resp_name)
        ).fetchone()[0]
    else:
        r_id = r["id"]
    return r_id


# --------------------------------------------------------------------- APIs
@app.route("/")
def home():
    return send_from_directory("templates", "table.html")


@app.route("/table")
def table_page():
    return send_from_directory("templates", "table.html")


@app.route("/graph")
def graph_page():
    return send_from_directory("templates", "graph.html")


@app.route("/static/<path:filename>")
def static_files(filename):
    return send_from_directory("static", filename)


@app.route("/api/data", methods=["GET"])
def api_data():
    conn = db()
    result = {"rows": fetch_rows(conn), "tree": fetch_tree(conn)}
    conn.close()
    return jsonify(result)


@app.route("/api/rows", methods=["POST"])
def api_upsert_row():
    """Create or update one flat row. Payload mirrors /api/data rows."""
    p = request.get_json(force=True)
    required = ["department", "responsibility", "task"]
    for k in required:
        if not str(p.get(k, "")).strip():
            return jsonify({"ok": False, "error": f"missing field: {k}"}), 400
    conn = db()
    r_id = ensure_resp(conn, p["department"].strip(), p["responsibility"].strip())
    preds = p.get("predecessors", [])
    if isinstance(preds, str):
        preds = [s.strip() for s in preds.replace("，", ",").split(",") if s.strip()]
    payload = (
        p["task"].strip(), p.get("description", "").strip(), p.get("outputs", "").strip(),
        p.get("resources", "").strip(), json.dumps(preds, ensure_ascii=False),
    )
    old_name = None
    if p.get("task_id"):
        cur = conn.execute("SELECT name FROM tasks WHERE id=?", (p["task_id"],)).fetchone()
        if cur:
            old_name = cur["name"]
            conn.execute(
                "UPDATE tasks SET resp_id=?,name=?,description=?,outputs=?,resources=?,predecessors=? "
                "WHERE id=?", (r_id, *payload, p["task_id"])
            )
            task_id = p["task_id"]
        else:
            conn.execute(
                "INSERT INTO tasks(resp_id,name,description,outputs,resources,predecessors) "
                "VALUES(?,?,?,?,?,?)", (r_id, *payload)
            )
            task_id = conn.execute("SELECT last_insert_rowid()").fetchone()[0]
    else:
        nxt = conn.execute(
            "SELECT COALESCE(MAX(sort_order),0)+1 FROM tasks WHERE resp_id=?", (r_id,)
        ).fetchone()[0]
        conn.execute(
            "INSERT INTO tasks(resp_id,name,description,outputs,resources,predecessors,sort_order) "
            "VALUES(?,?,?,?,?,?,?)", (r_id, *payload, nxt)
        )
        task_id = conn.execute("SELECT last_insert_rowid()").fetchone()[0]

    # Keep predecessor references consistent when a task is renamed.
    if old_name and old_name != payload[0]:
        for t in conn.execute("SELECT id,name,predecessors FROM tasks WHERE id<>?", (task_id,)):
            try:
                pl = json.loads(t["predecessors"])
            except (ValueError, TypeError):
                continue
            if old_name in pl:
                pl = [payload[0] if x == old_name else x for x in pl]
                conn.execute("UPDATE tasks SET predecessors=? WHERE id=?",
                             (json.dumps(pl, ensure_ascii=False), t["id"]))
    conn.commit()
    row = next(r for r in fetch_rows(conn) if r["task_id"] == task_id)
    conn.close()
    return jsonify({"ok": True, "row": row})


@app.route("/api/rows/<int:task_id>", methods=["DELETE"])
def api_delete_row(task_id):
    conn = db()
    name = conn.execute("SELECT name FROM tasks WHERE id=?", (task_id,)).fetchone()
    if not name:
        conn.close()
        return jsonify({"ok": False, "error": "not found"}), 404
    conn.execute("DELETE FROM tasks WHERE id=?", (task_id,))
    # Remove dangling predecessor references.
    for t in conn.execute("SELECT id,predecessors FROM tasks").fetchall():
        try:
            pl = json.loads(t["predecessors"])
        except (ValueError, TypeError):
            continue
        if name["name"] in pl:
            pl = [x for x in pl if x != name["name"]]
            conn.execute("UPDATE tasks SET predecessors=? WHERE id=?",
                         (json.dumps(pl, ensure_ascii=False), t["id"]))
    conn.commit()
    conn.close()
    return jsonify({"ok": True})


@app.route("/api/reset", methods=["POST"])
def api_reset():
    conn = db()
    conn.executescript("DELETE FROM tasks; DELETE FROM responsibilities; DELETE FROM departments;")
    seed(conn)
    conn.close()
    return jsonify({"ok": True})


if __name__ == "__main__":
    init_db()
    app.run(host="127.0.0.1", port=8765, debug=False)
