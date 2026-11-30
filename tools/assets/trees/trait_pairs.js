const key = "eight-tree-pairs-PACK_ID";
const draftKey = `${key}:draft`;
const options = [...document.querySelectorAll("[data-pair][data-answer]")];
const reply = document.querySelector("#reply");
const copy = document.querySelector("#copy");
const status = document.querySelector("#status");
let picks = {};

function parseReply(text) {
  const answers = {};
  let end = 0;
  let valid = true;
  for (const match of text.toUpperCase().matchAll(/([1-8])\s*([AB=?])/g)) {
    if (!/^[\s,;]*$/.test(text.slice(end, match.index))) valid = false;
    if (Object.hasOwn(answers, match[1])) valid = false;
    answers[match[1]] = match[2];
    end = match.index + match[0].length;
  }
  if (!/^[\s,;]*$/.test(text.slice(end))) valid = false;
  const completed = Object.fromEntries(
    Object.entries(answers).filter(([, answer]) => answer !== "?"),
  );
  return { answers: completed, valid };
}

function save() {
  try {
    localStorage.setItem(key, JSON.stringify(picks));
    localStorage.setItem(draftKey, reply.value);
  } catch {}
}

function readDraft() {
  const parsed = parseReply(reply.value);
  picks = parsed.answers;
  options.forEach((button) => {
    button.setAttribute(
      "aria-pressed",
      String(picks[button.dataset.pair] === button.dataset.answer),
    );
  });
  copy.disabled = !parsed.valid || Object.keys(picks).length !== 8;
  save();
  return parsed.valid;
}

function formatPicks() {
  return Object.keys(picks).length
    ? Array.from({ length: 8 }, (_, i) => `${i + 1}${picks[i + 1] || "?"}`).join(" ")
    : "";
}

try {
  const saved = JSON.parse(localStorage.getItem(key) || "{}");
  for (let i = 1; i <= 8; i++) {
    if (["A", "B", "="].includes(saved?.[i])) picks[i] = saved[i];
  }
  reply.value = localStorage.getItem(draftKey) ?? formatPicks();
} catch {
  reply.value = formatPicks();
}
readDraft();

reply.addEventListener("input", () => {
  status.textContent = "";
  readDraft(); // Never replace the text or move the caret while typing.
});
reply.addEventListener("blur", () => {
  if (!readDraft()) status.textContent = "Use 1A, 2B or 3=, once per pair.";
});
options.forEach((button) => {
  button.addEventListener("click", () => {
    picks[button.dataset.pair] = button.dataset.answer;
    reply.value = formatPicks();
    status.textContent = "";
    readDraft();
  });
});
copy.addEventListener("click", async () => {
  if (copy.disabled) return;
  try {
    await navigator.clipboard.writeText(reply.value);
    status.textContent = "Copied";
  } catch {
    reply.focus();
    reply.select();
    status.textContent = "Select and copy your reply above";
  }
});
