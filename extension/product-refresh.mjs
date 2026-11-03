// Reload saved data for all four sections; this does not collect new retailer data.
export function createProductRefresh(selection, reviews, analysis, pricing) {
  let generation = 0;
  let refreshing = false;
  let hasRefreshed = false;
  let disposed = false;
  const listeners = new Set();
  const sections = [selection, reviews, analysis, pricing];
  const loading = state => ["loading", "waiting"].includes(state.status);
  function getState() {
    const selected = selection.getState();
    const busy = refreshing || sections.some(section => loading(section.getState()));
    const failed = sections.filter(section => section.getState().status === "error").length;
    const message = !hasRefreshed ? "" : busy ? "Refreshing saved product data…"
      : failed === sections.length ? "Unable to refresh product data. Please try again."
      : failed === 1 ? "Refresh finished, but one section could not load. See its error message and retry."
      : failed > 1 ? `Refresh finished, but ${failed} sections could not load. See their errors and retry.`
      : "Refresh complete. Available saved product details, reviews, analysis, and pricing are shown.";
    return { disabled: disposed || !selected.productId || busy, busy, message };
  }
  function notify() { listeners.forEach(listener => listener(getState())); }
  const unsubscribeSelection = selection.subscribeIntent(() => {
    generation++;
    refreshing = false;
    hasRefreshed = false;
    notify();
  });
  const unsubscribeSections = sections.map(section => section.subscribe(notify));
  return {
    getState,
    subscribe(listener) {
      listeners.add(listener);
      listener(getState());
      return () => listeners.delete(listener);
    },
    async refresh() {
      if (getState().disabled) return;
      const current = ++generation;
      refreshing = true;
      hasRefreshed = true;
      notify();
      // Start details first so sample-analysis validation waits for refreshed metadata.
      // Each controller handles its own failure and discards stale responses.
      await Promise.allSettled(sections.map(section => section.retry()));
      if (disposed || current !== generation) return;
      refreshing = false;
      notify();
    },
    dispose() {
      disposed = true;
      generation++;
      unsubscribeSelection();
      unsubscribeSections.forEach(unsubscribe => unsubscribe());
      listeners.clear();
    },
  };
}

export function bindProductRefresh(controller, buttons, statuses) {
  const onClick = () => { void controller.refresh(); };
  buttons.forEach(button => button.addEventListener("click", onClick));
  const unsubscribe = controller.subscribe(state => {
    buttons.forEach(button => {
      button.disabled = state.disabled;
      button.textContent = state.busy ? "Refreshing product data…" : "Refresh product data";
    });
    statuses.forEach(status => { status.textContent = state.message; });
  });
  return () => {
    unsubscribe();
    buttons.forEach(button => button.removeEventListener("click", onClick));
  };
}
