const state = {
  page: 1,
  perPage: 100,
  total: 0,
};

// ------------------------------------------------------------- utilities --

function formatMoney(v) {
  const n = Number(v) || 0;
  return n.toLocaleString("ru-RU", { minimumFractionDigits: 2, maximumFractionDigits: 2 }) + " soʻm";
}

function showToast(msg, isError) {
  const t = document.getElementById("toast");
  t.textContent = msg;
  t.className = "toast" + (isError ? " error" : "");
  t.style.display = "block";
  setTimeout(() => { t.style.display = "none"; }, 3500);
}

function debounce(fn, delay) {
  let timer = null;
  return (...args) => {
    clearTimeout(timer);
    timer = setTimeout(() => fn(...args), delay);
  };
}

async function api(url, options) {
  const resp = await fetch(url, options);
  let data = null;
  try { data = await resp.json(); } catch (e) { data = null; }
  if (!resp.ok) {
    const msg = (data && data.error) ? data.error : `Xatolik: ${resp.status}`;
    throw new Error(msg);
  }
  return data;
}

// ------------------------------------------------------------------ tabs --

document.querySelectorAll(".tab-btn").forEach(btn => {
  btn.addEventListener("click", () => {
    document.querySelectorAll(".tab-btn").forEach(b => b.classList.remove("active"));
    document.querySelectorAll(".tab-panel").forEach(p => p.classList.remove("active"));
    btn.classList.add("active");
    document.getElementById("tab-" + btn.dataset.tab).classList.add("active");
    if (btn.dataset.tab === "stats") loadStats();
    if (btn.dataset.tab === "export") updateExportLinks();
    if (btn.dataset.tab === "ki-subjects") loadKiPriority();
  });
});

// -------------------------------------------------------------- students --

async function loadGroupsAndDirections() {
  const groups = await api("/api/groups");
  const dirData = await api("/api/directions");

  fillSelect("filter-group", groups, "Barcha guruhlar");
  fillSelect("stats-group", groups, "Barcha guruhlar");
  fillSelect("export-group", groups, "Barcha guruhlar");

  const directionOptions = dirData.selected.length ? dirData.selected : dirData.all;
  fillSelect("filter-direction", directionOptions, "Barcha yoʻnalishlar");
  fillSelect("stats-direction", directionOptions, "Barcha yoʻnalishlar");
  fillSelect("export-direction", directionOptions, "Barcha yoʻnalishlar");

  renderDirectionsBanner(dirData.selected);
  renderDirectionsChecklist(dirData.all, dirData.selected);
}

function fillSelect(id, items, placeholder) {
  const el = document.getElementById(id);
  const current = el.value;
  el.innerHTML = `<option value="">${placeholder}</option>`;
  items.forEach(item => {
    if (!item) return;
    const opt = document.createElement("option");
    opt.value = item;
    opt.textContent = item;
    el.appendChild(opt);
  });
  el.value = current;
}

function renderDirectionsBanner(selected) {
  const banner = document.getElementById("directions-banner");
  if (!selected || selected.length === 0) {
    banner.style.display = "block";
    banner.textContent = "Yoʻnalishlaringizni tanlang (Sozlamalar)";
    banner.onclick = () => {
      document.querySelector('.tab-btn[data-tab="settings"]').click();
      document.getElementById("directions-checklist").scrollIntoView({ behavior: "smooth" });
    };
  } else {
    banner.style.display = "block";
    banner.style.background = "#e7f0ff";
    banner.style.borderColor = "#b9d1ff";
    banner.style.color = "#1c3f8a";
    banner.textContent = `Yoʻnalishlar: ${selected.join(", ")} (${selected.length})`;
    banner.onclick = null;
  }
}

function renderDirectionsChecklist(all, selected) {
  const box = document.getElementById("directions-checklist");
  box.innerHTML = "";
  all.forEach(d => {
    const label = document.createElement("label");
    const cb = document.createElement("input");
    cb.type = "checkbox";
    cb.value = d;
    cb.checked = selected.includes(d);
    label.appendChild(cb);
    label.appendChild(document.createTextNode(d));
    box.appendChild(label);
  });
}

