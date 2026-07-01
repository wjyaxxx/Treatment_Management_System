from __future__ import annotations

import os
from contextlib import contextmanager
from datetime import date, datetime, timedelta

import pyodbc


DB_NAME = os.getenv("SCHEDULING_DB_NAME", "SmartHospitalSchedulingDemo")
SQL_SERVER = os.getenv("SCHEDULING_SQL_SERVER", "localhost")
SQL_DRIVER = os.getenv("SCHEDULING_SQL_DRIVER", "ODBC Driver 18 for SQL Server")


def _connection_string(database: str) -> str:
    return (
        f"DRIVER={{{SQL_DRIVER}}};"
        f"SERVER={SQL_SERVER};"
        f"DATABASE={database};"
        "Trusted_Connection=yes;"
        "Encrypt=no;"
        "TrustServerCertificate=yes;"
    )


@contextmanager
def connect(database: str = DB_NAME):
    conn = pyodbc.connect(_connection_string(database), autocommit=False)
    try:
        yield conn
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


def dict_rows(cursor):
    columns = [c[0] for c in cursor.description]
    return [dict(zip(columns, row)) for row in cursor.fetchall()]


def scalar(cursor, default=0):
    row = cursor.fetchone()
    return row[0] if row else default


def ensure_database():
    master = pyodbc.connect(_connection_string("master"), autocommit=True)
    try:
        cur = master.cursor()
        cur.execute(
            """
            IF DB_ID(?) IS NULL
            BEGIN
                DECLARE @sql nvarchar(max) = N'CREATE DATABASE ' + QUOTENAME(?);
                EXEC(@sql);
            END
            """,
            DB_NAME,
            DB_NAME,
        )
    finally:
        master.close()


