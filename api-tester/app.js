const STORAGE_KEY = "saas_microservices_api_tester_v1";

const DEFAULT_SERVICES = [
  {
    id: "auth-service",
    name: "auth-service",
    baseUrl: "http://127.0.0.1:8000",
    healthPath: "/",
    status: "unknown",
    endpoints: [
      {
        id: "auth-health",
        group: "Health",
        method: "GET",
        path: "/",
        summary: "Service & DB Health Check",
        description: "Runs SELECT 1 on the auth PostgreSQL database and verifies service status.",
        protected: false,
        pathParams: [],
        queryParams: [],
        body: null,
      },
      {
        id: "auth-register",
        group: "Public Auth",
        method: "POST",
        path: "/auth/register",
        summary: "Register Organisation & Admin",
        description: "Creates a new Organisation, seeds default profiles (admin, manager, staff), and creates the first Admin user.",
        protected: false,
        pathParams: [],
        queryParams: [],
        body: {
          organisation_name: "Acme Corp",
          name: "Admin User",
          email: "admin@acme.com",
          password: "Password@123",
        },
      },
      {
        id: "auth-login",
        group: "Public Auth",
        method: "POST",
        path: "/auth/login",
        summary: "Login & Get JWT Token",
        description: "Verifies email + password and returns a Bearer access_token (auto-saved in this UI).",
        protected: false,
        pathParams: [],
        queryParams: [],
        body: {
          email: "admin@acme.com",
          password: "Password@123",
        },
      },
      {
        id: "auth-set-password",
        group: "Public Auth",
        method: "PUT",
        path: "/auth/setPassword",
        summary: "Set / Reset User Password",
        description: "Updates the password for an existing user identified by email.",
        protected: false,
        pathParams: [],
        queryParams: [],
        body: {
          email: "admin@acme.com",
          newPassword: "NewPassword@123",
        },
      },
      {
        id: "auth-me",
        group: "Protected (JWT)",
        method: "GET",
        path: "/auth/me",
        summary: "Get Current Authenticated User",
        description: "Decodes the Bearer JWT token and returns the current user, profile, and organisation.",
        protected: true,
        pathParams: [],
        queryParams: [],
        body: null,
      },
      {
        id: "auth-organisations",
        group: "Protected (JWT)",
        method: "GET",
        path: "/auth/organisations",
        summary: "List All Organisations",
        description: "Returns all registered organisations.",
        protected: true,
        pathParams: [],
        queryParams: [],
        body: null,
      },
      {
        id: "auth-users-list",
        group: "Protected (JWT)",
        method: "GET",
        path: "/auth/users",
        summary: "List Users (Optional Org Filter)",
        description: "Lists all users, or filters by organisationId query parameter.",
        protected: true,
        pathParams: [],
        queryParams: [
          { key: "organisationId", value: "", placeholder: "Optional integer (e.g. 1)" },
        ],
        body: null,
      },
      {
        id: "auth-user-by-id",
        group: "Protected (JWT)",
        method: "GET",
        path: "/auth/users/{userId}",
        summary: "Get User by ID",
        description: "Fetches a single user by integer userId.",
        protected: true,
        pathParams: [{ key: "userId", value: "1" }],
        queryParams: [],
        body: null,
      },
      {
        id: "auth-user-invite",
        group: "Protected (JWT)",
        method: "POST",
        path: "/auth/userInvite",
        summary: "Invite User to Organisation",
        description: "Creates a new user inside an existing organisation & profile (defaults password to User@123456 if omitted).",
        protected: true,
        pathParams: [],
        queryParams: [],
        body: {
          organisation_id: 1,
          profile_id: 2,
          name: "Jane Doe",
          email: "jane@acme.com",
          password: "User@123456",
        },
      },
      {
        id: "auth-user-inactive",
        group: "Protected (JWT)",
        method: "PUT",
        path: "/auth/inactive/{userId}",
        summary: "Deactivate User",
        description: "Sets is_active = False for the specified userId.",
        protected: true,
        pathParams: [{ key: "userId", value: "1" }],
        queryParams: [],
        body: null,
      },
      {
        id: "auth-user-active",
        group: "Protected (JWT)",
        method: "PUT",
        path: "/auth/active/{userId}",
        summary: "Activate User",
        description: "Sets is_active = True for the specified userId.",
        protected: true,
        pathParams: [{ key: "userId", value: "1" }],
        queryParams: [],
        body: null,
      },
      {
        id: "auth-org-delete",
        group: "Protected (JWT)",
        method: "DELETE",
        path: "/auth/organisation/{organisationId}",
        summary: "Delete Organisation",
        description: "Deletes the organisation along with its profiles and users.",
        protected: true,
        pathParams: [{ key: "organisationId", value: "1" }],
        queryParams: [],
        body: null,
      },
    ],
  },
];

