import path from "node:path";
import { fileURLToPath } from "node:url";

export function getPackageManagerError(userAgent = process.env.npm_config_user_agent ?? "") {
  if (/\bpnpm\/\d/i.test(userAgent)) {
    return null;
  }

  return [
    "This repository only supports installs via Corepack-managed pnpm.",
    "Run:",
    "  corepack enable",
    "  corepack pnpm install --frozen-lockfile",
  ].join("\n");
}

if (process.argv[1] && path.resolve(process.argv[1]) === fileURLToPath(import.meta.url)) {
  const error = getPackageManagerError();

  if (error) {
    console.error(error);
    process.exit(1);
  }
}