async function loadStudents() {
  const q = document.getElementById("search-input").value.trim();
  const group = document.getElementById("filter-group").value;
  const direction = document.getElementById("filter-direction").value;
  const eduForm = document.getElementById("filter-edu-form").value;
  const status = document.getElementById("filter-status").value;
  const contacted = document.getElementById("filter-contacted").value;

  const params = new URLSearchParams({ q, group, direction, edu_form: eduForm, status, contacted, page: state.page });
  const data = await api("/api/students?" + params.toString());
  state.total = data.total;
  state.perPage = data.per_page;

  const tbody = document.getElementById("students-tbody");
  tbody.innerHTML = "";
  data.items.forEach(s => {
    const tr = document.createElement("tr");
    tr.innerHTML = `
      <td>${escapeHtml(s.full_name)}</td>
      <td>${escapeHtml(s.group_name || "")}</td>
      <td>${escapeHtml(s.course || "")}</td>
      <td>
        <span class="phone-mask" data-phone="${escapeHtml(s.phone || "")}">•• ••• •• ••</span>
        <button type="button" class="btn phone-eye-btn" title="Telefonni koʻrsatish">👁</button>
      </td>
      <td>${formatMoney(s.due)}</td>
      <td>${formatMoney(s.paid)}</td>
      <td>${formatMoney(s.debt)}</td>
      <td>
        <span class="status-badge status-${s.status}">${s.status}</span>
        ${s.unallocated > 0 ? `<span class="unallocated-badge" title="Buxgalteriya boʻyicha taqsimlanmagan mablagʻ">💰 ${formatMoney(s.unallocated)}</span>` : ""}
      </td>
      <td>
        <button type="button" class="btn contacted-btn ${s.phone_contacted ? "contacted-yes" : ""}" title="Telefon bilan bogʻlanishni belgilash">
          ${s.phone_contacted ? "✅ Bogʻlanildi" : "☎️ Bogʻlanilmadi"}
        </button>
      </td>
    `;
    tr.querySelector(".phone-eye-btn").addEventListener("click", (e) => {
      e.stopPropagation();
      revealPhone(e.currentTarget);
    });
    tr.querySelector(".contacted-btn").addEventListener("click", (e) => {
      e.stopPropagation();
      toggleContacted(s.id, e.currentTarget);
    });
    tr.addEventListener("click", () => openStudentProfile(s.id));
    tbody.appendChild(tr);
  });

  const totalPages = Math.max(1, Math.ceil(state.total / state.perPage));
  document.getElementById("page-info").textContent = `Sahifa ${state.page} / ${totalPages} (${state.total} ta)`;
  document.getElementById("page-prev").disabled = state.page <= 1;
  document.getElementById("page-next").disabled = state.page >= totalPages;
}

async function toggleContacted(studentId, btn) {
  btn.disabled = true;
  try {
    const result = await api(`/api/students/${studentId}/toggle-contacted`, { method: "POST" });
    btn.textContent = result.phone_contacted ? "✅ Bogʻlanildi" : "☎️ Bogʻlanilmadi";
    btn.classList.toggle("contacted-yes", result.phone_contacted);
  } catch (e) {
    showToast(e.message, true);
  } finally {
    btn.disabled = false;
  }
}

function revealPhone(btn) {
  const span = btn.previousElementSibling;
  const phone = span.dataset.phone;
  if (!phone) { showToast("Telefon raqami kiritilmagan", true); return; }

  clearTimeout(span._hideTimer);
  span.textContent = phone;
  span.classList.add("phone-revealed");

  span._hideTimer = setTimeout(() => {
    span.textContent = "•• ••• •• ••";
    span.classList.remove("phone-revealed");
  }, 15000);
}

function escapeHtml(s) {
  const div = document.createElement("div");
  div.textContent = s == null ? "" : String(s);
  return div.innerHTML;
}

async function updateFilterOptions() {
  const q = document.getElementById("search-input").value.trim();
  const group = document.getElementById("filter-group").value;
  const direction = document.getElementById("filter-direction").value;
  const status = document.getElementById("filter-status").value;

  const params = new URLSearchParams({ q, group, direction, status });
  const data = await api("/api/filter-options?" + params.toString());
  fillSelect("filter-group", data.groups, "Barcha guruhlar");
  fillSelect("filter-direction", data.directions, "Barcha yoʻnalishlar");
}

