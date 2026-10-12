// Reload stored data through the existing controllers; this does not collect reviews.
export function createProductRefresh(selection, reviews, analysis) {
  let generation = 0;
  let refreshing = false;
  let hasRefreshed = false;
  let disposed = false;
  const listeners = new Set();
  const loading = state => ["loading", "waiting"].includes(state.status);
  function getState() {
    const selected = selection.getState();
    const busy = refreshing || loading(reviews.getState()) || loading(analysis.getState());
    const failed = [reviews.getState(), analysis.getState()].filter(s => s.status === "error").length;
    const message = !hasRefreshed ? "" : busy ? "Refreshing saved reviews and analysis…"
      : failed === 2 ? "Unable to refresh reviews and analysis. Please try again."
      : failed === 1 ? "Refresh finished, but one section could not load. See its error message and retry."
      : "Refresh complete. Available saved reviews and analysis are shown.";
    return { disabled: disposed || selected.status !== "ready" || busy, busy, message };
  }
  function notify() { listeners.forEach(listener => listener(getState())); }
  const unsubscribeSelection = selection.subscribe(() => {
    generation++;
    refreshing = false;
    hasRefreshed = false;
    notify();
  });
  const unsubscribeReviews = reviews.subscribe(notify);
  const unsubscribeAnalysis = analysis.subscribe(notify);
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
      // Settle both so a failure cannot prevent the other section from updating.
      await Promise.allSettled([reviews.retry(), analysis.retry()]);
      if (disposed || current !== generation) return;
      refreshing = false;
      notify();
    },
    dispose() {
      disposed = true;
      generation++;
      unsubscribeSelection();
      unsubscribeReviews();
      unsubscribeAnalysis();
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
      button.textContent = state.busy ? "Loading reviews and analysis…" : "Refresh reviews and analysis";
    });
    statuses.forEach(status => { status.textContent = state.message; });
  });
  return () => {
    unsubscribe();
    buttons.forEach(button => button.removeEventListener("click", onClick));
  };
}