// --- State ---
const state = {
  services: structuredClone(DEFAULT_SERVICES),
  activeServiceId: "auth-service",
  activeEndpointId: "auth-health",
  token: "",
  useProxy: window.location.protocol !== "file:",
  autoAuth: true,
  pathValues: {},
  queryRows: [],
  headerRows: [{ key: "Content-Type", value: "application/json" }],
  sampleBody: null,
  history: [],
  lastResponseRaw: "",
};

function loadState() {
  try {
    const saved = JSON.parse(localStorage.getItem(STORAGE_KEY) || "null");
    if (!saved) return;
    if (Array.isArray(saved.services) && saved.services.length) {
      state.services = saved.services;
    }
    if (saved.activeServiceId) state.activeServiceId = saved.activeServiceId;
    if (saved.activeEndpointId) state.activeEndpointId = saved.activeEndpointId;
    if (typeof saved.token === "string") state.token = saved.token;
    if (typeof saved.autoAuth === "boolean") state.autoAuth = saved.autoAuth;
    if (typeof saved.useProxy === "boolean" && window.location.protocol !== "file:") {
      state.useProxy = saved.useProxy;
    }
  } catch {
    // Ignore corrupt localStorage
  }
}

function saveState() {
  try {
    localStorage.setItem(
      STORAGE_KEY,
      JSON.stringify({
        services: state.services,
        activeServiceId: state.activeServiceId,
        activeEndpointId: state.activeEndpointId,
        token: state.token,
        autoAuth: state.autoAuth,
        useProxy: state.useProxy,
      })
    );
  } catch {
    // Ignore storage quota errors
  }
}

// --- Helpers ---
const $ = (id) => document.getElementById(id);

