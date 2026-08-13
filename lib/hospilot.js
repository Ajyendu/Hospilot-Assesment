const BASE_URL = process.env.HOSPILOT_BASE_URL || "https://hospilot.carer.ai";

function requireCreds() {
  const username = process.env.HOSPILOT_USERNAME;
  const password = process.env.HOSPILOT_PASSWORD;
  if (!username || !password) {
    const err = new Error(
      "Missing HOSPILOT_USERNAME / HOSPILOT_PASSWORD environment variables"
    );
    err.status = 500;
    throw err;
  }
  return { username, password };
}

async function login() {
  const { username, password } = requireCreds();
  const res = await fetch(`${BASE_URL}/api/auth/login`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ username, password }),
  });
  const data = await res.json().catch(() => ({}));
  if (!res.ok) {
    const err = new Error(data.error || data.message || `Login failed (${res.status})`);
    err.status = res.status;
    throw err;
  }
  return data;
}

async function createSession(token, goal, constraints = "") {
  const prefix = process.env.CANDIDATE_PREFIX || "[CANDIDATE-ajyendu]";
  const trimmed = String(goal || "").trim();
  const finalGoal = trimmed.startsWith("[CANDIDATE-")
    ? trimmed
    : `${prefix} ${trimmed}`;

  const res = await fetch(`${BASE_URL}/api/sessions`, {
    method: "POST",
    headers: {
      "Content-Type": "application/json",
      Authorization: `Bearer ${token}`,
    },
    body: JSON.stringify({
      goal: finalGoal,
      constraints: constraints || "",
      autonomous: false,
    }),
  });
  const data = await res.json().catch(() => ({}));
  if (!res.ok) {
    const err = new Error(
      data.error || data.message || `Create session failed (${res.status})`
    );
    err.status = res.status;
    throw err;
  }
  return data;
}

async function getSession(token, sessionId) {
  const res = await fetch(`${BASE_URL}/api/sessions/${sessionId}`, {
    headers: { Authorization: `Bearer ${token}` },
  });
  const data = await res.json().catch(() => ({}));
  if (!res.ok) {
    const err = new Error(
      data.error || data.message || `Get session failed (${res.status})`
    );
    err.status = res.status;
    throw err;
  }
  return data;
}

function isPlanReady(session) {
  const pipeline = session?.pipeline;
  if (pipeline == null) return false;
  if (Array.isArray(pipeline)) return pipeline.length > 0;
  if (typeof pipeline === "object") return Object.keys(pipeline).length > 0;
  if (typeof pipeline === "string") return pipeline.trim().length > 0;
  return Boolean(pipeline);
}

module.exports = {
  login,
  createSession,
  getSession,
  isPlanReady,
};
