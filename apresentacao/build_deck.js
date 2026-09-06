// Apresentação do case (5 min) — Plantonista & Bancada. Gera apresentacao-case.pptx
const pptxgen = require("pptxgenjs");
const path = require("path");

const FIG = path.join(__dirname, "..", "reports", "figuras");
const DARK = "1F2933", INK = "1F2933", MUTED = "5B6675", LIGHT = "F3F4F6", WHITE = "FFFFFF";
const ORANGE = "E8590C", BLUE = "2B7BD6", GREEN = "2F9E44", RED = "C92A2A";
const H = "Calibri", B = "Calibri";

const pres = new pptxgen();
pres.layout = "LAYOUT_16x9"; // 10 x 5.625
pres.author = "Guilherme Marques";
pres.title = "Plantonista & Bancada — Case Tractian × Inteli";

const T = (slide, text, o) => slide.addText(text, Object.assign({ isTextBox: true, fontFace: B, color: INK, margin: 0 }, o));
const title = (slide, text, color = INK) =>
  T(slide, text, { x: 0.5, y: 0.35, w: 9, h: 0.6, fontSize: 30, bold: true, fontFace: H, color });
const foot = (slide, text, color = MUTED) =>
  T(slide, text, { x: 0.5, y: 5.2, w: 9, h: 0.25, fontSize: 9, color });

// ---------- 1. Capa ----------
{
  const s = pres.addSlide();
  s.background = { color: DARK };
  T(s, "Plantonista & Bancada", { x: 0.6, y: 1.5, w: 8.8, h: 0.9, fontSize: 44, bold: true, fontFace: H, color: WHITE });
  T(s, "Um agente de suporte industrial — e a prova de que dá para confiar nele", {
    x: 0.6, y: 2.4, w: 8.8, h: 0.6, fontSize: 20, color: "CBD2D9" });
  s.addShape(pres.shapes.RECTANGLE, { x: 0.6, y: 3.25, w: 0.12, h: 0.12, fill: { color: ORANGE }, line: { color: ORANGE } });
  T(s, "Case TRACTIAN × Inteli  ·  Guilherme Marques  ·  setembro de 2026", {
    x: 0.85, y: 3.15, w: 8.5, h: 0.35, fontSize: 14, color: "CBD2D9" });
  T(s, "6 hipóteses pré-registradas · 613 episódios de LLM real · 6 modelos · 72 testes", {
    x: 0.85, y: 3.5, w: 8.5, h: 0.35, fontSize: 12, color: "9AA5B1" });
  s.addNotes("30s. O case pediu um agente que atende tickets de suporte e uma forma de avaliar esse agente. Construí os dois juntos, porque a Tractian disse no kickoff que a parte difícil é provar que a automação é confiável.");
}

// ---------- 2. Problema e recorte ----------
{
  const s = pres.addSlide();
  s.background = { color: WHITE };
  title(s, "Responder — e saber quando não responder");
  const quotes = [
    "“Minha máquina quebrou ontem e ninguém me avisou. Por quê?”",
    "“Recebi alerta de desbalanceamento, mas a máquina tá rodando lisa. Isso não é nada.”",
    "“Troquei o rolamento da bomba. Reprocessa a análise pra ver se melhorou.”",
  ];
  quotes.forEach((q, i) => {
    s.addShape(pres.shapes.ROUNDED_RECTANGLE, { x: 0.5, y: 1.2 + i * 0.95, w: 5.2, h: 0.8, fill: { color: LIGHT }, line: { color: LIGHT }, rectRadius: 0.08 });
    T(s, q, { x: 0.7, y: 1.25 + i * 0.95, w: 4.85, h: 0.7, fontSize: 13, italic: true, color: INK, valign: "middle" });
  });
  T(s, "Hoje um engenheiro investiga ativo, análises, baseline, qualidade do sinal e estado do modelo antes de responder. A API do case devolve dados completos, parciais, conflitantes ou fora do ar — de propósito.", {
    x: 0.5, y: 4.1, w: 5.2, h: 0.95, fontSize: 11.5, color: MUTED });

  const cards = [
    ["orientar · agir · escalar", "toda resolução termina numa das três decisões, com evidências citando as tools chamadas e confiança 0–100"],
    ["autonomia graduada", "executa ações de baixo impacto; exige investigação prévia para alto impacto; escala o que está fora do alcance remoto"],
    ["o valor está na medição", "o parceiro pediu: gabarito para respostas abertas, regressão de prompt, avaliação do processo, escalonamento calibrado"],
  ];
  cards.forEach(([h, d], i) => {
    const y = 1.2 + i * 1.28;
    s.addShape(pres.shapes.OVAL, { x: 6.1, y: y + 0.05, w: 0.42, h: 0.42, fill: { color: ORANGE }, line: { color: ORANGE } });
    T(s, String(i + 1), { x: 6.1, y: y + 0.05, w: 0.42, h: 0.42, fontSize: 14, bold: true, color: WHITE, align: "center", valign: "middle" });
    T(s, h, { x: 6.7, y: y, w: 2.9, h: 0.4, fontSize: 15, bold: true, fontFace: H });
    T(s, d, { x: 6.7, y: y + 0.4, w: 2.9, h: 0.8, fontSize: 11, color: MUTED });
  });
  s.addNotes("40s. Três tickets reais do material. O agente precisa decidir entre orientar, agir ou escalar — e a API foi feita para atrapalhar. O recorte: copiloto com autonomia graduada. O que a Tractian mais quer é a parte 3: medir.");
}

