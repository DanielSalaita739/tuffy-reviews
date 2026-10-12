import { readFile } from "node:fs/promises";

export async function loadJsonFixture(fileUrl) {
  const contents = await readFile(fileUrl, "utf8");
  return JSON.parse(contents);
}
