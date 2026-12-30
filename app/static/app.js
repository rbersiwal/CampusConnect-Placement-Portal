const API = "";
let token = localStorage.getItem("cc_token") || "";
let user = null;
try {
  user = JSON.parse(localStorage.getItem("cc_user") || "null");
} catch {
  localStorage.removeItem("cc_user");
}
let authMode = "login";
const $ = selector => document.querySelector(selector);
const esc = value => String(value ?? "").replace(/[&<>"']/g, char => ({
  "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;"
}[char]));

function headers() {
  return token ? { Authorization: "Bearer " + token } : {};
}

async function request(url, options = {}) {
  const requestHeaders = { ...headers(), ...(options.headers || {}) };
  if (options.body && !(options.body instanceof FormData)) {
    requestHeaders["Content-Type"] = "application/json";
  }
  const response = await fetch(API + url, { ...options, headers: requestHeaders });
  let data = {};
  try {
    data = await response.json();
  } catch {
    if (!response.ok) throw new Error("The server returned an invalid response");
  }
  if (!response.ok) throw new Error(data.detail || "Something went wrong");
  return data;
}

function toast(message) {
  const element = $("#toast");
  element.textContent = message;
  element.classList.add("show");
  setTimeout(() => element.classList.remove("show"), 2600);
}

function openAuth(mode) {
  switchAuth(mode);
  $("#auth-modal").classList.remove("hidden");
}

function closeAuth() {
  $("#auth-modal").classList.add("hidden");
}

function switchAuth(mode) {
  authMode = mode;
  $("#tab-login").classList.toggle("active", mode === "login");
  $("#tab-register").classList.toggle("active", mode === "register");
  $("#register-fields").classList.toggle("hidden", mode !== "register");
  $("#register-fields").querySelectorAll("input").forEach(input => {
    input.disabled = mode !== "register";
  });
  $("#auth-title").textContent = mode === "login" ? "Welcome back." : "Create your student account.";
  $("#auth-desc").textContent = mode === "login"
    ? "Sign in to continue to your placement dashboard."
    : "Add your academic details to get started.";
  $("#auth-submit").textContent = mode === "login" ? "Log in →" : "Create account →";
  $("#auth-error").textContent = "";
}

async function submitAuth(event) {
  event.preventDefault();
  const form = new FormData(event.target);
  const payload = { email: form.get("email"), password: form.get("password") };
  if (authMode === "register") {
    Object.assign(payload, {
      name: form.get("name"),
      department: form.get("department"),
      graduation_year: Number(form.get("graduation_year"))
    });
  }
  try {
    const result = await request("/api/" + authMode, {
      method: "POST",
      body: JSON.stringify(payload)
    });
    token = result.token;
    user = result.user;
    localStorage.setItem("cc_token", token);
    localStorage.setItem("cc_user", JSON.stringify(user));
    closeAuth();
    updateNav();
    location.hash = "dashboard";
    toast("Welcome, " + user.name.split(" ")[0] + "!");
  } catch (error) {
    $("#auth-error").textContent = error.message;
  }
}

function logout() {
  token = "";
  user = null;
  localStorage.removeItem("cc_token");
  localStorage.removeItem("cc_user");
  location.hash = "";
  updateNav();
  renderWelcome();
}

function updateNav() {
  const nav = $("#nav-links");
  const actions = $("#nav-actions");
  if (user) {
    nav.innerHTML = `<a href="#dashboard">Dashboard</a><a href="#drives">Campus drives</a>`;
    actions.innerHTML = `<span class="nav-user">${esc(user.name)}</span><button class="btn btn-outline" onclick="logout()">Log out</button>`;
  } else {
    nav.innerHTML = "";
    actions.innerHTML = `<button class="btn btn-ghost" onclick="openAuth('login')">Log in</button><button class="btn btn-dark" onclick="openAuth('register')">Create student account</button>`;
  }
}