def init_schema_and_seed():
    ensure_database()
    with connect() as conn:
        cur = conn.cursor()
        cur.execute(
            """
            IF OBJECT_ID('dbo.sh_events', 'U') IS NOT NULL DROP TABLE dbo.sh_events;
            IF OBJECT_ID('dbo.sh_schedule', 'U') IS NOT NULL DROP TABLE dbo.sh_schedule;
            IF OBJECT_ID('dbo.sh_rooms', 'U') IS NOT NULL DROP TABLE dbo.sh_rooms;
            IF OBJECT_ID('dbo.sh_doctors', 'U') IS NOT NULL DROP TABLE dbo.sh_doctors;
            IF OBJECT_ID('dbo.sh_departments', 'U') IS NOT NULL DROP TABLE dbo.sh_departments;
            IF OBJECT_ID('dbo.sh_slots', 'U') IS NOT NULL DROP TABLE dbo.sh_slots;

            CREATE TABLE dbo.sh_departments (
                id nvarchar(20) NOT NULL PRIMARY KEY,
                name nvarchar(50) NOT NULL,
                floor nvarchar(20) NOT NULL,
                peak_factor float NOT NULL
            );

            CREATE TABLE dbo.sh_doctors (
                id nvarchar(20) NOT NULL PRIMARY KEY,
                name nvarchar(50) NOT NULL,
                department_id nvarchar(20) NOT NULL,
                title nvarchar(50) NOT NULL,
                specialty nvarchar(200) NOT NULL,
                avg_minutes int NOT NULL,
                daily_limit int NOT NULL,
                current_load float NOT NULL,
                rating float NOT NULL,
                available bit NOT NULL,
                CONSTRAINT FK_sh_doctors_dept FOREIGN KEY (department_id) REFERENCES dbo.sh_departments(id)
            );

            CREATE TABLE dbo.sh_rooms (
                id nvarchar(20) NOT NULL PRIMARY KEY,
                name nvarchar(50) NOT NULL,
                department_id nvarchar(20) NOT NULL,
                floor nvarchar(20) NOT NULL,
                status nvarchar(20) NOT NULL,
                equipment nvarchar(120) NOT NULL,
                CONSTRAINT FK_sh_rooms_dept FOREIGN KEY (department_id) REFERENCES dbo.sh_departments(id)
            );

            CREATE TABLE dbo.sh_slots (
                id nvarchar(20) NOT NULL PRIMARY KEY,
                label nvarchar(30) NOT NULL,
                base_peak float NOT NULL
            );

            CREATE TABLE dbo.sh_schedule (
                id nvarchar(120) NOT NULL PRIMARY KEY,
                schedule_date date NOT NULL,
                slot_id nvarchar(20) NOT NULL,
                doctor_id nvarchar(20) NOT NULL,
                room_id nvarchar(20) NOT NULL,
                capacity int NOT NULL,
                booked int NOT NULL,
                status nvarchar(20) NOT NULL,
                CONSTRAINT FK_sh_schedule_slot FOREIGN KEY (slot_id) REFERENCES dbo.sh_slots(id),
                CONSTRAINT FK_sh_schedule_doctor FOREIGN KEY (doctor_id) REFERENCES dbo.sh_doctors(id),
                CONSTRAINT FK_sh_schedule_room FOREIGN KEY (room_id) REFERENCES dbo.sh_rooms(id)
            );

            CREATE TABLE dbo.sh_events (
                id int IDENTITY(1,1) NOT NULL PRIMARY KEY,
                event_time datetime2 NOT NULL,
                title nvarchar(100) NOT NULL,
                detail nvarchar(500) NOT NULL
            );
            """
        )

        departments = [
            ("resp", "呼吸内科", "2F", 1.32),
            ("cardio", "心内科", "3F", 1.12),
            ("endo", "内分泌科", "3F", 0.96),
            ("pedia", "儿科", "4F", 1.28),
        ]
        doctors = [
            ("d01", "张敏", "resp", "主任医师", "慢阻肺、哮喘、呼吸道感染", 11, 42, 0.82, 4.8, 1),
            ("d02", "李强", "resp", "副主任医师", "肺炎、慢性咳嗽、发热门诊", 9, 48, 0.68, 4.6, 1),
            ("d03", "周婧", "cardio", "主任医师", "高血压、冠心病、心律失常", 13, 36, 0.74, 4.9, 1),
            ("d04", "王磊", "endo", "副主任医师", "糖尿病、甲状腺疾病、慢病复诊", 10, 44, 0.61, 4.5, 1),
            ("d05", "赵倩", "pedia", "主治医师", "儿童发热、咳嗽、腹泻", 8, 54, 0.91, 4.7, 1),
            ("d06", "陈浩", "resp", "主治医师", "复诊、普通呼吸道疾病、报告解读", 7, 56, 0.52, 4.4, 1),
        ]
        rooms = [
            ("r201", "201诊室", "resp", "2F", "busy", "雾化、血氧"),
            ("r202", "202诊室", "resp", "2F", "idle", "普通诊室"),
            ("r301", "301诊室", "cardio", "3F", "busy", "心电图"),
            ("r302", "302诊室", "endo", "3F", "cleaning", "普通诊室"),
            ("r401", "401诊室", "pedia", "4F", "busy", "儿童候诊区"),
            ("r402", "402备用诊室", "pedia", "4F", "idle", "备用诊室"),
        ]
        slots = [
            ("08:00", "08:00-08:30", 1.45),
            ("08:30", "08:30-09:00", 1.62),
            ("09:00", "09:00-09:30", 1.75),
            ("09:30", "09:30-10:00", 1.58),
            ("10:00", "10:00-10:30", 1.34),
            ("10:30", "10:30-11:00", 1.18),
            ("14:00", "14:00-14:30", 0.92),
            ("14:30", "14:30-15:00", 0.84),
            ("15:00", "15:00-15:30", 0.78),
            ("15:30", "15:30-16:00", 0.72),
        ]

        cur.executemany("INSERT INTO dbo.sh_departments VALUES (?, ?, ?, ?)", departments)
        cur.executemany("INSERT INTO dbo.sh_doctors VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)", doctors)
        cur.executemany("INSERT INTO dbo.sh_rooms VALUES (?, ?, ?, ?, ?, ?)", rooms)
        cur.executemany("INSERT INTO dbo.sh_slots VALUES (?, ?, ?)", slots)

        dept_peak = {d[0]: d[3] for d in departments}
        room_by_dept = {
            "resp": ["r201", "r202"],
            "cardio": ["r301"],
            "endo": ["r302"],
            "pedia": ["r401", "r402"],
        }
        today = date.today()
        schedule_rows = []
        for day_offset in range(5):
            current = today + timedelta(days=day_offset)
            weekday_factor = 1.22 if current.weekday() == 0 else 0.78 if current.weekday() in (5, 6) else 1.0
            for doctor in doctors:
                doctor_id, _, dept_id, _, _, _, daily_limit, current_load, _, available = doctor
                if not available:
                    continue
                for index, slot in enumerate(slots):
                    slot_id, _, base_peak = slot
                    if doctor_id == "d03" and slot_id in {"15:00", "15:30"}:
                        continue
                    if doctor_id == "d04" and slot_id.startswith("08"):
                        continue
                    room_id = room_by_dept[dept_id][index % len(room_by_dept[dept_id])]
                    capacity = max(5, round(daily_limit / 10))
                    demand_score = base_peak * dept_peak[dept_id] * weekday_factor
                    booked = min(capacity, max(1, round(capacity * min(1.0, demand_score * 0.62 + current_load * 0.22))))
                    schedule_rows.append(
                        (
                            f"s-{current.isoformat()}-{doctor_id}-{slot_id}",
                            current,
                            slot_id,
                            doctor_id,
                            room_id,
                            capacity,
                            booked,
                            "published",
                        )
                    )
        cur.executemany("INSERT INTO dbo.sh_schedule VALUES (?, ?, ?, ?, ?, ?, ?, ?)", schedule_rows)
        cur.executemany(
            "INSERT INTO dbo.sh_events(event_time, title, detail) VALUES (?, ?, ?)",
            [
                (datetime.now(), "呼吸内科上午高峰预警", "09:00-10:00 时段预测候诊压力较高，建议开放202诊室作为分流诊室。"),
                (datetime.now() - timedelta(minutes=18), "401诊室状态变更", "儿科诊室进入占用中，当前队列预计等待 28 分钟。"),
            ],
        )


