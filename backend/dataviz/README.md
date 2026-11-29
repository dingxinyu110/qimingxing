# 数据可视化（Excel / CSV / Word → 图表）

上传一份表格，自动判断哪列是维度、哪列是指标，直接出图。不需要写代码、不需要选图表库。

## 1. 跑起来

```bash
cd dataviz
pip install -r requirements.txt
python3 app.py            # http://127.0.0.1:8200
```

打开页面，把 `samples/示例-月度销售.csv` 拖进去就能看到效果。

## 2. 它做了什么

| 环节 | 说明 |
|---|---|
| 解析 | `.xlsx`（多工作表）、`.csv`（自动识别 UTF-8 / GBK）、`.docx`（自动抓取里面的表格） |
| 类型推断 | 每列自动判定为「数值 / 日期 / 分类」，日期列会自动按时间排序出折线 |
| 自动推荐 | 有日期列 → 折线看趋势；分类多 → 条形；只有分类 → 饼图；并自动挑主指标（销售额 / 合计 / 人数……） |
| 聚合 | 求和 / 平均 / 计数 / 最大 / 最小，按维度分组 |
| 清洗 | 自动剔除表格末尾的「合计 / 总计」行（否则会把图压扁），并在图下注明剔除了几行 |
| 图表 | 柱状 / 条形 / 折线 / 面积 / 饼 / 环形 / 散点，七种覆盖绝大多数汇报场景 |
| 洞察 | 自动生成「谁最高、占多少、差多少、变化多少」三到四句话 |
| 导出 | 一键导出 PNG（2 倍图）和聚合后的 CSV |
| 页面风格 | 统一使用大学学习工作台的标准配色与字号 |

## 3. 一个细节：为什么"合计行"要自动剔除

真实 Excel 几乎都有最后一行合计。如果直接画进去，"合计"会变成最高的那根柱子，整个图的对比全部失真。
所以默认剔除"合计/总计/小计/总和/Total"这类行，并在图下写明"已自动排除 1 行合计/总计"——**处理了，但没瞒着你**。

## 4. 接口

`POST /api/dataviz/upload`（multipart）

```
file=@销售数据.xlsx
```

返回：

```json
{
  "dataset": {
    "id": "b153ecdf...",
    "filename": "销售数据.xlsx",
    "kind": "excel",
    "sheets": [{
      "name": "Sheet1",
      "columns": [{"name": "月份", "type": "date", "unique": 6}],
      "row_count": 36,
      "preview": [["2025-01", "华东", 128000]],
      "numeric_columns": ["销售额"],
      "category_columns": ["地区"]
    }]
  },
  "suggest": {"dim": "月份", "metrics": ["销售额"], "chart_type": "line", "agg": "sum"},
  "default_sheet": "Sheet1"
}
```

`POST /api/dataviz/chart`

```json
{ "id": "...", "sheet": "Sheet1", "dim": "月份", "metrics": ["销售额"],
  "agg": "sum", "chart_type": "line", "top_n": 12 }
```

返回 `categories` + `series` + `insights`，前端直接喂给 ECharts；也可以拿去画别的库。

散点图把 `chart_type` 设为 `scatter`，`metrics` 传两个数值列（X、Y），会额外返回 `correlation`。

## 5. 并进主项目

- 后端：`ingest.py`（解析）+ `analyze.py`（聚合/推荐）都是纯函数，直接拷进 `server/app/`，加一个上传路由即可；
- 前端：`static/index.html` 里的 `buildOption()` 就是 ECharts 配置，搬进 Vue 组件只要换掉 `document.querySelector`；
- **ECharts 已经本地化**（`static/vendor/echarts.min.js`，1MB），不依赖 CDN，断网现场也能出图。

## 6. 现场演示建议

1. 用你们**自己的调查数据**演示最有说服力：问卷导出 Excel → 拖进去 → 选"专业/年级"做维度 → 一张分布图。
2. 讲"自动"这两个字：不说"我选了柱状图"，说"它自己判断这是时间序列，所以给了折线"。
3. 备一份 Word 里的表格（比如会议纪要里的数据表），演示"Word 也能直接出图"，这是别人的 demo 没有的。
4. 提前把 Excel 里的合并单元格拆掉——合并表头会导致列名变成"Unnamed"，影响识别（程序会兜底，但不好看）。

## 7. 已知限制

- 只解析 `.docx` 里的**表格**，纯文字段落不参与可视化（没有数据结构）；
- PDF 暂不支持（表格抽取需要额外依赖）；
- 单文件 ≤ 20MB、单表 ≤ 5 万行；
- 合并单元格表头只取第一行。

## 8. 待做

- [ ] 多图看板：同一份数据一次出 4 张图
- [ ] 透视表式拖拽（维度 × 指标 × 过滤）
- [ ] AI 解读：把 `insights` 交给大模型写成一段结论
- [ ] PDF / 图片表格识别（走多模态模型）
