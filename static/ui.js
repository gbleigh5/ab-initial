const AgencyUI = (() => {
  const API_BASE = "/api";

  const getToken = () => localStorage.getItem("access_token");
  const setToken = (token) => localStorage.setItem("access_token", token);
  const clearToken = () => localStorage.removeItem("access_token");

  const authHeaders = () => {
    const token = getToken();
    return token ? { Authorization: `Bearer ${token}` } : {};
  };

  const getUserRole = async () => {
    const cached = localStorage.getItem("user_role");
    if (cached) {
      return cached;
    }
    const profile = await apiGet("/users/me/");
    if (profile && profile.role) {
      localStorage.setItem("user_role", profile.role);
      return profile.role;
    }
    return null;
  };

  const applyRoleNav = async () => {
    const nav = document.querySelector("[data-role-nav]");
    if (!nav) return;
    const role = await getUserRole();
    if (!role) return;
    nav.querySelectorAll("a[data-roles]").forEach((link) => {
      const roles = link.getAttribute("data-roles") || "";
      if (!roles.split(",").includes(role)) {
        link.style.display = "none";
      }
    });
  };

  const handleResponse = async (response) => {
    if (response.status === 401) {
      clearToken();
      window.location.href = "/ui/login/";
      return null;
    }
    const contentType = response.headers.get("content-type") || "";
    if (contentType.includes("application/json")) {
      return response.json();
    }
    return response.text();
  };

  const apiGet = async (path) => {
    const response = await fetch(`${API_BASE}${path}`, {
      headers: { ...authHeaders() },
    });
    return handleResponse(response);
  };

  const apiPost = async (path, payload) => {
    const response = await fetch(`${API_BASE}${path}`, {
      method: "POST",
      headers: {
        "Content-Type": "application/json",
        ...authHeaders(),
      },
      body: JSON.stringify(payload),
    });
    return handleResponse(response);
  };

  const apiPostForm = async (path, formData) => {
    const response = await fetch(`${API_BASE}${path}`, {
      method: "POST",
      headers: { ...authHeaders() },
      body: formData,
    });
    return handleResponse(response);
  };

  const renderTable = (containerId, rows) => {
    const container = document.getElementById(containerId);
    if (!container) return;
    if (!rows || rows.length === 0) {
      container.innerHTML = "<div>No data found.</div>";
      return;
    }
    const columns = Object.keys(rows[0]);
    const header = columns.map((col) => `<th>${col}</th>`).join("");
    const body = rows
      .map((row) => {
        const cells = columns.map((col) => `<td>${row[col] ?? ""}</td>`).join("");
        return `<tr>${cells}</tr>`;
      })
      .join("");
    container.innerHTML = `<table><thead><tr>${header}</tr></thead><tbody>${body}</tbody></table>`;
  };

  const showResult = (id, data) => {
    const target = document.getElementById(id);
    if (!target) return;
    target.textContent = typeof data === "string" ? data : JSON.stringify(data, null, 2);
  };

  const showComingSoon = (targetId) => {
    showResult(targetId, "Settings persistence is coming soon.");
  };

  const updateNetworkStatus = () => {
    const badge = document.getElementById("network-status");
    if (!badge) return;
    if (navigator.onLine) {
      badge.textContent = "Online";
      badge.className = "badge good";
    } else {
      badge.textContent = "Offline";
      badge.className = "badge warn";
    }
  };

  const updateSyncStatus = (text, type = "muted") => {
    const badge = document.getElementById("sync-status");
    if (!badge) return;
    badge.textContent = text;
    badge.className = `badge ${type}`;
  };

  window.addEventListener("online", updateNetworkStatus);
  window.addEventListener("offline", updateNetworkStatus);
  window.addEventListener("load", updateNetworkStatus);
  window.addEventListener("load", applyRoleNav);

  const initLogin = () => {
    const form = document.getElementById("login-form");
    if (!form) return;
    form.addEventListener("submit", async (event) => {
      event.preventDefault();
      const formData = new FormData(form);
      const payload = {
        username: formData.get("username"),
        password: formData.get("password"),
      };
      const result = await apiPost("/token/", payload);
      if (result && result.access) {
        setToken(result.access);
        window.location.href = "/ui/";
      } else {
        showResult("login-error", "Login failed. Check credentials.");
      }
    });
  };

  const loadAgents = async () => renderTable("agents-table", await apiGet("/agents/"));
  const loadOperationalAccounts = async () =>
    renderTable("operational-accounts-table", await apiGet("/agent-operational-accounts/"));
  const loadCustomers = async () => renderTable("customers-table", await apiGet("/customers/"));
  const loadAccountRequests = async () =>
    renderTable("account-requests-table", await apiGet("/account-opening-requests/"));
  const loadTransactions = async () => renderTable("transactions-table", await apiGet("/transactions/"));
  const loadFeeConfigs = async () => renderTable("fee-configs-table", await apiGet("/fee-configs/"));
  const loadFeeTransactions = async () =>
    renderTable("fee-transactions-table", await apiGet("/fee-transactions/"));
  const loadOfflineItems = async () => renderTable("offline-items-table", await apiGet("/offline-items/"));
  const loadAuditLogs = async () => renderTable("audit-logs-table", await apiGet("/audit-logs/"));

  const bindAccountOpeningForm = () => {
    const form = document.getElementById("account-opening-form");
    if (!form) return;
    form.addEventListener("submit", async (event) => {
      event.preventDefault();
      const formData = new FormData(form);
      const payload = {
        full_name: formData.get("full_name"),
        phone_number: formData.get("phone_number"),
        id_type: formData.get("id_type"),
        id_number: formData.get("id_number"),
        date_of_birth: formData.get("date_of_birth") || null,
        gender: formData.get("gender") || null,
        address: formData.get("address") || null,
      };
      const multipart = new FormData();
      multipart.append("payload", JSON.stringify(payload));
      const signatureBlob = AgencyUI.captureSignatureBlob();
      if (signatureBlob) {
        multipart.append("signature", signatureBlob, "signature.png");
      }
      ["photo", "signature", "id_front", "id_back"].forEach((field) => {
        const file = formData.get(field);
        if (file && file instanceof File && file.size > 0) {
          multipart.append(field, file);
        }
      });
      const result = await apiPostForm("/account-opening-requests/", multipart);
      showResult("account-opening-result", result || "Submitted.");
    });
  };

  const saveOfflineAccountOpening = async () => {
    const form = document.getElementById("account-opening-form");
    if (!form) return;
    const formData = new FormData(form);
    const payload = {
      full_name: formData.get("full_name"),
      phone_number: formData.get("phone_number"),
      id_type: formData.get("id_type"),
      id_number: formData.get("id_number"),
      date_of_birth: formData.get("date_of_birth") || null,
      gender: formData.get("gender") || null,
      address: formData.get("address") || null,
    };
    const signatureBlob = AgencyUI.captureSignatureBlob();
    const offlinePayload = { ...payload };
    if (signatureBlob) {
      offlinePayload.signature_data_url = await blobToDataUrl(signatureBlob);
    }
    await saveOfflineDraft("ACCOUNT_OPENING", offlinePayload);
    showResult("account-opening-result", "Saved offline draft.");
  };

  const bindTransactionForm = () => {
    const form = document.getElementById("transaction-form");
    if (!form) return;
    form.addEventListener("submit", async (event) => {
      event.preventDefault();
      const data = new FormData(form);
      const transactionType = data.get("transaction_type");
      const payload = {
        amount: data.get("amount"),
        currency: data.get("currency"),
        source_account: data.get("source_account"),
        destination_account: data.get("destination_account") || null,
        customer: data.get("customer") || null,
        otp_reference: data.get("otp_reference"),
        otp_code: data.get("otp_code"),
      };
      const result = await apiPost(`/transactions/${transactionType.toLowerCase()}/`, payload);
      showResult("transaction-result", result || "Submitted.");
    });
  };

  const queueTransaction = async () => {
    const form = document.getElementById("transaction-form");
    if (!form) return;
    const data = new FormData(form);
    const payload = {
      transaction_type: data.get("transaction_type"),
      amount: data.get("amount"),
      currency: data.get("currency"),
      source_account: data.get("source_account"),
      destination_account: data.get("destination_account") || null,
      customer: data.get("customer") || null,
      otp_reference: data.get("otp_reference"),
      otp_code: data.get("otp_code"),
    };
    const result = await apiPost("/offline-items/", {
      item_type: "TRANSACTION",
      payload,
    });
    showResult("transaction-result", result || "Queued offline.");
  };

  const openDb = () =>
    new Promise((resolve, reject) => {
      const request = indexedDB.open("agency_banking", 1);
      request.onupgradeneeded = () => {
        const db = request.result;
        if (!db.objectStoreNames.contains("offline_drafts")) {
          db.createObjectStore("offline_drafts", { keyPath: "id" });
        }
      };
      request.onsuccess = () => resolve(request.result);
      request.onerror = () => reject(request.error);
    });

  const saveOfflineDraft = async (type, payload) => {
    const db = await openDb();
    const tx = db.transaction("offline_drafts", "readwrite");
    const store = tx.objectStore("offline_drafts");
    store.put({
      id: `${type}-${crypto.randomUUID()}`,
      type,
      payload,
      created_at: new Date().toISOString(),
    });
    return new Promise((resolve) => {
      tx.oncomplete = () => resolve(true);
    });
  };

  const loadOfflineDrafts = async () => {
    const db = await openDb();
    const tx = db.transaction("offline_drafts", "readonly");
    const store = tx.objectStore("offline_drafts");
    const request = store.getAll();
    return new Promise((resolve) => {
      request.onsuccess = () => resolve(request.result || []);
      request.onerror = () => resolve([]);
    });
  };

  const flushOfflineDrafts = async () => {
    const drafts = await loadOfflineDrafts();
    if (!drafts.length) return;
    updateSyncStatus("Syncing drafts...", "warn");
    for (const draft of drafts) {
      if (draft.type === "ACCOUNT_OPENING") {
        const payload = draft.payload || {};
        const form = new FormData();
        const basePayload = { ...payload };
        delete basePayload.signature_data_url;
        form.append("payload", JSON.stringify(basePayload));
        if (payload.signature_data_url) {
          const blob = await dataUrlToBlob(payload.signature_data_url);
          form.append("signature", blob, "signature.png");
        }
        await apiPostForm("/account-opening-requests/", form);
      }
      await deleteOfflineDraft(draft.id);
    }
    updateSyncStatus("Drafts synced", "good");
  };

  const deleteOfflineDraft = async (id) => {
    const db = await openDb();
    const tx = db.transaction("offline_drafts", "readwrite");
    tx.objectStore("offline_drafts").delete(id);
    return new Promise((resolve) => {
      tx.oncomplete = () => resolve(true);
    });
  };

  const blobToDataUrl = (blob) =>
    new Promise((resolve) => {
      const reader = new FileReader();
      reader.onloadend = () => resolve(reader.result);
      reader.readAsDataURL(blob);
    });

  const dataUrlToBlob = async (dataUrl) => {
    const response = await fetch(dataUrl);
    return response.blob();
  };

  const bindSignaturePad = () => {
    const canvas = document.getElementById("signature-pad");
    if (!canvas) return;
    const ctx = canvas.getContext("2d");
    let drawing = false;

    const resize = () => {
      const rect = canvas.getBoundingClientRect();
      const temp = ctx.getImageData(0, 0, canvas.width, canvas.height);
      canvas.width = rect.width;
      canvas.height = rect.height;
      ctx.putImageData(temp, 0, 0);
      ctx.lineWidth = 2;
      ctx.lineCap = "round";
      ctx.strokeStyle = "#111827";
    };
    resize();
    window.addEventListener("resize", resize);

    const start = (event) => {
      drawing = true;
      const { x, y } = getPoint(event, canvas);
      ctx.beginPath();
      ctx.moveTo(x, y);
    };
    const move = (event) => {
      if (!drawing) return;
      const { x, y } = getPoint(event, canvas);
      ctx.lineTo(x, y);
      ctx.stroke();
    };
    const end = () => {
      drawing = false;
      ctx.closePath();
    };

    canvas.addEventListener("pointerdown", start);
    canvas.addEventListener("pointermove", move);
    canvas.addEventListener("pointerup", end);
    canvas.addEventListener("pointerleave", end);
  };

  const getPoint = (event, canvas) => {
    const rect = canvas.getBoundingClientRect();
    return {
      x: event.clientX - rect.left,
      y: event.clientY - rect.top,
    };
  };

  const clearSignature = () => {
    const canvas = document.getElementById("signature-pad");
    if (!canvas) return;
    const ctx = canvas.getContext("2d");
    ctx.clearRect(0, 0, canvas.width, canvas.height);
  };

  const captureSignatureBlob = () => {
    const canvas = document.getElementById("signature-pad");
    if (!canvas) return null;
    const blank = document.createElement("canvas");
    blank.width = canvas.width;
    blank.height = canvas.height;
    if (canvas.toDataURL() === blank.toDataURL()) {
      return null;
    }
    return dataURLToBlob(canvas.toDataURL("image/png"));
  };

  const dataURLToBlob = (dataUrl) => {
    const parts = dataUrl.split(",");
    const byteString = atob(parts[1]);
    const mimeString = parts[0].split(":")[1].split(";")[0];
    const buffer = new ArrayBuffer(byteString.length);
    const data = new Uint8Array(buffer);
    for (let i = 0; i < byteString.length; i += 1) {
      data[i] = byteString.charCodeAt(i);
    }
    return new Blob([buffer], { type: mimeString });
  };

  const bindOtpForms = () => {
    const requestForm = document.getElementById("otp-request-form");
    if (requestForm) {
      requestForm.addEventListener("submit", async (event) => {
        event.preventDefault();
        const data = new FormData(requestForm);
        const payload = {
          phone_number: data.get("phone_number"),
          purpose: data.get("purpose"),
        };
        const result = await apiPost("/otp/request/", payload);
        showResult("otp-request-result", result || "OTP requested.");
      });
    }
    const verifyForm = document.getElementById("otp-verify-form");
    if (verifyForm) {
      verifyForm.addEventListener("submit", async (event) => {
        event.preventDefault();
        const data = new FormData(verifyForm);
        const payload = {
          reference: data.get("reference"),
          code: data.get("code"),
        };
        const result = await apiPost("/otp/verify/", payload);
        showResult("otp-verify-result", result || "OTP verified.");
      });
    }
  };

  const bindIntegrationForms = () => {
    const map = [
      ["account-validate-form", "/integrations/account/validate/", "account-validate-result"],
      ["balance-inquiry-form", "/integrations/account/balance/", "balance-inquiry-result"],
      ["customer-search-form", "/integrations/customers/search/", "customer-search-result"],
      ["customer-profile-form", "/integrations/customers/profile/", "customer-profile-result"],
    ];
    map.forEach(([formId, path, resultId]) => {
      const form = document.getElementById(formId);
      if (!form) return;
      form.addEventListener("submit", async (event) => {
        event.preventDefault();
        const data = new FormData(form);
        const payload = Object.fromEntries(data.entries());
        const result = await apiPost(path, payload);
        showResult(resultId, result || "Done.");
      });
    });
  };

  const syncOffline = async () => {
    updateSyncStatus("Syncing...", "warn");
    const result = await apiPost("/offline-items/sync/", {});
    updateSyncStatus("Sync completed", "good");
    showResult("sync-status", "Sync completed");
    if (result) {
      loadOfflineItems();
    }
    await flushOfflineDrafts();
  };

  return {
    initLogin,
    loadAgents,
    loadOperationalAccounts,
    loadCustomers,
    loadAccountRequests,
    loadTransactions,
    loadFeeConfigs,
    loadFeeTransactions,
    loadOfflineItems,
    loadAuditLogs,
    bindAccountOpeningForm,
    saveOfflineAccountOpening,
    bindSignaturePad,
    clearSignature,
    captureSignatureBlob,
    bindTransactionForm,
    queueTransaction,
    bindOtpForms,
    bindIntegrationForms,
    syncOffline,
    showComingSoon,
  };
})();

window.AgencyUI = AgencyUI;