document.getElementById("search-input").addEventListener("input", debounce(() => {
  state.page = 1;
  loadStudents();
  updateFilterOptions();
}, 300));
["filter-group", "filter-direction", "filter-edu-form", "filter-status", "filter-contacted"].forEach(id => {
  document.getElementById(id).addEventListener("change", () => {
    state.page = 1;
    loadStudents();
    updateFilterOptions();
  });
});
document.getElementById("page-prev").addEventListener("click", () => {
  if (state.page > 1) { state.page--; loadStudents(); }
});
document.getElementById("page-next").addEventListener("click", () => {
  state.page++; loadStudents();
});

document.getElementById("btn-refresh").addEventListener("click", async () => {
  const btn = document.getElementById("btn-refresh");
  btn.disabled = true;
  btn.textContent = "Yangilanmoqda...";
  try {
    const result = await api("/api/import", { method: "POST" });
    showToast(`Yangilandi: ${result.updated}, qoʻshildi: ${result.added}`);
    await loadGroupsAndDirections();
    await loadStudents();
    await refreshLastImport();
  } catch (e) {
    showToast(e.message, true);
  } finally {
    btn.disabled = false;
    btn.textContent = "Yangilash";
  }
});

document.getElementById("btn-distribute-students").addEventListener("click", async () => {
  const btn = document.getElementById("btn-distribute-students");
  btn.disabled = true;
  const originalText = btn.textContent;
  btn.textContent = "Taqsimlanmoqda...";
  try {
    const result = await api("/api/ki-distribute", { method: "POST" });
    showToast(`${result.students_affected} talabaga ${formatMoney(result.total_distributed)} taqsimlandi`);
    await loadStudents();
  } catch (e) {
    showToast(e.message, true);
  } finally {
    btn.disabled = false;
    btn.textContent = originalText;
  }
});

async function refreshLastImport() {
  const settings = await api("/api/settings");
  document.getElementById("last-import").textContent = settings.last_import_at
    ? `Oxirgi yangilash: ${settings.last_import_at.replace("T", " ")}`
    : "";
}

// -------------------------------------------------------- student profile --

let currentStudentId = null;

async function openStudentProfile(studentId) {
  currentStudentId = studentId;
  const data = await api(`/api/students/${studentId}`);
  renderProfile(data);
  document.getElementById("profile-modal").style.display = "flex";
}

let currentStudentData = null;

