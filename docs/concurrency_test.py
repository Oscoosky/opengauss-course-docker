# -*- coding: utf-8 -*-
"""并发选课验证：容量=1 的课程，8 个学生同时抢，验证不会超选"""
import json
import threading
import urllib.request
import urllib.error

BASE = "http://localhost:8080/api"


def call(method, path, body=None):
    data = json.dumps(body).encode() if body is not None else None
    req = urllib.request.Request(BASE + path, data=data, method=method,
                                 headers={"Content-Type": "application/json"})
    try:
        with urllib.request.urlopen(req, timeout=15) as r:
            return r.status, json.loads(r.read().decode() or "null")
    except urllib.error.HTTPError as e:
        return e.code, json.loads(e.read().decode() or "null")


status, course = call("POST", "/courses", {
    "code": "CONC901", "title": "并发测试课", "teacher": "测试", "credits": 1.0, "capacity": 1})
assert status == 201, (status, course)
cid = course["id"]
print("course id =", cid, "capacity = 1")

results = []
lock = threading.Lock()


def worker(sid, barrier):
    barrier.wait()
    st, body = call("POST", "/enrollments", {"student_id": sid, "course_id": cid})
    with lock:
        results.append((sid, st, (body or {}).get("detail", "ok")))


barrier = threading.Barrier(8)
threads = [threading.Thread(target=worker, args=(sid, barrier)) for sid in range(1, 9)]
for t in threads:
    t.start()
for t in threads:
    t.join()

ok = [r for r in results if r[1] == 201]
conflict = [r for r in results if r[1] == 409]
other = [r for r in results if r[1] not in (201, 409)]
print(f"成功 {len(ok)} 个，409 拒绝 {len(conflict)} 个，其他 {len(other)} 个")
for sid, st, detail in sorted(results):
    print(f"  student {sid}: {st} {detail}")

st, roster = call("GET", f"/courses/{cid}/enrollments")
print("最终名单人数:", len(roster), "->", [x["student_no"] for x in roster])
print("数据库最终 enrolled =", len(roster), "（容量 1）")

call("DELETE", f"/courses/{cid}")
print("已清理测试课程")
