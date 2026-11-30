const CONSENT_PHRASE = "I OWN THIS VOICE OR HAVE PERMISSION";

const consentInput = document.getElementById("consent");
const startBtn = document.getElementById("startBtn");
const stopBtn = document.getElementById("stopBtn");
const statusEl = document.getElementById("status");
const langSelect = document.getElementById("lang");
const serverInput = document.getElementById("server");

consentInput.addEventListener("input", () => {
  startBtn.disabled = consentInput.value.trim() !== CONSENT_PHRASE;
});

chrome.runtime.sendMessage({ type: "get_state" }, (state) => {
  if (state && state.running) {
    startBtn.style.display = "none";
    stopBtn.style.display = "block";
    statusEl.textContent = "Running...";
  }
});

startBtn.addEventListener("click", () => {
  if (consentInput.value.trim() !== CONSENT_PHRASE) return;
  chrome.tabs.query({ active: true, currentWindow: true }, (tabs) => {
    const tab = tabs[0];
    if (!tab || !/youtube\.com/.test(tab.url || "")) {
      statusEl.textContent = "Open a YouTube tab first.";
      return;
    }
    chrome.runtime.sendMessage(
      {
        type: "start",
        tabId: tab.id,
        targetLang: langSelect.value,
        serverUrl: serverInput.value,
        consent: consentInput.value.trim(),
      },
      (resp) => {
        if (resp && resp.ok) {
          startBtn.style.display = "none";
          stopBtn.style.display = "block";
          statusEl.textContent = "Dubbing started.";
        } else {
          statusEl.textContent = "Failed: " + (resp && resp.error ? resp.error : "unknown error");
        }
      }
    );
  });
});

stopBtn.addEventListener("click", () => {
  chrome.runtime.sendMessage({ type: "stop" }, () => {
    startBtn.style.display = "block";
    stopBtn.style.display = "none";
    statusEl.textContent = "Stopped.";
  });
});