function renderProfile(data) {
  currentStudentData = data;
  const s = data.student;
  const content = document.getElementById("profile-content");

  let subjectsHtml = data.subjects.map(sub => `
    <div class="subject-row">
      <div>
        <strong>${escapeHtml(sub.subject_name)}</strong><br>
        <span class="muted">${formatMoney(sub.amount_paid)} / ${formatMoney(sub.amount_due)}
          <span class="status-badge status-${sub.status}">${sub.status}</span>
        </span>
      </div>
      <div>
        <button class="btn btn-primary" onclick="openPaymentForm(${sub.student_subject_id}, '${escapeHtml(sub.subject_name)}', ${data.unallocated})">Toʻlov</button>
        ${sub.can_delete ? `<button class="btn btn-danger" onclick="deleteSubject(${sub.student_subject_id}, ${s.id})">Oʻchirish</button>` : ""}
      </div>
    </div>
  `).join("") || `<p class="muted">Fanlar biriktirilmagan</p>`;

  let paymentsHtml = data.payments.map(p => `
    <div class="subject-row payment-row ${p.is_cancelled ? "cancelled" : ""}">
      <div>
        ${p.paid_at.replace("T", " ")} — ${escapeHtml(p.subject_name)} — ${formatMoney(p.amount)}
        <br><span class="muted">${escapeHtml(p.staff_note || "")}</span>
      </div>
      <div>
        <a class="btn" href="/api/payments/${p.id}/receipt.pdf" target="_blank">Kvitansiya</a>
        ${!p.is_cancelled ? `<button class="btn btn-danger" onclick="cancelPayment(${p.id}, ${s.id})">Bekor qilish</button>` : ""}
      </div>
    </div>
  `).join("") || `<p class="muted">Toʻlovlar yoʻq</p>`;

  const overrides = s.manual_overrides || [];
  const overrideNote = (field) => overrides.includes(field)
    ? `<span class="manual-tag" title="Xodim tomonidan qoʻlda tuzatilgan, keyingi importda ustidan yozilmaydi">qoʻlda</span>`
    : "";

  content.innerHTML = `
    <div class="profile-header">
      <h2>${escapeHtml(s.full_name)}</h2>
      <div>
        <a class="btn" href="/api/students/${s.id}/report.pdf" target="_blank">📄 PDF hisobot</a>
        <button class="btn" onclick="toggleEditStudent(${s.id})">✏️ Tahrirlash</button>
      </div>
    </div>
    <p class="muted">
      JSHSHIR: ${escapeHtml(s.jshshir)} &nbsp;|&nbsp;
      Guruh: ${escapeHtml(s.group_name || "")} ${overrideNote("group_name")} &nbsp;|&nbsp;
      Kurs: ${escapeHtml(s.course || "")} ${overrideNote("course")} &nbsp;|&nbsp;
      Yoʻnalish: ${escapeHtml(s.direction || "")} ${overrideNote("direction")}
    </p>
    <p class="muted">
      Telefon: ${escapeHtml(s.phone || "")} ${overrideNote("phone")}
    </p>
    <div id="student-edit-area"></div>
    <p class="muted">
      Jadval boʻyicha (buxgalteriya): qarzdor fanlar soni ${s.debt_subject_count}, toʻlangan ${formatMoney(s.sheet_paid)}
    </p>
    ${data.warning ? `<p style="color:#8a6600;background:#fff2c9;padding:8px;border-radius:6px;">${escapeHtml(data.warning)}</p>` : ""}
    ${data.unallocated > 0 ? `<p style="color:#1c3f8a;background:#e7f0ff;padding:8px;border-radius:6px;">💰 Buxgalteriya boʻyicha taqsimlanmagan mablagʻ: <strong>${formatMoney(data.unallocated)}</strong> — quyidagi fanlarga taqsimlang</p>` : ""}

    <h3>Jami: qarz ${formatMoney(data.total_due)}, toʻlangan ${formatMoney(data.total_paid)}, qoldiq ${formatMoney(data.total_debt)}</h3>

    <h3>Fanlar</h3>
    <div id="subjects-list">${subjectsHtml}</div>

    <div class="form-row">
      <input type="text" id="new-subject-name" list="subjects-datalist" placeholder="Fan nomi">
      <datalist id="subjects-datalist"></datalist>
      <input type="text" inputmode="numeric" id="new-subject-amount" placeholder="Summa (tanlang yoki yozing)" style="max-width:200px">
      <button type="button" class="btn amount-preset-btn" onclick="setSubjectAmount('540000')">540 000</button>
      <button type="button" class="btn amount-preset-btn" onclick="setSubjectAmount('960000')">960 000</button>
      <button class="btn btn-primary" onclick="addSubject(${s.id})">Fan qoʻshish</button>
    </div>

    <h3>Toʻlovlar tarixi</h3>
    <div id="payments-list">${paymentsHtml}</div>

    <div id="payment-form-area"></div>
  `;

  setupSubjectAutocomplete();
}

function toggleEditStudent(studentId) {
  const area = document.getElementById("student-edit-area");
  if (area.dataset.open === "1") {
    area.innerHTML = "";
    area.dataset.open = "0";
    return;
  }
  const s = currentStudentData.student;
  area.dataset.open = "1";
  area.innerHTML = `
    <div class="edit-box">
      <div class="form-row"><label>F.I.Sh</label><input type="text" id="edit-full_name" value="${escapeHtml(s.full_name)}"></div>
      <div class="form-row"><label>Telefon</label><input type="text" id="edit-phone" value="${escapeHtml(s.phone || "")}"></div>
      <div class="form-row"><label>Kurs</label><input type="text" id="edit-course" value="${escapeHtml(s.course || "")}"></div>
      <div class="form-row"><label>Guruh</label><input type="text" id="edit-group_name" value="${escapeHtml(s.group_name || "")}"></div>
      <div class="form-row"><label>Yoʻnalish</label><input type="text" id="edit-direction" value="${escapeHtml(s.direction || "")}"></div>
      <div class="form-row"><label>Taʼlim shakli</label><input type="text" id="edit-edu_form" value="${escapeHtml(s.edu_form || "")}"></div>
      <p class="muted">Bu yerda tuzatilgan maydonlar keyingi CSV importda ustidan yozilmaydi.</p>
      <button class="btn btn-primary" onclick="saveStudentEdit(${studentId})">Saqlash</button>
    </div>
  `;
}

async function saveStudentEdit(studentId) {
  const fields = ["full_name", "phone", "course", "group_name", "direction", "edu_form"];
  const body = {};
  fields.forEach(f => { body[f] = document.getElementById(`edit-${f}`).value; });
  try {
    await api(`/api/students/${studentId}`, {
      method: "PUT",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(body),
    });
    showToast("Maʼlumotlar saqlandi");
    await openStudentProfile(studentId);
    await loadStudents();
    await loadGroupsAndDirections();
  } catch (e) {
    showToast(e.message, true);
  }
}

