from __future__ import annotations

from copy import deepcopy
from datetime import date, datetime, timedelta


DEPARTMENTS = [
    {"id": "resp", "name": "呼吸内科", "floor": "2F", "peak_factor": 1.32},
    {"id": "cardio", "name": "心内科", "floor": "3F", "peak_factor": 1.12},
    {"id": "endo", "name": "内分泌科", "floor": "3F", "peak_factor": 0.96},
    {"id": "pedia", "name": "儿科", "floor": "4F", "peak_factor": 1.28},
]


DOCTORS = [
    {
        "id": "d01",
        "name": "张敏",
        "department": "resp",
        "title": "主任医师",
        "specialty": "慢阻肺、哮喘、呼吸道感染",
        "avg_minutes": 11,
        "daily_limit": 42,
        "current_load": 0.82,
        "rating": 4.8,
        "available": True,
    },
    {
        "id": "d02",
        "name": "李强",
        "department": "resp",
        "title": "副主任医师",
        "specialty": "肺炎、慢性咳嗽、发热门诊",
        "avg_minutes": 9,
        "daily_limit": 48,
        "current_load": 0.68,
        "rating": 4.6,
        "available": True,
    },
    {
        "id": "d03",
        "name": "周婧",
        "department": "cardio",
        "title": "主任医师",
        "specialty": "高血压、冠心病、心律失常",
        "avg_minutes": 13,
        "daily_limit": 36,
        "current_load": 0.74,
        "rating": 4.9,
        "available": True,
    },
    {
        "id": "d04",
        "name": "王磊",
        "department": "endo",
        "title": "副主任医师",
        "specialty": "糖尿病、甲状腺疾病、慢病复诊",
        "avg_minutes": 10,
        "daily_limit": 44,
        "current_load": 0.61,
        "rating": 4.5,
        "available": True,
    },
    {
        "id": "d05",
        "name": "赵倩",
        "department": "pedia",
        "title": "主治医师",
        "specialty": "儿童发热、咳嗽、腹泻",
        "avg_minutes": 8,
        "daily_limit": 54,
        "current_load": 0.91,
        "rating": 4.7,
        "available": True,
    },
    {
        "id": "d06",
        "name": "陈浩",
        "department": "resp",
        "title": "主治医师",
        "specialty": "复诊、普通呼吸道疾病、报告解读",
        "avg_minutes": 7,
        "daily_limit": 56,
        "current_load": 0.52,
        "rating": 4.4,
        "available": True,
    },
]


ROOMS = [
    {"id": "r201", "name": "201诊室", "department": "resp", "floor": "2F", "status": "busy", "equipment": "雾化、血氧"},
    {"id": "r202", "name": "202诊室", "department": "resp", "floor": "2F", "status": "idle", "equipment": "普通诊室"},
    {"id": "r301", "name": "301诊室", "department": "cardio", "floor": "3F", "status": "busy", "equipment": "心电图"},
    {"id": "r302", "name": "302诊室", "department": "endo", "floor": "3F", "status": "cleaning", "equipment": "普通诊室"},
    {"id": "r401", "name": "401诊室", "department": "pedia", "floor": "4F", "status": "busy", "equipment": "儿童候诊区"},
    {"id": "r402", "name": "402备用诊室", "department": "pedia", "floor": "4F", "status": "idle", "equipment": "备用诊室"},
]


TIME_SLOTS = [
    {"id": "08:00", "label": "08:00-08:30", "base_peak": 1.45},
    {"id": "08:30", "label": "08:30-09:00", "base_peak": 1.62},
    {"id": "09:00", "label": "09:00-09:30", "base_peak": 1.75},
    {"id": "09:30", "label": "09:30-10:00", "base_peak": 1.58},
    {"id": "10:00", "label": "10:00-10:30", "base_peak": 1.34},
    {"id": "10:30", "label": "10:30-11:00", "base_peak": 1.18},
    {"id": "14:00", "label": "14:00-14:30", "base_peak": 0.92},
    {"id": "14:30", "label": "14:30-15:00", "base_peak": 0.84},
    {"id": "15:00", "label": "15:00-15:30", "base_peak": 0.78},
    {"id": "15:30", "label": "15:30-16:00", "base_peak": 0.72},
]


def _weekday_factor(target: date) -> float:
    if target.weekday() == 0:
        return 1.22
    if target.weekday() in (5, 6):
        return 0.78
    return 1.0


def _make_schedule():
    today = date.today()
    schedules = []
    room_by_dept = {
        "resp": ["r201", "r202"],
        "cardio": ["r301"],
        "endo": ["r302"],
        "pedia": ["r401", "r402"],
    }
    for day_offset in range(5):
        current = today + timedelta(days=day_offset)
        day_factor = _weekday_factor(current)
        for doctor in DOCTORS:
            dept = next(d for d in DEPARTMENTS if d["id"] == doctor["department"])
            for index, slot in enumerate(TIME_SLOTS):
                if doctor["id"] == "d03" and slot["id"] in {"15:00", "15:30"}:
                    continue
                if doctor["id"] == "d04" and slot["id"].startswith("08"):
                    continue
                room_id = room_by_dept[doctor["department"]][index % len(room_by_dept[doctor["department"]])]
                capacity = max(5, round(doctor["daily_limit"] / 10))
                demand_score = slot["base_peak"] * dept["peak_factor"] * day_factor
                booked = min(capacity, max(1, round(capacity * min(1.0, demand_score * 0.62 + doctor["current_load"] * 0.22))))
                schedules.append(
                    {
                        "id": f"s-{current.isoformat()}-{doctor['id']}-{slot['id']}",
                        "date": current.isoformat(),
                        "slot": slot["id"],
                        "slot_label": slot["label"],
                        "doctor_id": doctor["id"],
                        "room_id": room_id,
                        "capacity": capacity,
                        "booked": booked,
                        "status": "published",
                    }
                )
    return schedules


STATE = {
    "departments": deepcopy(DEPARTMENTS),
    "doctors": deepcopy(DOCTORS),
    "rooms": deepcopy(ROOMS),
    "slots": deepcopy(TIME_SLOTS),
    "schedule": _make_schedule(),
    "events": [
        {
            "time": datetime.now().strftime("%H:%M"),
            "title": "呼吸内科上午高峰预警",
            "detail": "09:00-10:00 时段预测候诊压力较高，建议开放202诊室作为分流诊室。",
        },
        {
            "time": (datetime.now() - timedelta(minutes=18)).strftime("%H:%M"),
            "title": "401诊室状态变更",
            "detail": "儿科诊室进入占用中，当前队列预计等待 28 分钟。",
        },
    ],
}


def get_state():
    return STATE

