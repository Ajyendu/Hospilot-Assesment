require("dotenv").config();
const path = require("path");
const express = require("express");
const cors = require("cors");
const { login, createSession, getSession, isPlanReady } = require("./lib/hospilot");

const app = express();
const PORT = process.env.PORT || 3000;

app.use(cors());
app.use(express.json());
app.use(express.static(__dirname));

app.post("/api/login", async (_req, res) => {
  try {
    const data = await login();
    res.json({ token: data.token, user: data.user });
  } catch (err) {
    res.status(err.status || 500).json({ error: err.message || "Login failed" });
  }
});

app.post("/api/sessions", async (req, res) => {
  try {
    const { goal, constraints } = req.body || {};
    if (!goal || !String(goal).trim()) {
      return res.status(400).json({ error: "goal is required" });
    }
    const { token } = await login();
    const session = await createSession(token, goal, constraints);
    res.json({
      token,
      session_id: session.session_id,
      status: session.status,
      autonomous: session.autonomous,
      goal: session.goal || goal,
    });
  } catch (err) {
    res.status(err.status || 500).json({
      error: err.message || "Failed to create session",
    });
  }
});

app.get("/api/session", async (req, res) => {
  try {
    const sessionId = req.query.session_id;
    if (!sessionId) {
      return res.status(400).json({ error: "session_id is required" });
    }
    const { token } = await login();
    const session = await getSession(token, sessionId);
    res.json({
      token,
      session_id: sessionId,
      status: session.status,
      ready: isPlanReady(session),
      pipeline: session.pipeline ?? null,
      session,
    });
  } catch (err) {
    res.status(err.status || 500).json({
      error: err.message || "Failed to fetch session",
    });
  }
});

app.get("/ask", (_req, res) => {
  const askUrl = process.env.ASK_HOSPILOT_URL || "http://localhost:8000";
  res.redirect(askUrl);
});

app.get("/dashboard", (_req, res) => {
  res.sendFile(path.join(__dirname, "dashboard.html"));
});

app.listen(PORT, () => {
  console.log(`Hospilot hub:     http://localhost:${PORT}`);
  console.log(`Widget dashboard: http://localhost:${PORT}/dashboard`);
  console.log(`Ask Hospilot:     ${process.env.ASK_HOSPILOT_URL || "http://localhost:8000"} (start rag/ajyendu separately)`);
});