async function setupSubjectAutocomplete() {
  const subjects = await api("/api/subjects");
  const datalist = document.getElementById("subjects-datalist");
  datalist.innerHTML = subjects.map(s => `<option value="${escapeHtml(s.name)}" data-price="${s.default_price}">`).join("");
  const input = document.getElementById("new-subject-name");
  input.addEventListener("change", () => {
    const match = subjects.find(s => s.name === input.value);
    if (match) document.getElementById("new-subject-amount").value = match.default_price;
  });
}

function setSubjectAmount(value) {
  document.getElementById("new-subject-amount").value = value;
}

async function addSubject(studentId) {
  const name = document.getElementById("new-subject-name").value.trim();
  const amountRaw = document.getElementById("new-subject-amount").value;
  const amount = amountRaw.replace(/[\s ]/g, "").replace(",", ".");
  if (!name || !amount || isNaN(Number(amount))) { showToast("Fan nomi va summani toʻgʻri kiriting", true); return; }
  try {
    await api(`/api/students/${studentId}/subjects`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ subject_name: name, amount_due: amount }),
    });
    showToast("Fan qoʻshildi");
    await openStudentProfile(studentId);
    await loadStudents();
  } catch (e) {
    showToast(e.message, true);
  }
}

async function deleteSubject(ssId, studentId) {
  if (!confirm("Bu fanni oʻchirishni tasdiqlaysizmi?")) return;
  try {
    await api(`/api/student-subjects/${ssId}`, { method: "DELETE" });
    showToast("Fan oʻchirildi");
    await openStudentProfile(studentId);
    await loadStudents();
  } catch (e) {
    showToast(e.message, true);
  }
}

function openPaymentForm(ssId, subjectName, unallocated) {
  const area = document.getElementById("payment-form-area");
  area.innerHTML = `
    <h3>Toʻlov: ${escapeHtml(subjectName)}</h3>
    <p class="muted">Buxgalteriya boʻyicha taqsimlanmagan mablagʻ: <strong>${formatMoney(unallocated)}</strong></p>
    <div class="form-row">
      <input type="number" id="payment-amount" placeholder="Summa" max="${unallocated}">
      <input type="text" id="payment-note" placeholder="Xodim izohi">
      <button class="btn btn-primary" onclick="submitPayment(${ssId}, ${unallocated})">Saqlash</button>
    </div>
  `;
  area.scrollIntoView({ behavior: "smooth" });
}

async function submitPayment(ssId, unallocated) {
  const amount = document.getElementById("payment-amount").value;
  const note = document.getElementById("payment-note").value.trim();
  if (!amount || Number(amount) <= 0) { showToast("Summani kiriting", true); return; }
  if (typeof unallocated === "number" && Number(amount) > unallocated + 0.01) {
    showToast(`Taqsimlanmagan mablagʻdan (${formatMoney(unallocated)}) koʻp summa kiritilmoqda`, true);
    return;
  }
  try {
    const result = await api(`/api/student-subjects/${ssId}/payments`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ amount, staff_note: note }),
    });
    showToast("Toʻlov saqlandi");
    window.open(`/api/payments/${result.id}/receipt.pdf`, "_blank");
    if (currentStudentId) await openStudentProfile(currentStudentId);
    await loadStudents();
  } catch (e) {
    showToast(e.message, true);
  }
}

async function cancelPayment(paymentId, studentId) {
  if (!confirm("Toʻlovni bekor qilishni tasdiqlaysizmi?")) return;
  try {
    await api(`/api/payments/${paymentId}/cancel`, { method: "POST" });
    showToast("Toʻlov bekor qilindi");
    await openStudentProfile(studentId);
    await loadStudents();
  } catch (e) {
    showToast(e.message, true);
  }
}

document.getElementById("profile-close").addEventListener("click", () => {
  document.getElementById("profile-modal").style.display = "none";
});
document.getElementById("profile-modal").addEventListener("click", (e) => {
  if (e.target.id === "profile-modal") document.getElementById("profile-modal").style.display = "none";
});

// ------------------------------------------------------------------ stats --

