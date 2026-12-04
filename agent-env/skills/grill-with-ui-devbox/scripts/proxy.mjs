// Tailnet bridge for a grill-with-ui page. Tailscale serve mounts this at a path on the
// box's HTTPS listener; it requires a token, presents each request to the grill server as
// a loopback one, and makes the page's absolute fetch paths relative to the mount.
// Usage: node proxy.mjs <listen-port> <grill-port> <token> [mount]
import http from "node:http";

const [listenPort, grillPort, token, mount = "/grill"] = process.argv.slice(2);
if (!listenPort || !grillPort || !token) {
  console.error("usage: node proxy.mjs <listen-port> <grill-port> <token> [mount]");
  process.exit(2);
}
const target = `127.0.0.1:${grillPort}`;

http
  .createServer((req, res) => {
    const u = new URL(req.url, "http://x");
    if (u.searchParams.get("t") !== token) {
      res.writeHead(403, { "content-type": "text/plain" }).end("missing or invalid token\n");
      return;
    }
    // Tailscale may or may not strip the mount; accept both.
    let path = u.pathname.startsWith(mount) ? u.pathname.slice(mount.length) || "/" : u.pathname;
    const headers = { ...req.headers, host: target };
    if (headers.origin) headers.origin = `http://${target}`;
    delete headers.referer;
    delete headers["accept-encoding"];
    const up = http.request({ host: "127.0.0.1", port: grillPort, method: req.method, path: path + u.search, headers }, (r) => {
      const isPage = path === "/" && (r.headers["content-type"] || "").includes("text/html");
      if (!isPage) {
        res.writeHead(r.statusCode ?? 502, r.headers);
        r.pipe(res);
        return;
      }
      const chunks = [];
      r.on("data", (c) => chunks.push(c));
      r.on("end", () => {
        const body = Buffer.concat(chunks)
          .toString("utf8")
          .replaceAll('withToken("/', 'withToken("./')
          .replaceAll("withToken(`/", "withToken(`./");
        const h = { ...r.headers, "content-length": Buffer.byteLength(body) };
        res.writeHead(r.statusCode ?? 200, h).end(body);
      });
    });
    up.on("error", (e) => res.writeHead(502, { "content-type": "text/plain" }).end(`grill server unreachable: ${e.message}\n`));
    req.pipe(up);
  })
  .listen(Number(listenPort), "127.0.0.1", () => console.log(`grill proxy on 127.0.0.1:${listenPort} -> ${target}`));
