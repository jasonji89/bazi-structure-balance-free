"use strict";
// 自包含排盘入口：从 stdin 读 JSON，调用真一开源排盘引擎，向 stdout 写 JSON。
// 不启 HTTP 服务、不联网、无第三方依赖。
const { computePaipan } = require("./api.js");

let text = "";
process.stdin.setEncoding("utf8");
process.stdin.on("data", (chunk) => { text += chunk; });
process.stdin.on("end", () => {
  try {
    const input = JSON.parse(text);
    const result = computePaipan(input);
    process.stdout.write(JSON.stringify(result));
  } catch (e) {
    process.stderr.write(String(e && e.stack ? e.stack : e));
    process.exit(1);
  }
});
