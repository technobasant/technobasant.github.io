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
const { FORMULAS, fmt, money, usd } = createRequire(import.meta.url)(join(root, "assets/js/explain.js"));
const data = JSON.parse(
  execFileSync(
    "ruby",
    ["-ryaml", "-rjson", "-e", "puts JSON.generate(YAML.load_file(ARGV[0]))", join(root, "_data/explorers/self-host-break-even.yml")],
    { encoding: "utf8" },
  ),
);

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
