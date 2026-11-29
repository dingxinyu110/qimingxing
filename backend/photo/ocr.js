/* OCR 封装：本地 Tesseract.js，中文识别，无需联网
 * 失败时自动回退到 CDN 版本（保证有网就能用）
 */
(function (root) {
  "use strict";

  var BASE = (function () {
    var p = location.pathname;
    return p.slice(0, p.lastIndexOf("/") + 1);
  })();

  function OCR() {
    this.worker = null;
    this.lang = "chi_sim";
  }

  OCR.prototype.init = function (onProgress) {
    var self = this;
    if (this.worker) return Promise.resolve(this.worker);
    if (!root.Tesseract) return Promise.reject(new Error("Tesseract 未加载"));

    var localOpts = {
      workerPath: BASE + "vendor/worker.min.js",
      corePath: BASE + "vendor/tesseract-core-simd.wasm.js",
      langPath: BASE + "vendor",
      cacheMethod: "none",
      logger: function (m) {
        if (onProgress && m && m.status) onProgress(m);
      }
    };

    return root.Tesseract.createWorker(self.lang, 1, localOpts)
      .then(function (w) { self.worker = w; return w; })
      .catch(function (err) {
        console.warn("本地 OCR 资源加载失败，回退 CDN：", err);
        return root.Tesseract.createWorker(self.lang, 1, {
          logger: function (m) { if (onProgress && m && m.status) onProgress(m); }
        }).then(function (w) { self.worker = w; return w; });
      });
  };

  OCR.prototype.recognize = function (canvas, onProgress) {
    var self = this;
    return this.init(onProgress).then(function (w) {
      return w.recognize(canvas).then(function (res) {
        var data = res.data || {};
        return {
          text: (data.text || "").trim(),
          lines: (data.lines || []).map(function (l) { return (l.text || "").trim(); }).filter(Boolean),
          confidence: data.confidence || 0
        };
      });
    });
  };

  OCR.prototype.terminate = function () {
    if (this.worker) { try { this.worker.terminate(); } catch (e) {} }
    this.worker = null;
  };

  /* 预处理：放大 + 灰度 + 对比度拉伸，手机上拍的暗图提升明显 */
  function preprocess(img, maxSide) {
    maxSide = maxSide || 1600;
    var w = img.naturalWidth || img.width;
    var h = img.naturalHeight || img.height;
    var scale = Math.min(1, maxSide / Math.max(w, h));
    if (scale < 1) { w = Math.round(w * scale); h = Math.round(h * scale); }

    var canvas = document.createElement("canvas");
    canvas.width = w; canvas.height = h;
    var ctx = canvas.getContext("2d", { willReadFrequently: true });
    ctx.drawImage(img, 0, 0, w, h);

    var data = ctx.getImageData(0, 0, w, h);
    var px = data.data;

    // 灰度
    for (var i = 0; i < px.length; i += 4) {
      var g = px[i] * 0.299 + px[i + 1] * 0.587 + px[i + 2] * 0.114;
      px[i] = px[i + 1] = px[i + 2] = g;
    }

    // 找 5% / 95% 分位，拉伸对比度（近似自动色阶）
    var hist = new Uint32Array(256);
    for (var j = 0; j < px.length; j += 4) hist[px[j]]++;
    var total = w * h, lo = 0, hi = 255, acc = 0, acc2 = 0;
    for (var v = 0; v < 256; v++) { acc += hist[v]; if (acc > total * 0.05) { lo = v; break; } }
    for (var v2 = 255; v2 >= 0; v2--) { acc2 += hist[v2]; if (acc2 > total * 0.05) { hi = v2; break; } }
    var range = Math.max(1, hi - lo);

    for (var k = 0; k < px.length; k += 4) {
      var val = Math.max(0, Math.min(255, (px[k] - lo) * 255 / range));
      px[k] = px[k + 1] = px[k + 2] = val;
    }
    ctx.putImageData(data, 0, 0);
    return canvas;
  }

  root.OCR = OCR;
  root.preprocessImage = preprocess;
})(window);
