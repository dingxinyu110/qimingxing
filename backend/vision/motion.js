/* 运动检测：帧差法 + 连通域
 * 用途：只识别「在动的东西」——摄像头前挥手、走动的人、移动的车，
 * 静止的背景不会被反复识别，能显著减少误报和算力。
 */
(function (root) {
  "use strict";

  function MotionDetector(opts) {
    opts = opts || {};
    this.w = opts.width || 96;
    this.h = opts.height || 72;
    this.threshold = opts.threshold || 24;
    this.minArea = opts.minArea || 0.004;   // 占画面比例
    this.prev = null;
    this.canvas = document.createElement("canvas");
    this.canvas.width = this.w;
    this.canvas.height = this.h;
    this.ctx = this.canvas.getContext("2d", { willReadFrequently: true });
  }

  MotionDetector.prototype.update = function (source) {
    var ctx = this.ctx, w = this.w, h = this.h;
    ctx.drawImage(source, 0, 0, w, h);
    var img = ctx.getImageData(0, 0, w, h).data;

    var gray = new Uint8Array(w * h);
    for (var i = 0, p = 0; i < gray.length; i++, p += 4) {
      gray[i] = (img[p] * 0.299 + img[p + 1] * 0.587 + img[p + 2] * 0.114) | 0;
    }

    if (!this.prev) {
      this.prev = gray;
      return { regions: [], ratio: 0, ready: false };
    }

    var mask = new Uint8Array(w * h);
    var changed = 0;
    for (var j = 0; j < gray.length; j++) {
      if (Math.abs(gray[j] - this.prev[j]) > this.threshold) { mask[j] = 1; changed++; }
    }
    this.prev = gray;

    // 连通域（4 邻域，迭代式，避免递归爆栈）
    var seen = new Uint8Array(w * h);
    var regions = [];
    var stack = [];

    for (var s = 0; s < mask.length; s++) {
      if (!mask[s] || seen[s]) continue;
      stack.length = 0;
      stack.push(s);
      seen[s] = 1;

      var minX = w, minY = h, maxX = 0, maxY = 0, count = 0;

      while (stack.length) {
        var idx = stack.pop();
        var x = idx % w, y = (idx / w) | 0;
        count++;
        if (x < minX) minX = x;
        if (x > maxX) maxX = x;
        if (y < minY) minY = y;
        if (y > maxY) maxY = y;

        if (x > 0 && mask[idx - 1] && !seen[idx - 1]) { seen[idx - 1] = 1; stack.push(idx - 1); }
        if (x < w - 1 && mask[idx + 1] && !seen[idx + 1]) { seen[idx + 1] = 1; stack.push(idx + 1); }
        if (y > 0 && mask[idx - w] && !seen[idx - w]) { seen[idx - w] = 1; stack.push(idx - w); }
        if (y < h - 1 && mask[idx + w] && !seen[idx + w]) { seen[idx + w] = 1; stack.push(idx + w); }
      }

      if (count / (w * h) >= this.minArea) {
        regions.push({
          x: minX / w, y: minY / h,
          w: (maxX - minX + 1) / w, h: (maxY - minY + 1) / h,
          area: count / (w * h)
        });
      }
    }

    // 小区域之间距离近的合并掉（避免一个人被拆成好几块）
    var merged = [];
    regions.forEach(function (r) {
      var hit = merged.find(function (m) {
        return !(r.x > m.x + m.w || m.x > r.x + r.w || r.y > m.y + m.h || m.y > r.y + r.h);
      });
      if (hit) {
        var x1 = Math.min(hit.x, r.x), y1 = Math.min(hit.y, r.y);
        var x2 = Math.max(hit.x + hit.w, r.x + r.w), y2 = Math.max(hit.y + hit.h, r.y + r.h);
        hit.x = x1; hit.y = y1; hit.w = x2 - x1; hit.h = y2 - y1;
      } else {
        merged.push({ x: r.x, y: r.y, w: r.w, h: r.h });
      }
    });

    return { regions: merged.slice(0, 8), ratio: changed / (w * h), ready: true };
  };

  // 判断检测框是否落在运动区域里（用于「只看移动物体」）
  function inMotion(box, regions, srcW, srcH) {
    var cx = (box[0] + box[2] / 2) / srcW;
    var cy = (box[1] + box[3] / 2) / srcH;
    return regions.some(function (r) {
      return cx >= r.x && cx <= r.x + r.w && cy >= r.y && cy <= r.y + r.h;
    });
  }

  root.MotionDetector = MotionDetector;
  root.motionInBox = inMotion;
})(window);
