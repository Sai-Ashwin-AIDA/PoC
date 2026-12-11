import { constants } from "node:fs";
import { access, copyFile, cp, mkdir, lstat, readdir } from "node:fs/promises";
import { dirname, join, resolve } from "node:path";
import { fileURLToPath } from "node:url";

// Prepare ordinary local files only. Never load, print or replace credentials,
// change consent/approval, install packages, or contact a running service.
const root = resolve(dirname(fileURLToPath(import.meta.url)), "..");

async function exists(path) {
  try {
    await lstat(path);
    return true;
  } catch (error) {
    if (error.code === "ENOENT") return false;
    throw error;
  }
}

for (const component of [
  "apps/api", "local-document-agent", "local-inventory-agent", "local-service-agent",
]) {
  const destination = join(root, component, ".env");
  try {
    await copyFile(join(root, component, ".env.example"), destination, constants.COPYFILE_EXCL);
    console.log(`Created ${component}/.env from its template; enter private settings there.`);
  } catch (error) {
    if (error.code !== "EEXIST") throw error;
    console.log(`Preserved existing ${component}/.env.`);
  }
}

const workspace = join(root, "local-document-agent/data/input/mock-workspace");
if (await exists(workspace)) {
  console.log("Preserved existing Document workspace; no fixture files merged or overwritten.");
} else {
  await mkdir(dirname(workspace), { recursive: true });
  // Reserve the destination first so an existing/concurrently created workspace
  // fails instead of receiving an implicit merge.
  await mkdir(workspace);
  const source = join(root, "local-document-agent/examples/mock-workspace");
  for (const entry of await readdir(source)) {
    await cp(join(source, entry), join(workspace, entry), {
      recursive: true, force: false, errorOnExist: true,
    });
  }
  console.log("Prepared the tracked fictional Document workspace.");
}

for (const directory of [
  "local-document-agent/data/output",
  "local-inventory-agent/data/output",
  "local-service-agent/data/output/five-tool-reports",
  "local-service-agent/data/output/five-tool-receipts",
]) {
  await mkdir(join(root, directory), { recursive: true });
}

for (const dataset of [
  "local-inventory-agent/data/input/inventory.json",
  "local-service-agent/data/input/service-requests-v2.json",
]) {
  await access(join(root, dataset), constants.R_OK);
}

console.log("Local files prepared. Install the component environments as documented in Documents/ADHITHYA_CODEBASE_HANDOVER_DRAFT.md.");
console.log("Enter each agent's OPENROUTER_API_KEY and distinct *_ADAPTER_TOKEN in its .env; enter matching connection tokens privately in SecMate.");
console.log("Review transmission consent and API destination approval before use. Existing values, registrations and running services were not changed.");
