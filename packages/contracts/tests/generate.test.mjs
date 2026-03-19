import assert from "node:assert/strict";
import fs from "node:fs/promises";
import os from "node:os";
import path from "node:path";
import test from "node:test";
import { fileURLToPath } from "node:url";

import { generateContracts } from "../scripts/generate.mjs";

const currentDir = path.dirname(fileURLToPath(import.meta.url));
const rootDir = path.resolve(currentDir, "..", "..", "..");
const schemaPath = path.join(rootDir, "openapi-v1-initial.yaml");

test("generateContracts reads the repo OpenAPI schema from disk", async () => {
  const tempDir = await fs.mkdtemp(path.join(os.tmpdir(), "zerofish-contracts-"));
  const outPath = path.join(tempDir, "generated.ts");

  await generateContracts({ schemaPath, outPath });

  const content = await fs.readFile(outPath, "utf8");
  assert.match(content, /export interface paths/);
});
