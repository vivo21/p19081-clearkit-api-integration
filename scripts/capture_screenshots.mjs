import { createHash, createHmac, randomUUID } from "node:crypto";
import { mkdir, writeFile } from "node:fs/promises";
import { createRequire } from "node:module";
import path from "node:path";
import { fileURLToPath } from "node:url";

const HERE = path.dirname(fileURLToPath(import.meta.url));
const ROOT = path.resolve(HERE, "..");
const OUT = path.join(ROOT, "evidence", "screenshots");
const WEB = process.env.CLEARKIT_WEB_URL ?? "http://127.0.0.1:5180";
const API = process.env.CLEARKIT_API_URL ?? "http://127.0.0.1:8227";
const SIM = process.env.CLEARKIT_SIM_URL ?? "http://127.0.0.1:8228";
const EDGE =
  process.env.EDGE_PATH ??
  "C:/Program Files (x86)/Microsoft/Edge/Application/msedge.exe";
const SECRET = process.env.CLEARKIT_CALLBACK_SECRET ?? "clearkit-sandbox-secret";
const WIDTH = 1440;
const HEIGHT = 900;
const require = createRequire(path.join(ROOT, "clearkit", "web", "package.json"));
const { chromium } = require("playwright-core");

function sha256(buffer) {
  return createHash("sha256").update(buffer).digest("hex");
}

function check(condition, message) {
  if (!condition) throw new Error(message);
  return { assertion: message, ok: true };
}

function sign(raw) {
  return "sha256=" + createHmac("sha256", SECRET).update(raw, "utf8").digest("hex");
}

async function apiGet(query) {
  const response = await fetch(`${API}/api/v1${query}`);
  if (!response.ok) throw new Error(`GET ${query} failed: ${response.status} ${await response.text()}`);
  return response.json();
}

async function apiPost(query, body) {
  const response = await fetch(`${API}/api/v1${query}`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(body),
  });
  const data = await response.json();
  if (!response.ok) {
    throw new Error(`POST ${query} failed: ${response.status} ${JSON.stringify(data)}`);
  }
  return data;
}

async function setPlatformReceipt(declarationNo, updates) {
  const response = await fetch(`${SIM}/__admin/receipts/${encodeURIComponent(declarationNo)}`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(updates),
  });
  const data = await response.json();
  if (!response.ok) {
    throw new Error(`platform receipt update failed: ${response.status} ${JSON.stringify(data)}`);
  }
  return data;
}

async function waitDeclaration(declarationNo, predicate, timeoutMs = 15000) {
  const deadline = Date.now() + timeoutMs;
  let last = null;
  while (Date.now() < deadline) {
    last = await apiGet(`/declarations/${encodeURIComponent(declarationNo)}`);
    if (predicate(last)) return last;
    await new Promise((resolve) => setTimeout(resolve, 200));
  }
  throw new Error(`declaration did not reach expected state: ${JSON.stringify(last)}`);
}

async function sendCallback(declarationNo, version, status, amount, tax, extra = {}) {
  const payload = {
    event_id: `SHOT-${version}-${randomUUID()}`,
    declaration_no: declarationNo,
    version,
    status,
    declared_value_cents: amount,
    tax_cents: tax,
    timestamp: new Date().toISOString(),
    nonce: `SHOT-NONCE-${randomUUID()}`,
    business_date: "2026-12-27",
    ...extra,
  };
  const raw = JSON.stringify(payload);
  const response = await fetch(`${API}/api/v1/callbacks/customs`, {
    method: "POST",
    headers: { "Content-Type": "application/json", "X-ClearKit-Signature": sign(raw) },
    body: raw,
  });
  const body = await response.json();
  if (!response.ok) throw new Error(`callback failed: ${response.status} ${JSON.stringify(body)}`);
  if (!body.applied) throw new Error(`callback was not applied: ${JSON.stringify(body)}`);
  return body;
}