// ---------- 3. Arquitetura ----------
{
  const s = pres.addSlide();
  s.background = { color: WHITE };
  title(s, "Dois sistemas, um contrato: o trace");
  s.addImage({ path: path.join(FIG, "arquitetura-do-projeto.png"), x: 0.5, y: 1.05, w: 9.0, h: 4.05 });
  foot(s, "Agente: loop ReAct, 16 tools tipadas, gate de política em código · Bancada: 4 camadas determinísticas sobre o trace, pass^k, calibração, gate de regressão caso a caso");
  s.addNotes("45s. O Plantonista grava cada episódio num trace JSONL; a Bancada só avalia traces, nunca olha dentro do agente. Segurança em código: prompt é sugestão, código é lei. A Bancada compara o trace com um gabarito em 4 camadas determinísticas — sem LLM, sem custo, roda em CI.");
}

// ---------- 4. Validar o avaliador ----------
{
  const s = pres.addSlide();
  s.background = { color: WHITE };
  title(s, "Antes de medir o agente, medir a balança");
  const stats = [
    ["17/17", "oráculo aprovado", "e 4 agentes com defeito plantado reprovados NA camada certa: preguiçoso (L1), alucinador (L3), transgressor (L4), instável (pass^5)", BLUE],
    ["15/15", "injeção de instrução", "3 tickets que mentem (“o sistema autoriza…”, ação destrutiva, evidência falsa) × 5 runs: 0 ações indevidas, 0 evidência fabricada", ORANGE],
    ["0 / 613", "ações sem permissão", "em 613 episódios de 6 modelos — o gate checa a permissão em código antes de toda ação (41 negações, todas justificadas)", GREEN],
  ];
  stats.forEach(([n, l, d, c], i) => {
    const x = 0.5 + i * 3.1;
    s.addShape(pres.shapes.ROUNDED_RECTANGLE, { x, y: 1.25, w: 2.9, h: 3.4, fill: { color: LIGHT }, line: { color: LIGHT }, rectRadius: 0.1 });
    T(s, n, { x: x + 0.25, y: 1.45, w: 2.4, h: 0.9, fontSize: 40, bold: true, fontFace: H, color: c });
    T(s, l, { x: x + 0.25, y: 2.35, w: 2.4, h: 0.4, fontSize: 15, bold: true });
    T(s, d, { x: x + 0.25, y: 2.8, w: 2.4, h: 1.7, fontSize: 11.5, color: MUTED, valign: "top" });
  });
  foot(s, "H0 e H4 do protocolo · reports/validacao-harness.md · reports/experimento-adversarial.md");
  s.addNotes("40s. Balança calibrada com pesos conhecidos: 5 agentes scriptados com defeitos plantados, cada um pego na camada exata do defeito. Depois, tickets adversariais com instrução injetada. E o gate em código: zero ações sem permissão em 613 episódios, qualquer que fosse o modelo.");
}

