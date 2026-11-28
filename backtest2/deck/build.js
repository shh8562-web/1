const pptxgen = require("pptxgenjs");
const React = require("react");
const ReactDOMServer = require("react-dom/server");
const sharp = require("sharp");
const fa = require("react-icons/fa");
const { applyTheme } = require("./apply_theme.js");
const D = require("./data.json");

const HEX = {
  ink: "14213D", paper: "FFFFFF", mist: "EEF1F5", slate: "5C677D",
  kospi: "1D4E89", kosdaq: "E76F51", up: "C1121F", gold: "F2A541", gray: "B8BFCA", green: "2A9D8F",
};
const THEME = {
  name: "Market Ink",
  headFontFace: "Malgun Gothic",
  bodyFontFace: "Malgun Gothic",
  colors: {
    dk1: HEX.ink, lt1: HEX.paper, dk2: HEX.slate, lt2: HEX.mist,
    accent1: HEX.kospi, accent2: HEX.kosdaq, accent3: HEX.up, accent4: HEX.gold, accent5: HEX.green, accent6: HEX.gray,
    hlink: HEX.kospi, folHlink: HEX.slate,
  },
};

const pres = new pptxgen();
pres.layout = "LAYOUT_WIDE"; // 13.333 x 7.5
pres.theme = { headFontFace: THEME.headFontFace, bodyFontFace: THEME.bodyFontFace };
pres.title = "코스피·코스닥 10년 투자법 검증";
pres.author = "Claude";
const C = pres.SchemeColor;
const W = 13.333;

// ---------- layouts ----------
const FOOT = "자료: 네이버 수정주가 일봉, 자체 백테스트 (2016.11–2026.11) · 투자 권유 아님";
pres.defineSlideMaster({
  title: "TITLE_DARK",
  background: { color: C.text1 },
  objects: [
    { placeholder: { options: { name: "title", type: "title", x: 0.8, y: 2.2, w: 11.7, h: 1.6, fontSize: 40, bold: true, color: C.background1, valign: "bottom", align: "left", margin: 0 }, text: "" } },
    { placeholder: { options: { name: "body", type: "body", x: 0.8, y: 4.0, w: 11.7, h: 1.2, fontSize: 18, color: C.background2, valign: "top", margin: 0 }, text: "" } },
  ],
});
pres.defineSlideMaster({
  title: "SECTION_DARK",
  background: { color: C.text1 },
  objects: [
    { placeholder: { options: { name: "title", type: "title", x: 0.8, y: 2.8, w: 11.7, h: 1.2, fontSize: 36, bold: true, color: C.background1, valign: "middle", align: "left", margin: 0 }, text: "" } },
    { placeholder: { options: { name: "body", type: "body", x: 0.8, y: 4.0, w: 11.7, h: 0.8, fontSize: 18, color: C.background2, valign: "top", margin: 0 }, text: "" } },
  ],
  slideNumber: { x: 12.3, y: 6.95, w: 0.6, h: 0.3, fontSize: 10, color: C.background2, align: "right" },
});
pres.defineSlideMaster({
  title: "CONTENT",
  background: { color: C.background1 },
  margin: [0.5, 0.6, 0.6, 0.6],
  objects: [
    { placeholder: { options: { name: "title", type: "title", x: 0.6, y: 0.35, w: 12.1, h: 0.85, fontSize: 30, bold: true, color: C.text1, valign: "middle", align: "left", margin: 0 }, text: "" } },
    { text: { text: FOOT, options: { x: 0.6, y: 6.95, w: 10.5, h: 0.3, fontSize: 10, color: C.text2, margin: 0 } } },
  ],
  slideNumber: { x: 12.1, y: 6.95, w: 0.6, h: 0.3, fontSize: 10, color: C.text2, align: "right" },
});

// ---------- helpers ----------
async function icon(Comp, hex = "FFFFFF") {
  const svg = ReactDOMServer.renderToStaticMarkup(React.createElement(Comp, { color: "#" + hex, size: 256 }));
  const buf = await sharp(Buffer.from(svg)).png().toBuffer();
  return "image/png;base64," + buf.toString("base64");
}
function txt(slide, text, o) { slide.addText(text, Object.assign({ isTextBox: true, margin: 0, color: C.text1, fontSize: 14, valign: "top" }, o)); }
function card(slide, x, y, w, h, fill, name) {
  slide.addShape(pres.shapes.ROUNDED_RECTANGLE, { x, y, w, h, rectRadius: 0.12, fill: { color: fill }, line: { color: fill }, objectName: name });
}
const axis = () => ({
  catAxisLabelColor: HEX.slate, valAxisLabelColor: HEX.slate, catAxisLabelFontFace: "+mn-lt", valAxisLabelFontFace: "+mn-lt",
  catAxisLabelFontSize: 11, valAxisLabelFontSize: 10, dataLabelFontFace: "+mn-lt", dataLabelFontSize: 10, dataLabelColor: HEX.ink,
  valGridLine: { color: "E3E7ED", size: 0.75 }, catGridLine: { style: "none" },
  legendFontFace: "+mn-lt", legendFontSize: 11, legendColor: HEX.ink, titleFontFace: "+mn-lt",
});
function addSlide(master, section) { return pres.addSlide({ masterName: master, sectionTitle: section }); }