function esc(str) {
  return String(str ?? "")
    .replace(/&/g, "&amp;")
    .replace(/</g, "&lt;")
    .replace(/>/g, "&gt;")
    .replace(/"/g, "&quot;")
    .replace(/'/g, "&#39;");
}

function getActiveService() {
  return state.services.find((s) => s.id === state.activeServiceId) || state.services[0];
}

function getActiveEndpoint() {
  const svc = getActiveService();
  return svc.endpoints.find((e) => e.id === state.activeEndpointId) || svc.endpoints[0] || null;
}

function decodeJwtPayload(token) {
  try {
    const parts = token.split(".");
    if (parts.length !== 3) return null;
    const base64 = parts[1].replace(/-/g, "+").replace(/_/g, "/");
    return JSON.parse(atob(base64));
  } catch {
    return null;
  }
}

function syntaxHighlightJson(str) {
  const escaped = str
    .replace(/&/g, "&amp;")
    .replace(/</g, "&lt;")
    .replace(/>/g, "&gt;");
  return escaped.replace(
    /("(\\u[a-zA-Z0-9]{4}|\\[^u]|[^\\"])*"(\s*:)?|\b(true|false|null)\b|-?\d+(?:\.\d*)?(?:[eE][+\-]?\d+)?)/g,
    (match) => {
      let cls = "json-number";
      if (/^"/.test(match)) {
        cls = /:$/.test(match) ? "json-key" : "json-string";
      } else if (/true|false/.test(match)) {
        cls = "json-boolean";
      } else if (/null/.test(match)) {
        cls = "json-null";
      }
      return `<span class="${cls}">${match}</span>`;
    }
  );
}

function buildResolvedUrl() {
  const baseUrl = $("baseUrlInput").value.trim().replace(/\/+$/, "");
  let path = $("reqPathInput").value.trim();
  if (!path.startsWith("/")) path = "/" + path;

  for (const [k, v] of Object.entries(state.pathValues)) {
    path = path.replaceAll(`{${k}}`, encodeURIComponent(v ?? ""));
  }

  const params = new URLSearchParams();
  for (const row of state.queryRows) {
    if (row.key.trim() && String(row.value).trim() !== "") {
      params.append(row.key.trim(), String(row.value).trim());
    }
  }
  const qs = params.toString();
  return qs ? `${baseUrl}${path}?${qs}` : `${baseUrl}${path}`;
}

function buildHeadersObject() {
  const headers = {};
  for (const row of state.headerRows) {
    if (row.key.trim() && row.value.trim()) {
      headers[row.key.trim()] = row.value.trim();
    }
  }
  const ep = getActiveEndpoint();
  const pathModified = ep && $("reqPathInput").value.trim() !== ep.path;
  const shouldAttachAuth = state.autoAuth && state.token.trim() && (!ep || ep.protected || pathModified);
  if (shouldAttachAuth && !headers.Authorization) {
    headers.Authorization = `Bearer ${state.token.trim()}`;
  }
  return headers;
}

function updateCurlPreview() {
  const method = $("reqMethodSelect").value;
  const url = buildResolvedUrl();
  const headers = buildHeadersObject();
  const parts = [`curl -X ${method} "${url}"`];

  for (const [k, v] of Object.entries(headers)) {
    parts.push(`  -H "${k}: ${v}"`);
  }

  const bodyText = $("reqBodyInput").value.trim();
  if (bodyText && !["GET", "HEAD"].includes(method)) {
    parts.push(`  -d '${bodyText.replace(/'/g, "'\\''")}'`);
  }
  $("curlPreview").textContent = parts.join(" \\\n");
}

// --- Rendering ---
function renderTokenBar() {
  $("bearerTokenInput").value = state.token;
  $("autoAuthToggle").checked = state.autoAuth;
  $("useProxyToggle").checked = state.useProxy;

  const pill = $("tokenStatusPill");
  const text = $("tokenStatusText");
  const claimsPreview = $("jwtClaimsPreview");

  if (!state.token.trim()) {
    pill.classList.remove("authenticated");
    text.textContent = "No JWT Token";
    claimsPreview.textContent = "";
    return;
  }

  pill.classList.add("authenticated");
  const claims = decodeJwtPayload(state.token.trim());
  if (claims) {
    text.textContent = `JWT Active (user #${claims.sub ?? "?"})`;
    const expStr = claims.exp
      ? `exp ${new Date(claims.exp * 1000).toLocaleTimeString()}`
      : "";
    claimsPreview.textContent = `• sub=${claims.sub ?? "?"} org=${claims.org_id ?? "?"} profile=${claims.profile ?? "?"} ${expStr}`;
  } else {
    text.textContent = "Bearer Token Set";
    claimsPreview.textContent = "";
  }
}

function renderServices() {
  const list = $("serviceList");
  list.innerHTML = "";
  const activeSvc = getActiveService();

  for (const svc of state.services) {
    const item = document.createElement("div");
    item.className = `service-item ${svc.id === activeSvc.id ? "active" : ""}`;
    item.innerHTML = `
      <div class="service-info">
        <span class="service-name">${esc(svc.name)}</span>
        <span class="service-url">${esc(svc.baseUrl)}</span>
      </div>
      <span class="service-dot ${esc(svc.status)}" title="Status: ${esc(svc.status)}"></span>
    `;
    item.addEventListener("click", () => selectService(svc.id));
    list.appendChild(item);
  }

  $("baseUrlInput").value = activeSvc.baseUrl;
  $("activeServiceLabel").textContent = `${activeSvc.name} (${activeSvc.endpoints.length})`;
  updateHealthBadge(activeSvc.status);
}

function updateHealthBadge(status) {
  const badge = $("activeHealthBadge");
  badge.className = "health-badge";
  if (status === "online") {
    badge.classList.add("ok");
    badge.textContent = "Online";
  } else if (status === "offline") {
    badge.classList.add("err");
    badge.textContent = "Offline";
  } else {
    badge.textContent = "Unknown";
  }
}

function renderEndpoints() {
  const svc = getActiveService();
  const filter = $("endpointSearch").value.trim().toLowerCase();
  const container = $("endpointList");
  container.innerHTML = "";

  const filtered = svc.endpoints.filter((ep) => {
    if (!filter) return true;
    return (
      ep.path.toLowerCase().includes(filter) ||
      ep.summary.toLowerCase().includes(filter) ||
      ep.method.toLowerCase().includes(filter)
    );
  });

  if (!filtered.length) {
    container.innerHTML = `<p class="muted">No matching endpoints.</p>`;
    return;
  }

  const groups = new Map();
  for (const ep of filtered) {
    const g = ep.group || "Endpoints";
    if (!groups.has(g)) groups.set(g, []);
    groups.get(g).push(ep);
  }

  for (const [groupName, items] of groups.entries()) {
    const groupEl = document.createElement("div");
    const titleEl = document.createElement("div");
    titleEl.className = "endpoint-group-title";
    titleEl.textContent = groupName;
    groupEl.appendChild(titleEl);

    for (const ep of items) {
      const el = document.createElement("div");
      el.className = `endpoint-item ${ep.id === state.activeEndpointId ? "active" : ""}`;
      el.title = ep.summary;
      el.innerHTML = `
        <span class="method-badge method-${esc(ep.method)}">${esc(ep.method)}</span>
        <span class="endpoint-path">${esc(ep.path)}</span>
        ${ep.protected ? '<span class="lock-icon" title="Requires Bearer JWT">🔒</span>' : ""}
      `;
      el.addEventListener("click", () => selectEndpoint(ep.id));
      groupEl.appendChild(el);
    }
    container.appendChild(groupEl);
  }
}

function renderParams() {
  const ep = getActiveEndpoint();
  const pathBlock = $("pathParamsContainer");
  const pathList = $("pathParamsList");
  pathList.innerHTML = "";

  const pathKeys = ep ? ep.pathParams.map((p) => p.key) : [];
  if (pathKeys.length) {
    pathBlock.classList.remove("hidden");
    for (const key of pathKeys) {
      const row = document.createElement("div");
      row.className = "kv-row";
      row.innerHTML = `
        <span class="kv-key">{${esc(key)}}</span>
        <input type="text" value="${esc(state.pathValues[key] ?? "")}" placeholder="${esc(key)}" />
        <span></span>
      `;
      row.querySelector("input").addEventListener("input", (e) => {
        state.pathValues[key] = e.target.value;
        updateCurlPreview();
      });
      pathList.appendChild(row);
    }
  } else {
    pathBlock.classList.add("hidden");
  }

  const queryList = $("queryParamsList");
  queryList.innerHTML = "";
  if (!state.queryRows.length) {
    queryList.innerHTML = `<span class="muted">No query parameters.</span>`;
  } else {
    state.queryRows.forEach((q, idx) => {
      const row = document.createElement("div");
      row.className = "kv-row";
      row.innerHTML = `
        <input type="text" class="q-key" value="${esc(q.key)}" placeholder="param name" />
        <input type="text" class="q-val" value="${esc(q.value)}" placeholder="${esc(q.placeholder || "value")}" />
        <button class="btn btn-ghost btn-sm">×</button>
      `;
      row.querySelector(".q-key").addEventListener("input", (e) => {
        state.queryRows[idx].key = e.target.value;
        updateCurlPreview();
      });
      row.querySelector(".q-val").addEventListener("input", (e) => {
        state.queryRows[idx].value = e.target.value;
        updateCurlPreview();
      });
      row.querySelector("button").addEventListener("click", () => {
        state.queryRows.splice(idx, 1);
        renderParams();
        updateCurlPreview();
      });
      queryList.appendChild(row);
    });
  }

  const activeCount = pathKeys.length + state.queryRows.filter((q) => q.key.trim()).length;
  $("paramsCount").textContent = String(activeCount);
}

function renderHeaders() {
  const list = $("headersList");
  list.innerHTML = "";
  state.headerRows.forEach((h, idx) => {
    const row = document.createElement("div");
    row.className = "kv-row";
    row.innerHTML = `
      <input type="text" class="h-key" value="${esc(h.key)}" placeholder="Header-Name" />
      <input type="text" class="h-val" value="${esc(h.value)}" placeholder="Value" />
      <button class="btn btn-ghost btn-sm">×</button>
    `;
    row.querySelector(".h-key").addEventListener("input", (e) => {
      state.headerRows[idx].key = e.target.value;
      updateCurlPreview();
    });
    row.querySelector(".h-val").addEventListener("input", (e) => {
      state.headerRows[idx].value = e.target.value;
      updateCurlPreview();
    });
    row.querySelector("button").addEventListener("click", () => {
      state.headerRows.splice(idx, 1);
      renderHeaders();
      updateCurlPreview();
    });
    list.appendChild(row);
  });
  $("headersCount").textContent = String(state.headerRows.filter((h) => h.key.trim()).length);
}

function renderActiveEndpoint() {
  const ep = getActiveEndpoint();
  if (!ep) {
    $("reqTitle").textContent = "No endpoints in this service";
    $("reqDescription").textContent = "Click 'Sync OpenAPI' to import endpoints from /openapi.json.";
    return;
  }

  $("reqMethodBadge").className = `method-badge method-${ep.method}`;
  $("reqMethodBadge").textContent = ep.method;
  $("reqTitle").textContent = ep.summary;
  $("reqDescription").textContent = ep.description || "";

  const authBadge = $("reqAuthBadge");
  authBadge.className = `auth-tag ${ep.protected ? "protected" : ""}`;
  authBadge.textContent = ep.protected ? "🔒 Protected (JWT)" : "Public";

  $("reqMethodSelect").value = ep.method;
  $("reqPathInput").value = ep.path;

  state.pathValues = {};
  for (const p of ep.pathParams || []) {
    state.pathValues[p.key] = p.value ?? "";
  }
  state.queryRows = (ep.queryParams || []).map((q) => ({ ...q }));
  state.sampleBody = ep.body;

  $("reqBodyInput").value = ep.body ? JSON.stringify(ep.body, null, 2) : "";
  $("jsonErrorMsg").classList.add("hidden");

  renderParams();
  renderHeaders();
  updateCurlPreview();

  // Auto-switch to Body tab for POST/PUT/PATCH with a body, else Params tab
  const targetTab = ep.body ? "bodyTab" : "paramsTab";
  activateRequestTab(targetTab);
}

function renderHistory() {
  $("historyCount").textContent = String(state.history.length);
  const container = $("historyList");
  if (!state.history.length) {
    container.innerHTML = `<p class="muted">No requests sent yet.</p>`;
    return;
  }
  container.innerHTML = "";
  state.history.forEach((item) => {
    const row = document.createElement("div");
    row.className = "history-item";
    row.innerHTML = `
      <div class="inline-row">
        <span class="method-badge method-${esc(item.method)}">${esc(item.method)}</span>
        <span class="endpoint-path">${esc(item.url)}</span>
      </div>
      <div class="inline-row">
        <span class="status-badge ${item.status >= 200 && item.status < 300 ? "ok" : "err"}">${esc(item.status)}</span>
        <span class="meta-stat">${esc(item.elapsedMs)} ms</span>
      </div>
    `;
    row.addEventListener("click", () => displayResponse(item));
    container.appendChild(row);
  });
}

function displayResponse(res) {
  const badge = $("respStatusBadge");
  badge.className = "status-badge";
  if (res.status >= 200 && res.status < 300) badge.classList.add("ok");
  else if (res.status >= 400 && res.status < 500) badge.classList.add("warn");
  else badge.classList.add("err");

  badge.textContent = `HTTP ${res.status}`;
  $("respTime").textContent = `${res.elapsedMs} ms`;
  $("respSize").textContent = `${new Blob([res.body]).size} B`;

  state.lastResponseRaw = res.body;
  $("respRawBody").textContent = res.body || "(empty body)";

  try {
    const parsed = JSON.parse(res.body);
    const pretty = JSON.stringify(parsed, null, 2);
    $("respPrettyBody").innerHTML = syntaxHighlightJson(pretty);
  } catch {
    $("respPrettyBody").textContent = res.body || "(empty body)";
  }

  const headerEntries = Object.entries(res.headers || {});
  $("respHeadersCount").textContent = String(headerEntries.length);
  $("respHeadersBody").textContent = JSON.stringify(res.headers || {}, null, 2);
}

// --- Selection & Actions ---
function selectService(serviceId) {
  state.activeServiceId = serviceId;
  const svc = getActiveService();
  state.activeEndpointId = svc.endpoints[0]?.id || "";
  saveState();
  renderServices();
  renderEndpoints();
  renderActiveEndpoint();
}

function selectEndpoint(endpointId) {
  state.activeEndpointId = endpointId;
  saveState();
  renderEndpoints();
  renderActiveEndpoint();
}

async function executeHttp({ method, url, headers = {}, body = null }) {
  if (state.useProxy) {
    const proxyRes = await fetch("/proxy", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ method, url, headers, body }),
    });
    const data = await proxyRes.json();
    if (proxyRes.status >= 400 && data.error) {
      throw new Error(data.error);
    }
    return {
      status: data.status,
      elapsedMs: data.elapsed_ms,
      headers: data.headers || {},
      body: data.body || "",
    };
  }

  const started = performance.now();
  const res = await fetch(url, {
    method,
    headers,
    body: body && !["GET", "HEAD"].includes(method) ? body : undefined,
  });
  const text = await res.text();
  const elapsedMs = Math.round((performance.now() - started) * 10) / 10;
  const resHeaders = {};
  res.headers.forEach((v, k) => {
    resHeaders[k] = v;
  });
  return { status: res.status, elapsedMs, headers: resHeaders, body: text };
}

