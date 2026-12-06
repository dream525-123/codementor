// 码鉴 · 数智马拉松参赛 PPT(10 页,叙事版:一个真实故事讲到底)
const pptxgen = require("pptxgenjs");
const path = require("path");

const p = new pptxgen();
p.layout = "LAYOUT_WIDE";
p.author = "码鉴 CodeMentor";
p.title = "码鉴 · 编程作业智能评审平台";

const W = 13.33, M = 0.5;
const DARK = "0F1729", PRIMARY = "2B5CFF", ACCENT = "7A3BFF";
const TEXT = "1A2437", MUTED = "64748B", TINT = "EEF2FF", LIGHT = "F5F7FF";
const RED = "C2410C", REDBG = "FEF1F1", GREEN = "15803D", GREENBG = "EEFAF3";
const F = "微软雅黑";
const IMG = path.join(__dirname, "img") + "/";

const shadow = () => ({ type: "outer", color: "0F1729", blur: 7, offset: 2, angle: 45, opacity: 0.14 });
const bu = () => ({ code: "25B8", indent: 12 });

function pageTitle(s, t) {
  s.addText(t, { x: M, y: 0.42, w: W - 2 * M, h: 0.75, fontSize: 30, bold: true,
    color: TEXT, fontFace: F, margin: 0 });
}
function pageNum(s, n) {
  s.addText(String(n).padStart(2, "0"), { x: W - 1.1, y: 7.02, w: 0.6, h: 0.35,
    fontSize: 12, color: MUTED, fontFace: F, align: "right", margin: 0 });
}
function img16x9(s, file, x, y, h, caption) {
  const w = h * (16 / 9);
  s.addShape(p.shapes.ROUNDED_RECTANGLE, { x: x - 0.06, y: y - 0.06, w: w + 0.12, h: h + 0.12,
    fill: { color: "FFFFFF" }, line: { color: "D8DFEA", width: 1 }, rectRadius: 0.06, shadow: shadow() });
  s.addImage({ path: IMG + file, x, y, w, h, sizing: { type: "cover", w, h } });
  if (caption) s.addText(caption, { x, y: y + h + 0.08, w, h: 0.32, fontSize: 11,
    color: MUTED, fontFace: F, margin: 0 });
  return w;
}

// ---------- S1 封面 ----------
let s = p.addSlide();
s.background = { color: DARK };
s.addText("码鉴 CodeMentor", { x: 0.75, y: 1.55, w: 6.0, h: 1.0, fontSize: 52, bold: true,
  color: "FFFFFF", fontFace: F, margin: 0 });
s.addText("编程作业智能评审平台", { x: 0.78, y: 2.62, w: 6.0, h: 0.55, fontSize: 23,
  color: "A78BFA", fontFace: F, margin: 0 });
s.addText("学生把代码交给 AI,AI 说「这段代码是对的」——但测试点挂了。\n码鉴让 AI 的每一句判断,都落在机器证据上。",
  { x: 0.78, y: 3.55, w: 5.9, h: 1.15, fontSize: 15.5, bold: true, color: "E2E8F0", fontFace: F, margin: 0 });
s.addText("武汉大学数智马拉松参赛作品 · 2026.11", { x: 0.78, y: 5.85, w: 5.6, h: 0.4,
  fontSize: 13, color: "94A3B8", fontFace: F, margin: 0 });
s.addText("参赛人:陶思琦 · 计算机学院", { x: 0.78, y: 6.35, w: 5.6, h: 0.4,
  fontSize: 13, color: "94A3B8", fontFace: F, margin: 0 });
s.addShape(p.shapes.ROUNDED_RECTANGLE, { x: 6.72, y: 1.55, w: 6.1, h: 3.62,
  fill: { color: "1E293B" }, line: { color: "334155", width: 1 }, rectRadius: 0.08 });
s.addImage({ path: IMG + "report-top.png", x: 6.9, y: 1.73, w: 5.74, h: 3.23,
  sizing: { type: "cover", w: 5.74, h: 3.23 } });
