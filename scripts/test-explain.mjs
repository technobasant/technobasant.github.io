// Checks the self-host break-even explorer against the post it belongs to.
//
//   node scripts/test-explain.mjs [built-site-dir]
//
// 1. The formula in assets/js/explain.js, fed the data file's defaults, must give
//    the break-evens the post prints, rounded the way the post rounds them: 196,
//    196, 392, 522 and 3,918 on the L40S, and 85, 85, 169, 226 and 1,694 on the L4.
// 2. If the site has been built, the static (no-script) table Liquid wrote into
//    the page must show the same figures as the formula, so the two renders of
//    the explorer cannot drift apart.
import { createRequire } from "node:module";
import { execFileSync } from "node:child_process";
import { readFileSync, existsSync } from "node:fs";
import { dirname, join } from "node:path";
import { fileURLToPath } from "node:url";
import assert from "node:assert/strict";

const root = join(dirname(fileURLToPath(import.meta.url)), "..");
const { FORMULAS, VIEWS, fmt, money, usd } = createRequire(import.meta.url)(join(root, "assets/js/explain.js"));
const load = (name) =>
  JSON.parse(
    execFileSync(
      "ruby",
      ["-ryaml", "-rjson", "-e", "puts JSON.generate(YAML.load_file(ARGV[0]))", join(root, "_data/explorers", name)],
      { encoding: "utf8" },
    ),
  );
const data = load("self-host-break-even.yml");

const defaults = Object.fromEntries(data.inputs.map((i) => [i.id, i.default]));
const price = Object.fromEntries(data.inputs.find((i) => i.id === "price").presets.map((p) => [p.label, p.value]));
const perModel = (v) =>
  FORMULAS[data.formula](v, data.rows).flatMap((x, i) => data.rows[i].names.map((n) => [n, Math.round(x.value)]));

// What the post prints (the table under "When a GPU of your own pays for itself").
const post = {
  "g6e.xlarge, 1× L40S": [["Claude Sonnet 5", 196], ["GPT-6.1 Sol", 196], ["Claude Haiku 4.5", 392], ["Gemini 3.8 Flash", 522], ["GPT-6 Luna", 3918]],
  "g6.xlarge, 1× L4": [["Claude Sonnet 5", 85], ["GPT-6.1 Sol", 85], ["Claude Haiku 4.5", 169], ["Gemini 3.8 Flash", 226], ["GPT-6 Luna", 1694]],
};
assert.equal(defaults.price, price["g6e.xlarge, 1× L40S"], "the default instance is the L40S");
for (const [instance, want] of Object.entries(post)) {
  const got = perModel({ ...defaults, price: price[instance] });
  assert.deepEqual(got, want, `${instance}: ${JSON.stringify(got)}`);
  console.log(`ok  ${instance} ($${price[instance]}/h): ` + got.map(([n, v]) => `${n} ${v.toLocaleString("en-US")}`).join(", "));
}

// The post's per-answer costs for the help-centre answer, four decimals.
const cost = FORMULAS[data.formula](defaults, data.rows).map((x) => money(x.cost));
assert.deepEqual(cost, ["0.0095", "0.0048", "0.0036", "0.0005"]);
console.log("ok  cost of one answer: " + cost.map((c) => "$" + c).join(", "));

// The verdict shows prices to cents; the arithmetic above kept the full price.
assert.equal(usd(1.861), "$1.86");
assert.equal(usd(0.8048), "$0.80");
console.log("ok  verdict prices to cents: " + usd(1.861) + ", " + usd(0.8048) + " (formula still uses 1.861 and 0.8048)");

// Static render against the formula.
const page = join(process.argv[2] || join(root, "_site"), "writing/ai-answer-cost-and-self-hosting/index.html");
if (existsSync(page)) {
  const html = readFileSync(page, "utf8");
  const rows = [...html.matchAll(/<tr[^>]*><th[^>]*>([^<]+)<\/th><td[^>]*>\$([\d.]+)<\/td><td[^>]*>([\d,]+)<\/td><\/tr>/g)];
  assert.equal(rows.length, data.rows.length, "static table has one row per model row");
  const res = FORMULAS[data.formula](defaults, data.rows);
  rows.forEach((m, i) => {
    assert.equal(m[1], data.rows[i].label);
    assert.equal(m[3], fmt(res[i].value), `static break-even for ${m[1]}`);
    assert.equal(Number(m[2]), Number(money(res[i].cost)), `static cost for ${m[1]}`);
  });
  const verdict = html.match(/<p class="xp__verdict">([^<]+)<\/p>/)[1];
  const beaten = data.rows.filter((_, i) => defaults.rate > res[i].value).flatMap((r) => r.names);
  assert.ok(beaten.every((n) => verdict.includes(n)), verdict);
  assert.ok(verdict.includes(usd(defaults.price) + " an hour"), `static verdict shows ${usd(defaults.price)}: ${verdict}`);
  console.log(`ok  static table matches the formula (${rows.length} rows)`);
  console.log("    " + verdict);
} else {
  console.log(`skip static comparison: ${page} not built`);
}

