const state = {
  overview: null,
  selectedDate: new Date().toISOString().slice(0, 10),
};

const titles = {
  patient: ["患者智能服务", "接入DeepSeek后，根据患者偏好、候诊压力和医生负载生成可解释推荐。"],
  schedule: ["智能排班", "展示医生、诊室、时段、号源压力和高峰分流建议。"],
  rooms: ["诊室看板", "实时查看诊室状态，并演示状态变更如何影响候诊预测。"],
  leave: ["停诊改约", "模拟医生请假后，系统自动识别受影响患者并推荐改约方案。"],
  dashboard: ["管理驾驶舱", "用等待时间、拥堵指数、诊室利用率和医生负载支持管理决策。"],
};

async function api(path, options = {}) {
  const res = await fetch(path, {
    headers: { "Content-Type": "application/json" },
    ...options,
  });
  if (!res.ok) throw new Error(await res.text());
  return res.json();
}

function $(id) {
  return document.getElementById(id);
}

function statusText(status) {
  return {
    idle: "空闲",
    busy: "占用中",
    cleaning: "清洁中",
    maintenance: "维护中",
  }[status] || status;
}

function pressureText(value) {
  if (value >= 0.88) return "高峰";
  if (value >= 0.72) return "偏高";
  return "平稳";
}

function departmentName(id) {
  return state.overview.departments.find((d) => d.id === id)?.name || id;
}

function switchView(view) {
  document.querySelectorAll(".nav").forEach((b) => b.classList.toggle("active", b.dataset.view === view));
  document.querySelectorAll(".view").forEach((v) => v.classList.toggle("active", v.id === view));
  $("pageTitle").textContent = titles[view][0];
  $("pageSubtitle").textContent = titles[view][1];
  if (view === "schedule") renderSchedule();
  if (view === "rooms") renderRooms();
  if (view === "dashboard") renderDashboard();
}

function fillSelects() {
  $("recDepartment").innerHTML = state.overview.departments.map((d) => `<option value="${d.id}">${d.name}</option>`).join("");
  $("preferredSlot").innerHTML = state.overview.slots.map((s) => `<option value="${s.id}">${s.label}</option>`).join("");
  $("leaveDoctor").innerHTML = state.overview.doctors
    .map((d) => `<option value="${d.id}">${d.name} - ${departmentName(d.department)}</option>`)
    .join("");
}

function renderMetrics() {
  const dash = state.overview.dashboard;
  $("avgWait").textContent = dash.avg_wait;
  $("peakPressure").textContent = pressureText(dash.avg_pressure);
  $("idleRooms").textContent = dash.rooms_idle;
}

async function generateRecommendations() {
  $("aiSummary").textContent = "AI正在分析患者画像、候诊压力和候选排班...";
  const payload = {
    department: $("recDepartment").value,
    preferredSlot: $("preferredSlot").value,
    patientType: $("patientType").value,
    age: $("patientAge").value,
    date: state.selectedDate,
  };
  const data = await api("/api/recommend", { method: "POST", body: JSON.stringify(payload) });
  const rows = data.items || [];
  $("aiSummary").textContent = data.ai_summary || "当前推荐由本地规则模型生成。";
  $("recommendations").innerHTML =
    rows
      .map(
        (r, idx) => `
        <article class="card">
          <div class="tag-row">
            <span class="tag good">推荐 ${idx + 1}</span>
            <span class="tag ${r.pressure >= 0.85 ? "warn" : "good"}">${pressureText(r.pressure)}</span>
          </div>
          <h4>${r.slot_label} · ${r.doctor_name}</h4>
          <p class="muted">${r.department} / ${r.room_name} / ${r.doctor_title}</p>
          <p>${r.specialty}</p>
          <div class="tag-row">
            <span class="tag">预计等待 ${r.estimated_wait} 分钟</span>
            <span class="tag">剩余 ${r.remaining} 号</span>
            <span class="tag">AI评分 ${r.score}</span>
          </div>
          <strong>${r.recommend_reason}</strong>
        </article>`
      )
      .join("") || `<p class="muted">当前条件下无可推荐号源，请调整科室或时段。</p>`;
}