s.addText("真实评审报告:真机执行 2/2 用例通过,总分由平台按量规重算",
  { x: 6.9, y: 5.28, w: 5.74, h: 0.35, fontSize: 11, color: "94A3B8", fontFace: F, margin: 0 });

// ---------- S2 一个真实场景 ----------
s = p.addSlide();
s.background = { color: "FFFFFF" };
pageTitle(s, "一个真实场景:AI 说「对的」,测试点挂了");
s.addShape(p.shapes.ROUNDED_RECTANGLE, { x: M, y: 1.5, w: 6.0, h: 4.55,
  fill: { color: LIGHT }, rectRadius: 0.1, shadow: shadow() });
s.addText([
  { text: "学生提交了一段成绩统计程序,逻辑看起来无懈可击,AI 助教看完也点头。", options: { breakLine: true } },
  { text: "", options: { breakLine: true } },
  { text: "但平台把教师预置的测试用例真实跑了一遍——", options: { breakLine: true } },
  { text: "边界用例挂了:当班级只有一个成绩时,程序直接崩溃。", options: { bold: true, color: RED, breakLine: true } },
  { text: "", options: { breakLine: true } },
  { text: "如果评审只靠「看代码猜」,这类错误就会溜进成绩单。", options: { breakLine: true } },
  { text: "评审该有的样子,不是「猜」,而是「跑给你看」——这就是码鉴的全部出发点。", options: { bold: true } },
], { x: 0.85, y: 1.8, w: 5.35, h: 3.9, fontSize: 15.5, color: TEXT, fontFace: F,
  paraSpaceAfter: 8, margin: 0 });
img16x9(s, "testcard.png", 6.95, 1.5, 3.35, "码鉴真实运行记录:期望输出 vs 实际输出,逐用例对照");
s.addText("本页画面来自平台真实运行记录(非演示数据)。",
  { x: M, y: 6.45, w: W - 2 * M, h: 0.4, fontSize: 11.5, color: MUTED, fontFace: F, margin: 0 });
pageNum(s, 2);

// ---------- S3 流水线 ----------
s = p.addSlide();
s.background = { color: "FFFFFF" };
pageTitle(s, "码鉴评审流水线:全程产物落库可查");
const steps = [
  ["语言识别", "6 种语言自动判断"],
  ["静态分析", "13 类规则 · 行号定位"],
  ["真机沙箱执行", "教师预置用例 · 5 秒限时"],
  ["Prompt 组装", "代码 + 静态 + 执行证据"],
  ["LLM 结构化评审", "5 维评分 + 逐行批注"],
  ["平台重算落库", "总分按量规权重重算"],
];
const bw = 3.7, bh = 1.3, gap = 0.55, x0 = M, rowY = [2.0, 4.15];
steps.forEach((st, i) => {
  const row = Math.floor(i / 3), col = i % 3;
  const x = x0 + col * (bw + gap);
  s.addShape(p.shapes.ROUNDED_RECTANGLE, { x, y: rowY[row], w: bw, h: bh,
    fill: { color: TINT }, rectRadius: 0.09 });
  s.addText(String(i + 1).padStart(2, "0"), { x: x + 0.18, y: rowY[row] + 0.12, w: 0.8, h: 0.5,
    fontSize: 22, bold: true, color: ACCENT, fontFace: F, margin: 0 });
  s.addText(st[0], { x: x + 0.95, y: rowY[row] + 0.14, w: bw - 1.1, h: 0.45,
    fontSize: 16, bold: true, color: TEXT, fontFace: F, margin: 0 });
  s.addText(st[1], { x: x + 0.95, y: rowY[row] + 0.62, w: bw - 1.1, h: 0.5,
    fontSize: 11.5, color: MUTED, fontFace: F, margin: 0 });
  if (col < 2) s.addShape(p.shapes.LINE, { x: x + bw + 0.08, y: rowY[row] + bh / 2,
    w: gap - 0.16, h: 0, line: { color: PRIMARY, width: 2.2, endArrowType: "triangle" } });
});
s.addShape(p.shapes.LINE, { x: x0 + 2 * (bw + gap) + bw / 2, y: rowY[0] + bh + 0.12,
  w: 0, h: rowY[1] - rowY[0] - bh - 0.24, line: { color: PRIMARY, width: 2.2, endArrowType: "triangle" } });
