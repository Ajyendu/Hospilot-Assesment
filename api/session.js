const { login, getSession, isPlanReady } = require("../lib/hospilot");

module.exports = async function handler(req, res) {
  if (req.method === "OPTIONS") {
    res.status(204).end();
    return;
  }
  if (req.method !== "GET") {
    res.status(405).json({ error: "Method not allowed" });
    return;
  }
  try {
    const sessionId =
      req.query.session_id ||
      (req.url && new URL(req.url, "http://localhost").searchParams.get("session_id"));
    if (!sessionId) {
      res.status(400).json({ error: "session_id is required" });
      return;
    }
    const { token } = await login();
    const session = await getSession(token, sessionId);
    res.status(200).json({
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
};
