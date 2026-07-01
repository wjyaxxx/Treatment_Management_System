from __future__ import annotations

import json
import mimetypes
from datetime import date, datetime
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, urlparse

import ai_client
import db


ROOT = Path(__file__).resolve().parent
STATIC = ROOT / "static"


def json_response(handler: BaseHTTPRequestHandler, data, status=200):
    payload = json.dumps(data, ensure_ascii=False, default=str).encode("utf-8")
    handler.send_response(status)
    handler.send_header("Content-Type", "application/json; charset=utf-8")
    handler.send_header("Content-Length", str(len(payload)))
    handler.end_headers()
    handler.wfile.write(payload)


def read_body(handler: BaseHTTPRequestHandler):
    length = int(handler.headers.get("Content-Length", "0"))
    if length == 0:
        return {}
    raw = handler.rfile.read(length).decode("utf-8")
    return json.loads(raw or "{}")


def status_factor(status: str) -> float:
    return {"idle": 0.88, "busy": 1.0, "cleaning": 1.25, "maintenance": 1.7}.get(status, 1.0)


def predict_wait(schedule_id, patient_type="first"):
    item = db.load_schedule_item(schedule_id)
    queue = item["booked"]
    type_factor = 1.18 if patient_type == "first" else 0.82
    minutes = round(queue * item["avg_minutes"] * type_factor * status_factor(item["room_status"]) / max(1, item["capacity"] / 5))
    confidence = max(62, min(94, 96 - abs(minutes - 25)))
    return {
        "schedule_id": schedule_id,
        "queue": queue,
        "estimated_wait": minutes,
        "confidence": confidence,
        "reason": f"基于当前队列 {queue} 人、{item['doctor_name']}平均问诊 {item['avg_minutes']} 分钟、诊室状态 {item['room_status']} 估算。",
    }


def recommend(payload):
    dept = payload.get("department", "resp")
    preferred = payload.get("preferredSlot", "")
    patient_type = payload.get("patientType", "first")
    target_date = payload.get("date") or date.today().isoformat()
    age = int(payload.get("age") or 35)
    candidates = []

    for item in db.candidate_schedule(target_date, dept):
        remaining = item["remaining"]
        wait = predict_wait(item["id"], patient_type)["estimated_wait"]
        peak = item["base_peak"]
        same_slot_bonus = 12 if preferred and item["slot"] == preferred else 0
        elderly_bonus = 8 if age >= 65 and peak < 1.0 else 0
        score = 100
        score -= wait * 0.9
        score -= peak * 10
        score -= item["current_load"] * 12
        score += remaining * 4
        score += item["rating"] * 3
        score += same_slot_bonus + elderly_bonus
        if patient_type == "followup":
            score += 5 if item["avg_minutes"] <= 10 else 0

        reason_parts = []
        if wait <= 20:
            reason_parts.append("预计等待较短")
        if peak < 1.0:
            reason_parts.append("避开高峰")
        if remaining >= 3:
            reason_parts.append("剩余号源充足")
        if elderly_bonus:
            reason_parts.append("更适合老年患者低峰就诊")
        if same_slot_bonus:
            reason_parts.append("符合患者偏好时段")
        if not reason_parts:
            reason_parts.append("综合等待时间、医生负载和号源余量较优")

        item["score"] = round(score, 1)
        item["estimated_wait"] = wait
        item["recommend_reason"] = "、".join(reason_parts)
        candidates.append(item)

    results = sorted(candidates, key=lambda x: x["score"], reverse=True)[:5]
    ai_summary = ai_client.enrich_recommendations(
        {
            "department": dept,
            "preferredSlot": preferred,
            "patientType": patient_type,
            "age": age,
            "date": target_date,
        },
        results,
    )
    return {"items": results, "ai_summary": ai_summary, "ai_enabled": ai_client.enabled()}


def dashboard(include_ai=True):
    target_date = date.today().isoformat()
    views = db.load_schedule(target_date)
    if not views:
        return {
            "today": target_date,
            "avg_pressure": 0,
            "avg_wait": 0,
            "rooms_idle": 0,
            "rooms_busy": 0,
            "departments": [],
            "suggestions": ["暂无排班数据，请先初始化测试数据库。"],
            "events": db.load_events(),
            "ai_enabled": ai_client.enabled(),
        }
    overview = db.load_overview()
    total_capacity = sum(v["capacity"] for v in views)
    total_booked = sum(v["booked"] for v in views)
    avg_pressure = total_booked / max(1, total_capacity)
    waits = [predict_wait(v["id"], "first")["estimated_wait"] for v in views[:18]]
    departments = []
    for dept in overview["departments"]:
        dept_views = [v for v in views if v["department_id"] == dept["id"]]
        if not dept_views:
            continue
        capacity = sum(v["capacity"] for v in dept_views)
        booked = sum(v["booked"] for v in dept_views)
        departments.append(
            {
                "id": dept["id"],
                "name": dept["name"],
                "pressure": round(booked / max(1, capacity), 2),
                "booked": booked,
                "capacity": capacity,
            }
        )
    rooms_idle = sum(1 for r in overview["rooms"] if r["status"] == "idle")
    rooms_busy = sum(1 for r in overview["rooms"] if r["status"] == "busy")
    suggestions = []
    for dept in departments:
        if dept["pressure"] >= 0.86:
            suggestions.append(f"{dept['name']} 拥堵指数较高，建议开放备用诊室或推荐患者选择下午低峰时段。")
    if not suggestions:
        suggestions.append("当前门诊压力总体可控，可维持现有排班并持续观察候诊队列。")
    result = {
        "today": target_date,
        "avg_pressure": round(avg_pressure, 2),
        "avg_wait": round(sum(waits) / max(1, len(waits))),
        "rooms_idle": rooms_idle,
        "rooms_busy": rooms_busy,
        "departments": departments,
        "suggestions": suggestions,
        "events": db.load_events(),
        "ai_enabled": ai_client.enabled(),
    }
    if include_ai:
        ai_suggestions = ai_client.management_advice({k: v for k, v in result.items() if k != "events"})
        if ai_suggestions:
            result["suggestions"] = ai_suggestions + suggestions
    return result