async function loadStats() {
  const group = document.getElementById("stats-group").value;
  const direction = document.getElementById("stats-direction").value;
  const dateFrom = document.getElementById("stats-date-from").value;
  const dateTo = document.getElementById("stats-date-to").value;

  const params = new URLSearchParams({ group, direction, date_from: dateFrom, date_to: dateTo });
  const data = await api("/api/stats?" + params.toString());

  document.getElementById("stat-total-due").textContent = formatMoney(data.total_due);
  document.getElementById("stat-total-paid").textContent = formatMoney(data.total_paid);
  document.getElementById("stat-total-debt").textContent = formatMoney(data.total_debt);

  const groupsBody = document.getElementById("stats-groups-tbody");
  groupsBody.innerHTML = data.groups.map(g => `
    <tr>
      <td>${escapeHtml(g.group_name)}</td>
      <td>${formatMoney(g.due)}</td>
      <td>${formatMoney(g.paid)}</td>
      <td>${formatMoney(g.debt)}</td>
    </tr>
  `).join("");

  const paymentsBody = document.getElementById("stats-payments-tbody");
  paymentsBody.innerHTML = data.payments.map(p => `
    <tr>
      <td>${p.paid_at.replace("T", " ")}</td>
      <td>${escapeHtml(p.full_name)}</td>
      <td>${escapeHtml(p.group_name || "")}</td>
      <td>${escapeHtml(p.subject_name)}</td>
      <td>${formatMoney(p.amount)}</td>
      <td>${escapeHtml(p.staff_note || "")}</td>
    </tr>
  `).join("");

}

async function updateStatsFilterOptions() {
  const group = document.getElementById("stats-group").value;
  const direction = document.getElementById("stats-direction").value;

  const params = new URLSearchParams({ group, direction });
  const data = await api("/api/filter-options?" + params.toString());
  fillSelect("stats-group", data.groups, "Barcha guruhlar");
  fillSelect("stats-direction", data.directions, "Barcha yoʻnalishlar");
}

document.getElementById("btn-stats-refresh").addEventListener("click", loadStats);
["stats-group", "stats-direction"].forEach(id => {
  document.getElementById(id).addEventListener("change", updateStatsFilterOptions);
});

// ------------------------------------------------------------------ export --

function updateExportLinks() {
  const group = document.getElementById("export-group").value;
  const direction = document.getElementById("export-direction").value;
  const dateFrom = document.getElementById("export-date-from").value;
  const dateTo = document.getElementById("export-date-to").value;

  const params = new URLSearchParams({ group, direction, date_from: dateFrom, date_to: dateTo });
  document.getElementById("btn-export-csv").href = "/api/stats/export.csv?" + params.toString();
  document.getElementById("btn-export-pdf").href = "/api/stats/report.pdf?" + params.toString();

  const subjectParams = new URLSearchParams({ group, direction });
  document.getElementById("btn-export-student-subjects-csv").href =
    "/api/export/student-subjects.csv?" + subjectParams.toString();
}

async function updateExportFilterOptions() {
  const group = document.getElementById("export-group").value;
  const direction = document.getElementById("export-direction").value;

  const params = new URLSearchParams({ group, direction });
  const data = await api("/api/filter-options?" + params.toString());
  fillSelect("export-group", data.groups, "Barcha guruhlar");
  fillSelect("export-direction", data.directions, "Barcha yoʻnalishlar");
}

["export-group", "export-direction", "export-date-from", "export-date-to"].forEach(id => {
  document.getElementById(id).addEventListener("change", () => {
    updateExportLinks();
    if (id === "export-group" || id === "export-direction") updateExportFilterOptions();
  });
});

// -------------------------------------------------------------- settings --

async function loadSettings() {
  const settings = await api("/api/settings");
  document.getElementById("settings-csv-url").value = settings.csv_url || "";
}

document.getElementById("btn-save-settings").addEventListener("click", async () => {
  const csvUrl = document.getElementById("settings-csv-url").value.trim();
  const checked = Array.from(document.querySelectorAll("#directions-checklist input:checked")).map(cb => cb.value);
  const btn = document.getElementById("btn-save-settings");
  const msg = document.getElementById("settings-msg");

  btn.disabled = true;
  try {
    await api("/api/settings", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ csv_url: csvUrl, my_directions: checked }),
    });

    if (csvUrl) {
      msg.textContent = "Saqlandi, CSV import qilinmoqda...";
      const result = await api("/api/import", { method: "POST" });
      msg.textContent = `Saqlandi. Import: yangilandi ${result.updated}, qoʻshildi ${result.added}`;
    } else {
      msg.textContent = "Saqlandi";
    }
    setTimeout(() => { msg.textContent = ""; }, 4000);

    await loadGroupsAndDirections();
    await loadStudents();
    await refreshLastImport();
  } catch (e) {
    msg.textContent = "";
    showToast(e.message, true);
  } finally {
    btn.disabled = false;
  }
});