s.addText("第三步是关键差异:代码在隔离沙箱里真实运行,执行结果作为正确性的客观依据。",
  { x: M, y: 5.85, w: W - 2 * M, h: 0.45, fontSize: 15, bold: true, color: TEXT, fontFace: F, margin: 0 });
s.addText("出报告耗时:离线演示模式端到端 <0.2 秒;真实模型口径实测约 25 秒(第 8 页调用台账留痕)。",
  { x: M, y: 6.4, w: W - 2 * M, h: 0.4, fontSize: 12, color: MUTED, fontFace: F, margin: 0 });
pageNum(s, 3);

// ---------- S4 核心创新 ----------
s = p.addSlide();
s.background = { color: "FFFFFF" };
pageTitle(s, "核心创新:证据锚定式评审(Evidence-Anchored Review)");
s.addText([
  { text: "EAR = 静态规则锚点 + 真机执行锚点 + 结构化 Prompt 约束 + 平台侧重算。", options: { breakLine: true } },
  { text: "模型只负责自然语言表达;证据负责正确性;总分由平台按量规重算,不采信模型自报。", options: {} },
], { x: M, y: 1.32, w: 7.5, h: 0.95, fontSize: 14.5, color: TEXT, fontFace: F, margin: 0 });
const tbl = [
  [{ text: "评审方式", options: { bold: true, color: "FFFFFF", fill: { color: PRIMARY } } },
   { text: "正确性依据", options: { bold: true, color: "FFFFFF", fill: { color: PRIMARY } } },
   { text: "输出与沉淀", options: { bold: true, color: "FFFFFF", fill: { color: PRIMARY } } }],
  ["LLM + 静态规则(无执行证据)", "看代码「猜」,存在幻觉", "自然语言,一次性,无沉淀"],
  ["传统 OJ 判题", "只判通过 / 失败", "无解释,无学习建议"],
  [{ text: "EAR(码鉴)", options: { bold: true, color: PRIMARY } },
   { text: "真机执行结果为准", options: { bold: true, color: PRIMARY } },
   { text: "行号 + 原因 + 建议 + 量规,全程落库", options: { bold: true, color: PRIMARY } }],
];
s.addTable(tbl, { x: M, y: 2.5, w: 7.5, colW: [2.6, 2.3, 2.6], rowH: 0.62,
  fontSize: 12.5, fontFace: F, color: TEXT, border: { pt: 1, color: "D8DFEA" },
  valign: "middle", margin: 0.06, fill: { color: "FFFFFF" } });
img16x9(s, "report-top.png", 8.35, 1.55, 2.62, "报告头部:真机验证徽标 + 作业关联 + 量规声明");
s.addText("Prompt 同时注入通过与失败用例,并明确要求模型「不得凭猜测推翻执行结论」;",
  { x: M, y: 5.85, w: W - 2 * M, h: 0.45, fontSize: 14.5, bold: true, color: TEXT, fontFace: F, margin: 0 });
s.addText("无测试用例时报告自动标注「预估分,未经真机验证」——不把 AI 判断冒充执行结论。",
  { x: M, y: 6.35, w: W - 2 * M, h: 0.4, fontSize: 12, color: MUTED, fontFace: F, margin: 0 });
pageNum(s, 4);

