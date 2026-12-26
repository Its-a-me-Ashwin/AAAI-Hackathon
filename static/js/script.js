"use strict";

const $ = selector => document.querySelector(selector);
const modes = [...document.querySelectorAll("[data-mode]")];
const choices = [...document.querySelectorAll("[data-choice]")];
let round, busy = false, heard = false, speech;
let mode = location.hash === "#pair" ? "pair" : "single";

function stopReading() {
  speech = null;
  window.speechSynthesis?.cancel();
  $("#audio span").textContent = "Listen";
}

function readAloud() {
  if (speech) return stopReading();
  const utterance = new SpeechSynthesisUtterance(
    [round.brief, ...round.claims.map((text, i) =>
      round.mode === "pair" ? ["A. ", "B. "][i] + text : text)].join(" ")
  );
  Object.assign(utterance, round.voice);
  utterance.onstart = () => { if (speech === utterance) heard = true; };
  utterance.onend = () => { if (speech === utterance) stopReading(); };
  utterance.onerror = () => {
    if (speech !== utterance) return;
    stopReading();
    $("#notice").textContent = "Audio is unavailable on this device.";
  };
  speech = utterance;
  $("#audio span").textContent = "Stop";
  window.speechSynthesis.speak(utterance);
}

function render() {
  const pair = round.mode === "pair";
  const done = "choice" in round;
  const correct = done && round.answer === round.choice;
  $("#game").hidden = false;
  $("#score").textContent = round.score;
  $("#streak").textContent = round.streak;
  $("#topic").textContent = round.topic;
  $("#question").textContent = pair ? "Which claim is misleading?" : "Does the evidence support this claim?";
  $("#brief").textContent = round.brief;
  $("#claim").hidden = pair;
  $("#claim").textContent = pair ? "" : "“" + round.claims[0] + "”";
  $("#choices").classList.toggle("pair", pair);
  choices.forEach((button, i) => {
    button.disabled = done;
    button.classList.toggle("correct", done && i === round.answer);
    button.classList.toggle("wrong", done && !correct && i === round.choice);
    button.querySelector(".symbol").textContent = pair ? ["A", "B"][i] : ["✓", "×"][i];
    button.querySelector(".text").textContent = pair ? round.claims[i] : ["Supported", "Misleading"][i];
    button.querySelector("kbd").hidden = done;
  });
  $("#feedback").hidden = !done;
  $("#source").textContent = round.generated
    ? "AI-generated exercise · Check the reasoning for yourself"
    : "Practice deck · Fictional scenario";
  if (done) {
    const solution = pair ? "Claim " + ["A", "B"][round.answer] + " is misleading."
      : ["The claim is supported.", "The claim is misleading."][round.answer];
    $("#result").textContent = (correct ? "Correct! +100 points. " : "Not quite. ") + solution;
    $("#explanation").textContent = round.explanation;
  }
}

async function request(action = "round", data = {}) {
  if (busy) return;
  busy = true;
  stopReading();
  $("#notice").textContent = "";
  $("#error").hidden = true;
  $(".paper").setAttribute("aria-busy", "true");
  if (action !== "answer") {
    $("#loading").hidden = false;
    $("#game").hidden = true;
  }
  for (const button of [...choices, ...modes, $("#audio"), $("#next"), $("#reset")]) button.disabled = true;
  try {
    const response = await fetch("/api/" + action, {
      method: "POST", headers: {"Content-Type": "application/json"},
      body: JSON.stringify({mode, ...data}), signal: AbortSignal.timeout(20000)
    });
    if (response.status === 204) return location.reload();
    const result = await response.json();
    if (!response.ok) {
      $("#error p").textContent = result.error || "Could not load the game.";
      $("#error").hidden = false;
      $("#game").hidden = true;
      return;
    }
    round = result;
    heard = false;
    render();
    if (action === "answer") {
      $("#next").focus({preventScroll: true});
      $("#feedback").scrollIntoView({block: "nearest"});
    } else if (data.next || data.mode) {
      $("#question").focus({preventScroll: true});
      $(".paper").scrollIntoView({block: "nearest"});
    }
  } catch {
    $("#game").hidden = true;
    $("#error p").textContent = "We lost the connection. Reload to pick up where you left off.";
    $("#error").hidden = false;
  } finally {
    busy = false;
    $("#loading").hidden = true;
    $(".paper").setAttribute("aria-busy", "false");
    for (const button of [...modes, $("#audio"), $("#next"), $("#reset")]) button.disabled = false;
  }
}

function selectMode(value) {
  mode = value;
  modes.forEach(button => button.setAttribute("aria-pressed", String(button.dataset.mode === mode)));
}

modes.forEach(button => button.onclick = () => {
  selectMode(button.dataset.mode);
  history.replaceState(null, "", "#" + mode);
  request("round", {mode});
});
choices.forEach((button, choice) => button.onclick = () => request("answer", {choice, id: round.id, heard}));
$("#next").onclick = () => request("round", {next: round.id});
$("#help").onclick = () => $("#guide").showModal();
$("#reset").onclick = () => {
  $("#confirm").returnValue = "";
  $("#confirm").showModal();
};
$("#confirm").onclose = () => { if ($("#confirm").returnValue === "reset") request("reset"); };
$("#retry").onclick = () => request();
$("#audio").hidden = !window.speechSynthesis || !window.SpeechSynthesisUtterance;
$("#audio").onclick = readAloud;
window.addEventListener("pagehide", stopReading);
document.addEventListener("keydown", event => {
  if (busy || event.repeat || event.altKey || event.metaKey || event.ctrlKey ||
      $("dialog[open]") || $("#game").hidden) return;
  if (event.key === "1" || event.key === "2") choices[Number(event.key) - 1].click();
  if (event.key === "Enter" && !$("#feedback").hidden && !event.target.closest("button")) $("#next").click();
});
selectMode(mode);
request();
