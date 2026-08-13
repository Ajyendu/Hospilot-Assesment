const { login } = require("../lib/hospilot");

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
    const data = await login();
    res.status(200).json({
      token: data.token,
      user: data.user,
    });
  } catch (err) {
    res.status(err.status || 500).json({ error: err.message || "Login failed" });
  }
};