async function sendCurrentRequest() {
  const method = $("reqMethodSelect").value;
  const url = buildResolvedUrl();
  const headers = buildHeadersObject();
  const bodyRaw = $("reqBodyInput").value.trim();

  $("jsonErrorMsg").classList.add("hidden");
  if (bodyRaw && !["GET", "HEAD"].includes(method)) {
    try {
      JSON.parse(bodyRaw);
    } catch (err) {
      $("jsonErrorMsg").textContent = `Invalid JSON body: ${err.message}`;
      $("jsonErrorMsg").classList.remove("hidden");
      activateRequestTab("bodyTab");
      return;
    }
  }

  const btn = $("sendRequestBtn");
  btn.disabled = true;
  btn.textContent = "Sending...";

  try {
    const result = await executeHttp({
      method,
      url,
      headers,
      body: bodyRaw && !["GET", "HEAD"].includes(method) ? bodyRaw : null,
    });

    displayResponse(result);
    state.history.unshift({ method, url, ...result });
    if (state.history.length > 25) state.history.pop();
    renderHistory();

    // Auto-capture JWT access_token on login
    if (result.status >= 200 && result.status < 300 && url.includes("/auth/login")) {
      try {
        const parsed = JSON.parse(result.body);
        if (parsed.access_token) {
          state.token = parsed.access_token;
          saveState();
          renderTokenBar();
          updateCurlPreview();
        }
      } catch {
        // Ignore non-JSON login response
      }
    }
  } catch (err) {
    displayResponse({
      status: 0,
      elapsedMs: 0,
      headers: {},
      body: JSON.stringify({ error: err.message }, null, 2),
    });
  } finally {
    btn.disabled = false;
    btn.innerHTML = 'Send <span class="kbd">Ctrl+↵</span>';
  }
}