// ---------- S5 教师作业库 ----------
s = p.addSlide();
s.background = { color: "FFFFFF" };
pageTitle(s, "教师作业库:真机测试的公信力闭环");
const flow = [
  ["教师建作业并预置测试用例", "题目要求作为评审上下文一并注入"],
  ["学生针对作业提交", "提交人 + 作业关联,查重与统计口径一致"],
  ["平台强制运行预置用例", "学生不可修改用例;逐用例限时 5 秒"],
  ["失败用例直接压低正确性分", "执行结果同时注入 Prompt 作为评审基准"],
];
flow.forEach((f, i) => {
  const y = 1.42 + i * 0.92;
  s.addShape(p.shapes.OVAL, { x: M, y: y + 0.05, w: 0.52, h: 0.52, fill: { color: PRIMARY } });
  s.addText(String(i + 1), { x: M, y: y + 0.05, w: 0.52, h: 0.52, fontSize: 18, bold: true,
    color: "FFFFFF", fontFace: F, align: "center", valign: "middle", margin: 0 });
  s.addText(f[0], { x: 1.25, y: y, w: 5.3, h: 0.4, fontSize: 15.5, bold: true, color: TEXT, fontFace: F, margin: 0 });
  s.addText(f[1], { x: 1.25, y: y + 0.4, w: 5.3, h: 0.38, fontSize: 11.5, color: MUTED, fontFace: F, margin: 0 });
  if (i < 3) s.addShape(p.shapes.LINE, { x: M + 0.26, y: y + 0.6, w: 0, h: 0.36,
    line: { color: PRIMARY, width: 1.6, endArrowType: "triangle" } });
});
s.addShape(p.shapes.ROUNDED_RECTANGLE, { x: M, y: 5.35, w: 6.1, h: 1.0,
  fill: { color: REDBG }, rectRadius: 0.08 });
s.addText([
  { text: "攻击性实测:", options: { bold: true, color: RED } },
  { text: "学生提交时自带伪造用例,后端直接忽略,仅执行教师预置用例。", options: { color: TEXT } },
], { x: 0.75, y: 5.5, w: 5.7, h: 0.7, fontSize: 12.5, fontFace: F, margin: 0 });
img16x9(s, "assignments.png", 6.95, 1.42, 2.85, "作业管理:创建作业 / 预置用例 / 收提交");
pageNum(s, 5);

// ---------- S6 运行效果(能力以一句话带过) ----------
s = p.addSlide();
s.background = { color: "FFFFFF" };
pageTitle(s, "运行效果:核心画面一览");
img16x9(s, "testcard.png", M, 1.5, 4.1, "真机测试卡:输入 / 期望 / 实际输出逐用例对照");
img16x9(s, "similarity.png", 8.35, 1.5, 2.62, "跨提交查重:同代码第二人提交,秒出命中");
const stats = [["2/2", "真机用例通过"], ["100%", "查重命中率"], ["13 类", "静态规则快扫"], ["~25s", "真实模型评审(离线 <0.2s)"]];
stats.forEach((st, i) => {
  const x = 8.35 + (i % 2) * 2.45, y = 4.75 + Math.floor(i / 2) * 1.15;
  s.addText(st[0], { x, y, w: 2.3, h: 0.55, fontSize: 26, bold: true,
    color: i === 0 ? GREEN : PRIMARY, fontFace: F, margin: 0 });
  s.addText(st[1], { x, y: y + 0.52, w: 2.3, h: 0.35, fontSize: 11.5, color: MUTED, fontFace: F, margin: 0 });
});
s.addText("配套数据闭环(均为评审主线的支撑):跨提交查重 · 班级看板 · 成长档案 · 双评分歧检测 · 带我修 · 评分量规外显",
  { x: M, y: 6.0, w: W - 2 * M, h: 0.4, fontSize: 13, color: MUTED, fontFace: F, margin: 0 });
s.addText("现场演示:离线演示模式秒出报告;真实模型口径约 25 秒(调用台账见第 8 页)。",
  { x: M, y: 6.5, w: W - 2 * M, h: 0.4, fontSize: 14, bold: true, color: TEXT, fontFace: F, margin: 0 });
pageNum(s, 6);

