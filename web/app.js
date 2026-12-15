"use strict";

const $ = (id) => document.getElementById(id);
const icons = {
  keyboard: '<rect x="2" y="5" width="20" height="14" rx="3"/><path d="M6 9h.01M10 9h.01M14 9h.01M18 9h.01M6 13h.01M10 13h.01M14 13h.01M18 13h.01M9 16h6"/>',
  mic: '<rect x="9" y="2" width="6" height="13" rx="3"/><path d="M5 10v2a7 7 0 0 0 14 0v-2M12 19v3m-4 0h8"/>',
  arrow: '<path d="M5 12h14m-6-6 6 6-6 6"/>',
  external: '<path d="M7 17 17 7M7 7h10v10"/>',
  sound: '<path d="M3 9v6h4l5 4V5L7 9H3Zm13-1a6 6 0 0 1 0 8m2-11a10 10 0 0 1 0 14"/>',
};

function icon(name) {
  const element = document.createElement("span");
  element.setAttribute("aria-hidden", "true");
  element.innerHTML = '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.65" stroke-linecap="round" stroke-linejoin="round">' + icons[name] + '</svg>';
  return element;
}
document.querySelectorAll("[data-icon]").forEach((element) => {
  element.replaceChildren(icon(element.dataset.icon));
});

const samples = [
  {
    headline: "The race for more efficient AI chips",
    content: "As AI demand grows, chipmakers are looking for ways to move data faster and do more work with less power. The challenge reaches from chip design to cooling and electricity in data centers.",
    location: "Technology",
    source_url: "https://www.iea.org/reports/energy-and-ai",
    keywords: "tech technology ai chips computing data semiconductors models",
  },
  {
    headline: "What it takes to put more wind on the grid",
    content: "Wind power can expand quickly, but generation is only one piece of the puzzle. Transmission, storage and planning help make renewable power available when and where it’s needed.",
    location: "Climate",
    source_url: "https://www.iea.org/energy-system/renewables/wind",
    keywords: "climate clean energy wind solar renewables environment grid",
  },
  {
    headline: "How interest rates shape the wider economy",
    content: "Central bank decisions affect borrowing costs, spending and investment. The effects work their way through the economy over time, and tend to show up at different speeds across sectors.",
    location: "Business",
    source_url: "https://www.federalreserve.gov/monetarypolicy/monetary-policy-what-are-its-goals-how-does-it-work.htm",
    keywords: "business economy banks markets finance rates inflation",
  },
];

const SpeechRecognition = window.SpeechRecognition || window.webkitSpeechRecognition;
const canSpeak = "speechSynthesis" in window && "SpeechSynthesisUtterance" in window;
const results = $("results");
const queryInput = $("query");
let mode = "text";
let request = null;
let recognition = null;
let transcript = "";
let voiceState = "idle";
let narration = null;
let currentArticles = [];
let connection = false;
let lastQuery = "";

for (let index = 0; index < 25; index++) {
  const bar = document.createElement("span");
  bar.style.setProperty("--height", 8 + 31 * Math.abs(Math.sin(index * .64)) * Math.sin((index + 1) * Math.PI / 26) + "px");
  bar.style.setProperty("--offset", -(index % 9) * .13 + "s");
  $("wave").append(bar);
}

function safeUrl(value) {
  if (typeof value !== "string") return null;
  try {
    const url = new URL(value);
    return ["http:", "https:"].includes(url.protocol) && !url.username && !url.password ? url : null;
  } catch {
    return null;
  }
}

function normalize(data) {
  if (!data || !Array.isArray(data.articles)) {
    throw new Error("This briefing needs an articles array.");
  }
  return data.articles.map((article, index) => {
    if (!article || typeof article.headline !== "string" || !article.headline.trim() ||
        typeof article.content !== "string" || !article.content.trim()) {
      throw new Error("Story " + (index + 1) + " needs a headline and summary.");
    }
    return article;
  });
}

function element(tag, className, value) {
  const node = document.createElement(tag);
  if (className) node.className = className;
  if (value) node.textContent = value;
  return node;
}

