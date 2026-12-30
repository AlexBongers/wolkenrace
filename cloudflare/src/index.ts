interface ApkPart {
  path: string;
  size: number;
}

interface ApkManifest {
  version: string;
  versionCode: number;
  fileName: string;
  totalSize: number;
  sha256: string;
  builtAt: string;
  architectures: string[];
  parts: ApkPart[];
}

interface ByteRange {
  start: number;
  end: number;
}

function parseRangeHeader(header: string, totalSize: number): ByteRange | "invalid" {
  const match = /^bytes=(\d*)-(\d*)$/.exec(header.trim());
  if (!match) return "invalid";
  const [, startStr, endStr] = match;
  if (!startStr && !endStr) return "invalid";

  let start: number;
  let end: number;
  if (!startStr) {
    const suffix = Number(endStr);
    if (!Number.isFinite(suffix) || suffix <= 0) return "invalid";
    start = Math.max(0, totalSize - suffix);
    end = totalSize - 1;
  } else {
    start = Number(startStr);
    end = endStr ? Math.min(totalSize - 1, Number(endStr)) : totalSize - 1;
  }

  if (!Number.isFinite(start) || !Number.isFinite(end) || start < 0 || start >= totalSize || end < start) {
    return "invalid";
  }
  return { start, end };
}

function createSliceTransform(skipBytes: number, takeBytes: number): TransformStream<Uint8Array, Uint8Array> {
  let skipped = 0;
  let taken = 0;
  return new TransformStream<Uint8Array, Uint8Array>({
    transform(chunk, controller) {
      if (taken >= takeBytes) return;
      let offset = 0;
      if (skipped < skipBytes) {
        const toSkip = Math.min(skipBytes - skipped, chunk.byteLength);
        skipped += toSkip;
        offset += toSkip;
      }
      if (offset >= chunk.byteLength) return;
      const remaining = takeBytes - taken;
      const avail = chunk.byteLength - offset;
      const count = Math.min(remaining, avail);
      controller.enqueue(count === chunk.byteLength && offset === 0 ? chunk : chunk.subarray(offset, offset + count));
      taken += count;
    },
  });
}

async function loadManifest(request: Request, env: Env): Promise<ApkManifest | null> {
  const manifestUrl = new URL("/apk/manifest.json", request.url);
  const res = await env.ASSETS.fetch(new Request(manifestUrl.toString()));
  if (!res.ok) return null;
  return (await res.json()) as ApkManifest;
}