// ---------- S7 评测证据:产品链路对照实验 ----------
s = p.addSlide();
s.background = { color: "FFFFFF" };
pageTitle(s, "评测证据:真实模型对照实验,检出率 84.2% vs 66.7%");
s.addText([
  { text: "数据集:PyMETA(HuggingFace: CircleCat/pymeta,CC BY-NC 4.0)—— 48,646 份真实中国学生 Python 提交,官方 OJ 执行标签为真值。", options: { breakLine: true } },
  { text: "方法:分层抽样 114 份,两组均走真实 /api/review + deepseek-flash 真实模型评审;唯一差异 = 是否注入真机执行证据(测试用例由数据集参考答案生成)。", options: { color: MUTED } },
], { x: M, y: 1.28, w: W - 2 * M, h: 1.0, fontSize: 13, color: TEXT, fontFace: F, margin: 0 });
s.addShape(p.shapes.ROUNDED_RECTANGLE, { x: M, y: 2.42, w: 6.0, h: 1.62,
  fill: { color: GREENBG }, rectRadius: 0.1, shadow: shadow() });
s.addText("84.2%", { x: 0.82, y: 2.52, w: 2.6, h: 0.85, fontSize: 44, bold: true, color: GREEN, fontFace: F, margin: 0 });
s.addText("证据锚定组检出率(96/114)", { x: 3.35, y: 2.58, w: 2.95, h: 0.45,
  fontSize: 13, bold: true, color: TEXT, fontFace: F, margin: 0 });
s.addText("真机执行证据注入 + 沙箱差分", { x: 3.35, y: 3.08, w: 2.95, h: 0.8,
  fontSize: 12, color: MUTED, fontFace: F, margin: 0 });
s.addShape(p.shapes.ROUNDED_RECTANGLE, { x: 6.85, y: 2.42, w: 6.0, h: 1.62,
  fill: { color: REDBG }, rectRadius: 0.1, shadow: shadow() });
s.addText("66.7%", { x: 7.17, y: 2.52, w: 2.6, h: 0.85, fontSize: 44, bold: true, color: "E5484D", fontFace: F, margin: 0 });
s.addText("无执行证据组检出率(76/114)", { x: 9.7, y: 2.58, w: 2.95, h: 0.45,
  fontSize: 13, bold: true, color: TEXT, fontFace: F, margin: 0 });
s.addText("同一评审管线,仅去掉执行结果", { x: 9.7, y: 3.08, w: 2.95, h: 0.8,
  fontSize: 12, color: MUTED, fontFace: F, margin: 0 });
s.addText("+17.5 个百分点 —— 这就是「证据锚定」在真实模型口径下的量化价值。",
  { x: M, y: 4.2, w: W - 2 * M, h: 0.45, fontSize: 16, bold: true, color: TEXT, fontFace: F, margin: 0 });
const gm = [
  ["错误类别", "锚定组", "无执行证据组"],
  ["语法错误", "49.4", "50.0"],
  ["运行时错误", "31.0", "49.5"],
  ["逻辑错误", "48.1", "60.2"],
  ["无错误", "85.3", "78.7"],
];
s.addTable(gm, { x: M, y: 4.78, w: 6.0, colW: [2.4, 1.8, 1.8], rowH: 0.34,
  fontSize: 11.5, fontFace: F, color: TEXT, border: { pt: 1, color: "D8DFEA" },
  valign: "middle", margin: 0.04, fill: { color: "FFFFFF" } });
s.addText([
  { text: "读法:无执行证据组对运行时崩溃打 49.5 分(看不见崩溃),锚定组凭执行证据压至 31.0;", options: { breakLine: true } },
  { text: "无错误组 85.3 分 —— 执行证据既抓住错误,也不误伤正确代码。", options: { breakLine: true } },
  { text: "口径:真实模型 deepseek-flash 主评(睿云模型广场);PyMETA 官方 OJ 标签为真值。", options: { color: MUTED, breakLine: true } },
  { text: "阈值 67 由分布分离点确定,非结果拟合;敏感性扫描 50-90 全区间两组差值均为正(+3.5% ~ +19.3%),结论不依赖特定阈值;seed=2026 可复现。", options: { color: MUTED } },
], { x: 6.85, y: 4.78, w: 6.0, h: 2.0, fontSize: 12, color: TEXT, fontFace: F,
  paraSpaceAfter: 6, margin: 0 });