function makeCard(article, index) {
  const card = element("article", "card");
  card.style.setProperty("--delay", Math.min(index, 5) * 65 + "ms");
  const imageUrl = safeUrl(article.image_url);
  if (imageUrl) {
    const art = element("div", "card-art");
    const image = new Image();
    image.alt = "";
    image.loading = "lazy";
    image.decoding = "async";
    image.referrerPolicy = "no-referrer";
    image.addEventListener("error", () => art.remove());
    image.src = imageUrl.href;
    art.append(image);
    card.append(art);
  }
  const source = safeUrl(article.source_url);
  const sourceName = source?.hostname.replace(/^www\./, "");
  const body = element("div", "card-body");
  if (typeof article.location === "string" && article.location.trim()) {
    body.append(element("span", "card-tag", article.location.trim()));
  }
  body.append(element("h3", "", article.headline), element("p", "", article.content));
  const footer = element("div", "card-footer");
  if (source) {
    const link = element("a", "", sourceName);
    link.href = source.href;
    link.target = "_blank";
    link.rel = "noopener noreferrer";
    link.setAttribute("aria-label", "Read source for " + article.headline + " (opens in a new tab)");
    link.append(icon("external"));
    footer.append(link);
  }
  if (typeof article.published_date === "string" && /^\d{4}-\d{2}-\d{2}$/.test(article.published_date)) {
    const day = new Date(article.published_date + "T00:00:00Z");
    if (!Number.isNaN(day.valueOf())) {
      const formatted = new Intl.DateTimeFormat(document.documentElement.lang, { dateStyle: "medium", timeZone: "UTC" }).format(day);
      const time = element("time", "", formatted);
      time.dateTime = article.published_date;
      footer.append(time);
    }
  }
  body.append(footer);
  card.append(body);
  return card;
}

function setHeading(title, meta) {
  $("briefing-title").textContent = title;
  $("briefing-meta").textContent = meta;
}

function showArticles(articles, title, meta, animate = true) {
  results.dataset.static = String(!animate);
  currentArticles = articles;
  results.setAttribute("aria-busy", "false");
  setHeading(title, meta);
  results.replaceChildren(...articles.map(makeCard));
  $("listen").hidden = !canSpeak || !articles.length;
  $("announcement").textContent = articles.length + " stories available.";
}

function showState(title, description, action, callback) {
  currentArticles = [];
  $("listen").hidden = true;
  results.setAttribute("aria-busy", "false");
  const state = element("div", "state");
  state.append(element("h3", "", title), element("p", "", description));
  if (action) {
    const button = element("button", "quiet", action);
    button.type = "button";
    button.addEventListener("click", callback);
    state.append(button);
  }
  results.replaceChildren(state);
  $("announcement").textContent = title + ". " + description;
}

function showLoading() {
  setHeading("Finding your stories", "Searching…");
  currentArticles = [];
  $("listen").hidden = true;
  results.setAttribute("aria-busy", "true");
  $("announcement").textContent = "Finding your stories.";
  const placeholders = Array.from({ length: 3 }, () => {
    const skeleton = element("div", "card skeleton");
    skeleton.setAttribute("aria-hidden", "true");
    skeleton.append(element("i"), element("i"), element("i"));
    return skeleton;
  });
  results.replaceChildren(...placeholders);
}

function setVoice(state, label) {
  voiceState = state;
  document.body.dataset.voice = state;
  $("voice-status").textContent = label;
  $("mic-label").textContent = recognition ? "Stop listening" : state === "speaking" ?
    "Stop speaking" : "Start listening";
  $("mic").disabled = state === "processing" || (!SpeechRecognition && state !== "speaking");
}

function stopRecognition() {
  if (!recognition) return;
  const session = recognition;
  recognition = null;
  session.abort();
}

function stopSpeech() {
  if (!narration) return;
  narration = null;
  window.speechSynthesis.cancel();
  results.querySelector(".speaking")?.classList.remove("speaking");
  $("listen-label").textContent = "Listen";
  if (voiceState === "speaking") setVoice("idle", SpeechRecognition ? "Ready to listen" : "Microphone transcription unavailable");
}

function setMode(next, moveFocus = true) {
  if (mode === next) return;
  stopRecognition();
  stopSpeech();
  mode = next;
  document.body.dataset.mode = mode;
  $("text-mode").setAttribute("aria-pressed", String(mode === "text"));
  $("voice-mode").setAttribute("aria-pressed", String(mode === "voice"));
  $("text-panel").hidden = mode !== "text";
  $("voice-panel").hidden = mode !== "voice";
  if (request) setVoice("processing", "Finding your stories");
  else setVoice("idle", SpeechRecognition ? "Ready to listen" : "Microphone transcription unavailable");
  if (mode === "voice" && !SpeechRecognition && !transcript) {
    $("transcript").textContent = "This browser does not expose speech recognition. Ask in Text mode, then use Listen to hear the briefing.";
  }
  if (moveFocus && mode === "text") queryInput.focus();
}

