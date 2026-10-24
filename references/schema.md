# course.json

最小输入：

```json
{"title":"课程标题","subtitle":"副标题","instructor":"一宏老师","slides":[
 {"type":"cover","title":"课程标题","notes":"开场说明"},
 {"type":"points","title":"一个任务","items":["要点一","要点二"]},
 {"type":"closing","title":"谢谢","subtitle":"带走一个行动"}
]}
```

署名省略时默认“一宏老师”，封面封底正文均渲染此字段。至少两页，首`cover`、尾`closing`。页数不限，章节导航从`chapter`页自动产生，无章节时仍有总览/搜索/翻页。每页`title`必填，可选`notes`字符串。文本不会当HTML解析，换行用`\n`。

可选`description`为网页描述；可选`theme`的`ink`、`paper`、`accent`、`muted`、`line`、`teal`为`#RRGGBB`颜色。

| type | 字段 | 用途 |
|---|---|---|
| cover | title, subtitle?, image?, imageCaption?, eyebrow? | 封面，无图片时文字版，正文署名 |
| closing | title, subtitle?, eyebrow? | 封底，正文署名、回顾 |
| chapter | title, subtitle?, eyebrow? | 章节转场、自动编号 |
| agenda | items? | 省略列全部章节；自定义`[{label,page,description?}]`，page从1开始 |
| points | items | 字符串数组或`[{label,detail?}]` |
| checklist | items | 同上，可勾选、重置、看进度 |
| flow | steps | `[{label,detail}]`，至少一项 |
| tabs | sections | `[{label,text,url?}]`，至少一项，url仅HTTPS外链 |
| prompt | sections | 同上，增加单节/全文复制下载 |
| script | text或paragraphs | 完整文字；paragraphs优先，text按空行分段 |
| compare | before, after, explanation? | 前后对比，点击揭晓 |
| quiz | question?, options, answer, explanation | options字符串数组，answer为从0开始的正确索引 |
| chart | rows, metricLabel?, definition, simulated? | 可编辑比例，simulated默认true |
| image | image, caption?, text?, zoom? | 案例/图片缩放，zoom=true显示缩放按钮 |

不要留下空items占位；缺少内容应换页型或删页。

图表最多6行。`rows`形如`[{"label":"A","numerator":20,"denominator":100},{"label":"B","numerator":35,"denominator":100}]`。分母>0，分子≥0；按分子/分母计算百分比，不声称因果或显著性。`definition`写清含义、单位/观察条件。真实业务定义不同则调整模板，不强套比例。

## 媒体与构建

可设顶层`media`映射，例如`{"media":{"case":"images/case.jpg"}}`，页中`"image":"@case"`。也可直接用相对/绝对本地路径或data:image URL。相对路径基于JSON目录解析。构建器内嵌本地图片，不下载远程媒体；外链用url字段。

```text
python scripts/build_course.py course.json --check
python scripts/build_course.py course.json --out output
python scripts/build_course.py course.json --out output --template-dir ./custom-template
```

模板保留`/*__CSS__*/`、`/*__DATA__*/`和`/*__JS__*/`三个标记及导航控件ID。增加页型时同步数据校验、渲染和交互，并实测。

`--check`只检查数据约束与媒体，不写交付文件。构建输出的规范化course.json使用Data URL代替本地路径，便于换电脑再次构建；HTML不带原机器路径。
