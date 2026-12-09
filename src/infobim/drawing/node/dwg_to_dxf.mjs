// Converts one DWG file into a DXF file: node dwg_to_dxf.mjs <input.dwg> <output.dxf>
import { readFileSync, writeFileSync } from "node:fs";
import { init, convertDwgToDxf } from "dwgdxf";

const [input, output, ...extra] = process.argv.slice(2);
if (!input || !output || extra.length > 0) {
  throw new Error("Usage: node dwg_to_dxf.mjs <input.dwg> <output.dxf>");
}

await init();
const dxf = await convertDwgToDxf(new Uint8Array(readFileSync(input)));
writeFileSync(output, dxf);
