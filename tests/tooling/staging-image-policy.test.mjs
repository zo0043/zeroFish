import assert from "node:assert/strict";
import fs from "node:fs";
import path from "node:path";
import test from "node:test";
import { fileURLToPath } from "node:url";

const currentDir = path.dirname(fileURLToPath(import.meta.url));
const rootDir = path.resolve(currentDir, "..", "..");

function readText(relativePath) {
  return fs.readFileSync(path.join(rootDir, relativePath), "utf8");
}

test("staging assets include service Dockerfiles", () => {
  for (const relativePath of ["services/api/Dockerfile", "services/workflow-worker/Dockerfile", "apps/web/Dockerfile"]) {
    assert.equal(fs.existsSync(path.join(rootDir, relativePath)), true, `Missing Dockerfile: ${relativePath}`);
  }
});

test("staging compose builds service images instead of bind-mounting repo installs", () => {
  const compose = readText("infra/docker/docker-compose.staging.yml");

  assert.match(compose, /dockerfile: services\/api\/Dockerfile/);
  assert.match(compose, /dockerfile: services\/workflow-worker\/Dockerfile/);
  assert.match(compose, /dockerfile: apps\/web\/Dockerfile/);
  assert.doesNotMatch(compose, /- \.\.\/\.\.:\/workspace/);
  assert.doesNotMatch(compose, /pip install -e/);
  assert.doesNotMatch(compose, /pnpm install --frozen-lockfile/);
});