pageNum(s, 7);

// ---------- S8 AI 使用方式 + 个人贡献 ----------
s = p.addSlide();
s.background = { color: "FFFFFF" };
pageTitle(s, "AI 使用方式 · 个人贡献(个人参赛声明)");
s.addShape(p.shapes.ROUNDED_RECTANGLE, { x: M, y: 1.42, w: 6.05, h: 3.85,
  fill: { color: LIGHT }, rectRadius: 0.1, shadow: shadow() });
s.addText("AI 使用方式:3 个模型调用点(已实测)", { x: 0.8, y: 1.62, w: 5.5, h: 0.45,
  fontSize: 16, bold: true, color: PRIMARY, fontFace: F, margin: 0 });
s.addText([
  { text: "主评审:生成五维评分、逐行批注与学习建议", options: { bullet: bu(), breakLine: true } },
  { text: "带我修:针对单个问题给苏格拉底式提示(禁止输出代码)", options: { bullet: bu(), breakLine: true } },
  { text: "双评校验:双模型交叉复核 —— deepseek-flash 主评,qwen-27b 独立重评(qwen-27b 实测 3 次)", options: { bullet: bu(), breakLine: true } },
  { text: "Prompt 迭代:v1 只注入失败用例 → v2 全量用例 + 禁止推翻执行结论 → v3 量规外显 + 无执行证据对照开关", options: { bullet: bu() } },
], { x: 0.8, y: 2.2, w: 5.45, h: 2.9, fontSize: 12.5, color: TEXT, fontFace: F,
  paraSpaceAfter: 7, margin: 0 });
s.addShape(p.shapes.ROUNDED_RECTANGLE, { x: 6.9, y: 1.42, w: 5.95, h: 3.85,
  fill: { color: LIGHT }, rectRadius: 0.1, shadow: shadow() });
s.addText("个人贡献:核心机制均为本人设计实现", { x: 7.2, y: 1.62, w: 5.4, h: 0.45,
  fontSize: 16, bold: true, color: ACCENT, fontFace: F, margin: 0 });
s.addText([
  { text: "沙箱执行与编码处理(超时 / 隔离 / 提示语容忍)", options: { bullet: bu(), breakLine: true } },
  { text: "13 类静态规则引擎与行号定位", options: { bullet: bu(), breakLine: true } },
  { text: "总分按权重平台重算,不采信模型自报", options: { bullet: bu(), breakLine: true } },
  { text: "证据冲突消解:冲突时以执行证据为准并输出人工复核标记", options: { bullet: bu(), breakLine: true } },
  { text: "确定性成长锚点(静态规则 + 失败用例)", options: { bullet: bu(), breakLine: true } },
  { text: "查重指纹、教师作业库、证据链与对照实验", options: { bullet: bu() } },
], { x: 7.2, y: 2.2, w: 5.4, h: 2.9, fontSize: 12.5, color: TEXT, fontFace: F,
  paraSpaceAfter: 7, margin: 0 });
img16x9(s, "aiusage.png", M, 5.42, 1.78, "");
s.addText([
  { text: "AI 调用台账:累计 233 次真实模型调用 · 60.9 万 Token · 平均响应 26.9s,每次 Prompt→Response 全程留痕可追溯(平台页 /ai-usage)。", options: { breakLine: true, bold: true } },
  { text: "责任边界:平台输出均为证据与建议,成绩决定权在教师(AI 判断 + 教师终审)。", options: {} },
], { x: 4.35, y: 5.5, w: 8.5, h: 1.6, fontSize: 13, color: TEXT, fontFace: F,
  paraSpaceAfter: 8, margin: 0 });
pageNum(s, 8);

