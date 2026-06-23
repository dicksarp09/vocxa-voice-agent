const state = {
  payload: null,
  conversationFilter: "",
  customerFilter: "",
};

const views = {
  analytics: ["Analytics", "Track customer calls, requests, and follow-up work."],
  conversations: ["Conversations", "Review customer conversations logged by the agent."],
  faq: ["FAQ Insights", "Understand what customers ask most often."],
  escalations: ["Escalations", "Monitor requests that need owner follow-up."],
  revenue: ["Revenue Insights", "Track purchase intent until checkout is connected."],
  intent: ["Customer Intent", "Understand what customers want and how they engage."],
  customers: ["All Customers", "See every known customer reference from the voice agent logs."],
};

document.querySelectorAll(".nav").forEach((button) => {
  button.addEventListener("click", () => switchView(button.dataset.view));
});

document.getElementById("refreshButton").addEventListener("click", loadDashboard);
document.getElementById("conversationSearch").addEventListener("input", (event) => {
  state.conversationFilter = event.target.value.toLowerCase();
  renderConversations();
});
document.getElementById("customerSearch").addEventListener("input", (event) => {
  state.customerFilter = event.target.value.toLowerCase();
  renderCustomers();
});

function switchView(view) {
  document.querySelectorAll(".nav").forEach((button) => {
    button.classList.toggle("active", button.dataset.view === view);
  });
  document.querySelectorAll(".view").forEach((section) => {
    section.classList.toggle("active", section.id === view);
  });
  document.getElementById("viewTitle").textContent = views[view][0];
  document.getElementById("viewSubtitle").textContent = views[view][1];
}

async function loadDashboard() {
  const sync = document.getElementById("syncStatus");
  sync.textContent = "Syncing Google Sheets";

  try {
    const response = await fetch("/api/dashboard", { cache: "no-store" });
    const payload = await response.json();
    if (!response.ok) throw new Error(payload.error || "Dashboard API failed");
    state.payload = payload;
    render();
    sync.textContent = `Updated ${formatTime(payload.generated_at)}`;
  } catch (error) {
    sync.textContent = error.message;
  }
}

function render() {
  const { metrics, charts, faq_insights, revenue } = state.payload;
  setText("totalCalls", metrics.total_calls);
  setText("successRate", `${metrics.success_rate}%`);
  setText("needsFollowup", metrics.needs_follow_up);
  setText("uniqueCustomers", metrics.unique_customers);
  setText("escalationCount", metrics.escalations);
  setText("pendingReview", metrics.needs_follow_up);
  setText("purchaseIntent", metrics.purchase_intent);
  setText("bagRequests", revenue.bag_requests);
  setText("shoeRequests", revenue.shoe_requests);
  setText("revenueNote", revenue.note);

  renderLineChart("callsTrend", charts.calls_over_time);
  renderLineChart("faqTrend", charts.calls_over_time);
  renderDonut("categoryDonut", "categoryLegend", charts.by_category);
  renderDonut("intentDonut", "intentLegend", charts.by_request_type);
  renderBars("requestBars", charts.by_request_type);
  renderBars("statusBars", charts.by_status);
  renderBars("dayBars", charts.by_day);
  renderBars("hourBars", charts.by_hour);
  renderBars("intentBars", charts.by_category);
  renderBars("revenueBars", [
    { label: "Purchase Intent", value: revenue.opportunities },
    { label: "Bag Requests", value: revenue.bag_requests },
    { label: "Shoe Requests", value: revenue.shoe_requests },
  ]);
  renderFaq(faq_insights);
  renderConversations();
  renderCustomers();
  renderEscalations();
}

function renderConversations() {
  const rows = (state.payload?.conversations || []).filter((item) =>
    searchable(item).includes(state.conversationFilter),
  );
  document.getElementById("conversationRows").innerHTML = rows
    .map((item) => `
      <tr>
        <td>${escapeHtml(item.date)}</td>
        <td>${escapeHtml(item.day)}</td>
        <td>${escapeHtml(item.hour)}</td>
        <td>${escapeHtml(item.time)}</td>
        <td>${escapeHtml(item.caller_name)}</td>
        <td>${escapeHtml(item.caller_reference)}</td>
        <td>${escapeHtml(titleCase(item.request_type))}</td>
        <td>${escapeHtml(titleCase(item.product_category))}</td>
        <td>${statusBadge(item.call_status, item.follow_up_needed)}</td>
        <td>${escapeHtml(item.request_summary)}</td>
      </tr>
    `)
    .join("") || emptyRow(10);
}

function renderCustomers() {
  const rows = (state.payload?.customers || []).filter((item) =>
    searchable(item).includes(state.customerFilter),
  );
  document.getElementById("customerRows").innerHTML = rows
    .map((item) => `
      <tr>
        <td>${escapeHtml(item.caller_name)}</td>
        <td>${escapeHtml(item.caller_reference)}</td>
        <td>${item.total_calls}</td>
        <td>${escapeHtml(titleCase(item.product_category))}</td>
        <td>${escapeHtml(titleCase(item.request_type))}</td>
        <td>${item.follow_up_needed === "yes" ? '<span class="badge follow">Yes</span>' : '<span class="badge good">No</span>'}</td>
        <td>${escapeHtml(item.last_date)}</td>
        <td>${escapeHtml(item.last_day)}</td>
        <td>${escapeHtml(item.last_hour)}</td>
        <td>${escapeHtml(item.last_request)}</td>
      </tr>
    `)
    .join("") || emptyRow(10);
}