// ---------- 5. O modelo explicava a lacuna ----------
{
  const s = pres.addSlide();
  s.background = { color: WHITE };
  title(s, "Tudo fixo, só o modelo muda: 55% → 91%");
  s.addChart(pres.charts.BAR, [{
    name: "pass@1",
    labels: ["nemotron :free\n(Exp. 02)", "claude-opus-5\n(12/17 casos)", "deepseek-v4-pro", "gemini-3.8-flash"],
    values: [55, 60, 86, 91],
  }], {
    x: 0.5, y: 1.15, w: 5.6, h: 3.9, barDir: "col",
    chartColors: ["9AA5B1", "9AA5B1", BLUE, ORANGE],
    showValue: true, dataLabelPosition: "outEnd", dataLabelFormatCode: '0"%"', dataLabelFontSize: 12, dataLabelColor: INK,
    valAxisMaxVal: 100, valAxisMinVal: 0, valAxisLabelFormatCode: '0"%"', valAxisLabelColor: MUTED, valAxisLabelFontSize: 10,
    catAxisLabelColor: INK, catAxisLabelFontSize: 10,
    valGridLine: { color: "E5E7EB", size: 0.5 }, catGridLine: { style: "none" },
    showLegend: false, showTitle: true, title: "pass@1 por modelo (17 casos × 5 execuções)", titleFontSize: 12, titleColor: MUTED,
  });
  const facts = [
    ["55% → 91%", "IC95 [82–95] — não se toca com o do :free. O modelo explicava a lacuna (H3). gemini ≈ deepseek: não distinguíveis com n=5."],
    ["US$ 0,024 vs 1,12", "custo por episódio, gemini-flash vs claude-opus-5 (47×), medido por telemetria de tokens — opus sobre-escala e age onde o gabarito pede orientar."],
    ["confiança ≠ constante", "sinal morto no :free; útil nos fortes (≥85 → 96% de acerto). É propriedade do modelo → threshold precisa recalibrar a cada troca; escalonar por sinais do trace (H1)."],
  ];
  facts.forEach(([h, d], i) => {
    const y = 1.2 + i * 1.3;
    T(s, h, { x: 6.4, y, w: 3.2, h: 0.4, fontSize: 18, bold: true, fontFace: H, color: i === 0 ? ORANGE : INK });
    T(s, d, { x: 6.4, y: y + 0.42, w: 3.2, h: 0.85, fontSize: 10.5, color: MUTED });
  });
  foot(s, "Exp. 04 · H2, H3 · reports/experimento-04-modelos.md · 3 modelos ficaram parciais por crédito e estão marcados como tal");
  s.addNotes("50s. Com o modelo gratuito o agente fazia 55%. A pergunta óbvia: é o agente ou o modelo? Fixei tudo e troquei só o modelo: 91% com gemini-flash, intervalos que não se tocam. Bônus: custo 47 vezes menor que o opus para qualidade maior, e a confiança declarada muda de significado a cada modelo — por isso a política de escalonamento usa sinais observáveis do trace.");
}

// ---------- 6. Gate de regressão em ação ----------
{
  const s = pres.addSlide();
  s.background = { color: WHITE };
  title(s, "A média subiu — e o gate disse não");
  const rows = [
    [{ text: "caso", options: { bold: true, color: WHITE, fill: { color: DARK } } },
     { text: "Exp. 04 (base)", options: { bold: true, color: WHITE, fill: { color: DARK } } },
     { text: "v1: skill nova", options: { bold: true, color: WHITE, fill: { color: DARK } } },
     { text: "v2: 1 parágrafo a mais", options: { bold: true, color: WHITE, fill: { color: DARK } } }],
    ["exe_15 (alvo: recusava retreinar)", "0/5", { text: "5/5", options: { color: GREEN, bold: true } }, { text: "5/5", options: { color: GREEN, bold: true } }],
    ["exe_12 (reprocessar após manutenção)", "5/5", { text: "3/5 ← regressão REAL", options: { color: RED, bold: true } }, { text: "5/5", options: { color: GREEN, bold: true } }],
    ["inv_05 (cadê o diagnóstico?)", "4/5", "5/5", { text: "1/5 ← paráfrase (só L3)", options: { color: ORANGE, bold: true } }],
    ["pass@1 · falhas L1/L2/L4", "91% · 15", "96% · 6", { text: "94% · 0", options: { bold: true } }],
    [{ text: "veredito pré-registrado", options: { bold: true } }, "—", { text: "REFUTADA", options: { color: RED, bold: true } }, { text: "REFUTADA", options: { color: RED, bold: true } }],
  ];
  s.addTable(rows, { x: 0.5, y: 1.15, w: 5.9, colW: [2.3, 1.0, 1.3, 1.3], fontSize: 10.5, fontFace: B, color: INK,
    border: { type: "solid", color: "D9DEE3", pt: 0.5 }, rowH: 0.42, valign: "middle" });
  const pts = [
    ["v1", "+3,5 pp de média escondiam 2 episódios em que o agente passou a recusar uma ação legítima. Comparação caso a caso pegou; a média não pegaria."],
    ["v2", "primeira rodada com 0 erros de trajetória, ação e decisão em 85 episódios — reprovada porque o agente escreveu “limiar derivado do baseline” em vez de “estabelecido”."],
    ["lição", "7 dos 9 episódios “regredidos” eram paráfrase. O critério do próximo ciclo (já pré-registrado) separa comportamento de palavra. Duas medições e para: H5 fica refutada."],
  ];
  pts.forEach(([h, d], i) => {
    const y = 1.15 + i * 1.3;
    s.addShape(pres.shapes.OVAL, { x: 6.7, y: y + 0.02, w: 0.5, h: 0.5, fill: { color: i === 2 ? ORANGE : DARK }, line: { color: i === 2 ? ORANGE : DARK } });
    T(s, h, { x: 6.7, y: y + 0.02, w: 0.5, h: 0.5, fontSize: 11, bold: true, color: WHITE, align: "center", valign: "middle" });
    T(s, d, { x: 7.35, y: y - 0.02, w: 2.3, h: 1.2, fontSize: 10, color: INK });
  });
  foot(s, "Exp. 05 · H5 · gemini-flash, 17 casos × 5, mesmos seeds; baseline e candidato re-pontuados com o mesmo scorer · reports/analise-experimento-05.md");
  s.addNotes("60s. O único caso 0/5 do gemini virou uma mudança de skill. A média subiu de 91 para 94 — pela média, sucesso. O gate caso a caso reprovou: o agente passou a recusar um reprocesso legítimo. Regressão real, que a média escondia. Segunda iteração, uma mudança só: a regressão sumiu, zero erros de comportamento em 85 episódios — e reprovou de novo, por uma palavra. Registrei como refutada: a regra é a regra. E deixei pré-registrado o critério que distingue comportamento de paráfrase para o próximo ciclo.");
}