function renderWelcome() {
  $("#workspace").innerHTML = `
    <section class="welcome">
      <div class="welcome-copy">
        <div class="eyebrow"><span class="pulse"></span> YOUR CAMPUS PLACEMENT HUB</div>
        <h1>One campus.<br>Every <em>next step.</em></h1>
        <p>Placement drives, eligibility, applications and selection updates—organized for your campus, all in one place.</p>
        <div class="welcome-actions">
          <button class="btn btn-dark btn-lg" onclick="openAuth('login')">Log in to your portal ↗</button>
          <button class="text-link" onclick="openAuth('register')">Create a student account →</button>
        </div>
        <div class="welcome-note"><span>01</span> Student accounts access live drives and application status.<br><span>02</span> Placement admins schedule drives and manage outcomes.</div>
      </div>
      <aside class="welcome-panel">
        <div class="eyebrow">PLACEMENT CYCLE</div>
        <h2>From drive<br>to decision.</h2>
        <div class="cycle"><span>01</span><div><b>Discover</b><small>Review companies, roles and eligibility</small></div></div>
        <div class="cycle"><span>02</span><div><b>Apply</b><small>Submit your resume before registration closes</small></div></div>
        <div class="cycle"><span>03</span><div><b>Track</b><small>Follow interview and selection updates</small></div></div>
        <button class="btn btn-outline full" onclick="openAuth('login')">Open placement portal →</button>
      </aside>
    </section>
    <section class="welcome-foot"><span>BUILT FOR CAMPUS PLACEMENT TEAMS</span><span>COMPANIES · DRIVES · APPLICATIONS · OUTCOMES</span></section>`;
}

function formatDate(value) {
  if (!value) return "To be announced";
  return new Date(value + "T00:00:00").toLocaleDateString(undefined, {
    month: "short", day: "numeric", year: "numeric"
  });
}

function timeline(drive) {
  return `<div class="drive-dates">
    <span><small>Registration opens</small><b>${esc(formatDate(drive.registration_open_date))}</b></span>
    <span><small>Registration closes</small><b>${esc(formatDate(drive.registration_close_date))}</b></span>
    <span><small>Drive dates</small><b>${esc(formatDate(drive.opening_date))}${drive.closing_date ? " – " + esc(formatDate(drive.closing_date)) : ""}</b></span>
    <span><small>Interview</small><b>${esc(formatDate(drive.interview_date))}</b></span>
  </div>`;
}

function driveCard(drive, showApply = true) {
  const mark = drive.company_logo
    ? `<img src="${esc(drive.company_logo)}" alt="${esc(drive.company)} logo">`
    : esc(drive.company.slice(0, 1).toUpperCase());
  const status = drive.drive_status || "Upcoming";
  return `<article class="drive-card">
    <div class="drive-card-top">
      <div class="company-mark">${mark}</div>
      <span class="drive-status ${esc(status.toLowerCase())}">${esc(status)}</span>
    </div>
    <div class="company-name">${esc(drive.company)}</div>
    <h3>${esc(drive.title)}</h3>
    <div class="drive-meta"><span>⌖ ${esc(drive.location)}</span><span>${esc(drive.job_type)}</span><b>${esc(drive.package)}</b></div>
    <p class="drive-description">${esc(drive.description || "Placement opportunity for eligible students.")}</p>
    <div class="eligibility"><small>ELIGIBILITY</small><span>${esc(drive.eligibility || "See placement office for details.")}</span></div>
    ${timeline(drive)}
    ${showApply ? `<button class="btn btn-dark apply-drive" onclick="applyDrive(${drive.id})">Apply with resume ↗</button>` : ""}
  </article>`;
}

function dashboardShell(title, subtitle) {
  return `<section class="dashboard">
    <div class="dash-head"><div><div class="eyebrow">CAMPUS PLACEMENT PORTAL</div><h1>${esc(title)}</h1><p>${esc(subtitle)}</p></div>
      <button class="btn btn-outline" onclick="location.hash='drives'">Browse campus drives ↗</button>
    </div>
    <div id="dashboard-content"><div class="loading">Loading your dashboard…</div></div>
  </section>`;
}