def ensure_ready():
    ensure_database()
    with connect() as conn:
        cur = conn.cursor()
        cur.execute("SELECT COUNT(*) FROM INFORMATION_SCHEMA.TABLES WHERE TABLE_NAME = 'sh_schedule'")
        exists = cur.fetchone()[0] > 0
    if not exists:
        init_schema_and_seed()


def load_overview():
    with connect() as conn:
        cur = conn.cursor()
        cur.execute("SELECT id, name, floor, peak_factor FROM dbo.sh_departments ORDER BY id")
        departments = dict_rows(cur)
        cur.execute(
            """
            SELECT id, name, department_id AS department, title, specialty, avg_minutes,
                   daily_limit, current_load, rating, CAST(available AS int) AS available
            FROM dbo.sh_doctors ORDER BY id
            """
        )
        doctors = dict_rows(cur)
        for row in doctors:
            row["available"] = bool(row["available"])
        cur.execute("SELECT id, name, department_id AS department, floor, status, equipment FROM dbo.sh_rooms ORDER BY id")
        rooms = dict_rows(cur)
        cur.execute("SELECT id, label, base_peak FROM dbo.sh_slots ORDER BY id")
        slots = dict_rows(cur)
    return {"departments": departments, "doctors": doctors, "rooms": rooms, "slots": slots}


def load_schedule(schedule_date: str):
    with connect() as conn:
        cur = conn.cursor()
        cur.execute(
            """
            SELECT s.id, CONVERT(nvarchar(10), s.schedule_date, 23) AS [date],
                   s.slot_id AS slot, sl.label AS slot_label,
                   s.doctor_id, d.name AS doctor_name, d.title AS doctor_title,
                   d.department_id AS department_id, dep.name AS department,
                   d.specialty, d.avg_minutes, d.current_load, d.rating,
                   s.room_id, r.name AS room_name, r.status AS room_status,
                   s.capacity, s.booked, s.status,
                   s.capacity - s.booked AS remaining,
                   CAST(s.booked AS float) / NULLIF(s.capacity, 0) AS pressure
            FROM dbo.sh_schedule s
            JOIN dbo.sh_slots sl ON s.slot_id = sl.id
            JOIN dbo.sh_doctors d ON s.doctor_id = d.id
            JOIN dbo.sh_departments dep ON d.department_id = dep.id
            JOIN dbo.sh_rooms r ON s.room_id = r.id
            WHERE s.schedule_date = ?
            ORDER BY s.slot_id, dep.name, d.name
            """,
            schedule_date,
        )
        return dict_rows(cur)