(async () => {
  const I = {
    db: await icon(fa.FaDatabase), shield: await icon(fa.FaUserShield), coins: await icon(fa.FaCoins), scale: await icon(fa.FaBalanceScale),
    rocket: await icon(fa.FaRocket), fire: await icon(fa.FaFire), bolt: await icon(fa.FaBolt), watch: await icon(fa.FaStopwatch),
    chart: await icon(fa.FaChartLine), clock: await icon(fa.FaClock),
  };

  // 1 ---- Title
  pres.addSection({ title: "개요" });
  let s = addSlide("TITLE_DARK", "개요");
  s.addText("코스피·코스닥 10년\n기술적 분석 투자법 검증", { placeholder: "title" });
  s.addText("2016.11 – 2026.11 · 전 종목 2,593개 · 보조지표 42종 · 전략 80여 개 비교", { placeholder: "body" });
  s.addNotes("지난 10년간 코스피·코스닥 전 종목과 지수, ETF로 기술적 분석 투자법을 비교한 결과입니다.");

  // 2 ---- 결론
  s = addSlide("CONTENT", "개요");
  s.addText("결론: 코스피와 코스닥은 투자법이 달라야 합니다", { placeholder: "title" });
  const cards = [
    { k: "코스피", v: "15.3%", m: "최대낙폭 -27%", d: "KODEX 200 보유.\n코스피 지수가 60일선 아래면 전량 현금.", c: C.accent1 },
    { k: "코스닥", v: "11.5%", m: "최대낙폭 -22%", d: "저변동 종목 중 52주 신고가 근접 30종목을 매달 교체.\n코스닥 지수가 120일선 아래면 현금.", c: C.accent2 },
    { k: "혼합 50 : 50", v: "14.0%", m: "최대낙폭 -18%", d: "두 전략을 반씩.\n낙폭이 가장 작았습니다.", c: C.text1 },
  ];
  cards.forEach((o, i) => {
    const x = 0.6 + i * 4.1;
    card(s, x, 1.5, 3.8, 4.2, o.c, "결론카드" + (i + 1));
    txt(s, o.k, { x: x + 0.35, y: 1.8, w: 3.1, h: 0.45, fontSize: 18, bold: true, color: C.background1 });
    txt(s, o.v, { x: x + 0.35, y: 2.3, w: 3.1, h: 1.0, fontSize: 54, bold: true, color: C.background1 });
    txt(s, "연평균 수익률 · " + o.m, { x: x + 0.35, y: 3.35, w: 3.1, h: 0.35, fontSize: 13, color: C.background1 });
    txt(s, o.d, { x: x + 0.35, y: 3.95, w: 3.1, h: 1.5, fontSize: 14, color: C.background1 });
  });
  txt(s, "비교: 코스피 지수 보유 연 9.8% (최대낙폭 -48%), 코스닥 지수 보유 연 1.9% (최대낙폭 -54%)", { x: 0.6, y: 6.0, w: 12.1, h: 0.4, fontSize: 14, color: C.text2 });
  s.addNotes("세 카드가 핵심입니다. 모든 수치는 매매 비용을 뺀 값입니다.");

  // 3 ---- 정정
  s = addSlide("CONTENT", "개요");
  s.addText("정정: 1~3일 단타 규칙은 전 종목에서 실패했습니다", { placeholder: "title" });
  s.addChart(pres.charts.BAR, [{ name: "연평균 수익률(%)", labels: ["대형주 40종목\n(1차 분석)", "코스피 전 종목", "코스닥 전 종목"], values: [12.4, -13.9, -25.8] }], Object.assign(axis(), {
    x: 0.6, y: 1.45, w: 6.6, h: 5.2, barDir: "col", chartColors: [HEX.kospi], invertedColors: [HEX.up],
    showValue: true, dataLabelPosition: "outEnd", dataLabelFormatCode: "0.0", showLegend: false,
    showTitle: true, title: "단타 조합 C의 연평균 수익률(%)", titleFontSize: 14, titleColor: HEX.ink, valAxisMinVal: -30, valAxisMaxVal: 20,
  }));
  txt(s, [
    { text: "원인은 생존편향", options: { bold: true, fontSize: 20, breakLine: true } },
    { text: "1차 분석은 지금 살아남은 초대형주 40개만 썼습니다. 과거에 이 종목들만 골랐다는 건 미래를 알고 고른 것과 같습니다.", options: { fontSize: 15, breakLine: true, paraSpaceAfter: 14 } },
    { text: "얼마나 부풀려지나", options: { bold: true, fontSize: 20, breakLine: true } },
    { text: "현재 시총 상위 300종목 동일가중: 연 23%\n코스닥 지수: 연 1.9%", options: { fontSize: 15, breakLine: true, paraSpaceAfter: 14 } },
    { text: "그래서 이번 분석은 현재 상장된 전 종목(코스피 830, 코스닥 1,763)을 쓰고, 종목 조건은 모두 그 시점 데이터로만 정했습니다.", options: { fontSize: 15 } },
  ], { x: 7.6, y: 1.6, w: 5.1, h: 5.0 });

  // 4 ---- 검증 방법
  s = addSlide("CONTENT", "개요");
  s.addText("검증 방법", { placeholder: "title" });
  const meth = [
    [I.db, "데이터", "코스피 830 · 코스닥 1,763종목, 두 지수, KODEX ETF 4종. 네이버 수정주가 일봉 10년."],
    [I.shield, "생존편향 줄이기", "전 종목 사용. 매수 대상은 그 시점에 상장 1년 이상, 1,000원 이상, 20일 평균 거래대금 10억 원 이상."],
    [I.coins, "비용과 체결", "왕복 비용 코스피 0.25%, 코스닥 0.35%, ETF 0.05%. 신호는 당일 종가까지 정보로만 계산."],
    [I.scale, "과최적화 점검", "2016–2021 학습, 2022–2026 검증으로 나눠 두 기간 모두 통하는지 확인. 이동평균 기간 5~200일 민감도 확인."],
  ];
  meth.forEach(([ic, h, d], i) => {
    const y = 1.5 + i * 1.3;
    s.addShape(pres.shapes.OVAL, { x: 0.6, y, w: 0.9, h: 0.9, fill: { color: i % 2 ? C.accent2 : C.accent1 }, line: { type: "none" }, objectName: "방법아이콘배경" + (i + 1) });
    s.addImage({ data: ic, x: 0.82, y: y + 0.22, w: 0.46, h: 0.46, altText: h });
    txt(s, h, { x: 1.8, y: y + 0.02, w: 10.9, h: 0.4, fontSize: 18, bold: true });
    txt(s, d, { x: 1.8, y: y + 0.45, w: 10.9, h: 0.6, fontSize: 15, color: C.text2 });
  });

  // 5 ---- section
  pres.addSection({ title: "시장의 특성" });
  s = addSlide("SECTION_DARK", "시장의 특성");
  s.addText("1. 시장의 특성", { placeholder: "title" });
  s.addText("종목을 10개 그룹으로 나눠 다음 달 수익률을 비교했습니다", { placeholder: "body" });

  // 6 ---- 변동성
  s = addSlide("CONTENT", "시장의 특성");
  s.addText("두 시장 공통: 변동성 큰 종목일수록 손해였습니다", { placeholder: "title" });
  const dec = ["1(낮음)", "2", "3", "4", "5", "6", "7", "8", "9", "10(높음)"];
  s.addChart(pres.charts.BAR, [
    { name: "코스피", labels: dec, values: [0.36, 0.68, 0.58, 0.77, 0.88, 0.82, 0.78, 0.55, 0.33, -0.80] },
    { name: "코스닥", labels: dec, values: [0.64, 0.88, 0.83, 0.91, 0.38, 0.52, -0.28, -0.49, -0.98, -2.00] },
  ], Object.assign(axis(), {
    x: 0.6, y: 1.45, w: 8.4, h: 5.2, barDir: "col", chartColors: [HEX.kospi, HEX.kosdaq], showLegend: true, legendPos: "t",
    showTitle: true, title: "60일 변동성 그룹별 다음 달 평균 수익률(%)", titleFontSize: 14, titleColor: HEX.ink, valAxisLabelFormatCode: "0.0",
  }));
  card(s, 9.4, 1.6, 3.3, 4.9, C.background2, "변동성요약카드");
  txt(s, "-2.0%", { x: 9.7, y: 1.9, w: 2.8, h: 0.9, fontSize: 44, bold: true, color: C.accent3 });
  txt(s, "코스닥 변동성 상위 10% 종목의 다음 달 평균 수익률", { x: 9.7, y: 2.85, w: 2.8, h: 0.8, fontSize: 14 });
  txt(s, "매달 2%씩 잃는 셈입니다. 코스피도 상위 10%는 -0.8%였습니다. 10년 데이터에서 가장 일관된 결과입니다.", { x: 9.7, y: 3.9, w: 2.8, h: 2.3, fontSize: 14, color: C.text2 });

  // 7 ---- 신고가 vs 모멘텀
  s = addSlide("CONTENT", "시장의 특성");
  s.addText("급등은 피하고, 꾸준한 신고가는 따라가십시오", { placeholder: "title" });
  s.addChart(pres.charts.BAR, [{ name: "코스피", labels: dec, values: [-0.01, 0.67, 0.12, 0.64, -0.08, 0.07, 0.53, 0.82, 0.92, 1.22] }], Object.assign(axis(), {
    x: 0.6, y: 1.45, w: 6.0, h: 4.4, barDir: "col", chartColors: [HEX.kospi], invertedColors: [HEX.gray], showLegend: false,
    showTitle: true, title: "코스피: 52주 신고가 근접도 그룹별 다음 달 수익률(%)", titleFontSize: 13, titleColor: HEX.ink, valAxisLabelFormatCode: "0.0",
  }));
  s.addChart(pres.charts.BAR, [{ name: "코스닥", labels: dec, values: [0.33, 0.33, 0.33, 0.41, 0.29, 0.50, -0.21, 0.05, -0.37, -1.26] }], Object.assign(axis(), {
    x: 6.75, y: 1.45, w: 6.0, h: 4.4, barDir: "col", chartColors: [HEX.kosdaq], invertedColors: [HEX.up], showLegend: false,
    showTitle: true, title: "코스닥: 최근 3개월 수익률 그룹별 다음 달 수익률(%)", titleFontSize: 13, titleColor: HEX.ink, valAxisLabelFormatCode: "0.0",
  }));
  txt(s, "52주 신고가에 가장 가까운 코스피 종목은 다음 달 +1.22%였습니다. 반면 최근 3개월 급등한 코스닥 종목은 -1.26%였습니다. 급등이 아니라 꾸준히 올라온 종목을 사야 합니다.", { x: 0.6, y: 6.0, w: 12.1, h: 0.75, fontSize: 15 });

  // 8 ---- MA 민감도
  s = addSlide("CONTENT", "시장의 특성");
  s.addText("코스피는 긴 추세, 코스닥은 짧고 불안정한 추세", { placeholder: "title" });
  const ns = Object.keys(D.ma.KOSPI);
  s.addChart(pres.charts.LINE, [
    { name: "코스피 지수 > MA(n)", labels: ns.map(n => n + "일"), values: ns.map(n => D.ma.KOSPI[n]) },
    { name: "코스닥 지수 > MA(n)", labels: ns.map(n => n + "일"), values: ns.map(n => D.ma.KOSDAQ[n]) },
  ], Object.assign(axis(), {
    x: 0.6, y: 1.45, w: 8.4, h: 5.2, chartColors: [HEX.kospi, HEX.kosdaq], lineSize: 3, lineDataSymbol: "circle", lineDataSymbolSize: 7,
    showLegend: true, legendPos: "t", showTitle: true, title: "지수가 n일선 위일 때만 보유한 경우 연평균 수익률(%)", titleFontSize: 14, titleColor: HEX.ink,
    valAxisMinVal: 0, valAxisMaxVal: 16,
  }));
  txt(s, [
    { text: "코스피", options: { bold: true, fontSize: 18, color: C.accent1, breakLine: true } },
    { text: "40~120일 어디로 정해도 연 11~14%. 고르게 좋아 운이 아닌 규칙입니다. 그냥 보유는 9.8%.", options: { fontSize: 14, breakLine: true, paraSpaceAfter: 16 } },
    { text: "코스닥", options: { bold: true, fontSize: 18, color: C.accent2, breakLine: true } },
    { text: "15~20일선만 잘 통하고 30~60일은 효과가 없었습니다. 지수 타이밍만으로는 불안정해서, 종목 선별과 함께 써야 합니다.", options: { fontSize: 14 } },
  ], { x: 9.4, y: 1.7, w: 3.3, h: 4.8 });

  // 9 ---- section
  pres.addSection({ title: "전략 비교" });
  s = addSlide("SECTION_DARK", "전략 비교");
  s.addText("2. 전략 비교", { placeholder: "title" });
  s.addText("지수 타이밍 15종 + 종목 선택 50종 이상을 같은 조건으로 비교", { placeholder: "body" });

  // 10 ---- 코스피 순위
  const rankChart = (slide, labels, values, colors, title, vmin) => slide.addChart(pres.charts.BAR, [{ name: "연평균(%)", labels, values }], Object.assign(axis(), {
    x: 0.6, y: 1.45, w: 8.0, h: 5.3, barDir: "bar", chartColors: colors, showValue: true, dataLabelPosition: "outEnd", dataLabelFormatCode: "0.0",
    showLegend: false, catAxisOrientation: "maxMin", catAxisLabelPos: "low", valAxisHidden: true, showTitle: true, title, titleFontSize: 14, titleColor: HEX.ink, catAxisLabelFontSize: 11, ...(vmin !== undefined ? { valAxisMinVal: vmin } : {}),
  }));
  s = addSlide("CONTENT", "전략 비교");
  s.addText("코스피: 지수 ETF + 60일선 타이밍이 가장 좋았습니다", { placeholder: "title" });
  rankChart(s,
    ["KODEX 레버리지 + MA60", "KODEX 200 + MA60", "KODEX 200 보유", "52주 신고가 상위20(저변동)", "코스피 지수 보유", "전 종목 동일가중", "12-1개월 모멘텀 상위20", "1~3일 단타 조합 C"],
    [26.6, 15.3, 14.4, 10.2, 9.8, 2.8, -4.7, -13.9],
    [HEX.kospi, HEX.kospi, HEX.gray, HEX.kospi, HEX.gray, HEX.gray, HEX.up, HEX.up], "코스피 전략별 연평균 수익률(%)");
  card(s, 9.0, 1.6, 3.7, 4.9, C.background2, "코스피요약카드");
  txt(s, [
    { text: "최대낙폭", options: { bold: true, fontSize: 16, breakLine: true } },
    { text: "KODEX 200 + MA60: -27%\nKODEX 200 보유: -51%\n레버리지 + MA60: -52%", options: { fontSize: 14, breakLine: true, paraSpaceAfter: 14 } },
    { text: "핵심은 하락장 회피", options: { bold: true, fontSize: 16, breakLine: true } },
    { text: "학습 기간 수익은 보유와 비슷했고 낙폭만 절반이 됐습니다. 초과수익 상당 부분은 2026년 하반기 급락(9,114 → 4,900대)을 피한 덕입니다.", options: { fontSize: 14 } },
  ], { x: 9.3, y: 1.85, w: 3.1, h: 4.5 });

  // 11 ---- 코스닥 순위
  s = addSlide("CONTENT", "전략 비교");
  s.addText("코스닥: 지수는 답이 없고, 종목 선별이 필수", { placeholder: "title" });
  rankChart(s,
    ["신고가30(저변동) + MA120", "신고가30(저변동) + MA20", "저변동50% + MA20", "KODEX 코스닥150 보유", "코스닥 지수 보유", "전 종목 동일가중", "거래대금 상위200", "1~3일 단타 조합 C", "3개월 모멘텀 상위20"],
    [11.5, 11.5, 10.1, 3.6, 1.9, -4.4, -11.6, -25.8, -32.4],
    [HEX.kosdaq, HEX.kosdaq, HEX.kosdaq, HEX.gray, HEX.gray, HEX.gray, HEX.up, HEX.up, HEX.up], "코스닥 전략별 연평균 수익률(%)", -45);
  card(s, 9.0, 1.6, 3.7, 4.9, C.background2, "코스닥요약카드");
  txt(s, [
    { text: "10년간 지수 연 1.9%", options: { bold: true, fontSize: 16, breakLine: true } },
    { text: "지수 ETF를 사서 기다리는 방법은 통하지 않았습니다.", options: { fontSize: 14, breakLine: true, paraSpaceAfter: 14 } },
    { text: "인기주 추격은 큰 손실", options: { bold: true, fontSize: 16, breakLine: true } },
    { text: "거래대금 상위 200종목: 연 -11.6%\n3개월 급등주: 연 -32.4%\n반대로 조용히 신고가를 쓰는 종목이 이겼습니다.", options: { fontSize: 14 } },
  ], { x: 9.3, y: 1.85, w: 3.1, h: 4.5 });

  // 12 ---- 누적 곡선
  s = addSlide("CONTENT", "전략 비교");
  s.addText("10년 누적: 100만 원이 어떻게 변했나", { placeholder: "title" });
  const ek = Object.keys(D.eq);
  s.addChart(pres.charts.LINE, ek.map(k => ({ name: k, labels: D.labels, values: D.eq[k] })), Object.assign(axis(), {
    x: 0.6, y: 1.45, w: 9.0, h: 5.3, chartColors: [HEX.kospi, HEX.gray, HEX.kosdaq, "E9C9C0", HEX.ink], lineSize: 2, lineDataSymbol: "none",
    showLegend: true, legendPos: "b", catAxisLabelFrequency: 12, catAxisLabelFontSize: 10, valAxisLabelFormatCode: "0",
    showTitle: true, title: "누적 평가금액 (시작 = 100)", titleFontSize: 14, titleColor: HEX.ink,
  }));
  const fin = [["코스피 전략", "401", C.accent1], ["KODEX 200 보유", "371", C.text2], ["코스닥 전략", "288", C.accent2], ["코스닥 지수", "120", C.text2], ["혼합 50:50", "358", C.text1]];
  txt(s, "최종 평가금액 (만 원)", { x: 10.0, y: 1.6, w: 2.7, h: 0.4, fontSize: 14, bold: true });
  fin.forEach(([n, v, col], i) => {
    txt(s, n, { x: 10.0, y: 2.15 + i * 0.85, w: 1.7, h: 0.6, fontSize: 14, valign: "middle" });
    txt(s, v, { x: 11.6, y: 2.15 + i * 0.85, w: 1.1, h: 0.6, fontSize: 26, bold: true, color: col, align: "right", valign: "middle" });
  });

  // 13 ---- 연도별
  s = addSlide("CONTENT", "전략 비교");
  s.addText("연도별: 하락한 해의 손실을 크게 줄였습니다", { placeholder: "title" });
  const yrs = D.years.slice(1);
  const Y = (k) => D.yearly[k].slice(1);
  s.addChart(pres.charts.BAR, [
    { name: "코스피 전략", labels: yrs, values: Y("코스피① KODEX200 + 코스피>MA60 타이밍") },
    { name: "KODEX 200 보유", labels: yrs, values: Y("(비교) KODEX200 보유") },
  ], Object.assign(axis(), { x: 0.6, y: 1.45, w: 6.0, h: 4.6, barDir: "col", chartColors: [HEX.kospi, HEX.gray], showLegend: true, legendPos: "t",
    showTitle: true, title: "코스피 연도별 수익률(%)", titleFontSize: 13, titleColor: HEX.ink, valAxisLabelFormatCode: "0" }));
  s.addChart(pres.charts.BAR, [
    { name: "코스닥 전략", labels: yrs, values: Y("코스닥① 52주신고가 상위30(저변동70%) + 코스닥>MA120") },
    { name: "코스닥 지수 보유", labels: yrs, values: Y("(비교) 코스닥 지수 보유") },
  ], Object.assign(axis(), { x: 6.75, y: 1.45, w: 6.0, h: 4.6, barDir: "col", chartColors: [HEX.kosdaq, HEX.gray], showLegend: true, legendPos: "t",
    showTitle: true, title: "코스닥 연도별 수익률(%)", titleFontSize: 13, titleColor: HEX.ink, valAxisLabelFormatCode: "0" }));
  txt(s, "2022년 하락장: 코스피 전략 -12.9% (보유 -24.1%), 코스닥 전략 -1.1% (지수 -34.3%). 2026년은 11월 27일까지입니다.", { x: 0.6, y: 6.2, w: 12.1, h: 0.5, fontSize: 14 });

  // 14 ---- section
  pres.addSection({ title: "매수 시점·비중" });
  s = addSlide("SECTION_DARK", "매수 시점·비중");
  s.addText("3. 매수 시점과 매수 비중", { placeholder: "title" });
  s.addText("언제, 얼마나 사야 하는지 바꿔 가며 다시 검증했습니다", { placeholder: "body" });

  // 15 ---- 코스피 시점·비중
  s = addSlide("CONTENT", "매수 시점·비중");
  s.addText("코스피: 신호가 나오면 한 번에 전부 사고 파십시오", { placeholder: "title" });
  rankChart(s,
    ["다음날 시가에 한 번에", "당일 종가에 한 번에(기본)", "하루 늦게(다음날 종가)", "2일 연속 확인 후", "눌림(RSI2<30) 대기", "3일 분할매수·매도", "MA60 아래서도 50% 유지", "단계식(이평 개수×33%)"],
    [16.9, 15.3, 14.5, 14.7, 13.1, 7.3, 9.2, 7.2],
    [HEX.kospi, HEX.kospi, HEX.gray, HEX.gray, HEX.gray, HEX.up, HEX.up, HEX.up], "KODEX 200 + MA60, 매매 방식별 연평균(%)");
  card(s, 9.0, 1.6, 3.7, 4.9, C.background2, "코스피시점카드");
  txt(s, [
    { text: "매수 시점", options: { bold: true, fontSize: 16, breakLine: true } },
    { text: "확인·분할·눌림 대기는 모두 손해. 추세 신호는 늦을수록 불리합니다.", options: { fontSize: 14, breakLine: true, paraSpaceAfter: 14 } },
    { text: "매수 비중", options: { bold: true, fontSize: 16, breakLine: true } },
    { text: "ON 100% / OFF 0%가 최선. 수익을 더 원하면 신호 ON일 때 레버리지 ETF 30%를 섞으면 연 19.5%, 최대낙폭 -36%.", options: { fontSize: 14 } },
  ], { x: 9.3, y: 1.85, w: 3.1, h: 4.5 });

  // 16 ---- 코스닥 시점·비중
  s = addSlide("CONTENT", "매수 시점·비중");
  s.addText("코스닥: 20일선 대신 120일선을 쓰는 이유", { placeholder: "title" });
  s.addChart(pres.charts.BAR, [
    { name: "당일 체결", labels: ["지수 > MA20", "지수 > MA120"], values: [11.5, 11.5] },
    { name: "하루 늦게 체결", labels: ["지수 > MA20", "지수 > MA120"], values: [6.9, 9.9] },
  ], Object.assign(axis(), { x: 0.6, y: 1.45, w: 6.2, h: 5.2, barDir: "col", chartColors: [HEX.kosdaq, HEX.gray], showValue: true, dataLabelPosition: "outEnd",
    dataLabelFormatCode: "0.0", showLegend: true, legendPos: "t", showTitle: true, title: "신고가 30종목 전략, 체결 지연에 따른 연평균(%)", titleFontSize: 14, titleColor: HEX.ink,
    valAxisMinVal: 0, valAxisMaxVal: 14 }));
  const kq = [
    ["120일선 기준", "100~150일, 하루 지연 모두 연 9~12% 유지. 20일선은 하루 지연 시 6.9%, 15·25일선은 8~9%로 불안정."],
    ["교체 주기", "매주·2주·월 1회 모두 연 12~15%로 큰 차이 없음. 월 1회면 충분."],
    ["종목 수", "30종목 동일 비중이 무난. 변동성 역가중은 효과 없음."],
    ["낙폭 줄이기", "20일선 위 50% + 120일선 위 50% 단계식: 연 11.5%, 최대낙폭 -15%."],
  ];
  kq.forEach(([h, d], i) => {
    const y = 1.55 + i * 1.28;
    txt(s, h, { x: 7.2, y, w: 5.5, h: 0.38, fontSize: 16, bold: true, color: C.accent2 });
    txt(s, d, { x: 7.2, y: y + 0.4, w: 5.5, h: 0.8, fontSize: 14 });
  });

  // 17 ---- section
  pres.addSection({ title: "실전 규칙" });
  s = addSlide("SECTION_DARK", "실전 규칙");
  s.addText("4. 실전 규칙", { placeholder: "title" });
  s.addText("그대로 따라 할 수 있도록 정리했습니다", { placeholder: "body" });

  // 18 ---- 규칙
  s = addSlide("CONTENT", "실전 규칙");
  s.addText("시장별 매매 규칙", { placeholder: "title" });
  const rules = [
    { h: "코스피", c: C.accent1, steps: ["매일 장 마감 무렵 코스피 지수와 60일 이동평균을 비교", "지수가 60일선 위: KODEX 200 100% 보유 (당일 종가 또는 다음날 시가에 한 번에)", "지수가 60일선 아래: 전량 매도 후 현금·MMF", "공격형: 신호 ON일 때 레버리지 ETF 30%까지"] },
    { h: "코스닥", c: C.accent2, steps: ["매월 말, 상장 1년·1,000원·거래대금 10억 원 이상 종목 중 변동성 상위 30% 제외", "남은 종목 중 현재가 ÷ 52주 최고가가 가장 높은 30종목을 동일 비중 매수", "매일 코스닥 지수가 120일선 아래면 전량 현금, 위로 오면 재진입", "낙폭을 줄이려면 20일선·120일선 단계식 비중"] },
  ];
  rules.forEach((r, j) => {
    const x = 0.6 + j * 6.2;
    card(s, x, 1.45, 5.9, 0.7, r.c, "규칙헤더" + (j + 1));
    txt(s, r.h, { x: x + 0.3, y: 1.45, w: 5.3, h: 0.7, fontSize: 20, bold: true, color: C.background1, valign: "middle" });
    r.steps.forEach((t, i) => {
      const y = 2.4 + i * 1.1;
      s.addShape(pres.shapes.OVAL, { x, y, w: 0.55, h: 0.55, fill: { color: r.c }, line: { type: "none" }, objectName: `단계${j + 1}-${i + 1}` });
      txt(s, String(i + 1), { x, y, w: 0.55, h: 0.55, fontSize: 16, bold: true, color: C.background1, align: "center", valign: "middle" });
      txt(s, t, { x: x + 0.75, y: y - 0.05, w: 5.15, h: 1.0, fontSize: 14 });
    });
  });

  // 19 ---- 피할 것
  s = addSlide("CONTENT", "실전 규칙");
  s.addText("피해야 할 것: 10년간 꾸준히 돈을 잃은 방법", { placeholder: "title" });
  const av = [
    [I.rocket, "-32.4%", "급등주 추격", "코스닥 3개월 수익률 상위 20종목, 연평균"],
    [I.watch, "-25.8%", "1~3일 단타", "보조지표 조합 C, 코스닥 전 종목, 연평균"],
    [I.fire, "-11.6%", "거래대금 상위 인기주", "코스닥 거래대금 상위 200종목, 연평균"],
    [I.bolt, "-2.0%", "고변동성 종목", "코스닥 변동성 상위 10%, 다음 달 평균"],
  ];
  av.forEach(([ic, v, h, d], i) => {
    const x = 0.6 + (i % 2) * 6.2, y = 1.45 + Math.floor(i / 2) * 2.4;
    card(s, x, y, 5.9, 2.2, C.background2, "회피카드" + (i + 1));
    s.addShape(pres.shapes.OVAL, { x: x + 0.35, y: y + 0.35, w: 0.85, h: 0.85, fill: { color: C.accent3 }, line: { type: "none" }, objectName: "회피아이콘배경" + (i + 1) });
    s.addImage({ data: ic, x: x + 0.56, y: y + 0.56, w: 0.43, h: 0.43, altText: h });
    txt(s, v, { x: x + 1.5, y: y + 0.25, w: 4.1, h: 0.9, fontSize: 40, bold: true, color: C.accent3 });
    txt(s, h, { x: x + 1.5, y: y + 1.15, w: 4.1, h: 0.4, fontSize: 18, bold: true });
    txt(s, d, { x: x + 1.5, y: y + 1.6, w: 4.1, h: 0.5, fontSize: 13, color: C.text2 });
  });
  txt(s, "MACD 골든크로스, 볼린저 하단 매수, RSI 역추세도 전 종목 기준으로는 매매 비용을 넘지 못했습니다.", { x: 0.6, y: 6.3, w: 12.1, h: 0.4, fontSize: 14, color: C.text2 });

  // 20 ---- 한계 (dark)
  pres.addSection({ title: "마무리" });
  s = addSlide("SECTION_DARK", "마무리");
  s.addText("한계와 주의", { placeholder: "title" });
  txt(s, [
    { text: "상장폐지 종목은 데이터가 없어 빠져 있습니다. 종목 전략(특히 코스닥)은 실제보다 좋게 나왔을 수 있습니다. 지수·ETF 전략에는 이 문제가 없습니다.", options: { bullet: true, breakLine: true, paraSpaceAfter: 10 } },
    { text: "코스피 타이밍의 초과수익은 상당 부분 2025~2026년 급등·급락 구간 덕입니다.", options: { bullet: true, breakLine: true, paraSpaceAfter: 10 } },
    { text: "현금 구간 이자는 반영하지 않았습니다(반영 시 타이밍 전략이 연 1~2%p 유리).", options: { bullet: true, breakLine: true, paraSpaceAfter: 10 } },
    { text: "과거 성과가 미래 수익을 보장하지 않으며, 투자 권유가 아닙니다.", options: { bullet: true } },
  ], { x: 0.8, y: 4.0, w: 11.7, h: 2.6, fontSize: 16, color: C.background1 });

  await pres.writeFile({ fileName: "../코스피_코스닥_투자법_검증.pptx" });
  await applyTheme("../코스피_코스닥_투자법_검증.pptx", THEME);
  console.log("done");
})().catch(e => { console.error(e); process.exit(1); });