// -------------------------------------------------- kompyuter injiniringi --

document.getElementById("btn-ki-import").addEventListener("click", async () => {
  const btn = document.getElementById("btn-ki-import");
  const msg = document.getElementById("ki-import-msg");
  btn.disabled = true;
  msg.textContent = "Import qilinmoqda...";
  try {
    const result = await api("/api/ki-import", { method: "POST" });
    msg.textContent = `Topildi: ${result.matched}, fan qoʻshildi: ${result.subjects_added}, topilmadi: ${result.unmatched_count}`;
    await loadStudents();
  } catch (e) {
    msg.textContent = "";
    showToast(e.message, true);
  } finally {
    btn.disabled = false;
  }
});

async function loadKiPriority() {
  const data = await api("/api/ki-subjects/priority");
  renderKiPriorityList(data.order);
}

function renderKiPriorityList(order) {
  const box = document.getElementById("ki-priority-list");
  box.innerHTML = order.map((name, i) => `
    <div class="ki-priority-row" data-name="${escapeHtml(name)}">
      <span class="ki-priority-index">${i + 1}</span>
      <span class="ki-priority-name">${escapeHtml(name)}</span>
      <div class="ki-priority-actions">
        <button type="button" class="btn" onclick="moveKiPriority(${i}, -1)">↑</button>
        <button type="button" class="btn" onclick="moveKiPriority(${i}, 1)">↓</button>
      </div>
    </div>
  `).join("");
}

function getKiPriorityOrder() {
  return Array.from(document.querySelectorAll(".ki-priority-row")).map(row => row.dataset.name);
}

function moveKiPriority(index, delta) {
  const order = getKiPriorityOrder();
  const newIndex = index + delta;
  if (newIndex < 0 || newIndex >= order.length) return;
  [order[index], order[newIndex]] = [order[newIndex], order[index]];
  renderKiPriorityList(order);
}

document.getElementById("btn-ki-save-priority").addEventListener("click", async () => {
  const order = getKiPriorityOrder();
  const msg = document.getElementById("ki-msg");
  try {
    await api("/api/ki-subjects/priority", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ order }),
    });
    msg.textContent = "Tartib saqlandi";
    setTimeout(() => { msg.textContent = ""; }, 3000);
  } catch (e) {
    showToast(e.message, true);
  }
});

document.getElementById("btn-ki-distribute").addEventListener("click", async () => {
  const btn = document.getElementById("btn-ki-distribute");
  const msg = document.getElementById("ki-msg");
  btn.disabled = true;
  msg.textContent = "Taqsimlanmoqda...";
  try {
    const result = await api("/api/ki-distribute", { method: "POST" });
    msg.textContent = `${result.students_affected} talabaga ${formatMoney(result.total_distributed)} taqsimlandi`;
    await loadStudents();
  } catch (e) {
    msg.textContent = "";
    showToast(e.message, true);
  } finally {
    btn.disabled = false;
  }
});

// ------------------------------------------------------------------ search --

function renderSearchResultRow(s, onClick) {
  return `
    <div class="search-result-row" onclick="${onClick}">
      <strong>${escapeHtml(s.full_name)}</strong> — ${escapeHtml(s.group_name || "")}
      <span class="status-badge status-${s.status}">${s.status}</span>
    </div>
  `;
}

const debouncedSearch2 = debounce(async () => {
  const q = document.getElementById("search2-input").value.trim();
  const resultsBox = document.getElementById("search2-results");
  if (!q) {
    resultsBox.innerHTML = "";
    document.getElementById("search2-detail").innerHTML = "";
    return;
  }
  const params = new URLSearchParams({ q, group: "", direction: "", edu_form: "", status: "", page: 1 });
  const data = await api("/api/students?" + params.toString());
  resultsBox.innerHTML = data.items.slice(0, 15)
    .map(s => renderSearchResultRow(s, `selectSearchStudent(${s.id})`))
    .join("") || `<p class="muted">Topilmadi</p>`;
}, 300);