async function renderSchedule() {
  const rows = await api(`/api/schedule?date=${state.selectedDate}`);
  $("scheduleGrid").innerHTML = rows
    .slice(0, 30)
    .map((r) => {
      const level = r.pressure >= 0.86 ? "hot" : r.pressure >= 0.72 ? "mid" : "";
      return `
      <div class="schedule-item ${level}">
        <strong>${r.slot_label}</strong>
        <p>${r.doctor_name} · ${r.department}</p>
        <p class="muted">${r.room_name} / ${r.doctor_title}</p>
        <p>预约 ${r.booked}/${r.capacity}，剩余 ${r.remaining}</p>
        <span class="tag ${level === "hot" ? "warn" : "good"}">${pressureText(r.pressure)}</span>
      </div>`;
    })
    .join("");
}

async function renderRooms() {
  const data = await api("/api/overview");
  state.overview = data;
  $("roomBoard").innerHTML = data.rooms
    .map(
      (room) => `
      <article class="room">
        <h3>${room.name}</h3>
        <p>${departmentName(room.department)} · ${room.floor}</p>
        <p class="muted">${room.equipment}</p>
        <p class="room-status status-${room.status}">${statusText(room.status)}</p>
        <select data-room="${room.id}">
          ${["idle", "busy", "cleaning", "maintenance"]
            .map((s) => `<option value="${s}" ${room.status === s ? "selected" : ""}>${statusText(s)}</option>`)
            .join("")}
        </select>
      </article>`
    )
    .join("");
  document.querySelectorAll("#roomBoard select").forEach((sel) => {
    sel.addEventListener("change", async () => {
      await api("/api/room-status", {
        method: "POST",
        body: JSON.stringify({ roomId: sel.dataset.room, status: sel.value }),
      });
      state.overview = await api("/api/overview");
      renderRooms();
    });
  });
}

async function simulateLeave() {
  const data = await api("/api/leave-simulate", {
    method: "POST",
    body: JSON.stringify({ doctorId: $("leaveDoctor").value, date: state.selectedDate }),
  });
  $("leavePlans").innerHTML =
    data.plans
      .map(
        (plan) => `
      <article class="plan">
        <h4>原排班：${plan.original.slot_label} · ${plan.original.doctor_name} · ${plan.original.room_name}</h4>
        <p class="muted">受影响患者 ${plan.affected_patients} 人</p>
        <div class="cards">
          ${plan.recommendations
            .map(
              (r) => `
            <div class="card">
              <h4>${r.slot_label} · ${r.doctor_name}</h4>
              <p>${r.room_name} / 预计等待 ${r.estimated_wait} 分钟</p>
              <strong>${r.recommend_reason}</strong>
            </div>`
            )
            .join("")}
        </div>
      </article>`
      )
      .join("") || `<p class="muted">该医生今日没有受影响排班。</p>`;
}

async function renderDashboard() {
  const dash = await api("/api/dashboard");
  $("dashWait").textContent = dash.avg_wait;
  $("dashPressure").textContent = dash.avg_pressure;
  $("dashBusy").textContent = dash.rooms_busy;
  $("dashIdle").textContent = dash.rooms_idle;
  $("aiStatus").textContent = dash.ai_enabled ? "DeepSeek AI 已接入：管理建议由AI结合实时指标生成。" : "DeepSeek AI 未启用：当前展示本地规则建议。";
  $("deptPressure").innerHTML = dash.departments
    .map(
      (d) => `
      <div class="bar">
        <span style="width:${Math.max(12, d.pressure * 100)}%">${d.name} ${Math.round(d.pressure * 100)}%</span>
      </div>`
    )
    .join("");
  $("suggestions").innerHTML = dash.suggestions.map((s) => `<li>${s}</li>`).join("");
  $("events").innerHTML = dash.events
    .map((e) => `<div class="event"><strong>${e.time} ${e.title}</strong><p class="muted">${e.detail}</p></div>`)
    .join("");
}

async function init() {
  state.overview = await api("/api/overview");
  fillSelects();
  renderMetrics();
  await generateRecommendations();
  document.querySelectorAll(".nav").forEach((b) => b.addEventListener("click", () => switchView(b.dataset.view)));
  $("recommendBtn").addEventListener("click", generateRecommendations);
  $("leaveBtn").addEventListener("click", simulateLeave);
}

init().catch((err) => {
  console.error(err);
  alert("应用加载失败：" + err.message);
});
