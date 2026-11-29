/* YOLOv8 浏览器推理（ONNX Runtime Web）
 * 预处理 letterbox → 推理 → 置信度过滤 → NMS → 映射回原图坐标
 */
(function (root) {
  "use strict";

  var COCO_ZH = [
    "人", "自行车", "汽车", "摩托车", "飞机", "公交车", "火车", "卡车", "船", "红绿灯",
    "消防栓", "停车标志", "停车计时器", "长椅", "鸟", "猫", "狗", "马", "羊", "牛",
    "大象", "熊", "斑马", "长颈鹿", "背包", "雨伞", "手提包", "领带", "行李箱", "飞盘",
    "滑雪板", "单板滑雪", "球", "风筝", "棒球棒", "棒球手套", "滑板", "冲浪板", "网球拍", "瓶子",
    "酒杯", "杯子", "叉子", "刀", "勺子", "碗", "香蕉", "苹果", "三明治", "橙子",
    "西兰花", "胡萝卜", "热狗", "披萨", "甜甜圈", "蛋糕", "椅子", "沙发", "盆栽", "床",
    "餐桌", "马桶", "电视", "笔记本电脑", "鼠标", "遥控器", "键盘", "手机", "微波炉", "烤箱",
    "烤面包机", "水槽", "冰箱", "书", "时钟", "花瓶", "剪刀", "泰迪熊", "吹风机", "牙刷"
  ];

  function iou(a, b) {
    var x1 = Math.max(a[0], b[0]), y1 = Math.max(a[1], b[1]);
    var x2 = Math.min(a[0] + a[2], b[0] + b[2]), y2 = Math.min(a[1] + a[3], b[1] + b[3]);
    var w = Math.max(0, x2 - x1), h = Math.max(0, y2 - y1);
    var inter = w * h;
    var uni = a[2] * a[3] + b[2] * b[3] - inter;
    return uni > 0 ? inter / uni : 0;
  }

  function nms(boxes, iouThr) {
    boxes.sort(function (a, b) { return b.score - a.score; });
    var out = [];
    boxes.forEach(function (b) {
      if (!out.some(function (o) { return iou(o.box, b.box) > iouThr; })) out.push(b);
    });
    return out;
  }


  /* 从 [1, 84, N] 的输出里解码检测框（单独抽出来是为了能单测） */
  function decodeOutput(data, dims, opt) {
    var n = dims[dims.length - 1];             // 8400
    var attrs = dims[dims.length - 2];         // 84
    var padX = opt.padX || 0, padY = opt.padY || 0, r = opt.ratio || 1;
    var conf = opt.conf == null ? 0.35 : opt.conf;
    var boxes = [];

    for (var j = 0; j < n; j++) {
      var best = 0, bestCls = -1;
      for (var c = 4; c < attrs; c++) {
        var v = data[c * n + j];
        if (v > best) { best = v; bestCls = c - 4; }
      }
      if (best < conf) continue;

      var cx = data[j], cy = data[n + j], w = data[2 * n + j], h = data[3 * n + j];
      boxes.push({
        box: [(cx - w / 2 - padX) / r, (cy - h / 2 - padY) / r, w / r, h / r],
        score: best, cls: bestCls,
        label: COCO_ZH[bestCls] || ("类别" + bestCls)
      });
    }
    return nms(boxes, opt.iou == null ? 0.45 : opt.iou).slice(0, 30);
  }

  function Detector(opts) {
    opts = opts || {};
    this.size = opts.size || 640;
    this.conf = opts.conf || 0.35;
    this.nmsIoU = opts.nmsIoU || 0.45;
    this.session = null;
    this.canvas = document.createElement("canvas");
    this.canvas.width = this.size;
    this.canvas.height = this.size;
    this.ctx = this.canvas.getContext("2d", { willReadFrequently: true });
    this.inputName = "images";
  }

  Detector.prototype.load = function (url, onProgress) {
    var self = this;
    if (!root.ort) return Promise.reject(new Error("onnxruntime 未加载"));
    root.ort.env.wasm.wasmPaths = new URL("vendor/", document.baseURI).href;
    root.ort.env.wasm.numThreads = 1;   // 不开多线程，避免 http 下没有 SharedArrayBuffer 报错
    root.ort.env.logLevel = "error";
    var opts = { executionProviders: ["wasm"], graphOptimizationLevel: "all" };

    return root.ort.InferenceSession.create(url, opts).then(function (session) {
      self.session = session;
      self.inputName = session.inputNames ? session.inputNames[0] : "images";
      if (onProgress) onProgress(1);
      return session;
    });
  };

  Detector.prototype.ready = function () { return !!this.session; };

  Detector.prototype.detect = function (source) {
    var self = this;
    if (!this.session) return Promise.reject(new Error("模型还没加载"));

    var sw = source.videoWidth || source.naturalWidth || source.width;
    var sh = source.videoHeight || source.naturalHeight || source.height;
    if (!sw || !sh) return Promise.resolve([]);

    var r = Math.min(this.size / sw, this.size / sh);
    var nw = Math.round(sw * r), nh = Math.round(sh * r);
    var padX = Math.round((this.size - nw) / 2), padY = Math.round((this.size - nh) / 2);

    var ctx = this.ctx;
    ctx.fillStyle = "#727272";
    ctx.fillRect(0, 0, this.size, this.size);
    ctx.drawImage(source, padX, padY, nw, nh);

    var img = ctx.getImageData(0, 0, this.size, this.size).data;
    var area = this.size * this.size;
    var input = new Float32Array(3 * area);
    for (var i = 0, p = 0; i < area; i++, p += 4) {
      input[i] = img[p] / 255;
      input[area + i] = img[p + 1] / 255;
      input[2 * area + i] = img[p + 2] / 255;
    }

    var tensor = new root.ort.Tensor("float32", input, [1, 3, this.size, this.size]);
    var feeds = {};
    feeds[this.inputName] = tensor;

    var t0 = performance.now();
    return this.session.run(feeds).then(function (res) {
      var key = Object.keys(res)[0];
      var out = res[key];
      var kept = decodeOutput(out.data, out.dims, {
        padX: padX, padY: padY, ratio: r, conf: self.conf, iou: self.nmsIoU
      });
      return { detections: kept, ms: Math.round(performance.now() - t0) };
    });
  };

  root.YoloDetector = Detector;
  root.__yolo = { decodeOutput: decodeOutput, nms: nms, iou: iou };
  root.COCO_ZH = COCO_ZH;
})(window);