async function renderDashboard() {
  if (!user) {
    location.hash = "";
    renderWelcome();
    openAuth("login");
    return;
  }
  $("#workspace").innerHTML = dashboardShell(
    user.role === "admin" ? "Placement overview." : "Your placement dashboard.",
    "Welcome, " + user.name + ". Keep track of campus opportunities and outcomes."
  );
  if (user.role === "admin") await renderAdmin();
  else await renderStudent();
}

async function renderDrives() {
  if (!user) {
    location.hash = "";
    renderWelcome();
    openAuth("login");
    return;
  }
  $("#workspace").innerHTML = `<section class="dashboard">
    <div class="dash-head"><div><div class="eyebrow">COMPANY OPPORTUNITIES</div><h1>Campus drives.</h1><p>Review eligibility and the complete schedule before applying.</p></div>
      <button class="btn btn-outline" onclick="location.hash='dashboard'">← Dashboard</button>
    </div>
    <div class="drive-toolbar"><input id="drive-search" placeholder="Search companies, roles or locations" oninput="loadDrives()"><span id="drive-count"></span></div>
    <div id="drive-list" class="drive-grid"><div class="loading">Loading campus drives…</div></div>
  </section>`;
  await loadDrives();
}

async function loadDrives() {
  const list = $("#drive-list");
  if (!list) return;
  const query = encodeURIComponent($("#drive-search").value || "");
  try {
    const drives = await request("/api/drives?q=" + query);
    $("#drive-count").textContent = drives.length + " drives";
    list.innerHTML = drives.length
      ? drives.map(drive => driveCard(drive)).join("")
      : `<div class="empty">No matching campus drives. Try another search.</div>`;
  } catch (error) {
    list.innerHTML = `<div class="empty">Could not load campus drives: ${esc(error.message)}</div>`;
  }
}

async function renderStudent() {
  const content = $("#dashboard-content");
  try {
    const [applications, drives] = await Promise.all([
      request("/api/applications"),
      request("/api/drives")
    ]);
    const shortlistCount = applications.filter(application =>
      ["Shortlisted", "Interview", "Selected"].includes(application.status)
    ).length;
    const selectedCount = applications.filter(application => application.status === "Selected").length;
    const upcoming = drives.filter(drive => drive.drive_status === "Upcoming").slice(0, 3);
    content.innerHTML = `
      <div class="metric-grid student-metrics">
        <div class="metric"><b>${applications.length}</b><span>APPLIED DRIVES</span></div>
        <div class="metric"><b>${shortlistCount}</b><span>SHORTLISTED COMPANIES</span></div>
        <div class="metric"><b>${selectedCount}</b><span>SELECTIONS</span></div>
      </div>
      <section class="dash-panel"><div class="panel-heading"><div><div class="eyebrow">NEXT OPPORTUNITIES</div><h2>Upcoming campus drives</h2></div><button class="text-link" onclick="location.hash='drives'">View all drives →</button></div>
        ${upcoming.length ? `<div class="drive-grid compact-grid">${upcoming.map(drive => driveCard(drive)).join("")}</div>` : `<div class="dash-empty">No upcoming drives are scheduled right now.</div>`}
      </section>
      <section class="dash-panel"><div class="panel-heading"><div><div class="eyebrow">YOUR APPLICATIONS</div><h2>Application tracker</h2></div><span class="result-count">${applications.length} total</span></div>
        ${applications.length ? `<div class="table-wrap"><table><thead><tr><th>ROLE</th><th>COMPANY</th><th>INTERVIEW</th><th>APPLIED</th><th>SELECTION STATUS</th></tr></thead><tbody>
          ${applications.map(application => `<tr><td><b>${esc(application.job.title)}</b></td><td>${esc(application.job.company)}</td><td>${esc(formatDate(application.job.interview_date))}</td><td>${new Date(application.applied_at).toLocaleDateString()}</td><td><span class="status ${esc(application.status)}">${esc(application.status)}</span></td></tr>`).join("")}
        </tbody></table></div>` : `<div class="dash-empty">You have not applied to a campus drive yet. Browse the scheduled drives to get started.</div>`}
      </section>`;
  } catch (error) {
    content.innerHTML = `<div class="dash-empty">${esc(error.message)}</div>`;
  }
}

