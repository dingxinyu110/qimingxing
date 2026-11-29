/* 检测解码单元测试：node test_detector.js */
global.window = {};
require("./detector.js");
const { decodeOutput, nms, iou } = global.window.__yolo;

let pass = 0, fail = 0;
function ok(name, cond, extra) {
  if (cond) { pass++; console.log("  ✓", name); }
  else { fail++; console.log("  ✗", name, extra === undefined ? "" : JSON.stringify(extra)); }
}

console.log("\n[1] IoU / NMS");
const a = [0, 0, 100, 100], b = [0, 0, 100, 100], c = [200, 200, 50, 50];
ok("完全重合 IoU=1", Math.abs(iou(a, b) - 1) < 1e-6, iou(a, b));
ok("不相交 IoU=0", iou(a, c) === 0);
const kept = nms([
  { box: [0, 0, 100, 100], score: 0.9, label: "人" },
  { box: [5, 5, 100, 100], score: 0.8, label: "人" },
  { box: [300, 300, 50, 50], score: 0.7, label: "狗" }
], 0.45);
ok("重叠框只留分数高的", kept.length === 2, kept.length);
ok("保留的是 0.9 那个", kept[0].score === 0.9);

console.log("\n[2] 输出解码（[1,84,N] 布局）");
// 造一个 84 x 3 的输出：一个高置信「人」，一个低置信，一个高置信「狗」
const N = 3, ATTRS = 84;
const data = new Float32Array(ATTRS * N);
function put(j, cx, cy, w, h, cls, score) {
  data[j] = cx; data[N + j] = cy; data[2 * N + j] = w; data[3 * N + j] = h;
  data[(4 + cls) * N + j] = score;
}
put(0, 320, 320, 100, 200, 0, 0.9);    // 人在中心
put(1, 100, 100, 50, 50, 16, 0.2);     // 狗但低分
put(2, 500, 200, 60, 80, 16, 0.7);     // 狗

const out = decodeOutput(data, [1, ATTRS, N], { padX: 0, padY: 0, ratio: 1, conf: 0.35, iou: 0.45 });
ok("低分被过滤", out.length === 2, out.length);
ok("类别正确", out.map(o => o.label).sort().join(",") === "人,狗", out.map(o => o.label));
ok("分数正确", Math.abs(out[0].score - 0.9) < 1e-6, out[0].score);
ok("坐标是左上角", Math.abs(out[0].box[0] - 270) < 1e-6 && Math.abs(out[0].box[1] - 220) < 1e-6, out[0].box);
ok("宽高正确", Math.abs(out[0].box[2] - 100) < 1e-6 && Math.abs(out[0].box[3] - 200) < 1e-6, out[0].box);

console.log("\n[3] letterbox 还原");
// 原图 800x600 → r=0.8, 画到 640，padX=32, padY=0
const out2 = decodeOutput(data, [1, ATTRS, N], { padX: 32, padY: 0, ratio: 0.8, conf: 0.35, iou: 0.45 });
const px = out2[0].box[0];
ok("去掉 padding 并还原缩放", Math.abs(px - (320 - 50 - 32) / 0.8) < 1e-6, px);

console.log("\n结果：通过 " + pass + "，失败 " + fail);
process.exit(fail ? 1 : 0);