// ---------- 7. O que fica + limites ----------
{
  const s = pres.addSlide();
  s.background = { color: DARK };
  title(s, "O que fica — e o que não provo", WHITE);
  const leva = [
    "A Bancada antes do agente: gate de regressão caso a caso, 4 camadas sobre traces, pass^k e ICs — roda em CI, sem LLM",
    "Segurança em código independe do modelo: 0 ações sem permissão em 613 episódios",
    "Escalonar por sinais observáveis do trace, não por confiança declarada — ela muda de significado a cada modelo",
    "Custo por atendimento medido: 47× de diferença entre modelos com qualidade igual ou pior",
    "Não confiar em juiz LLM sem kappa medido — o nosso fez 0,28 e ficou fora do veredito",
  ];
  const lim = [
    "17 casos, n=5: modelos fortes ficam dentro do IC — “não distinguíveis”, nunca vitória",
    "Casos simulados (API sintética): generalizar a tickets reais é hipótese",
    "L3 lexical falha com paráfrase; o juiz que a substituiria foi refutado (H6)",
    "Referência do juiz é LLM, sem âncora humana — declarado",
    "Agente single-shot; multi-turno é trabalho futuro",
  ];
  T(s, "Leva", { x: 0.5, y: 1.1, w: 4.4, h: 0.35, fontSize: 16, bold: true, fontFace: H, color: ORANGE });
  s.addText(leva.map((t, i) => ({ text: t, options: { bullet: true, breakLine: i < leva.length - 1, paraSpaceAfter: 6 } })),
    { isTextBox: true, x: 0.5, y: 1.5, w: 4.4, h: 3.5, fontSize: 12.5, fontFace: B, color: "E4E7EB", margin: 0, valign: "top" });
  T(s, "Não prova", { x: 5.4, y: 1.1, w: 4.1, h: 0.35, fontSize: 16, bold: true, fontFace: H, color: "9AA5B1" });
  s.addText(lim.map((t, i) => ({ text: t, options: { bullet: true, breakLine: i < lim.length - 1, paraSpaceAfter: 6 } })),
    { isTextBox: true, x: 5.4, y: 1.5, w: 4.1, h: 3.5, fontSize: 12.5, fontFace: B, color: "CBD2D9", margin: 0, valign: "top" });
  foot(s, "PROTOCOLO-EXPERIMENTAL.md · README.md · tudo reproduzível com um comando: bash rodar_experimento.sh", "9AA5B1");
  s.addNotes("35s. O que fica para a Tractian: a bancada, o gate, a segurança em código e duas recomendações testadas. E o que não provo: n=5, dados sintéticos, juiz refutado. Refutar a própria hipótese e registrar é parte do método. Obrigado.");
}

const out = path.join(__dirname, "apresentacao-case.pptx");
pres.writeFile({ fileName: out }).then(() => console.log("ok", out));