async function main() {
  await mkdir(OUT, { recursive: true });
  const browser = await chromium.launch({ executablePath: EDGE, headless: true });
  const context = await browser.newContext({
    viewport: { width: WIDTH, height: HEIGHT },
    locale: "zh-CN",
  });
  const page = await context.newPage();
  const entries = [];

  async function shot(file, caption, assertions, { resetScroll = true } = {}) {
    if (resetScroll) await page.evaluate(() => window.scrollTo(0, 0));
    const target = path.join(OUT, file);
    const buffer = await page.screenshot({ path: target, fullPage: false });
    if (buffer.length < 10000) throw new Error(`${file} looks empty (${buffer.length} bytes)`);
    entries.push({
      file: `evidence/screenshots/${file}`,
      caption,
      width: WIDTH,
      height: HEIGHT,
      bytes: buffer.length,
      sha256: sha256(buffer),
      assertions,
      assertion_ok: assertions.every((item) => item.ok === true),
    });
  }

  async function openMain(total) {
    await page.goto(WEB, { waitUntil: "domcontentloaded" });
    await page.getByRole("heading", { name: "ClearKit 清关申报联调台" }).waitFor();
    await page.getByText("种子 20261227 · 本地沙箱").waitFor();
    await page.getByText(/共 \d+ 条，当前显示最近 \d+ 条/).waitFor();
    await page.waitForFunction(
      (expected) =>
        (document.querySelector(".table-footer")?.innerText ?? "").includes(`共 ${expected} 条`),
      total,
    );
  }

  try {
    const initialList = await apiGet("/declarations?limit=1");
    if (initialList.total < 1500) throw new Error(`需要先 seed 1500 条历史申报，当前 ${initialList.total}`);
    await openMain(initialList.total);
    const mainAssertions = [
      check(
        (await page.getByRole("heading", { name: "ClearKit 清关申报联调台" }).count()) === 1,
        "主视图显示页面标题",
      ),
      check(
        (await page.getByText("种子 20261227 · 本地沙箱").count()) === 1,
        "页面标明固定种子与本地沙箱",
      ),
      check(
        (await page.locator(".table-footer").innerText()).includes(`共 ${initialList.total} 条`),
        `页脚显示种子台账总数 ${initialList.total}`,
      ),
      check(
        (await page.getByText("已放行").count()) >= 1 &&
          (await page.getByText("查验中").count()) >= 1,
        "首屏同时出现已放行与查验中两类中文状态",
      ),
      check(
        (await page.getByRole("button", { name: "刷新列表" }).count()) === 1,
        "主视图包含刷新列表入口",
      ),
    ];
    await shot(
      "01-main-list.png",
      `主视图：ClearKit 清关申报联调台首屏，三栏为新建申报、种子台账与单票详情；初始数据为 6 关区、200 编码、${initialList.total} 条合成申报，角色为清关运营坐席。`,
      mainAssertions,
    );

    const expectedFilter = await apiGet("/declarations?status=released&region=SOUTH&limit=1");
    if (expectedFilter.total < 1) throw new Error("种子数据缺少已放行/南屿关区样例");
    await page.locator("#status-filter").selectOption("released");
    await page.locator("#region-filter").selectOption("SOUTH");
    await page.waitForFunction(
      (expected) =>
        (document.querySelector(".table-footer")?.innerText ?? "").includes(`共 ${expected} 条`),
      expectedFilter.total,
    );
    const firstFiltered = await page.locator(".row-link").first().textContent();
    const filterAssertions = [
      check(
        (await page.locator("#status-filter").inputValue()) === "released" &&
          (await page.locator("#region-filter").inputValue()) === "SOUTH",
        "状态筛选为已放行，关区筛选为南屿关区",
      ),
      check(
        (await page.locator(".table-footer").innerText()).includes(`共 ${expectedFilter.total} 条`),
        `筛选后的总数与服务端一致：${expectedFilter.total}`,
      ),
      check(
        Boolean(firstFiltered && firstFiltered.trim().startsWith("CLR-SEED-")),
        "筛选结果首行仍是种子申报单",
      ),
      check(
        (await page.locator(".status-released").count()) >= 1,
        "筛选结果中的状态标签为已放行",
      ),
    ];
    await shot(
      "02-filter-released.png",
      `筛选展开态：状态选择「已放行」、关区选择「南屿关区」，列表仅显示匹配的 ${expectedFilter.total} 条；数据档位为种子历史回执，角色为清关运营坐席。`,
      filterAssertions,
    );

    await page.locator("#status-filter").selectOption("");
    await page.locator("#region-filter").selectOption("");
    await page.waitForFunction(
      (expected) =>
        (document.querySelector(".table-footer")?.innerText ?? "").includes(`共 ${expected} 条`),
      initialList.total,
    );

    const submissionNo = "SHOT-SPLIT-01";
    const orderNo = "SHOT-ORD-01";
    await page.getByLabel("申报号").fill(submissionNo);
    await page.getByLabel("订单号").fill(orderNo);
    await page.getByLabel("目的关区").selectOption("CENTRAL");
    await page.getByLabel("商品编码").selectOption("HS-0002");
    await page.getByLabel("申报金额（元）").fill("90000.00");
    await page.getByLabel("业务日期").fill("2026-12-27");
    const formAssertions = [
      check((await page.getByLabel("申报号").inputValue()) === submissionNo, "申报号已填写"),
      check((await page.getByLabel("订单号").inputValue()) === orderNo, "订单号已填写"),
      check((await page.getByLabel("目的关区").inputValue()) === "CENTRAL", "选择中州关区（单票限额 4 万元）"),
      check((await page.getByLabel("商品编码").inputValue()) === "HS-0002", "选择税率 3% 的合成商品编码"),
      check((await page.getByLabel("申报金额（元）").inputValue()) === "90000.00", "申报金额填写 90000.00 元"),
      check((await page.getByLabel("业务日期").inputValue()) === "2026-12-27", "业务日期固定为 2026-12-27"),
    ];
    await shot(
      "03-create-form.png",
      "新建申报填写态：申报号 SHOT-SPLIT-01、订单号 SHOT-ORD-01、中州关区、HS-0002、金额 90000.00 元、业务日期 2026-12-27；该金额超过中州关区单票限额，用于触发自动拆单。",
      formAssertions,
    );

    await page.getByRole("button", { name: "提交申报" }).click();
    await page.locator(".result-title", { hasText: "申报已提交" }).waitFor({ timeout: 15000 });
    const listed = await apiGet(`/declarations?limit=50`);
    const created = listed.items.filter((item) => item.submission_no === submissionNo);
    const pieces = created.sort((a, b) => a.piece_no - b.piece_no);
    if (pieces.length !== 3) throw new Error(`期望拆成 3 份，实际 ${pieces.length}`);
    const total = pieces.reduce((acc, item) => acc + item.declared_value_cents, 0);
    await page.locator(".piece-row").first().waitFor();
    const resultText = await page.locator(".submission-result").innerText();
    const successAssertions = [
      check(pieces.length === 3, "服务端把 90000.00 元申报拆成 3 份"),
      check(
        pieces.every((item) => item.declared_value_cents <= 4_000_000),
        "拆单后每份金额不超过中州关区 40000.00 元限额",
      ),
      check(total === 9_000_000, "拆单金额合计等于原申报 90000.00 元"),
      check(resultText.includes("已自动拆为 3 份"), "页面成功提示说明已自动拆为 3 份"),
      check((await page.locator(".piece-row").count()) === 3, "结果区列出 3 份明细"),
    ];
    await page.evaluate(() => {
      const element = document.querySelector(".submission-result");
      if (element) {
        const top = element.getBoundingClientRect().top + window.scrollY - 90;
        window.scrollTo(0, Math.max(0, top));
      }
    });
    await shot(
      "04-split-success.png",
      "保存成功反馈：参考解将 90000.00 元申报自动拆为 3 份，页面显示「已自动拆为 3 份」、批次受理号和三份金额；每份不超过 40000.00 元且合计 90000.00 元。",
      successAssertions,
      { resetScroll: false },
    );

    const firstPiece = pieces[0];
    await sendCallback(
      firstPiece.declaration_no,
      2,
      "inspecting",
      firstPiece.declared_value_cents,
      firstPiece.expected_tax_cents + 1234,
      { supplement_due_at: "2026-12-31T10:00:00Z" },
    );
    await page.getByRole("button", { name: "刷新列表" }).click();
    const detail = page.locator('aside[aria-label="申报详情"]');
    await detail.locator(".status-inspecting").waitFor({ timeout: 15000 });
    const detailText = await detail.innerText();
    const inspectingAssertions = [
      check(detailText.includes("第 2 版"), "详情显示回执推进到第 2 版"),
      check((await detail.locator(".status-inspecting").count()) === 1, "详情状态为查验中"),
      check(detailText.includes("¥12.34"), "详情显示平台税费与试算税费差异 12.34 元"),
      check(detailText.includes("2026/12/31"), "详情显示补资料截止日期"),
      check((await detail.getByRole("button", { name: "补资料并重提" }).count()) === 1, "查验中提供补资料重提入口"),
    ];
    await page.evaluate(() => window.scrollTo(0, 0));
    await shot(
      "05-detail-inspecting.png",
      "AC 状态细节：第一份申报收到已验证的 v2 回执后进入查验中，第 2 版、补资料截止 2026/12/31 与税费差异 12.34 元均可见，详情提供补资料重提入口。",
      inspectingAssertions,
    );

    await page.getByLabel("申报号").fill("SHOT-RESTRICT-01");
    await page.getByLabel("订单号").fill("SHOT-ORD-02");
    await page.getByLabel("目的关区").selectOption("NORTH");
    await page.getByLabel("商品编码").selectOption("HS-0001");
    await page.getByLabel("申报金额（元）").fill("1000.00");
    await page.getByLabel("业务日期").fill("2026-12-27");
    await page.getByRole("button", { name: "提交申报" }).click();
    const alert = page.getByRole("alert").filter({ hasText: "该商品编码在目的关区受限" });
    await alert.waitFor({ timeout: 15000 });
    await alert.scrollIntoViewIfNeeded();
    const errorAssertions = [
      check((await alert.count()) === 1, "页面显示目的关区受限的中文错误"),
      check((await page.getByLabel("申报号").inputValue()) === "SHOT-RESTRICT-01", "错误后保留用户填写的申报号"),
      check((await page.getByLabel("目的关区").inputValue()) === "NORTH", "错误后保留北岭关区选择"),
      check((await page.getByLabel("商品编码").inputValue()) === "HS-0001", "错误后保留受限商品编码"),
    ];
    await shot(
      "06-restricted-error.png",
      "失败反馈：HS-0001 在北岭关区受限，提交返回 422 并在表单下方显示中文错误「该商品编码在目的关区受限」；已填字段保留供修改。",
      errorAssertions,
      { resetScroll: false },
    );

    await openMain(initialList.total + pieces.length);
    await page.getByRole("button", { name: `查看 ${firstPiece.declaration_no}` }).click();
    await detail.locator(".status-inspecting").waitFor({ timeout: 15000 });
    await sendCallback(
      firstPiece.declaration_no,
      3,
      "released",
      firstPiece.declared_value_cents,
      firstPiece.expected_tax_cents,
    );
    await page.getByRole("button", { name: "刷新列表" }).click();
    await detail.locator(".status-released").waitFor({ timeout: 15000 });
    const releasedText = await detail.innerText();
    const releasedAssertions = [
      check((await detail.locator(".status-released").count()) === 1, "详情状态变为已放行"),
      check(releasedText.includes("第 3 版"), "详情显示放行回执的第 3 版"),
      check(releasedText.includes(firstPiece.receipt_no ?? ""), "详情保留批次受理号"),
      check((await page.getByText("已放行").count()) >= 1, "台账和详情展示已放行中文标签"),
    ];
    await page.evaluate(() => window.scrollTo(0, 0));
    await shot(
      "07-released-status.png",
      "状态流转终态：第一份申报收到已验证的 v3 放行回执后，页面刷新显示「已放行」、第 3 版与原受理号；签名、版本单调与页面刷新全链路可见。",
      releasedAssertions,
    );

    const draftBatch = await apiPost("/declarations", {
      submission_no: "SHOT-DRAFT-01",
      order_no: "SHOT-ORD-DRAFT",
      destination_region_code: "EAST",
      hs_code: "HS-0001",
      declared_value_cents: 123_456,
      business_date: "2026-12-27",
      submit: false,
    });
    const draft = draftBatch.declarations[0];
    await page.getByRole("button", { name: "刷新列表" }).click();
    await page.getByRole("button", { name: `查看 ${draft.declaration_no}` }).click();
    await page.getByRole("button", { name: "提交这张草稿" }).waitFor();
    await page.getByRole("button", { name: "提交这张草稿" }).click();
    const submittedDraft = await waitDeclaration(
      draft.declaration_no,
      (item) => item.status === "submitted" && Boolean(item.receipt_no),
    );
    await page
      .getByText(submittedDraft.receipt_no, { exact: true })
      .first()
      .waitFor({ timeout: 15000 });
    const draftAssertions = [
      check(
        submittedDraft.status === "submitted" && Boolean(submittedDraft.receipt_no),
        "点击提交草稿后后端状态变为已申报并取得受理号",
      ),
      check(
        (await page.getByRole("button", { name: "提交这张草稿" }).count()) === 0,
        "提交草稿按钮在提交后消失",
      ),
      check(
        (await page.getByText(submittedDraft.receipt_no, { exact: true }).count()) >= 1,
        "页面显示草稿提交后的受理号",
      ),
    ];
    await shot(
      "08-draft-submitted.png",
      "详情操作「提交这张草稿」结束态：草稿 SHOT-DRAFT-01 提交成功，受理号 SHOT-… 在详情可见，「提交这张草稿」按钮消失，状态变为已申报。",
      draftAssertions,
    );

    const syncBatch = await apiPost("/declarations", {
      submission_no: "SHOT-SYNC-01",
      order_no: "SHOT-ORD-SYNC",
      destination_region_code: "EAST",
      hs_code: "HS-0001",
      declared_value_cents: 234_567,
      business_date: "2026-12-27",
      submit: true,
    });
    const syncDeclaration = syncBatch.declarations[0];
    await page.getByRole("button", { name: "刷新列表" }).click();
    await page.getByRole("button", { name: `查看 ${syncDeclaration.declaration_no}` }).click();
    await page.getByRole("button", { name: "同步回执" }).waitFor();
    await setPlatformReceipt(syncDeclaration.declaration_no, {
      status: "released",
      version: 2,
    });
    await page.getByRole("button", { name: "同步回执" }).click();
    const synced = await waitDeclaration(
      syncDeclaration.declaration_no,
      (item) => item.status === "released" && item.version === 2,
    );
    await page
      .getByText("已放行", { exact: true })
      .filter({ visible: true })
      .first()
      .waitFor({ timeout: 15000 });
    await page
      .getByText("第 2 版", { exact: true })
      .filter({ visible: true })
      .first()
      .waitFor({ timeout: 15000 });
    const syncAssertions = [
      check(
        synced.status === "released" && synced.version === 2,
        "点击同步回执后后端状态变为已放行 v2",
      ),
      check(
        (await page.getByText("已放行", { exact: true }).count()) >= 1,
        "页面可见已放行中文状态",
      ),
      check(
        (await page.getByText("第 2 版", { exact: true }).count()) >= 1,
        "详情显示同步后的第 2 版",
      ),
    ];
    await shot(
      "09-sync-released.png",
      "详情操作「同步回执」结束态：平台回执更新为 v2 已放行后点击同步，申报单由已申报变为已放行 v2，页面显示中文状态与版本；SHOT-SYNC-01。",
      syncAssertions,
    );

    const supBatch = await apiPost("/declarations", {
      submission_no: "SHOT-SUP-01",
      order_no: "SHOT-ORD-SUP",
      destination_region_code: "EAST",
      hs_code: "HS-0001",
      declared_value_cents: 345_678,
      business_date: "2026-12-27",
      submit: true,
    });
    const supDeclaration = supBatch.declarations[0];
    await sendCallback(
      supDeclaration.declaration_no,
      2,
      "inspecting",
      supDeclaration.declared_value_cents,
      supDeclaration.expected_tax_cents,
    );
    await page.getByRole("button", { name: "刷新列表" }).click();
    await page.getByRole("button", { name: `查看 ${supDeclaration.declaration_no}` }).click();
    await page.getByRole("button", { name: "补资料并重提" }).waitFor();
    await page.getByRole("button", { name: "补资料并重提" }).click();
    const supplemented = await waitDeclaration(
      supDeclaration.declaration_no,
      (item) => item.status === "submitted" && item.version === 3,
    );
    await page
      .getByText("第 3 版", { exact: true })
      .filter({ visible: true })
      .first()
      .waitFor({ timeout: 15000 });
    const supplementAssertions = [
      check(
        supplemented.status === "submitted" && supplemented.version === 3,
        "点击补资料并重提后状态回到已申报且版本由 v2 递增到 v3",
      ),
      check(
        (await page.getByRole("button", { name: "补资料并重提" }).count()) === 0,
        "补资料并重提按钮在重提后消失",
      ),
      check(
        (await page.getByText("第 3 版", { exact: true }).count()) >= 1,
        "页面显示补资料重提后的第 3 版",
      ),
    ];
    await shot(
      "10-supplement-resent.png",
      "详情操作「补资料并重提」结束态：查验中的 SHOT-SUP-01 点击补资料并重提，状态回到已申报、版本递增为 v3，页面显示第 3 版且补资料按钮消失。",
      supplementAssertions,
    );

    const hashes = entries.map((entry) => entry.sha256);
    if (new Set(hashes).size !== hashes.length) {
      throw new Error("screenshot sha256 values are not unique");
    }
    if (entries.length !== 10) throw new Error(`expected 10 screenshots, got ${entries.length}`);
    await writeFile(
      path.join(OUT, "manifest.json"),
      JSON.stringify(
        {
          captured_at: new Date().toISOString(),
          viewport: { width: WIDTH, height: HEIGHT },
          browser: "Microsoft Edge headless (playwright-core 1.51.1)",
          web_url: WEB,
          api_url: API,
          seed: 20261227,
          reference_implementation: "solution-ref",
          screenshots: entries,
        },
        null,
        2,
      ) + "\n",
      "utf8",
    );
    console.log(`captured ${entries.length} screenshots; all sha256 values unique`);
  } finally {
    await browser.close();
  }
}

main().catch((error) => {
  console.error(error);
  process.exitCode = 1;
});