function renderEscalations() {
  const rows = (state.payload?.conversations || []).filter(
    (item) => item.follow_up_needed === "yes" || item.call_status === "needs_owner_follow_up",
  );
  document.getElementById("escalationRows").innerHTML = rows
    .map((item) => `
      <tr>
        <td>${escapeHtml(item.caller_name)}</td>
        <td>${escapeHtml(titleCase(item.product_category))}</td>
        <td>${escapeHtml(titleCase(item.request_type))}</td>
        <td>${escapeHtml(item.request_summary)}</td>
        <td>${statusBadge(item.call_status, item.follow_up_needed)}</td>
      </tr>
    `)
    .join("") || emptyRow(5);
}

function renderFaq(rows) {
  document.getElementById("faqRows").innerHTML = rows
    .map((item, index) => `
      <div class="rank-row">
        <strong>${index + 1}</strong>
        <span>${escapeHtml(item.question)}</span>
        <b>${item.views}</b>
      </div>
    `)
    .join("") || '<p class="note">No FAQ patterns yet.</p>';
}

function renderBars(id, rows) {
  const max = Math.max(...rows.map((row) => row.value), 1);
  document.getElementById(id).innerHTML = rows
    .slice(0, 8)
    .map((row) => `
      <div class="bar-row">
        <span>${escapeHtml(row.label)}</span>
        <div class="bar-track"><div class="bar-fill" style="width:${Math.max(5, (row.value / max) * 100)}%"></div></div>
        <strong>${row.value}</strong>
      </div>
    `)
    .join("") || '<p class="note">No data yet.</p>';
}

function renderDonut(donutId, legendId, rows) {
  const colors = ["#2563eb", "#10a36f", "#f59e0b", "#7c3aed", "#0891b2", "#ef4444"];
  const total = rows.reduce((sum, row) => sum + row.value, 0);
  let start = 0;
  const stops = rows.length
    ? rows.map((row, index) => {
        const size = (row.value / total) * 100;
        const segment = `${colors[index % colors.length]} ${start}% ${start + size}%`;
        start += size;
        return segment;
      })
    : ["#e5e7eb 0 100%"];

  document.getElementById(donutId).style.background = `conic-gradient(${stops.join(",")})`;
  document.getElementById(legendId).innerHTML = rows
    .map((row) => `<div class="legend-row"><span>${escapeHtml(row.label)}</span><strong>${row.value}</strong></div>`)
    .join("") || '<p class="note">No data yet.</p>';
}

function renderLineChart(id, rows) {
  const el = document.getElementById(id);
  const width = 560;
  const height = 210;
  if (!rows.length) {
    el.innerHTML = '<p class="note">No trend data yet.</p>';
    return;
  }

  const max = Math.max(...rows.map((row) => row.value), 1);
  const points = rows.map((row, index) => {
    const x = 20 + (index / Math.max(rows.length - 1, 1)) * (width - 40);
    const y = height - 22 - (row.value / max) * (height - 52);
    return `${x},${y}`;
  });

  el.innerHTML = `
    <svg viewBox="0 0 ${width} ${height}" role="img" aria-label="Calls trend">
      <line x1="20" y1="${height - 22}" x2="${width - 10}" y2="${height - 22}" stroke="#dfe5ee" />
      <polyline fill="none" stroke="#2563eb" stroke-width="4" stroke-linecap="round" stroke-linejoin="round" points="${points.join(" ")}" />
      ${rows.map((row, index) => {
        const [x, y] = points[index].split(",");
        return `<circle cx="${x}" cy="${y}" r="4" fill="#2563eb"><title>${escapeHtml(row.label)}: ${row.value}</title></circle>`;
      }).join("")}
    </svg>
  `;
}

function setText(id, value) {
  document.getElementById(id).textContent = value;
}

function statusBadge(status, followUp) {
  const good = followUp !== "yes" && status !== "needs_owner_follow_up";
  return `<span class="badge ${good ? "good" : "follow"}">${escapeHtml(titleCase(status))}</span>`;
}

function emptyRow(colspan) {
  return `<tr><td colspan="${colspan}">No logs found yet.</td></tr>`;
}

function searchable(item) {
  return Object.values(item).join(" ").toLowerCase();
}

function titleCase(value) {
  return String(value || "unknown").replaceAll("_", " ").replace(/\b\w/g, (char) => char.toUpperCase());
}

function formatTime(value) {
  const date = new Date(value);
  if (Number.isNaN(date.getTime())) return "Unknown";
  return date.toLocaleString([], { month: "short", day: "numeric", hour: "2-digit", minute: "2-digit" });
}

function escapeHtml(value) {
  return String(value ?? "").replace(/[&<>"']/g, (char) => ({
    "&": "&amp;",
    "<": "&lt;",
    ">": "&gt;",
    '"': "&quot;",
    "'": "&#039;",
  })[char]);
}

loadDashboard();
setInterval(loadDashboard, 20000);
