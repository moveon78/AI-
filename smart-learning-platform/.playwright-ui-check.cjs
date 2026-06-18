const { chromium } = require("playwright");
const fs = require("fs");
const path = require("path");
(async() => {
  const outDir = path.resolve("output/ui-check");
  fs.mkdirSync(outDir, { recursive: true });
  const browser = await chromium.launch({ headless: true });
  const page = await browser.newPage({ viewport: { width: 1440, height: 960 } });
  const base = "http://127.0.0.1:4173";
  const stamp = Date.now();
  const username = `ui_${stamp}`;
  const password = "Test123456";
  await page.goto(`${base}/login`, { waitUntil: "networkidle" });
  await page.screenshot({ path: path.join(outDir, "login.png"), fullPage: true });
  const registerRes = await page.evaluate(async ({ username, password }) => {
    const r = await fetch('/api/register', { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ username, password, email: `${username}@example.com` }) });
    const data = await r.json().catch(() => ({}));
    return { ok: r.ok, status: r.status, data };
  }, { username, password });
  const loginRes = await page.evaluate(async ({ username, password }) => {
    const r = await fetch('/api/login', { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ username, password }) });
    const data = await r.json().catch(() => ({}));
    return { ok: r.ok, status: r.status, data };
  }, { username, password });
  if (!loginRes.ok) throw new Error(`login failed: ${JSON.stringify(loginRes)}`);
  await page.evaluate((payload) => {
    localStorage.setItem('user', JSON.stringify(payload));
    localStorage.setItem('smart-learning-guided-intake', JSON.stringify({ goal: 'system_build', label: '系统补阶', focusLabel: '先补齐知识结构，再开始连贯练习', homeCta: '回到主课程', heroTitle: '先把主线搭稳，再持续推进练习。' }));
  }, loginRes.data.user || loginRes.data);
  await page.goto(`${base}/home`, { waitUntil: "networkidle" });
  await page.screenshot({ path: path.join(outDir, "home.png"), fullPage: true });
  await page.goto(`${base}/learning-path`, { waitUntil: "networkidle" });
  await page.screenshot({ path: path.join(outDir, "learning-path.png"), fullPage: true });
  console.log(JSON.stringify({ outDir }, null, 2));
  await browser.close();
})();