def leave_simulation(payload):
    doctor_id = payload.get("doctorId") or "d01"
    leave_date = payload.get("date") or date.today().isoformat()
    doctor = db.find_doctor(doctor_id)
    affected = [s for s in db.load_schedule(leave_date) if s["doctor_id"] == doctor_id and s["booked"] > 0]
    alternatives = []
    for item in affected[:5]:
        rec_payload = {
            "department": doctor["department"],
            "preferredSlot": item["slot"],
            "patientType": "followup",
            "date": leave_date,
            "age": 45,
        }
        recs = [r for r in recommend(rec_payload)["items"] if r["doctor_id"] != doctor_id]
        alternatives.append(
            {
                "original": item,
                "affected_patients": item["booked"],
                "recommendations": recs[:3],
            }
        )
    db.insert_event(f"{doctor['name']}请假影响分析", f"识别受影响排班 {len(affected)} 条，已生成自动改约建议。")
    return {"doctor": doctor, "date": leave_date, "affected_count": len(affected), "plans": alternatives}


class Handler(BaseHTTPRequestHandler):
    def do_GET(self):
        parsed = urlparse(self.path)
        path = parsed.path
        query = parse_qs(parsed.query)
        try:
            if path == "/api/overview":
                overview = db.load_overview()
                return json_response(self, {**overview, "dashboard": dashboard(include_ai=False)})
            if path == "/api/schedule":
                target_date = query.get("date", [date.today().isoformat()])[0]
                return json_response(self, db.load_schedule(target_date))
            if path == "/api/dashboard":
                return json_response(self, dashboard())
            if path.startswith("/api/wait/"):
                schedule_id = path.rsplit("/", 1)[-1]
                patient_type = query.get("patientType", ["first"])[0]
                return json_response(self, predict_wait(schedule_id, patient_type))
            if path == "/api/ai-status":
                return json_response(self, {"enabled": ai_client.enabled(), "model": ai_client.DEEPSEEK_MODEL})
            return self.serve_static(path)
        except Exception as exc:
            return json_response(self, {"error": str(exc), "type": type(exc).__name__}, 500)

    def do_POST(self):
        parsed = urlparse(self.path)
        payload = read_body(self)
        try:
            if parsed.path == "/api/recommend":
                return json_response(self, recommend(payload))
            if parsed.path == "/api/leave-simulate":
                return json_response(self, leave_simulation(payload))
            if parsed.path == "/api/room-status":
                room = db.update_room_status(payload.get("roomId"), payload.get("status"))
                return json_response(self, room)
            return json_response(self, {"error": "not found"}, 404)
        except Exception as exc:
            return json_response(self, {"error": str(exc), "type": type(exc).__name__}, 500)

    def serve_static(self, path):
        if path == "/":
            path = "/index.html"
        target = (STATIC / path.lstrip("/")).resolve()
        if not str(target).startswith(str(STATIC.resolve())) or not target.exists():
            return json_response(self, {"error": "not found"}, 404)
        content = target.read_bytes()
        content_type = mimetypes.guess_type(str(target))[0] or "application/octet-stream"
        self.send_response(200)
        self.send_header("Content-Type", content_type + ("; charset=utf-8" if content_type.startswith("text/") else ""))
        self.send_header("Content-Length", str(len(content)))
        self.end_headers()
        self.wfile.write(content)

    def log_message(self, fmt, *args):
        print("[%s] %s" % (datetime.now().strftime("%H:%M:%S"), fmt % args))


def main():
    db.ensure_ready()
    server = ThreadingHTTPServer(("127.0.0.1", 8000), Handler)
    print(f"Smart outpatient scheduling demo running at http://127.0.0.1:8000")
    print(f"SQL Server database: {db.SQL_SERVER}/{db.DB_NAME}")
    print(f"DeepSeek AI: {'enabled' if ai_client.enabled() else 'disabled'} ({ai_client.DEEPSEEK_MODEL})")
    print("Press Ctrl+C to stop.")
    server.serve_forever()


if __name__ == "__main__":
    main()
