"use strict";

const frames = [...document.querySelectorAll(".frame")];
const stages = document.querySelector("#stages");
const back = document.querySelector("#back");
const forward = document.querySelector("#forward");
const confirmation = document.querySelector("#confirm");
const revoke = document.querySelector("#revoke");
const readers = [...document.querySelectorAll("#shogun, #kagami")];
const packet = document.querySelector("#packet").textContent;
const current = document.querySelector("#outcome").textContent;
const gone = "omokage.py: error: Selected memory is unavailable for this reader";
let step = 0;
let confirmed = false;
let revoked = false;
let reader = "shogun";

function text(id, value) {
  document.querySelector(id).textContent = value;
}

function show(index) {
  step = index;
  frames.forEach((frame, i) => {
    frame.hidden = i !== step;
    stages.children[i].disabled = i > 1 && !confirmed;
    stages.children[i].setAttribute("aria-pressed", String(i === step));
  });
  const status = revoked ? "revoked" : confirmed ? "confirmed" : "pending";
  text("#units", "stage.probe · revision 1 · " + status);
  text("#counter", `Step ${step + 1} of ${frames.length} · ${frames[step].dataset.stage}`);
  back.disabled = step === 0;
  forward.disabled = step === 1 && !confirmed;
  forward.textContent = step === frames.length - 1 ? "Start again" : "Next step";
  confirmation.setAttribute("aria-pressed", String(confirmed));
  confirmation.disabled = confirmed;
  text("#status", "history · revision 1 · " + status);
  text("#decision", revoked ? "Revoked. No skill can receive this revision." :
    confirmed ? "Confirmed. Shogun may receive this revision until 2027-06-30." :
    "Confirm this exact revision to continue.");
  readers.forEach(button => button.setAttribute("aria-pressed", String(button.id === reader)));
  text("#request", "context · reader " + reader);
  text("#packet", reader === "kagami" ? "omokage.py: error: This reader cannot receive project memory" :
    revoked ? gone : packet);
  revoke.setAttribute("aria-pressed", String(revoked));
  revoke.disabled = revoked;
  text("#outcome", revoked ? gone : current);
}

frames.forEach((frame, i) => {
  const button = document.createElement("button");
  button.type = "button";
  button.textContent = frame.dataset.stage;
  button.addEventListener("click", () => show(i));
  stages.append(button);
});
back.addEventListener("click", () => show(step - 1));
forward.addEventListener("click", () => {
  if (step === frames.length - 1) {
    confirmed = revoked = false;
    reader = "shogun";
  }
  show((step + 1) % frames.length);
});
confirmation.addEventListener("click", () => {
  confirmed = true;
  show(step);
  forward.focus();
});
revoke.addEventListener("click", () => {
  revoked = true;
  show(step);
});
readers.forEach(button => button.addEventListener("click", () => {
  reader = button.id;
  show(step);
}));
show(0);
stages.hidden = document.querySelector(".playback").hidden = false;
document.querySelectorAll(".samples").forEach(group => { group.hidden = false; });

document.querySelectorAll("[data-copy]").forEach(button => {
  if (!navigator.clipboard) return;
  button.hidden = false;
  const label = button.textContent;
  let timer;
  button.addEventListener("click", async () => {
    const source = document.getElementById(button.dataset.copy);
    const status = document.querySelector("#copy-status");
    try {
      await navigator.clipboard.writeText(source.textContent.trim());
      button.textContent = "Copied";
      status.textContent = "Copied to clipboard.";
    } catch {
      const range = document.createRange();
      range.selectNodeContents(source);
      const selection = window.getSelection();
      selection.removeAllRanges();
      selection.addRange(range);
      button.textContent = "Text selected";
      status.textContent = "Use the copy command to copy the selected text.";
    }
    clearTimeout(timer);
    timer = setTimeout(() => { button.textContent = label; status.textContent = ""; }, 2500);
  });
});
