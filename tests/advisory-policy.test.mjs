import assert from "node:assert/strict";
import test from "node:test";
import { readFileSync } from "node:fs";
import { assessAudit } from "../scripts/check-advisories.mjs";

const activePolicy = JSON.parse(readFileSync(new URL("../security/advisory-exceptions.json", import.meta.url), "utf8"));
// Historical, synthetic inputs exercise the fail-closed exception evaluator.
// They are never loaded by the release gate as active exceptions.
const fixturePolicy = {
  "version": 1,
  "exceptions": [
    {
      "advisory": "GHSA-vfj7-8cjw-p6xm",
      "url": "https://github.com/advisories/GHSA-vfj7-8cjw-p6xm",
      "package": "braces",
      "version": "3.0.3",
      "severity": "high",
      "scope": "development-only",
      "reviewed_on": "2026-10-16",
      "expires_on": "2026-10-26",
      "reason": "No published patched braces version on October 16. Re-reviewed the exact development-only lint dependency path after the Next 16.4.2 security update; fixed source/test patterns and bounded check processes remain. Production audit must be clean. Expiry is unchanged; re-review on an upstream patch or before October 26.",
      "affected_packages": {
        "@next/eslint-plugin-next": "16.4.2",
        "eslint-config-next": "16.4.2",
        "fast-glob": "3.3.1",
        "micromatch": "4.0.8",
        "braces": "3.0.3"
      }
    }
  ]
};
const now = new Date("2026-10-16T22:00:00Z");
function fixture() {
  const names = Object.keys(fixturePolicy.exceptions[0].affected_packages);
  const vulnerabilities = Object.fromEntries(names.map((name) => [name, {
    name, severity: "high", nodes: [`node_modules/${name}`],
    via: name === "braces" ? [{ name, severity: "high", url: fixturePolicy.exceptions[0].url }] : ["braces"],
  }]));
  const lock = { packages: Object.fromEntries(names.map((name) => [`node_modules/${name}`, {
    version: fixturePolicy.exceptions[0].affected_packages[name], dev: true,
  }])) };
  return { report: { auditReportVersion: 2, vulnerabilities,
    metadata: { vulnerabilities: { info: 0, low: 0, moderate: 0, high: names.length, critical: 0, total: names.length } } },
  lock, policy: structuredClone(fixturePolicy) };
}
function evaluate(value, options = {}) {
  return assessAudit(value.report, value.lock, value.policy, { mode: "full", now, ...options });
}

test("the active policy rejects the withdrawn braces exception and accepts a clean report", () => {
  const value = { ...fixture(), policy: activePolicy };
  assert.throws(() => evaluate(value), /Unreviewed advisory/);
  value.report.vulnerabilities = {};
  value.report.metadata.vulnerabilities.high = value.report.metadata.vulnerabilities.total = 0;
  assert.deepEqual(evaluate(value).acceptedExceptions, []);
  assert.equal(evaluate(value, { mode: "production" }).productionClean, true);
});

test("accepts only the exact reviewed development chain and requires clean production", () => {
  const value = fixture();
  assert.deepEqual(evaluate(value).acceptedExceptions, ["GHSA-vfj7-8cjw-p6xm"]);
  assert.throws(() => evaluate(value, { mode: "production" }), /Production/);
  value.report.vulnerabilities = {};
  value.report.metadata.vulnerabilities.high = value.report.metadata.vulnerabilities.total = 0;
  assert.equal(evaluate(value, { mode: "production" }).productionClean, true);
});

test("fails closed on additional advisories, changed versions, runtime paths and expiry", () => {
  for (const mutate of [
    (v) => { v.report.vulnerabilities.braces.via.push({ name: "braces", severity: "high", url: "https://github.com/advisories/GHSA-new-issue" }); },
    (v) => { v.lock.packages["node_modules/braces"].version = "3.0.4"; },
    (v) => { v.lock.packages["node_modules/braces"].dev = false; },
    (v) => { v.report.vulnerabilities.braces.nodes = ["node_modules/other/node_modules/braces"]; },
    (v) => { v.policy.exceptions[0].expires_on = "2026-10-16"; },
    (v) => { v.policy.exceptions[0].reviewed_on = "2026-10-17"; },
    (v) => { v.policy.exceptions[0].severity = "critical"; },
    (v) => { v.policy.exceptions.push(structuredClone(v.policy.exceptions[0])); },
  ]) { const value = fixture(); mutate(value); assert.throws(() => evaluate(value)); }
});

test("fails closed on scanner errors, incomplete counts, missing dependencies and graph cycles", () => {
  for (const mutate of [
    (v) => { v.report.error = { message: "registry unavailable" }; },
    (v) => { delete v.report.metadata; },
    (v) => { v.report.metadata.vulnerabilities.total = 0; },
    (v) => { v.report.vulnerabilities.braces.via = ["braces"]; },
    (v) => { v.report.vulnerabilities.braces.via = ["missing"]; },
    (v) => { v.report.vulnerabilities.braces.via = []; },
  ]) { const value = fixture(); mutate(value); assert.throws(() => evaluate(value)); }
});