function setTranscript(value, placeholder) {
  transcript = value;
  $("transcript").textContent = value || placeholder || "Tap the microphone and ask a question.";
  $("use-transcript").hidden = !value;
}

function startRecognition() {
  if (!SpeechRecognition || request) return;
  if (recognition) {
    recognition.stop();
    return;
  }
  if (narration) {
    stopSpeech();
    return;
  }
  const session = new SpeechRecognition();
  recognition = session;
  session.lang = navigator.language || "en-US";
  session.interimResults = true;
  let finalText = "";
  setTranscript("", "Waiting for microphone access…");
  setVoice("idle", "Opening microphone");
  session.onstart = () => {
    if (recognition !== session) return;
    setTranscript("", "Go ahead, I’m listening.");
    setVoice("listening", "Listening");
  };
  session.onresult = (event) => {
    if (recognition !== session) return;
    const settled = [];
    const interim = [];
    for (const result of event.results) {
      (result.isFinal ? settled : interim).push(result[0].transcript.trim());
    }
    finalText = settled.join(" ").trim();
    setTranscript([...settled, ...interim].join(" ").trim());
  };
  session.onerror = (event) => {
    if (recognition !== session) return;
    recognition = null;
    const label = ["not-allowed", "service-not-allowed"].includes(event.error) ?
      "Microphone access unavailable" : event.error === "no-speech" ? "I didn’t hear anything" : "Transcription interrupted";
    if (!transcript) setTranscript("", "Try again or switch to Text mode.");
    setVoice("idle", label);
  };
  session.onend = () => {
    if (recognition !== session) return;
    recognition = null;
    if (finalText) {
      setTranscript(finalText);
      ask(finalText, true);
    } else {
      if (!transcript) setTranscript("", "Try again or switch to Text mode.");
      setVoice("idle", "No complete question heard");
    }
  };
  try {
    session.start();
  } catch {
    recognition = null;
    setTranscript("", "Try again or switch to Text mode.");
    setVoice("idle", "Couldn’t open the microphone");
  }
}

function readBriefing() {
  if (!canSpeak || !currentArticles.length) return;
  stopRecognition();
  stopSpeech();
  const run = { articles: currentArticles, index: 0 };
  narration = run;
  $("listen-label").textContent = "Stop audio";
  setVoice("speaking", "Preparing audio");
  function next() {
    if (narration !== run) return;
    const article = run.articles[run.index];
    if (!article) {
      stopSpeech();
      return;
    }
    const card = results.children[run.index];
    const utterance = new SpeechSynthesisUtterance(article.headline + ". " + article.content);
    utterance.lang = document.documentElement.lang;
    utterance.rate = .95;
    run.utterance = utterance;
    utterance.onstart = () => {
      if (narration !== run) return;
      results.querySelector(".speaking")?.classList.remove("speaking");
      card?.classList.add("speaking");
      if (mode === "voice") {
        card?.scrollIntoView({ block: "nearest", behavior: matchMedia("(prefers-reduced-motion: reduce)").matches ? "instant" : "smooth" });
      }
      setVoice("speaking", "Speaking · " + (run.index + 1) + " of " + run.articles.length);
    };
    utterance.onend = () => {
      run.index++;
      next();
    };
    utterance.onerror = () => {
      if (narration !== run) return;
      stopSpeech();
      setVoice("idle", "Audio unavailable");
      $("announcement").textContent = "Audio could not play. The full briefing is available below.";
    };
    window.speechSynthesis.speak(utterance);
  }
  next();
}