// ---------- S9 局限与下一步 ----------
s = p.addSlide();
s.background = { color: DARK };
s.addText("局限与下一步(如实声明)", { x: M, y: 0.55, w: W - 2 * M, h: 0.7,
  fontSize: 30, bold: true, color: "FFFFFF", fontFace: F, margin: 0 });
const limits = [
  ["真机测试仅支持 Python", "其他语言为静态扫描 + AI 评审,不支持真机执行"],
  ["查重对语义级改写与 AI 代写无效", "以「教师参考风险提示」定位推进,不作为处分依据"],
  ["沙箱为教学演示级", "不做公网部署;生产化需容器隔离与统一身份认证"],
];
limits.forEach((l, i) => {
  const y = 1.75 + i * 1.15;
  s.addShape(p.shapes.ROUNDED_RECTANGLE, { x: M, y, w: 7.3, h: 0.98,
    fill: { color: "1E293B" }, rectRadius: 0.08 });
  s.addText(l[0], { x: 0.78, y: y + 0.1, w: 6.7, h: 0.42, fontSize: 15, bold: true,
    color: "FFFFFF", fontFace: F, margin: 0 });
  s.addText(l[1], { x: 0.78, y: y + 0.52, w: 6.7, h: 0.4, fontSize: 11.5,
    color: "94A3B8", fontFace: F, margin: 0 });
});
s.addText("下一步", { x: 8.3, y: 1.75, w: 4.4, h: 0.45, fontSize: 16, bold: true,
  color: "A78BFA", fontFace: F, margin: 0 });
s.addText([
  { text: "20 份第三方人工对照定稿", options: { bullet: bu(), breakLine: true } },
  { text: "真实课程小样本试用(1 门课)", options: { bullet: bu(), breakLine: true } },
  { text: "容器隔离沙箱(生产化)", options: { bullet: bu(), breakLine: true } },
  { text: "EAR 规范模板包推广(已发布 v1.0)", options: { bullet: bu(), breakLine: true } },
  { text: "作者试用自评 3 条不足 → 修复计划(traceback 行号解析 / 对抗性输入生成)", options: { bullet: bu() } },
], { x: 8.3, y: 2.3, w: 4.5, h: 3.2, fontSize: 13, color: "E2E8F0", fontFace: F,
  paraSpaceAfter: 10, margin: 0 });
s.addText("码鉴:让每一份作业都得到专业、可解释、有据可查的评审反馈。",
  { x: M, y: 5.75, w: W - 2 * M, h: 0.7, fontSize: 21, bold: true, color: "FFFFFF", fontFace: F, margin: 0 });
s.addText("码鉴 CodeMentor · 武汉大学数智马拉松 · 陶思琦",
  { x: M, y: 6.6, w: W - 2 * M, h: 0.4, fontSize: 12, color: "94A3B8", fontFace: F, margin: 0 });

// ---------- S10 结尾 ----------
s = p.addSlide();
s.background = { color: DARK };
s.addText("码鉴 CodeMentor", { x: 0.75, y: 2.3, w: 11.8, h: 0.9, fontSize: 44, bold: true,
  color: "FFFFFF", fontFace: F, margin: 0 });
s.addText("让 AI 的每一句评审,都落在机器证据上。", { x: 0.78, y: 3.4, w: 11.8, h: 0.7,
  fontSize: 24, color: "A78BFA", fontFace: F, margin: 0 });
s.addText("谢谢评审 · 欢迎现场提交任意代码实测", { x: 0.78, y: 4.6, w: 11.8, h: 0.5,
  fontSize: 15, color: "CBD5E1", fontFace: F, margin: 0 });
s.addText("陶思琦 · 计算机学院 · 武汉大学数智马拉松", { x: 0.78, y: 5.6, w: 11.8, h: 0.4,
  fontSize: 13, color: "94A3B8", fontFace: F, margin: 0 });

p.writeFile({ fileName: path.join(__dirname, "码鉴.pptx") })
  .then(() => console.log("PPT 生成完成"));