async function renderAdmin() {
  const content = $("#dashboard-content");
  try {
    const [stats, applications, drives] = await Promise.all([
      request("/api/admin/stats"),
      request("/api/admin/applications"),
      request("/api/drives")
    ]);
    content.innerHTML = `
      <div class="metric-grid">
        <div class="metric"><b>${stats.companies}</b><span>COMPANIES</span></div>
        <div class="metric"><b>${stats.upcoming_drives}</b><span>UPCOMING DRIVES</span></div>
        <div class="metric"><b>${stats.students}</b><span>REGISTERED STUDENTS</span></div>
        <div class="metric"><b>${stats.applications}</b><span>APPLICATIONS</span></div>
      </div>
      <section class="dash-panel"><div class="panel-heading"><div><div class="eyebrow">COMPANY + SCHEDULE</div><h2>Add a company and schedule a drive</h2></div></div>
        <form class="drive-form" onsubmit="createDrive(event)">
          <label>Company name<input name="company" required maxlength="120" placeholder="Company name"></label>
          <label>Role / position<input name="title" required maxlength="160" placeholder="Graduate Software Engineer"></label>
          <label>Company logo URL<input name="company_logo" type="url" placeholder="https://example.com/logo.png"></label>
          <label>Location<input name="location" placeholder="Bengaluru / Hybrid"></label>
          <label>Package / stipend<input name="package" placeholder="₹8–12 LPA"></label>
          <label>Employment type<input name="job_type" placeholder="Full-time / Internship"></label>
          <label>Registration opens<input name="registration_open_date" type="date"></label>
          <label>Registration closes<input name="registration_close_date" type="date"></label>
          <label>Drive opening date<input name="opening_date" type="date"></label>
          <label>Drive closing date<input name="closing_date" type="date"></label>
          <label>Interview date<input name="interview_date" type="date"></label>
          <label class="wide-field">Eligibility criteria<textarea name="eligibility" placeholder="Degree, department, graduation year, CGPA or other criteria"></textarea></label>
          <label class="wide-field">Role details<textarea name="description" placeholder="Role responsibilities and placement details"></textarea></label>
          <button class="btn btn-dark">Publish campus drive ↗</button>
        </form>
      </section>
      <section class="dash-panel"><div class="panel-heading"><div><div class="eyebrow">CANDIDATE PIPELINE</div><h2>Manage applications</h2></div></div>
        ${applications.length ? `<div class="table-wrap"><table><thead><tr><th>STUDENT</th><th>DRIVE</th><th>APPLIED</th><th>RESUME</th><th>SELECTION STATUS</th></tr></thead><tbody>
          ${applications.map(application => `<tr><td><b>${esc(application.student.name)}</b><br>${esc(application.student.email)}<br>${esc(application.student.department)} · ${esc(application.student.graduation_year)}</td>
            <td>${esc(application.job.title)}<br>${esc(application.job.company)}</td><td>${new Date(application.applied_at).toLocaleDateString()}</td>
            <td><button class="text-link" onclick="downloadResume(${application.id})">Download PDF</button></td>
            <td><select onchange="updateStatus(${application.id},this.value)">${["Applied", "Shortlisted", "Interview", "Selected", "Rejected"].map(status => `<option ${application.status === status ? "selected" : ""}>${status}</option>`).join("")}</select></td></tr>`).join("")}
        </tbody></table></div>` : `<div class="dash-empty">No student applications received yet.</div>`}
      </section>
      <section class="dash-panel"><div class="panel-heading"><div><div class="eyebrow">SCHEDULED OPPORTUNITIES</div><h2>Campus drives</h2></div></div>
        ${drives.length ? `<div class="table-wrap"><table><thead><tr><th>COMPANY</th><th>ROLE</th><th>REGISTRATION CLOSES</th><th>DRIVE STATUS</th><th></th></tr></thead><tbody>
          ${drives.map(drive => `<tr><td>${esc(drive.company)}</td><td><b>${esc(drive.title)}</b></td><td>${esc(formatDate(drive.registration_close_date))}</td><td><span class="drive-status ${esc(drive.drive_status.toLowerCase())}">${esc(drive.drive_status)}</span></td><td><button class="text-link danger-link" onclick="deleteDrive(${drive.id})">Remove</button></td></tr>`).join("")}
        </tbody></table></div>` : `<div class="dash-empty">No drives have been scheduled.</div>`}
      </section>`;
  } catch (error) {
    content.innerHTML = `<div class="dash-empty">${esc(error.message)}</div>`;
  }
}