async function ask(rawQuery, speak = false) {
  const query = rawQuery.trim().slice(0, 500);
  if (!query) return;
  request?.abort();
  stopRecognition();
  stopSpeech();
  lastQuery = query;
  queryInput.value = query;
  if (mode === "voice") setTranscript(query);
  const controller = new AbortController();
  request = controller;
  const timeout = setTimeout(() => controller.abort(), 120000);
  showLoading();
  setVoice("processing", "Finding your stories");
  try {
    const live = await connectionReady;
    if (request !== controller) return;
    let articles;
    if (live) {
      const response = await fetch("/api/news", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ query }),
        signal: controller.signal,
      });
      const data = await response.json();
      if (!response.ok) throw new Error(data.error || "The news agent couldn’t complete this request.");
      articles = normalize(data);
    } else {
      const tokens = query.toLowerCase().match(/[a-z]+/g) || [];
      articles = /^(today('?s)? (top )?news|top stories|news)$/i.test(query) ? samples :
        samples.filter((article) => article.keywords.split(" ").some((word) => tokens.includes(word)));
    }
    if (request !== controller) return;
    if (!articles.length) {
      setHeading(query, "No stories");
      showState(live ? "No stories found" : "No matching sample stories",
        live ? "Try a different topic, place, or date." : "Try Technology, Climate, or Business in the sample edition.",
        "View sample edition", showSampleEdition);
    } else {
      showArticles(articles, query, (live ? "" : "Sample · ") + articles.length + (articles.length === 1 ? " story" : " stories"));
    }
    setVoice("idle", articles.length ? "Briefing ready" : "No stories found");
    revealBriefing();
    if (articles.length && speak && mode === "voice") readBriefing();
  } catch (error) {
    if (request !== controller) return;
    setHeading(query, "Request failed");
    showState("Couldn’t load this briefing",
      controller.signal.aborted ? "The news agent took too long to respond." :
        error instanceof SyntaxError || error instanceof TypeError ? "Check that the local news adapter is running." : error.message,
      "Try again", () => ask(lastQuery, mode === "voice"));
    setVoice("idle", "Briefing unavailable");
    revealBriefing();
  } finally {
    clearTimeout(timeout);
    if (request === controller) request = null;
  }
}

function revealBriefing() {
  $("briefing-title").scrollIntoView({ block: "nearest", behavior: matchMedia("(prefers-reduced-motion: reduce)").matches ? "instant" : "smooth" });
}

function showSampleEdition() {
  showArticles(samples, "Sample stories", samples.length + " stories", false);
}

const connectionReady = fetch("/api/news", { signal: AbortSignal.timeout(3000), cache: "no-store" })
  .then(async (response) => response.ok && (await response.json()).available === true)
  .catch(() => false)
  .then((live) => {
    connection = live;
    document.querySelector(".edition").dataset.live = String(connection);
    $("edition-label").textContent = connection ? "Live agent" : "Sample edition";
    return connection;
  });

$("text-mode").addEventListener("click", () => setMode("text"));
$("voice-mode").addEventListener("click", () => setMode("voice"));
$("text-panel").addEventListener("submit", (event) => {
  event.preventDefault();
  ask(queryInput.value);
});
$("suggestions").addEventListener("click", (event) => {
  const button = event.target.closest("[data-topic]");
  if (button) ask(connection ? "Latest news in " + button.dataset.topic : button.dataset.topic, mode === "voice");
});
$("mic").addEventListener("click", () => {
  if (narration) stopSpeech();
  else startRecognition();
});
$("listen").addEventListener("click", () => {
  if (narration) stopSpeech();
  else readBriefing();
});
$("use-transcript").addEventListener("click", () => {
  queryInput.value = transcript;
  setMode("text");
});
$("import-button").addEventListener("click", () => $("import-file").click());
$("import-file").addEventListener("change", async (event) => {
  const file = event.target.files[0];
  event.target.value = "";
  if (!file) return;
  request?.abort();
  request = null;
  stopRecognition();
  stopSpeech();
  try {
    if (file.size > 1_000_000) throw new Error("Choose a briefing JSON file under 1 MB.");
    const data = JSON.parse(await file.text());
    const articles = normalize(data);
    if (!articles.length) {
      setHeading("Imported briefing", "No stories");
      showState("This briefing is empty", "Choose a JSON file with at least one article.", "Import again", () => $("import-file").click());
    } else {
      showArticles(articles, "Imported briefing", articles.length + (articles.length === 1 ? " story" : " stories"));
    }
  } catch (error) {
    setHeading("Import failed", "Invalid briefing");
    showState("Couldn’t open this briefing",
      error instanceof SyntaxError ? "Choose a valid JSON file from the news agent." : error.message,
      "Import again", () => $("import-file").click());
  }
  setVoice("idle", "Ready for another question");
  revealBriefing();
});
window.addEventListener("pagehide", () => {
  request?.abort();
  stopRecognition();
  stopSpeech();
});
showSampleEdition();
