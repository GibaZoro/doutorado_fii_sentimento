const fs = require("fs");
const html = fs.readFileSync(process.argv[2], "utf8");
const m = html.match(/<script id="nucleo">([\s\S]*?)<\/script>/);
const mod = { exports: {} };
new Function("module", m[1])(mod);
const N = mod.exports;
let n = 0;
const assert = (c, t) => { n++; if (!c) { console.error("FALHOU:", t); process.exit(1); } };
assert(N.pendencias({}).join() === "Q1", "vazio exige Q1");
assert(N.pendencias({ q1: "CORTADA" }).length === 0, "CORTADA completa");
assert(N.pendencias({ q1: "OK" }).join() === "Q2,Q3,Q4,Q5", "OK exige Q2-Q5");
const cheio = { q1: "OK", q2: "CORPO", q3: "FACTUAL", q4: "NEUTRA", q5: "NAO_PROSPECTIVA" };
assert(N.pendencias(cheio).length === 0, "completo");
// FORA_DO_TEMA: so Q1 e Q2
assert(N.pendencias({ q1: "OK", q2: "FORA_DO_TEMA" }).length === 0, "FORA_DO_TEMA completa sem Q3-Q5");
assert(!N.aplicavel("q3", { q1: "OK", q2: "FORA_DO_TEMA" }) && !N.aplicavel("q5", { q1: "OK", q2: "FORA_DO_TEMA" }), "Q3-Q5 inaplicaveis");
assert(N.aplicavel("q2", { q1: "OK", q2: "FORA_DO_TEMA" }), "Q2 aplicavel com FORA_DO_TEMA");
assert(!N.aplicavel("q2", { q1: "GRUDADAS" }), "Q2 inaplicavel sem Q1 OK");
assert(N.motivoInativa("q3", { q1: "OK", q2: "FORA_DO_TEMA" }) === "não se aplica com FORA_DO_TEMA", "motivo FORA");
assert(N.motivoInativa("q3", { q1: "CORTADA" }) === "só quando Q1 = OK", "motivo Q1");
// INCERTO guardado em Q4, depois FORA_DO_TEMA: nao exige observacao
assert(N.pendencias(Object.assign({}, cheio, { q2: "FORA_DO_TEMA", q4: "INCERTO" })).length === 0, "INCERTO inaplicavel");
assert(N.pendencias(Object.assign({}, cheio, { q4: "INCERTO" })).length === 1, "INCERTO sem obs");
assert(N.pendencias(Object.assign({}, cheio, { q2: "INCERTO", observacao: "x" })).length === 0, "Q2 INCERTO com obs");
const dados = [{ item: "1", verificacao: "aa" }, { item: "2", verificacao: "bb" }, { item: "3", verificacao: "cc" }];
const est = { "1": Object.assign({}, cheio, { q2: "FORA_DO_TEMA", q4: "POSITIVA" }), "2": cheio,
              "3": Object.assign({}, cheio, { q1: "CORTADA" }) };
const csv = N.gerarCSV(dados, est, "padrao_A", "v2:abc");
const L = csv.slice(1).split("\r\n");
assert(csv.charCodeAt(0) === 0xfeff, "BOM");
assert(L[1] === '"padrao_A","1","aa","OK","FORA_DO_TEMA","","","","","","v2:abc"', "linha FORA_DO_TEMA: " + L[1]);
assert(L[2].startsWith('"padrao_A","2","bb","OK","CORPO","FACTUAL","NEUTRA","NAO_PROSPECTIVA"'), "linha completa");
assert(L[3] === '"padrao_A","3","cc","CORTADA","","","","","","","v2:abc"', "linha CORTADA");
const esperado = { q1: ["OK","CORTADA","GRUDADAS","ILEGIVEL","INCERTO"],
  q2: ["CORPO","NOTA_FONTE","ITEM_LISTA","DEFINICAO","AVISO_LEGAL","OUTRO","FORA_DO_TEMA","INCERTO"],
  q3: ["AVALIATIVA","FACTUAL","INCERTO"], q4: ["POSITIVA","NEGATIVA","NEUTRA","MISTA","INCERTO"],
  q5: ["PROSPECTIVA","NAO_PROSPECTIVA","INCERTO"] };
for (const q of N.PERGUNTAS) assert(JSON.stringify(q.rotulos.map(x => x[0])) === JSON.stringify(esperado[q.id]), "rotulos " + q.id);
console.log("NUCLEO_JS_V2: APROVADO (" + n + " verificacoes)");
