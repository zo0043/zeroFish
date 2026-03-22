import assert from "node:assert/strict";
import { spawnSync } from "node:child_process";
import fs from "node:fs";
import path from "node:path";
import test from "node:test";
import { fileURLToPath } from "node:url";

const currentDir = path.dirname(fileURLToPath(import.meta.url));
const rootDir = path.resolve(currentDir, "..", "..");

function readText(relativePath) {
  return fs.readFileSync(path.join(rootDir, relativePath), "utf8");
}

function readPackageJson() {
  return JSON.parse(readText("package.json"));
}

test("root scripts route workspace commands through corepack pnpm", () => {
  const pkg = readPackageJson();

  assert.equal(pkg.packageManager, "pnpm@10.0.0");
  assert.equal(pkg.scripts.preinstall, "node ./scripts/enforce-package-manager.mjs");
  assert.match(pkg.scripts["web:dev"], /^corepack pnpm /);
  assert.match(pkg.scripts["web:typecheck"], /^corepack pnpm /);
  assert.match(pkg.scripts["web:test"], /^corepack pnpm /);
  assert.match(pkg.scripts["web:e2e"], /^corepack pnpm /);
  assert.match(pkg.scripts["web:e2e:install"], /^corepack pnpm /);
  assert.match(pkg.scripts["contracts:generate"], /^corepack pnpm /);
});

test("web package exposes explicit e2e and browser install entrypoints", () => {
  const webPkg = JSON.parse(readText("apps/web/package.json"));

  assert.equal(webPkg.scripts["e2e"], "playwright test e2e/events-workbench.spec.ts e2e/advice-approval.spec.ts e2e/audit-and-operation.spec.ts");
  assert.equal(webPkg.scripts["e2e:install"], "playwright install --with-deps chromium");
});

test("preinstall guard rejects non-pnpm installers with a corepack hint", () => {
  const result = spawnSync(process.execPath, ["./scripts/enforce-package-manager.mjs"], {
    cwd: rootDir,
    encoding: "utf8",
    env: {
      ...process.env,
      npm_config_user_agent: "npm/10.8.2 node/v20.19.0 linux x64",
      npm_execpath: "/usr/bin/npm",
    },
  });

  assert.equal(result.status, 1);
  assert.match(result.stderr, /corepack enable/);
  assert.match(result.stderr, /corepack pnpm install/);
});

test("preinstall guard allows pnpm installers", () => {
  const result = spawnSync(process.execPath, ["./scripts/enforce-package-manager.mjs"], {
    cwd: rootDir,
    encoding: "utf8",
    env: {
      ...process.env,
      npm_config_user_agent: "pnpm/10.0.0 npm/? node/v20.19.0 linux x64",
      npm_execpath: "/tmp/pnpm",
    },
  });

  assert.equal(result.status, 0);
  assert.equal(result.stderr, "");
});

test("justfile routes Node workspace commands through corepack pnpm", () => {
  const justfile = readText("justfile");

  assert.match(justfile, /corepack pnpm --dir apps\/web dev/);
  assert.match(justfile, /corepack pnpm --dir packages\/contracts generate/);
  assert.match(justfile, /corepack pnpm web:e2e/);
  assert.match(justfile, /corepack pnpm web:e2e:install/);
});

test("CI uses corepack pnpm with a frozen lockfile", () => {
  const workflow = readText(".github/workflows/ci.yml");

  assert.match(workflow, /corepack enable/);
  assert.match(workflow, /just bootstrap/);
  assert.match(workflow, /corepack pnpm web:e2e:install/);
  assert.match(workflow, /just ci-p0/);
});

test("pnpm lockfile is tracked by git policy", () => {
  const gitignore = readText(".gitignore");
  const lockfilePath = path.join(rootDir, "pnpm-lock.yaml");

  assert.doesNotMatch(gitignore, /^pnpm-lock\.yaml$/m);
  assert.equal(fs.existsSync(lockfilePath), true);
});