async function applyDrive(id) {
  if (!user || user.role !== "student") {
    toast("Sign in with a student account to apply");
    return;
  }
  const input = document.createElement("input");
  input.type = "file";
  input.accept = ".pdf,application/pdf";
  input.onchange = async () => {
    if (!input.files[0]) return;
    const form = new FormData();
    form.append("resume", input.files[0]);
    try {
      await request(`/api/drives/${id}/apply`, { method: "POST", body: form });
      toast("Application submitted successfully");
      if (location.hash === "#dashboard") renderDashboard();
    } catch (error) {
      toast(error.message);
    }
  };
  input.click();
}

async function createDrive(event) {
  event.preventDefault();
  const data = Object.fromEntries(new FormData(event.target));
  try {
    await request("/api/drives", { method: "POST", body: JSON.stringify(data) });
    toast("Campus drive scheduled");
    await renderAdmin();
  } catch (error) {
    toast(error.message);
  }
}

async function deleteDrive(id) {
  if (!confirm("Remove this drive and its applications?")) return;
  try {
    await request("/api/drives/" + id, { method: "DELETE" });
    toast("Campus drive removed");
    await renderAdmin();
  } catch (error) {
    toast(error.message);
  }
}

async function updateStatus(id, status) {
  try {
    await request("/api/admin/applications/" + id, {
      method: "PATCH",
      body: JSON.stringify({ status })
    });
    toast("Application status updated");
  } catch (error) {
    toast(error.message);
  }
}

async function downloadResume(applicationId) {
  try {
    const response = await fetch(`/api/applications/${applicationId}/resume`, { headers: headers() });
    if (!response.ok) {
      let error = {};
      try { error = await response.json(); } catch {}
      throw new Error(error.detail || "Could not download resume");
    }
    const blobUrl = URL.createObjectURL(await response.blob());
    const link = document.createElement("a");
    link.href = blobUrl;
    link.download = "resume.pdf";
    link.click();
    URL.revokeObjectURL(blobUrl);
  } catch (error) {
    toast(error.message);
  }
}

window.addEventListener("hashchange", () => {
  if (location.hash === "#dashboard") renderDashboard();
  else if (location.hash === "#drives") renderDrives();
  else renderWelcome();
});

async function start() {
  updateNav();
  if (token) {
    try {
      user = await request("/api/me");
      localStorage.setItem("cc_user", JSON.stringify(user));
      updateNav();
      if (location.hash === "#drives") await renderDrives();
      else await renderDashboard();
      return;
    } catch {
      token = "";
      user = null;
      localStorage.removeItem("cc_token");
      localStorage.removeItem("cc_user");
      updateNav();
    }
  }
  renderWelcome();
  if (location.hash) location.hash = "";
}

start();