test("a reviewed advisory cannot be attached directly to a different package", () => {
  const value = fixture();
  const parent = value.report.vulnerabilities["eslint-config-next"];
  parent.via = value.report.vulnerabilities.braces.via;
  value.report.vulnerabilities = { "eslint-config-next": parent };
  delete value.lock.packages["node_modules/braces"];
  value.report.metadata.vulnerabilities.high = value.report.metadata.vulnerabilities.total = 1;
  assert.throws(() => evaluate(value), /Invalid advisory leaf/);
});

test("duplicate paths and oversized graphs cannot amplify evaluator work", () => {
  for (const mutate of [
    (v) => { v.report.vulnerabilities["eslint-config-next"].via = ["braces", "braces"]; },
    (v) => { v.report.vulnerabilities.braces.via.push(structuredClone(v.report.vulnerabilities.braces.via[0])); },
    (v) => { v.report.vulnerabilities.braces.via = Array(33).fill("braces"); },
    (v) => { v.report.vulnerabilities.braces.nodes = Array(17).fill("node_modules/braces"); },
    (v) => { v.policy.exceptions[0].expires_on = "2026-02-30"; },
  ]) { const value = fixture(); mutate(value); assert.throws(() => evaluate(value)); }
});

const current = new Date("2026-11-17T22:00:00Z");
const historicalPicomatchPolicy = JSON.parse(readFileSync(new URL("./fixtures/picomatch-policy-2026-11-17.json", import.meta.url), "utf8"));
function picomatchFixture() {
  const value = JSON.parse(readFileSync(new URL("./fixtures/picomatch-audit-2026-11-17.json", import.meta.url), "utf8"));
  return { ...value, policy: structuredClone(historicalPicomatchPolicy) };
}
test("the active policy retains no withdrawn exceptions and refuses the historical Picomatch finding", () => {
  assert.deepEqual(activePolicy, { version: 1, exceptions: [] });
  const value = picomatchFixture();
  assert.throws(() => assessAudit(value.report, value.lock, activePolicy,
    { mode: "full", now: current }), /Unreviewed advisory/);
});
test("the November17 exception admits exactly fourteen dev findings and fifteen pinned lock paths", () => {
  const value = picomatchFixture();
  const result = assessAudit(value.report, value.lock, value.policy, { mode: "full", now: current });
  assert.equal(result.findings, 14);
  assert.deepEqual(result.acceptedExceptions, ["GHSA-fc5q-39xc-vjpf"]);
  assert.equal(Object.keys(value.policy.exceptions[0].findings).length, 14);
  assert.equal(Object.values(value.policy.exceptions[0].findings).flatMap(pin => Object.keys(pin.nodes)).length, 15);
  assert.equal(value.policy.exceptions[0].expires_on, "2026-11-24");
  assert.throws(() => assessAudit(value.report, value.lock, value.policy, { mode: "production", now: current }), /Production/);
});

test("the historical exception rejects changed nested paths, versions, runtime exposure and dependency edges", () => {
  for (const mutate of [
    value => { value.lock.packages["node_modules/tinyglobby/node_modules/picomatch"].version = "4.0.8"; },
    value => { value.lock.packages["node_modules/picomatch"].dev = false; },
    value => { value.report.vulnerabilities.picomatch.nodes.pop(); },
    value => { value.report.vulnerabilities.fdir.nodes = ["node_modules/fdir"]; },
    value => { value.report.vulnerabilities.picomatch.nodes.push("node_modules/picomatch"); },
    value => { value.report.vulnerabilities["eslint-config-next"].via = ["picomatch"]; },
    value => { value.report.vulnerabilities.picomatch.via[0].range = "<=5.0.0"; },
    value => { value.report.vulnerabilities.picomatch.via[0].url = "https://github.com/advisories/GHSA-unreviewed"; },
    value => { value.report.vulnerabilities.picomatch.via.push({ ...value.report.vulnerabilities.picomatch.via[0], url: "https://github.com/advisories/GHSA-unreviewed" }); },
    value => { value.report.vulnerabilities.picomatch.severity = "critical"; value.report.metadata.vulnerabilities.high--; value.report.metadata.vulnerabilities.critical++; },
  ]) {
    const value = picomatchFixture(); mutate(value);
    assert.throws(() => assessAudit(value.report, value.lock, value.policy, { mode: "full", now: current }));
  }
});

test("the historical exception expires without permitting missing or altered advisory graph evidence", () => {
  const value = picomatchFixture();
  assert.throws(() => assessAudit(value.report, value.lock, value.policy,
    { mode: "full", now: new Date("2026-11-24T00:00:00Z") }), /Expired/);
  delete value.report.vulnerabilities.fdir;
  value.report.metadata.vulnerabilities.high--; value.report.metadata.vulnerabilities.total--;
  assert.throws(() => assessAudit(value.report, value.lock, value.policy, { mode: "full", now: current }));
});