def load_schedule_item(schedule_id: str):
    with connect() as conn:
        cur = conn.cursor()
        cur.execute(
            """
            SELECT s.id, CONVERT(nvarchar(10), s.schedule_date, 23) AS [date],
                   s.slot_id AS slot, sl.label AS slot_label, sl.base_peak,
                   s.doctor_id, d.name AS doctor_name, d.title AS doctor_title,
                   d.department_id AS department_id, dep.name AS department,
                   d.specialty, d.avg_minutes, d.current_load, d.rating,
                   s.room_id, r.name AS room_name, r.status AS room_status,
                   s.capacity, s.booked, s.status,
                   s.capacity - s.booked AS remaining,
                   CAST(s.booked AS float) / NULLIF(s.capacity, 0) AS pressure
            FROM dbo.sh_schedule s
            JOIN dbo.sh_slots sl ON s.slot_id = sl.id
            JOIN dbo.sh_doctors d ON s.doctor_id = d.id
            JOIN dbo.sh_departments dep ON d.department_id = dep.id
            JOIN dbo.sh_rooms r ON s.room_id = r.id
            WHERE s.id = ?
            """,
            schedule_id,
        )
        rows = dict_rows(cur)
        if not rows:
            raise KeyError(schedule_id)
        return rows[0]


def candidate_schedule(schedule_date: str, department: str):
    with connect() as conn:
        cur = conn.cursor()
        cur.execute(
            """
            SELECT s.id, CONVERT(nvarchar(10), s.schedule_date, 23) AS [date],
                   s.slot_id AS slot, sl.label AS slot_label, sl.base_peak,
                   s.doctor_id, d.name AS doctor_name, d.title AS doctor_title,
                   d.department_id AS department_id, dep.name AS department,
                   d.specialty, d.avg_minutes, d.current_load, d.rating,
                   s.room_id, r.name AS room_name, r.status AS room_status,
                   s.capacity, s.booked, s.status,
                   s.capacity - s.booked AS remaining,
                   CAST(s.booked AS float) / NULLIF(s.capacity, 0) AS pressure
            FROM dbo.sh_schedule s
            JOIN dbo.sh_slots sl ON s.slot_id = sl.id
            JOIN dbo.sh_doctors d ON s.doctor_id = d.id
            JOIN dbo.sh_departments dep ON d.department_id = dep.id
            JOIN dbo.sh_rooms r ON s.room_id = r.id
            WHERE s.schedule_date = ? AND d.department_id = ? AND d.available = 1
                  AND r.status <> 'maintenance' AND s.capacity > s.booked
            ORDER BY s.slot_id, d.current_load
            """,
            schedule_date,
            department,
        )
        return dict_rows(cur)


def load_events(limit=8):
    with connect() as conn:
        cur = conn.cursor()
        cur.execute(
            f"""
            SELECT TOP ({int(limit)}) FORMAT(event_time, 'HH:mm') AS [time], title, detail
            FROM dbo.sh_events
            ORDER BY event_time DESC, id DESC
            """
        )
        return dict_rows(cur)


def insert_event(title: str, detail: str):
    with connect() as conn:
        conn.cursor().execute(
            "INSERT INTO dbo.sh_events(event_time, title, detail) VALUES (?, ?, ?)",
            datetime.now(),
            title,
            detail,
        )


def update_room_status(room_id: str, status: str):
    with connect() as conn:
        cur = conn.cursor()
        cur.execute("SELECT name, status FROM dbo.sh_rooms WHERE id = ?", room_id)
        row = cur.fetchone()
        if not row:
            raise KeyError(room_id)
        name, old_status = row
        cur.execute("UPDATE dbo.sh_rooms SET status = ? WHERE id = ?", status, room_id)
        cur.execute(
            "INSERT INTO dbo.sh_events(event_time, title, detail) VALUES (?, ?, ?)",
            datetime.now(),
            f"{name}状态更新",
            f"诊室状态由 {old_status} 调整为 {status}，候诊预测将自动重算。",
        )
        return {"id": room_id, "name": name, "status": status, "old_status": old_status}


def find_doctor(doctor_id: str):
    with connect() as conn:
        cur = conn.cursor()
        cur.execute(
            """
            SELECT id, name, department_id AS department, title, specialty, avg_minutes,
                   daily_limit, current_load, rating, CAST(available AS int) AS available
            FROM dbo.sh_doctors WHERE id = ?
            """,
            doctor_id,
        )
        rows = dict_rows(cur)
        if not rows:
            raise KeyError(doctor_id)
        rows[0]["available"] = bool(rows[0]["available"])
        return rows[0]