async function handleApkDownload(request: Request, env: Env, ctx: ExecutionContext): Promise<Response> {
  if (request.method !== "GET" && request.method !== "HEAD") {
    return new Response("Method Not Allowed", {
      status: 405,
      headers: { Allow: "GET, HEAD" },
    });
  }

  const manifest = await loadManifest(request, env);
  if (!manifest || !manifest.parts.length) {
    return Response.json({ error: "APK manifest not found" }, { status: 404 });
  }

  const rangeHeader = request.headers.get("Range");
  let range: ByteRange = { start: 0, end: manifest.totalSize - 1 };
  let isPartial = false;

  if (rangeHeader) {
    const parsed = parseRangeHeader(rangeHeader, manifest.totalSize);
    if (parsed === "invalid") {
      return new Response("Range Not Satisfiable", {
        status: 416,
        headers: { "Content-Range": `bytes */${manifest.totalSize}` },
      });
    }
    range = parsed;
    isPartial = true;
  }

  const contentLength = range.end - range.start + 1;
  const headers = new Headers({
    "Content-Type": "application/vnd.android.package-archive",
    "Content-Disposition": `attachment; filename="${manifest.fileName}"`,
    "Content-Length": String(contentLength),
    "Accept-Ranges": "bytes",
    "ETag": `"${manifest.sha256}"`,
    "X-Content-SHA256": manifest.sha256,
    "X-App-Version": manifest.version,
    "Cache-Control": "public, max-age=3600",
    "X-Content-Type-Options": "nosniff",
  });

  if (isPartial) {
    headers.set("Content-Range", `bytes ${range.start}-${range.end}/${manifest.totalSize}`);
  }

  console.log(
    JSON.stringify({
      event: "apk_download",
      method: request.method,
      version: manifest.version,
      partial: isPartial,
      start: range.start,
      end: range.end,
      bytes: contentLength,
    }),
  );

  if (request.method === "HEAD") {
    return new Response(null, { status: isPartial ? 206 : 200, headers });
  }

  // Stream only the needed APK chunks directly from Cloudflare Workers Static Assets (zero full-file buffering!)
  const { readable, writable } = new TransformStream<Uint8Array, Uint8Array>();

  ctx.waitUntil(
    (async () => {
      try {
        let partOffset = 0;
        for (const part of manifest.parts) {
          const partStart = partOffset;
          const partEnd = partOffset + part.size - 1;
          partOffset += part.size;

          if (partEnd < range.start) continue;
          if (partStart > range.end) break;

          const sliceStart = Math.max(0, range.start - partStart);
          const sliceEnd = Math.min(part.size - 1, range.end - partStart);
          const sliceLen = sliceEnd - sliceStart + 1;
          const isFullPart = sliceStart === 0 && sliceLen === part.size;

          const partUrl = new URL(part.path, request.url);
          const partRes = await env.ASSETS.fetch(new Request(partUrl.toString()));
          if (!partRes.ok || !partRes.body) {
            throw new Error(`Missing APK chunk ${part.path} (${partRes.status})`);
          }

          if (isFullPart) {
            await partRes.body.pipeTo(writable, { preventClose: true });
          } else {
            await partRes.body
              .pipeThrough(createSliceTransform(sliceStart, sliceLen))
              .pipeTo(writable, { preventClose: true });
          }
        }
        await writable.close();
      } catch (err) {
        const message = err instanceof Error ? err.message : String(err);
        console.error(JSON.stringify({ event: "apk_stream_error", error: message }));
        await writable.abort(err);
      }
    })(),
  );

  return new Response(readable, { status: isPartial ? 206 : 200, headers });
}

export default {
  async fetch(request: Request, env: Env, ctx: ExecutionContext): Promise<Response> {
    const url = new URL(request.url);
    try {
      if (
        url.pathname === "/Wolkenrace.apk" ||
        url.pathname === "/Wolkenrace-v1.2.0.apk" ||
        url.pathname === "/download" ||
        url.pathname === "/download/Wolkenrace.apk"
      ) {
        return await handleApkDownload(request, env, ctx);
      }

      if (url.pathname === "/api/release") {
        const manifest = await loadManifest(request, env);
        if (!manifest) {
          return Response.json({ error: "Release metadata unavailable" }, { status: 404 });
        }
        return Response.json(
          {
            app: "Wolkenrace",
            version: manifest.version,
            versionCode: manifest.versionCode,
            fileName: manifest.fileName,
            totalSize: manifest.totalSize,
            sha256: manifest.sha256,
            builtAt: manifest.builtAt,
            architectures: manifest.architectures,
            downloadUrl: `${url.origin}/Wolkenrace.apk`,
          },
          { headers: { "Cache-Control": "public, max-age=300" } },
        );
      }

      // Block direct access to raw internal chunks so visitors always use /Wolkenrace.apk
      if (url.pathname.startsWith("/apk/part-")) {
        return new Response("Not Found", { status: 404 });
      }

      return await env.ASSETS.fetch(request);
    } catch (err) {
      const message = err instanceof Error ? err.message : String(err);
      console.error(JSON.stringify({ event: "unhandled_error", path: url.pathname, error: message }));
      return Response.json({ error: "Internal server error" }, { status: 500 });
    }
  },
} satisfies ExportedHandler<Env>;
