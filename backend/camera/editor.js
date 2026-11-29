/* 拍摄 + 编辑核心：变换、美颜、滤镜、裁剪、贴纸/文字/涂鸦、导出
 * 预览和导出走同一套渲染函数，所见即所得。
 */
(function (root) {
  "use strict";

  var PRESETS = [
    { id: "none",   name: "原图",   filter: "" },
    { id: "bright", name: "明亮",   filter: "brightness(1.12) contrast(1.05) saturate(1.05)" },
    { id: "strong", name: "增强",   filter: "contrast(1.22) saturate(1.12)" },
    { id: "gray",   name: "黑白",   filter: "grayscale(1) contrast(1.1)" },
    { id: "warm",   name: "暖阳",   filter: "sepia(.25) saturate(1.2) brightness(1.05)" },
    { id: "cool",   name: "冷调",   filter: "saturate(1.1) hue-rotate(-12deg) brightness(1.02)" },
    { id: "film",   name: "复古",   filter: "sepia(.45) contrast(.95) brightness(1.03)" }
  ];

  var RATIOS = [
    { id: "free", label: "原图", value: 0 },
    { id: "1:1", label: "1:1", value: 1 },
    { id: "4:3", label: "4:3", value: 4 / 3 },
    { id: "16:9", label: "16:9", value: 16 / 9 },
    { id: "3:4", label: "3:4", value: 3 / 4 }
  ];

  function Editor(canvas) {
    this.canvas = canvas;
    this.ctx = canvas.getContext("2d");
    this.img = null;
    this.rotate = 0;
    this.flipH = false;
    this.preset = "none";
    this.brightness = 1;
    this.contrast = 1;
    this.saturate = 1;
    this.smooth = 0;
    this.whiten = 0;
    this.rosy = 0;
    this.ratio = 0;
    this.zoom = 1;
    this.offsetX = 0;
    this.offsetY = 0;
    this.overlays = [];
  }

  Editor.prototype.ready = function () { return !!this.img; };

  Editor.prototype.load = function (image) {
    this.img = image;
    this.rotate = 0; this.flipH = false;
    this.brightness = 1; this.contrast = 1; this.saturate = 1;
    this.smooth = 0; this.whiten = 0; this.rosy = 0;
    this.zoom = 1; this.offsetX = 0; this.offsetY = 0;
    this.ratio = 0; this.preset = "none";
    this.overlays = [];
    return this.render();
  };

  Editor.prototype.setRatio = function (r) {
    this.ratio = r;
    this.zoom = 1; this.offsetX = 0; this.offsetY = 0;
    this.render();
  };

  Editor.prototype.filterString = function () {
    var base = (PRESETS.filter(function (p) { return p.id === this.preset; }, this)[0] || PRESETS[0]).filter;
    var parts = [];
    if (base) parts.push(base);
    var b = this.brightness + this.whiten * 0.16;
    if (b !== 1) parts.push("brightness(" + b.toFixed(3) + ")");
    if (this.contrast !== 1) parts.push("contrast(" + this.contrast + ")");
    if (this.saturate !== 1) parts.push("saturate(" + this.saturate + ")");
    if (this.whiten > 0) parts.push("saturate(" + (1 - this.whiten * 0.08).toFixed(3) + ")");
    return parts.join(" ") || "none";
  };

  Editor.prototype.rotatedSize = function () {
    var w = this.img.naturalWidth || this.img.width;
    var h = this.img.naturalHeight || this.img.height;
    return (this.rotate % 180 === 0) ? { w: w, h: h } : { w: h, h: w };
  };

  Editor.prototype.render = function (exportScale) {
    if (!this.img) return;
    var c = this.canvas;
    var rot = this.rotatedSize();
    var aspect = this.ratio || (rot.w / rot.h);

    var W, H;
    if (exportScale) {
      var base = 1600;
      if (aspect >= 1) { W = base; H = Math.round(base / aspect); }
      else { H = base; W = Math.round(base * aspect); }
    } else {
      W = c.clientWidth || 320;
      H = Math.round(W / aspect);
      if (H > (c.clientHeight || 9999)) { H = c.clientHeight; W = Math.round(H * aspect); }
    }
    if (c.width !== W || c.height !== H) { c.width = W; c.height = H; }

    var ctx = this.ctx;
    ctx.save();
    ctx.clearRect(0, 0, W, H);
    ctx.fillStyle = "#0d1626";
    ctx.fillRect(0, 0, W, H);

    this._drawBase(ctx, W, H, false);

    if (this.smooth > 0) {
      ctx.save();
      ctx.globalAlpha = this.smooth * 0.55;
      var f = this.filterString();
      ctx.filter = (f === "none" ? "" : f + " ") + "blur(" + (this.smooth * 3 + 1).toFixed(1) + "px)";
      this._drawBase(ctx, W, H, true);
      ctx.restore();
    }

    if (this.rosy > 0) {
      ctx.save();
      ctx.globalCompositeOperation = "soft-light";
      ctx.fillStyle = "rgba(255,120,110," + (this.rosy * 0.35).toFixed(3) + ")";
      ctx.fillRect(0, 0, W, H);
      ctx.restore();
    }

    this._drawOverlays(ctx, W, H);
    ctx.restore();
  };

  Editor.prototype._drawBase = function (ctx, W, H, keepFilter) {
    var rot = this.rotatedSize();
    ctx.save();
    if (!keepFilter) ctx.filter = this.filterString();

    var iw = this.img.naturalWidth || this.img.width;
    var ih = this.img.naturalHeight || this.img.height;

    var scale = Math.max(W / rot.w, H / rot.h) * this.zoom;
    var dw = rot.w * scale, dh = rot.h * scale;
    var dx = (W - dw) / 2 + this.offsetX * W;
    var dy = (H - dh) / 2 + this.offsetY * H;

    ctx.translate(W / 2, H / 2);
    ctx.scale(this.flipH ? -1 : 1, 1);
    ctx.translate(-W / 2, -H / 2);
    ctx.translate(dx + dw / 2, dy + dh / 2);
    ctx.rotate(this.rotate * Math.PI / 180);
    ctx.drawImage(this.img, -iw * scale / 2, -ih * scale / 2, iw * scale, ih * scale);
    ctx.restore();
  };

  Editor.prototype._drawOverlays = function (ctx, W, H) {
    this.overlays.forEach(function (o) {
      if (o.type === "sticker" || o.type === "text") {
        var size = (o.size || 0.12) * Math.min(W, H);
        ctx.save();
        ctx.font = (o.type === "sticker" ? "" : "700 ") + size + "px -apple-system,PingFang SC,sans-serif";
        ctx.textAlign = "center";
        ctx.textBaseline = "middle";
        if (o.type === "text") {
          ctx.fillStyle = o.color || "#ffffff";
          ctx.shadowColor = "rgba(0,0,0,.35)";
          ctx.shadowBlur = size * 0.12;
        }
        ctx.fillText(o.text, o.x * W, o.y * H);
        ctx.restore();
      } else if (o.type === "stroke") {
        ctx.save();
        ctx.strokeStyle = o.color || "#ff3b30";
        ctx.lineWidth = (o.width || 0.012) * Math.min(W, H);
        ctx.lineCap = "round";
        ctx.lineJoin = "round";
        ctx.beginPath();
        o.points.forEach(function (p, i) {
          var x = p.x * W, y = p.y * H;
          i ? ctx.lineTo(x, y) : ctx.moveTo(x, y);
        });
        ctx.stroke();
        ctx.restore();
      }
    });
  };

  Editor.prototype.hit = function (nx, ny, W, H) {
    for (var i = this.overlays.length - 1; i >= 0; i--) {
      var o = this.overlays[i];
      if (o.type !== "sticker" && o.type !== "text") continue;
      var r = (o.size || 0.12) * 0.6;
      if (Math.abs(nx - o.x) < r && Math.abs(ny - o.y) < r) return o;
    }
    return null;
  };

  Editor.prototype.addSticker = function (emoji) {
    this.overlays.push({ type: "sticker", text: emoji, x: 0.5, y: 0.5, size: 0.16 });
    this.render();
  };

  Editor.prototype.addText = function (text, color) {
    this.overlays.push({ type: "text", text: text, color: color || "#ffffff", x: 0.5, y: 0.72, size: 0.08 });
    this.render();
  };

  Editor.prototype.startStroke = function (p, color, width) {
    var s = { type: "stroke", points: [p], color: color, width: width || 0.012 };
    this.overlays.push(s);
    return s;
  };

  Editor.prototype.addPoint = function (stroke, p) { stroke.points.push(p); };

  Editor.prototype.undo = function () { this.overlays.pop(); this.render(); };

  Editor.prototype.toBlob = function (type, quality) {
    var off = document.createElement("canvas");
    var backupCanvas = this.canvas, backupCtx = this.ctx;
    this.canvas = off; this.ctx = off.getContext("2d");
    this.render(true);
    var self = this;
    return new Promise(function (resolve) {
      off.toBlob(function (blob) {
        self.canvas = backupCanvas;
        self.ctx = backupCtx;
        resolve(blob);
      }, type || "image/jpeg", quality || 0.9);
    });
  };

  root.PhotoEditor = Editor;
  root.EDITOR_PRESETS = PRESETS;
  root.EDITOR_RATIOS = RATIOS;
})(window);