async function checkServiceHealth(svc) {
  const url = `${svc.baseUrl.replace(/\/+$/, "")}${svc.healthPath || "/"}`;
  try {
    const res = await executeHttp({ method: "GET", url });
    svc.status = res.status >= 200 && res.status < 400 ? "online" : "offline";
  } catch {
    svc.status = "offline";
  }
  renderServices();
}

// --- OpenAPI Parser ---
function resolveSchemaSample(schema, components) {
  if (!schema) return null;
  if (schema.$ref) {
    const refName = schema.$ref.split("/").pop();
    return resolveSchemaSample(components?.schemas?.[refName], components);
  }
  if (schema.anyOf) {
    const nonNull = schema.anyOf.find((s) => s.type !== "null");
    return resolveSchemaSample(nonNull || schema.anyOf[0], components);
  }
  if (schema.type === "object" || schema.properties) {
    const out = {};
    for (const [k, prop] of Object.entries(schema.properties || {})) {
      out[k] = resolveSchemaSample(prop, components);
    }
    return out;
  }
  if (schema.type === "array") {
    return [resolveSchemaSample(schema.items, components)];
  }
  if (schema.example !== undefined) return schema.example;
  if (schema.default !== undefined) return schema.default;
  if (schema.format === "email") return "user@example.com";
  if (schema.type === "integer" || schema.type === "number") return 1;
  if (schema.type === "boolean") return true;
  return "string";
}

