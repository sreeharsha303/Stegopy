const StegoPy = (() => {
  const IMAGE_ALGOS = [
    { value: "lsb", label: "LSB" },
    { value: "dct", label: "DCT" },
  ];
  const AUDIO_ALGOS = [
    { value: "audio_phase", label: "Phase Coding" },
    { value: "audio_echo", label: "Echo Hiding" },
  ];

  function $(sel, root = document) {
    return root.querySelector(sel);
  }

  function setStatus(el, text, kind = "") {
    if (!el) return;
    el.textContent = text || "";
    el.classList.remove("error", "ok");
    if (kind) el.classList.add(kind);
  }

  function fillAlgoSelect(select, format, includeAuto = false) {
    const options = format === "audio" ? AUDIO_ALGOS : IMAGE_ALGOS;
    select.innerHTML = "";
    if (includeAuto) {
      const opt = document.createElement("option");
      opt.value = "";
      opt.textContent = "Auto-detect";
      select.appendChild(opt);
    }
    options.forEach((o) => {
      const opt = document.createElement("option");
      opt.value = o.value;
      opt.textContent = o.label;
      select.appendChild(opt);
    });
  }

  function syncAccept(input, format) {
    input.accept = format === "audio" ? "audio/wav,audio/*" : "image/*";
  }

  async function api(url, options = {}) {
    const res = await fetch(url, {
      credentials: "include",
      ...options,
    });
    const contentType = res.headers.get("content-type") || "";
    const body = contentType.includes("application/json")
      ? await res.json()
      : await res.text();
    if (!res.ok) {
      const detail =
        typeof body === "object" && body?.detail
          ? typeof body.detail === "string"
            ? body.detail
            : JSON.stringify(body.detail)
          : res.statusText;
      throw new Error(detail);
    }
    return body;
  }

  function activateWorkspaceTab(name) {
    document.querySelectorAll(".workspace .tab").forEach((t) => {
      t.classList.toggle("active", t.dataset.tab === name);
    });
    document.querySelectorAll(".workspace .panel").forEach((p) => {
      p.classList.toggle("active", p.id === `panel-${name}`);
    });
    const url = new URL(window.location.href);
    if (url.pathname.includes("workspace")) {
      url.searchParams.set("tab", name);
      window.history.replaceState({}, "", url);
    }
  }

  function initTabs() {
    document.querySelectorAll(".workspace .tab").forEach((tab) => {
      tab.addEventListener("click", () => activateWorkspaceTab(tab.dataset.tab));
    });

    const params = new URLSearchParams(window.location.search);
    const tabParam = params.get("tab");
    if (tabParam === "decode" || tabParam === "encode") {
      activateWorkspaceTab(tabParam);
    }

    document.querySelectorAll("[data-auth-tab]").forEach((tab) => {
      tab.addEventListener("click", () => {
        document.querySelectorAll("[data-auth-tab]").forEach((t) => t.classList.remove("active"));
        tab.classList.add("active");
        const mode = tab.dataset.authTab;
        $("#login-form")?.classList.toggle("hidden", mode !== "login");
        $("#register-form")?.classList.toggle("hidden", mode !== "register");
      });
    });
  }

  function initEncode() {
    const form = $("#encode-form");
    if (!form) return;

    const formatSel = $("#encode-format");
    const algoSel = $("#encode-algo");
    const fileInput = $("#encode-file");
    const messageInput = $("#encode-message");
    const encryptToggle = $("#encode-encrypt");
    const passwordWrap = $("#encode-password-wrap");
    const passwordInput = $("#encode-password");
    const status = $("#encode-status");
    const result = $("#encode-result");
    const fill = $("#capacity-fill");
    const capacityLabel = $("#capacity-label");

    fillAlgoSelect(algoSel, formatSel.value);

    formatSel.addEventListener("change", () => {
      fillAlgoSelect(algoSel, formatSel.value);
      syncAccept(fileInput, formatSel.value);
      updateCapacity();
    });
    algoSel.addEventListener("change", updateCapacity);
    fileInput.addEventListener("change", updateCapacity);
    messageInput.addEventListener("input", updateCapacity);

    encryptToggle.addEventListener("change", () => {
      passwordWrap.classList.toggle("hidden", !encryptToggle.checked);
    });

    async function updateCapacity() {
      if (!fileInput.files?.[0]) {
        capacityLabel.textContent = "—";
        fill.style.width = "0%";
        fill.classList.remove("over");
        return;
      }
      const fd = new FormData();
      fd.append("file", fileInput.files[0]);
      fd.append("algorithm", algoSel.value);
      fd.append("message", messageInput.value || "");
      try {
        const data = await api("/api/stego/capacity", { method: "POST", body: fd });
        capacityLabel.textContent = `${data.message_bytes} / ${data.capacity_bytes} bytes (${data.percent_used}%)`;
        fill.style.width = `${Math.min(data.percent_used, 100)}%`;
        fill.classList.toggle("over", !data.ok);
      } catch (err) {
        capacityLabel.textContent = err.message;
      }
    }

    form.addEventListener("submit", async (e) => {
      e.preventDefault();
      result.classList.add("hidden");
      setStatus(status, "Encoding…");
      const fd = new FormData();
      fd.append("file", fileInput.files[0]);
      fd.append("message", messageInput.value);
      fd.append("algorithm", algoSel.value);
      if (encryptToggle.checked) {
        if (!passwordInput.value) {
          setStatus(status, "Password required for encryption", "error");
          return;
        }
        fd.append("password", passwordInput.value);
      }
      try {
        const data = await api("/api/stego/encode", { method: "POST", body: fd });
        setStatus(status, "Encode complete", "ok");
        result.classList.remove("hidden");
        result.innerHTML = `
          <div><strong>Algorithm:</strong> ${data.algorithm}</div>
          <div><strong>Encrypted:</strong> ${data.encrypted}</div>
          <div class="hash"><strong>SHA-256:</strong> ${data.sha256}</div>
          <a class="btn accent" href="${data.download_url}" download="${data.filename}">Download ${data.filename}</a>
        `;
      } catch (err) {
        setStatus(status, err.message, "error");
      }
    });
  }

  function initDecode() {
    const form = $("#decode-form");
    if (!form) return;

    const formatSel = $("#decode-format");
    const algoSel = $("#decode-algo");
    const fileInput = $("#decode-file");
    const encryptedToggle = $("#decode-encrypted");
    const passwordWrap = $("#decode-password-wrap");
    const passwordInput = $("#decode-password");
    const status = $("#decode-status");
    const result = $("#decode-result");

    fillAlgoSelect(algoSel, formatSel.value, true);

    formatSel.addEventListener("change", () => {
      fillAlgoSelect(algoSel, formatSel.value, true);
      syncAccept(fileInput, formatSel.value);
    });

    encryptedToggle.addEventListener("change", () => {
      passwordWrap.classList.toggle("hidden", !encryptedToggle.checked);
    });

    form.addEventListener("submit", async (e) => {
      e.preventDefault();
      result.classList.add("hidden");
      setStatus(status, "Decoding…");
      const fd = new FormData();
      fd.append("file", fileInput.files[0]);
      if (algoSel.value) fd.append("algorithm", algoSel.value);
      if (encryptedToggle.checked) {
        if (!passwordInput.value) {
          setStatus(status, "Password required", "error");
          return;
        }
        fd.append("password", passwordInput.value);
      }
      try {
        const data = await api("/api/stego/decode", { method: "POST", body: fd });
        setStatus(status, "Decode complete", "ok");
        result.classList.remove("hidden");
        result.innerHTML = `
          <div><strong>Algorithm used:</strong> ${data.algorithm}</div>
          <div><strong>Was encrypted:</strong> ${data.encrypted}</div>
          <div class="hash"><strong>File SHA-256:</strong> ${data.sha256}</div>
          <div><strong>Message</strong></div>
          <pre>${escapeHtml(data.message)}</pre>
        `;
      } catch (err) {
        setStatus(status, err.message, "error");
      }
    });
  }

  function escapeHtml(str) {
    return String(str)
      .replaceAll("&", "&amp;")
      .replaceAll("<", "&lt;")
      .replaceAll(">", "&gt;");
  }

  function initAuth() {
    const loginForm = $("#login-form");
    const registerForm = $("#register-form");

    loginForm?.addEventListener("submit", async (e) => {
      e.preventDefault();
      const fd = new FormData(loginForm);
      setStatus($("#login-status"), "Signing in…");
      try {
        await api("/api/auth/login", {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({
            email: fd.get("email"),
            password: fd.get("password"),
          }),
        });
        window.location.href = "/workspace";
      } catch (err) {
        setStatus($("#login-status"), err.message, "error");
      }
    });

    registerForm?.addEventListener("submit", async (e) => {
      e.preventDefault();
      const fd = new FormData(registerForm);
      setStatus($("#register-status"), "Creating account…");
      try {
        await api("/api/auth/register", {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({
            email: fd.get("email"),
            password: fd.get("password"),
            username: fd.get("username") || null,
          }),
        });
        window.location.href = "/workspace";
      } catch (err) {
        setStatus($("#register-status"), err.message, "error");
      }
    });

    $("#logout-btn")?.addEventListener("click", async () => {
      await api("/api/auth/logout", { method: "POST" });
      window.location.href = "/";
    });
  }

  async function loadHistory() {
    const list = $("#history-list");
    if (!list) return;
    try {
      const rows = await api("/api/history");
      if (!rows.length) {
        list.innerHTML = `<p class="hint">No encodes yet. Encode a file while signed in to build history.</p>`;
        return;
      }
      list.innerHTML = rows
        .map(
          (row) => `
        <article class="history-item">
          <h3>${escapeHtml(row.stego_file?.filename || "Encoded file")}</h3>
          <div class="meta">
            <span>${escapeHtml(row.algorithm)}</span>
            <span>${escapeHtml(row.file_format)}</span>
            <span>${row.encrypted ? "encrypted" : "plain"}</span>
            <span>${new Date(row.created_at).toLocaleString()}</span>
          </div>
          <div class="hash">${escapeHtml(row.stego_file?.sha256 || "")}</div>
          ${
            row.stego_file
              ? `<a class="btn ghost" href="/api/stego/download/${row.stego_file.storage_key}?kind=stego">Download</a>`
              : ""
          }
        </article>`
        )
        .join("");
    } catch (err) {
      list.innerHTML = `<p class="hint error">${escapeHtml(err.message)}</p>`;
    }
  }

  function init() {
    initTabs();
    initEncode();
    initDecode();
    initAuth();
  }

  document.addEventListener("DOMContentLoaded", init);

  return { loadHistory, api };
})();
