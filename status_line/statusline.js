#!/usr/bin/env node
const { execFileSync } = require("child_process");
const fs = require("fs");
const os = require("os");
const path = require("path");

const WARN_AT = 60;
const WARN_TOKENS = 150000;
const QUOTA_WARN_AT = 80;
const BAR_WIDTH = 10;
const RED = "\x1b[31m";
const RESET = "\x1b[0m";

let input = "";
process.stdin.on("data", (chunk) => (input += chunk));
process.stdin.on("end", () => {
  const data = parse(input);
  saveRateLimits(data.rate_limits);
  process.stdout.write(render(data));
});

function parse(text) {
  try {
    return JSON.parse(text);
  } catch {
    return {};
  }
}

function saveRateLimits(limits) {
  if (!limits) return;
  const file = path.join(os.homedir(), ".claude", "rate-limits.json");
  const temp = `${file}.${process.pid}`;
  try {
    fs.writeFileSync(temp, JSON.stringify(limits));
    fs.renameSync(temp, file);
  } catch {
    // The status line must still render.
  }
}

function currentDir(data) {
  return data.workspace?.current_dir ?? data.cwd ?? process.cwd();
}

function git(dir, args) {
  try {
    return execFileSync("git", ["-C", dir, ...args], {
      stdio: ["ignore", "pipe", "ignore"],
    })
      .toString()
      .trim();
  } catch {
    return null;
  }
}

function abbreviateHome(dir) {
  const home = os.homedir();
  return dir.startsWith(home) ? dir.replace(home, "~") : dir;
}

function modelPart(data) {
  const name = data.model?.display_name ?? data.model?.id ?? "unknown model";
  return `🤖 ${name}`;
}

function cwdPart(data) {
  return `📁 ${abbreviateHome(currentDir(data))}`;
}

function repoPart(data) {
  const dir = currentDir(data);
  const root = git(dir, ["rev-parse", "--show-toplevel"]);
  if (!root) return null;
  const name = path.basename(root);
  const branch = git(dir, ["branch", "--show-current"]);
  return branch ? `⎇ ${name} (${branch})` : `⎇ ${name}`;
}

function progressBar(pct) {
  const filled = Math.round((pct / 100) * BAR_WIDTH);
  return "█".repeat(filled) + "░".repeat(BAR_WIDTH - filled);
}

function contextTokens(data) {
  const usage = data.context_window?.current_usage;
  if (!usage) return 0;
  return (usage.input_tokens ?? 0) + (usage.cache_creation_input_tokens ?? 0) + (usage.cache_read_input_tokens ?? 0);
}

function contextPart(data) {
  const used = data.context_window?.used_percentage;
  if (used == null) return "🧠 –";
  const pct = Math.min(100, Math.max(0, Math.round(used)));
  const text = `🧠 ${progressBar(pct)} ${pct}%`;
  if (pct < WARN_AT && contextTokens(data) < WARN_TOKENS) return text;
  return `${RED}⚠ ${text} – consider /compact or a new session${RESET}`;
}

function formatDuration(ms) {
  const totalMinutes = Math.floor(ms / 60000);
  if (totalMinutes < 60) return `${totalMinutes}m`;
  const hours = Math.floor(totalMinutes / 60);
  if (hours >= 24) return `${Math.floor(hours / 24)}d ${hours % 24}h`;
  const minutes = String(totalMinutes % 60).padStart(2, "0");
  return `${hours}h ${minutes}m`;
}

function durationPart(data) {
  const ms = data.cost?.total_duration_ms;
  if (ms == null) return null;
  return `⏱ ${formatDuration(ms)}`;
}

function elapsedPercent(resetsAt, windowHours) {
  if (resetsAt == null) return null;
  const remaining = resetsAt - Date.now() / 1000;
  const pct = 100 * (1 - remaining / (windowHours * 3600));
  return Math.min(100, Math.max(0, pct));
}

function resetPart(resetsAt) {
  if (resetsAt == null) return "";
  const ms = Math.max(0, resetsAt * 1000 - Date.now());
  return ` ↻ ${formatDuration(ms)}`;
}

function paceBar(pct, ideal) {
  const bar = progressBar(Math.min(100, pct));
  if (ideal == null) return bar;
  const at = Math.min(BAR_WIDTH - 1, Math.floor((ideal / 100) * BAR_WIDTH));
  return bar.slice(0, at) + "┃" + bar.slice(at + 1);
}

function quotaPart(label, limit, windowHours) {
  const used = limit?.used_percentage;
  if (used == null) return null;
  const pct = Math.round(used);
  const ideal = elapsedPercent(limit.resets_at, windowHours);
  const text = `${label} ${paceBar(pct, ideal)} ${pct}%${resetPart(limit.resets_at)}`;
  const over = pct > QUOTA_WARN_AT || (ideal != null && pct > ideal);
  return over ? `${RED}${text}${RESET}` : text;
}

function render(data) {
  const parts = [
    modelPart(data),
    cwdPart(data),
    repoPart(data),
    contextPart(data),
    quotaPart("5h", data.rate_limits?.five_hour, 5),
    quotaPart("7d", data.rate_limits?.seven_day, 7 * 24),
    durationPart(data),
  ];
  return parts.filter(Boolean).join(" │ ");
}