function parseOpenApiSpec(spec, serviceId) {
  const endpoints = [];
  for (const [path, methods] of Object.entries(spec.paths || {})) {
    for (const [methodLower, op] of Object.entries(methods)) {
      const method = methodLower.toUpperCase();
      if (!["GET", "POST", "PUT", "PATCH", "DELETE"].includes(method)) continue;

      const params = op.parameters || [];
      const pathParams = params
        .filter((p) => p.in === "path")
        .map((p) => ({ key: p.name, value: "1" }));
      const queryParams = params
        .filter((p) => p.in === "query")
        .map((p) => ({ key: p.name, value: "" }));

      const jsonSchema = op.requestBody?.content?.["application/json"]?.schema;
      const body = jsonSchema ? resolveSchemaSample(jsonSchema, spec.components) : null;
      const isProtected = Array.isArray(op.security) && op.security.length > 0;

      endpoints.push({
        id: `${serviceId}-${method}-${path}`,
        group: (op.tags && op.tags[0]) || "Endpoints",
        method,
        path,
        summary: op.summary || `${method} ${path}`,
        description: op.description || "",
        protected: isProtected,
        pathParams,
        queryParams,
        body,
      });
    }
  }
  return endpoints;
}

async function syncServiceOpenApi(svc) {
  const url = `${svc.baseUrl.replace(/\/+$/, "")}/openapi.json`;
  const res = await executeHttp({ method: "GET", url });
  if (res.status < 200 || res.status >= 300) {
    throw new Error(`OpenAPI fetch failed with HTTP ${res.status}`);
  }
  const spec = JSON.parse(res.body);
  const endpoints = parseOpenApiSpec(spec, svc.id);
  if (!endpoints.length) throw new Error("No paths found in openapi.json");

  svc.endpoints = endpoints;
  svc.status = "online";
  if (svc.id === state.activeServiceId) {
    state.activeEndpointId = endpoints[0].id;
  }
  saveState();
  renderServices();
  renderEndpoints();
  renderActiveEndpoint();
}