document.getElementById("search2-input").addEventListener("input", debouncedSearch2);

async function selectSearchStudent(studentId) {
  const data = await api(`/api/students/${studentId}`);
  renderSearchDetail(data);
}

function renderSearchDetail(data) {
  const s = data.student;
  const box = document.getElementById("search2-detail");

  const subjectsHtml = data.subjects.map(sub => `
    <div class="subject-row">
      <div>
        <strong>${escapeHtml(sub.subject_name)}</strong><br>
        <span class="muted">${formatMoney(sub.amount_paid)} / ${formatMoney(sub.amount_due)}
          <span class="status-badge status-${sub.status}">${sub.status}</span>
        </span>
      </div>
    </div>
  `).join("") || `<p class="muted">Fanlar biriktirilmagan</p>`;

  const paymentsHtml = data.payments.map(p => `
    <div class="subject-row payment-row ${p.is_cancelled ? "cancelled" : ""}">
      <div>
        ${p.paid_at.replace("T", " ")} — <strong>${escapeHtml(p.subject_name)}</strong> yoʻnaltirilgan — ${formatMoney(p.amount)}
        <br><span class="muted">${escapeHtml(p.staff_note || "")}</span>
      </div>
    </div>
  `).join("") || `<p class="muted">Toʻlovlar yoʻq</p>`;

  box.innerHTML = `
    <div class="profile-header">
      <h2>${escapeHtml(s.full_name)}</h2>
      <a class="btn btn-primary" href="/api/students/${s.id}/report.pdf" target="_blank">📄 PDF hisobot</a>
    </div>
    <p class="muted">
      JSHSHIR: ${escapeHtml(s.jshshir)} &nbsp;|&nbsp;
      Guruh: ${escapeHtml(s.group_name || "")} &nbsp;|&nbsp;
      Kurs: ${escapeHtml(s.course || "")} &nbsp;|&nbsp;
      Yoʻnalish: ${escapeHtml(s.direction || "")} &nbsp;|&nbsp;
      Taʼlim shakli: ${escapeHtml(s.edu_form || "")}
    </p>
    <h3>Jami: qarz ${formatMoney(data.total_due)}, toʻlangan ${formatMoney(data.total_paid)}, qoldiq ${formatMoney(data.total_debt)}</h3>
    ${data.unallocated > 0 ? `<p style="color:#1c3f8a;background:#e7f0ff;padding:8px;border-radius:6px;">💰 Buxgalteriya boʻyicha taqsimlanmagan mablagʻ: <strong>${formatMoney(data.unallocated)}</strong></p>` : ""}

    <h3>Qarzdor / toʻlangan fanlar</h3>
    <div>${subjectsHtml}</div>

    <h3>Toʻlovlar tarixi (qaysi fanga yoʻnaltirilgani)</h3>
    <div>${paymentsHtml}</div>
  `;
}

// ---------------------------------------------- export: single student --

const debouncedExportSearch = debounce(async () => {
  const q = document.getElementById("export-student-search").value.trim();
  const resultsBox = document.getElementById("export-student-results");
  if (!q) { resultsBox.innerHTML = ""; return; }
  const params = new URLSearchParams({ q, group: "", direction: "", edu_form: "", status: "", page: 1 });
  const data = await api("/api/students?" + params.toString());
  resultsBox.innerHTML = data.items.slice(0, 10)
    .map(s => renderSearchResultRow(s, `selectExportStudent(${s.id})`))
    .join("") || `<p class="muted">Topilmadi</p>`;
}, 300);

document.getElementById("export-student-search").addEventListener("input", debouncedExportSearch);

async function selectExportStudent(studentId) {
  const data = await api(`/api/students/${studentId}`);
  const s = data.student;
  document.getElementById("export-student-selected").innerHTML = `
    <strong>${escapeHtml(s.full_name)}</strong> (${escapeHtml(s.group_name || "")}) —
    <a class="btn btn-primary" href="/api/students/${studentId}/report.pdf" target="_blank">PDF yuklab olish</a>
  `;
  document.getElementById("export-student-results").innerHTML = "";
  document.getElementById("export-student-search").value = "";
}

// -------------------------------------------------------------------- init --

(async function init() {
  await loadGroupsAndDirections();
  await loadSettings();
  await refreshLastImport();
  await loadStudents();
  updateExportLinks();
})();
