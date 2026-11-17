// Track failures by endpoint so concurrent successes cannot hide a failed section.
export function createApiClient(base, fetcher = (...args) => fetch(...args), timeoutMs = 5000) {
  let sequence = 0;
  let responding = false;
  let healthyThrough = 0;
  const latest = new Map();
  const failures = new Map();
  const listeners = new Set();
  let productScopeEnabled = false;
  let selectedProductId = null;
  let productGeneration = 0;
  function productIdFor(path) {
    const match = path.match(/^\/api\/products\/([^/?]+)(?:[/?]|$)/);
    return match ? decodeURIComponent(match[1]) : null;
  }
  function getState() {
    const errors = [...failures.values()];
    if (errors.some(error => error.network)) return {
      label: "Unavailable", className: "status-badge error",
      message: "An API request could not connect. Start the backend, then retry or check the connection.",
    };
    if (errors.length) return {
      label: "API issue", className: "status-badge error",
      message: "The API responded with an error. Retry the affected section to check recovery.",
    };
    return responding
      ? { label: "Connected", className: "status-badge connected", message: "API responding. Product data availability is shown in each section." }
      : { label: "Checking…", className: "status-badge", message: "Checking connection…" };
  }
  function notify() { listeners.forEach(listener => listener(getState())); }
  function record(path, id, generation, failure = null, healthy = false) {
    const productId = productIdFor(path);
    // Ignore abandoned requests, including an old A response after A → B → A.
    if (productScopeEnabled && productId !== null
        && (productId !== selectedProductId || generation !== productGeneration)) return;
    if (latest.get(path) !== id) return;
    if (failure) {
      if (failure.network && id < healthyThrough) return;
      failures.set(path, { ...failure, id });
    }
    else {
      responding = true;
      failures.delete(path);
      // A fresh health check confirms connectivity after an outage, but does not
      // claim that another endpoint's server error has been fixed.
      if (healthy) healthyThrough = Math.max(healthyThrough, id);
      if (healthy) for (const [key, value] of failures) {
        if (value.network && value.id < id) failures.delete(key);
      }
    }
    notify();
  }
  return {
    getState,
    setSelectedProduct(productId) {
      if (productScopeEnabled && selectedProductId === productId) return;
      productScopeEnabled = true;
      selectedProductId = productId;
      productGeneration++;
      // Only retire product-specific outcomes. Health/search errors retain their
      // own recovery rules, and refreshing the same product preserves failures.
      for (const path of failures.keys()) {
        if (productIdFor(path) !== null) failures.delete(path);
      }
      notify();
    },
    subscribe(listener) {
      listeners.add(listener);
      listener(getState());
      return () => listeners.delete(listener);
    },
    async request(path) {
      const id = ++sequence;
      const generation = productGeneration;
      latest.set(path, id);
      const controller = new AbortController();
      const timeout = setTimeout(() => controller.abort(), timeoutMs);
      let reported = false;
      try {
        const response = await fetcher(`${base}${path}`, { signal: controller.signal });
        if (!response.ok) {
          const body = await response.json().catch(() => ({}));
          record(path, id, generation, response.status >= 500 ? { network: false } : null);
          reported = true;
          const error = new Error(typeof body.detail === "string" ? body.detail : `Request failed (${response.status}).`);
          error.status = response.status;
          throw error;
        }
        const data = await response.json();
        if (path === "/health" && (data?.status !== "ok" || data?.database !== "connected")) {
          throw new Error("The API did not confirm the database connection.");
        }
        record(path, id, generation, null, path === "/health");
        return data;
      } catch (error) {
        const network = error.name === "AbortError" || error instanceof TypeError;
        if (!reported) record(path, id, generation, { network });
        if (network) throw new Error("Cannot reach the API. Start the backend, then try again.");
        throw error;
      } finally {
        clearTimeout(timeout);
      }
    },
  };
}

export function bindConnectionStatus(client, badge, status) {
  return client.subscribe(state => {
    badge.textContent = state.label;
    badge.className = state.className;
    status.textContent = state.message;
  });
}