// ── Warehouse idle billing ───────────────────────────────────────────────────
// _posts/2026-10-19-warehouse-billed-for-waiting-to-stop.md. At the data file's defaults the
// explorer must give every figure the post prints for the day and for the month.
const w = load("warehouse-idle-billing.yml");
const wd = Object.fromEntries(w.inputs.map((i) => [i.id, i.default]));
const wres = FORMULAS[w.formula](wd, w.rows);
const wview = VIEWS[w.formula].draw(wd, wres, w);

// The day: "billed for 11 minutes 9 seconds ... 0.743 DBU ... about $0.68", 10 min 33 s of it
// (95%) after the last statement, "an hour of the smallest warehouse is $3.64".
const billed = wd.autostop * 60 + wd.work_s + wd.stop_s;
assert.equal(billed, 11 * 60 + 9, "one wake bills 11 min 9 s");
assert.equal(wd.autostop * 60 + wd.stop_s, 10 * 60 + 33, "10 min 33 s after the last statement");
assert.equal(Math.round(((wd.autostop * 60 + wd.stop_s) * 100) / billed), 95);
const dayDbu = (billed / 3600) * wd.dbu;
assert.equal(dayDbu.toFixed(3), "0.743");
assert.equal((dayDbu * wd.price).toFixed(2), "0.68");
assert.equal(usd(wd.dbu * wd.price), "$3.64");
// The post's Medium-warehouse figure uses the same days a month: 1.5 h x 24 DBU x $0.91 x 30.4.
assert.equal(Math.round(1.5 * 24 * wd.price * wd.days), 996);
console.log(`ok  one day: ${billed} s billed, ${dayDbu.toFixed(3)} DBU, $${(dayDbu * wd.price).toFixed(2)}, 95% waiting, $3.64 an hour, Medium $996`);

// The month table: 5.6 h $21; about 30 h about $109; 264 h $961; 730 h $2,657.
assert.deepEqual(
  wview.verdict,
  "At a 10-minute auto-stop, each wake is billed for 11 minutes 9 seconds, 95% of it the wait to stop. " +
    "The warehouse costs $21 a month woken once a day and $961 awake through working hours.",
);
assert.deepEqual(wres.map((x) => x.sub), ["5.6 hours awake", "about 30 hours awake", "264 hours awake", "730 hours awake"]);
assert.deepEqual(wres.map((x) => x.out), ["$21", "about $109", "$961", "$2,657"]);
console.log("ok  month: " + wres.map((x, i) => `${x.sub.replace(" hours awake", " h")} ${x.out}`).join("; "));
console.log("    " + wview.key);
console.log("    " + wview.verdict);

// The one-minute auto-stop the post's boundary paragraph mentions, from the proof of concept's
// 0005 decision (linked from the post's source): a day on it "at about $0.13".
const one = { ...wd, autostop: 1 };
assert.equal((((one.autostop * 60 + one.work_s + one.stop_s) / 3600) * one.dbu * one.price).toFixed(2), "0.13");
console.log("ok  one-minute auto-stop: a day costs $0.13");
// A shorter auto-stop never raises a cost; the always-awake rows do not move.
const shorter = FORMULAS[w.formula]({ ...wd, autostop: 5 }, w.rows).map((x) => x.value);
assert.ok(shorter[0] < wres[0].value && shorter[1] < wres[1].value);
assert.equal(shorter[2], wres[2].value);
assert.equal(shorter[3], wres[3].value);

const wpage = join(process.argv[2] || join(root, "_site"), "writing/warehouse-billed-for-waiting-to-stop/index.html");
if (existsSync(wpage)) {
  const html = readFileSync(wpage, "utf8");
  const fig = html.slice(html.indexOf('id="xp-warehouse-idle-billing"'));
  const trs = [...fig.matchAll(/<tr[^>]*><th[^>]*>([^<]+)<\/th><td[^>]*>([^<]+)<\/td><td[^>]*>([^<]+)<\/td><\/tr>/g)];
  assert.equal(trs.length, w.rows.length);
  trs.forEach((m, i) => {
    assert.equal(m[1], w.rows[i].label);
    assert.equal(m[2] + " hours awake", wres[i].sub, `static hours for ${m[1]}`);
    assert.equal(m[3], wres[i].out, `static cost for ${m[1]}`);
  });
  const sv = fig.match(/<p class="xp__verdict">([^<]+)<\/p>/)[1];
  assert.equal(sv, wview.verdict, "static verdict equals the script's");
  console.log(`ok  static table and verdict match the formula (${trs.length} rows)`);
} else {
  console.log(`skip static comparison: ${wpage} not built`);
}
