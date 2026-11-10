import { cp, mkdir, readFile, readdir, rm, writeFile } from "node:fs/promises";
import path from "node:path";
import { fileURLToPath } from "node:url";

const root = path.dirname(fileURLToPath(import.meta.url));
const source = path.join(root, "frontend");
const output = path.join(root, "dist");
const mediaExtensions = new Set([
    ".avi", ".m4v", ".mkv", ".mov", ".mp4", ".mpeg", ".mpg", ".webm", ".wmv"
]);

const configuredApiUrl = process.env.NOTESPARK_API_BASE_URL;
const staticOnly = Boolean(process.env.VERCEL && !configuredApiUrl);
const apiUrl = configuredApiUrl || (staticOnly ? "" : "http://127.0.0.1:8000");
if (apiUrl && !/^https?:\/\//i.test(apiUrl)) {
    throw new Error("NOTESPARK_API_BASE_URL must be an http(s) URL.");
}

await rm(output, { recursive: true, force: true });

async function copyFrontendTree(from, to) {
    await mkdir(to, { recursive: true });
    for (const entry of await readdir(from, { withFileTypes: true })) {
        const sourcePath = path.join(from, entry.name);
        const outputPath = path.join(to, entry.name);
        if (entry.isDirectory()) {
            await copyFrontendTree(sourcePath, outputPath);
        } else if (
            entry.isFile()
            && path.extname(entry.name).toLowerCase() !== ".py"
            && !mediaExtensions.has(path.extname(entry.name).toLowerCase())
        ) {
            if (staticOnly && path.extname(entry.name).toLowerCase() === ".html") {
                const html = await readFile(sourcePath, "utf8");
                const notice = `<aside role="status" style="position:sticky;top:0;z-index:9999;padding:12px 20px;text-align:center;background:#fff3cd;color:#3b2f00;font:14px/1.5 system-ui,sans-serif">Static preview: video generation, course-video playback, and cloud library features need the backend and media hosting, which are not connected yet.</aside>`;
                const staticHtml = html.replace(/(<body\b[^>]*>)/i, `$1${notice}`);
                await writeFile(outputPath, staticHtml, "utf8");
            } else {
                await cp(sourcePath, outputPath);
            }
        }
    }
}

await copyFrontendTree(source, output);
await writeFile(
    path.join(output, "api-config.js"),
    `window.NOTESPARK_API_BASE_URL = ${JSON.stringify(apiUrl.replace(/\/+$/, ""))};\n`,
    "utf8"
);
console.log(
    `Built ${staticOnly ? "static preview" : "frontend"} in ${path.relative(root, output)}.`
);
