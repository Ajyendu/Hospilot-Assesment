const { login, createSession } = require("../lib/hospilot");

module.exports = async function handler(req, res) {
  if (req.method === "OPTIONS") {
    res.status(204).end();
    return;
  }
  if (req.method !== "POST") {
    res.status(405).json({ error: "Method not allowed" });
    return;
  }
  try {
    const { goal, constraints } = req.body || {};
    if (!goal || !String(goal).trim()) {
      res.status(400).json({ error: "goal is required" });
      return;
    }
    const { token } = await login();
    const session = await createSession(token, goal, constraints);
    res.status(200).json({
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
};
