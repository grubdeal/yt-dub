let ws = null;
let audioCtx = null;
let workletNode = null;
let mediaStream = null;
let sourceNode = null;
let playQueue = [];
let isPlaying = false;

chrome.runtime.onMessage.addListener((msg) => {
  if (msg.type === "offscreen_start") {
    start(msg.streamId, msg.targetLang, msg.serverUrl).catch((e) =>
      console.error("yt-dub start failed", e)
    );
  } else if (msg.type === "offscreen_stop") {
    stop();
  }
});

async function start(streamId, targetLang, serverUrl) {
  mediaStream = await navigator.mediaDevices.getUserMedia({
    audio: {
      mandatory: {
        chromeMediaSource: "tab",
        chromeMediaSourceId: streamId,
      },
    },
    video: false,
  });

  audioCtx = new AudioContext({ sampleRate: 16000 });
  await audioCtx.audioWorklet.addModule("pcm-worklet.js");
  sourceNode = audioCtx.createMediaStreamSource(mediaStream);
  workletNode = new AudioWorkletNode(audioCtx, "pcm-capture");
  sourceNode.connect(workletNode);
  // Intentionally not connected to audioCtx.destination: the tab itself is
  // muted by background.js, so only the dubbed audio below should be heard.

  ws = new WebSocket(serverUrl);
  ws.binaryType = "arraybuffer";

  ws.onopen = () => {
    ws.send(JSON.stringify({ type: "config", target_lang: targetLang, sample_rate: 16000 }));
  };

  ws.onmessage = (ev) => {
    if (typeof ev.data === "string") {
      console.log("yt-dub server:", ev.data);
      return;
    }
    enqueueAndPlay(ev.data);
  };

  ws.onerror = (e) => console.error("yt-dub websocket error", e);
  ws.onclose = () => console.log("yt-dub websocket closed");

  workletNode.port.onmessage = (ev) => {
    if (ws && ws.readyState === WebSocket.OPEN) {
      ws.send(ev.data); // raw Int16 PCM, little-endian
    }
  };
}

function enqueueAndPlay(arrayBuffer) {
  const blob = new Blob([arrayBuffer], { type: "audio/wav" });
  const url = URL.createObjectURL(blob);
  playQueue.push(url);
  if (!isPlaying) playNext();
}

function playNext() {
  if (playQueue.length === 0) {
    isPlaying = false;
    return;
  }
  isPlaying = true;
  const url = playQueue.shift();
  const player = document.getElementById("dubbedPlayer");
  player.src = url;
  player.onended = () => {
    URL.revokeObjectURL(url);
    playNext();
  };
  player.play().catch((e) => console.error("yt-dub playback error", e));
}

function stop() {
  if (ws) {
    try {
      ws.close();
    } catch (_) {}
    ws = null;
  }
  if (sourceNode) sourceNode.disconnect();
  if (workletNode) workletNode.disconnect();
  if (mediaStream) mediaStream.getTracks().forEach((t) => t.stop());
  if (audioCtx) audioCtx.close();
  playQueue = [];
  isPlaying = false;
}
