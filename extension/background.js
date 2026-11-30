let state = { running: false, tabId: null };

async function ensureOffscreen() {
  const existing = await chrome.runtime.getContexts({
    contextTypes: ["OFFSCREEN_DOCUMENT"],
  });
  if (existing.length > 0) return;
  await chrome.offscreen.createDocument({
    url: "offscreen.html",
    reasons: ["USER_MEDIA"],
    justification: "Capture tab audio and play back the dubbed track.",
  });
}

chrome.runtime.onMessage.addListener((msg, sender, sendResponse) => {
  if (msg.type === "get_state") {
    sendResponse(state);
    return;
  }

  if (msg.type === "start") {
    (async () => {
      try {
        if (msg.consent !== "I OWN THIS VOICE OR HAVE PERMISSION") {
          sendResponse({ ok: false, error: "Consent phrase missing or incorrect." });
          return;
        }
        const streamId = await chrome.tabCapture.getMediaStreamId({
          targetTabId: msg.tabId,
        });
        await ensureOffscreen();
        await chrome.tabs.update(msg.tabId, { muted: true });
        chrome.runtime.sendMessage({
          type: "offscreen_start",
          streamId,
          targetLang: msg.targetLang,
          serverUrl: msg.serverUrl,
        });
        state = { running: true, tabId: msg.tabId };
        sendResponse({ ok: true });
      } catch (e) {
        sendResponse({ ok: false, error: String(e) });
      }
    })();
    return true; // async response
  }

  if (msg.type === "stop") {
    (async () => {
      chrome.runtime.sendMessage({ type: "offscreen_stop" });
      if (state.tabId != null) {
        try {
          await chrome.tabs.update(state.tabId, { muted: false });
        } catch (_) {}
      }
      state = { running: false, tabId: null };
      sendResponse({ ok: true });
    })();
    return true;
  }
});