// --- Tabs & Events ---
function activateRequestTab(tabId) {
  document.querySelectorAll("#requestTabs .tab").forEach((t) => {
    t.classList.toggle("active", t.dataset.tab === tabId);
  });
  document.querySelectorAll(".tab-content").forEach((c) => {
    c.classList.toggle("active", c.id === tabId);
  });
}

function wireEvents() {
  document.querySelectorAll("#requestTabs .tab").forEach((btn) => {
    btn.addEventListener("click", () => activateRequestTab(btn.dataset.tab));
  });

  document.querySelectorAll("#responseTabs .tab").forEach((btn) => {
    btn.addEventListener("click", () => {
      document.querySelectorAll("#responseTabs .tab").forEach((t) => {
        t.classList.toggle("active", t === btn);
      });
      document.querySelectorAll(".rtab-content").forEach((c) => {
        c.classList.toggle("active", c.id === btn.dataset.rtab);
      });
    });
  });

  $("baseUrlInput").addEventListener("input", (e) => {
    const svc = getActiveService();
    svc.baseUrl = e.target.value;
    saveState();
    renderServices();
    updateCurlPreview();
  });

  $("bearerTokenInput").addEventListener("input", (e) => {
    state.token = e.target.value;
    saveState();
    renderTokenBar();
    updateCurlPreview();
  });

  $("autoAuthToggle").addEventListener("change", (e) => {
    state.autoAuth = e.target.checked;
    saveState();
    updateCurlPreview();
  });

  $("useProxyToggle").addEventListener("change", (e) => {
    state.useProxy = e.target.checked;
    saveState();
  });

  $("clearTokenBtn").addEventListener("click", () => {
    state.token = "";
    saveState();
    renderTokenBar();
    updateCurlPreview();
  });

  $("endpointSearch").addEventListener("input", renderEndpoints);
  $("reqMethodSelect").addEventListener("change", updateCurlPreview);
  $("reqPathInput").addEventListener("input", updateCurlPreview);
  $("reqBodyInput").addEventListener("input", updateCurlPreview);

  $("addQueryParamBtn").addEventListener("click", () => {
    state.queryRows.push({ key: "", value: "" });
    renderParams();
  });

  $("addHeaderBtn").addEventListener("click", () => {
    state.headerRows.push({ key: "", value: "" });
    renderHeaders();
  });

  $("formatBodyBtn").addEventListener("click", () => {
    try {
      const parsed = JSON.parse($("reqBodyInput").value);
      $("reqBodyInput").value = JSON.stringify(parsed, null, 2);
      $("jsonErrorMsg").classList.add("hidden");
      updateCurlPreview();
    } catch (err) {
      $("jsonErrorMsg").textContent = `Invalid JSON: ${err.message}`;
      $("jsonErrorMsg").classList.remove("hidden");
    }
  });

  $("resetBodyBtn").addEventListener("click", () => {
    $("reqBodyInput").value = state.sampleBody ? JSON.stringify(state.sampleBody, null, 2) : "";
    $("jsonErrorMsg").classList.add("hidden");
    updateCurlPreview();
  });

  $("sendRequestBtn").addEventListener("click", sendCurrentRequest);
  document.addEventListener("keydown", (e) => {
    if ((e.ctrlKey || e.metaKey) && e.key === "Enter") {
      sendCurrentRequest();
    }
  });

  $("checkHealthBtn").addEventListener("click", () => checkServiceHealth(getActiveService()));
  $("checkAllHealthBtn").addEventListener("click", () => {
    state.services.forEach((svc) => checkServiceHealth(svc));
  });

  $("syncActiveOpenApiBtn").addEventListener("click", async () => {
    const svc = getActiveService();
    try {
      await syncServiceOpenApi(svc);
    } catch (err) {
      displayResponse({
        status: 0,
        elapsedMs: 0,
        headers: {},
        body: JSON.stringify({ error: `OpenAPI sync failed: ${err.message}` }, null, 2),
      });
    }
  });

  $("copyRespBtn").addEventListener("click", () => {
    navigator.clipboard?.writeText(state.lastResponseRaw || "");
  });
  $("copyCurlBtn").addEventListener("click", () => {
    navigator.clipboard?.writeText($("curlPreview").textContent || "");
  });

  // Modal controls
  $("openAddServiceBtn").addEventListener("click", () => {
    $("serviceModalError").classList.add("hidden");
    $("serviceModal").classList.remove("hidden");
  });
  $("closeServiceModalBtn").addEventListener("click", () => {
    $("serviceModal").classList.add("hidden");
  });

  async function addService(shouldSync) {
    const name = $("newServiceName").value.trim();
    const baseUrl = $("newServiceUrl").value.trim().replace(/\/+$/, "");
    const errEl = $("serviceModalError");
    errEl.classList.add("hidden");

    if (!name || !baseUrl) {
      errEl.textContent = "Please provide both Service Name and Base URL.";
      errEl.classList.remove("hidden");
      return;
    }

    const svc = {
      id: `${name.toLowerCase().replace(/[^a-z0-9]+/g, "-")}-${Date.now()}`,
      name,
      baseUrl,
      healthPath: "/",
      status: "unknown",
      endpoints: [],
    };

    if (shouldSync) {
      try {
        const res = await executeHttp({ method: "GET", url: `${baseUrl}/openapi.json` });
        if (res.status < 200 || res.status >= 300) {
          throw new Error(`HTTP ${res.status} fetching /openapi.json`);
        }
        const spec = JSON.parse(res.body);
        svc.endpoints = parseOpenApiSpec(spec, svc.id);
        svc.status = "online";
      } catch (err) {
        errEl.textContent = `Could not sync OpenAPI: ${err.message}`;
        errEl.classList.remove("hidden");
        return;
      }
    }

    state.services.push(svc);
    state.activeServiceId = svc.id;
    state.activeEndpointId = svc.endpoints[0]?.id || "";
    saveState();
    $("serviceModal").classList.add("hidden");
    $("newServiceName").value = "";
    $("newServiceUrl").value = "";
    renderServices();
    renderEndpoints();
    renderActiveEndpoint();
  }

  $("syncAndAddServiceBtn").addEventListener("click", () => addService(true));
  $("addEmptyServiceBtn").addEventListener("click", () => addService(false));
}

// --- Boot ---
loadState();
wireEvents();
renderTokenBar();
renderServices();
renderEndpoints();
renderActiveEndpoint();
state.services.forEach((svc) => checkServiceHealth(svc));
