const fs = require("fs");
const html = fs.readFileSync(process.argv[2], "utf8");
const m = html.match(/<script id="nucleo">([\s\S]*?)<\/script>/);
const mod = { exports: {} };
new Function("module", m[1])(mod);
const N = mod.exports;
const assert = (c, t) => { if (!c) { console.error("FALHOU:", t); process.exit(1); } };
// q1 obrigatoria
assert(N.pendencias({}).join() === "Q1", "vazio exige Q1");
// Q1 != OK: so q1
assert(N.pendencias({ q1: "CORTADA" }).length === 0, "CORTADA completa");
// Q1 OK exige q2..q5
assert(N.pendencias({ q1: "OK" }).join() === "Q2,Q3,Q4,Q5", "OK exige Q2-Q5");
const cheio = { q1: "OK", q2: "CORPO", q3: "FACTUAL", q4: "NEUTRA", q5: "NAO_PROSPECTIVA" };
assert(N.pendencias(cheio).length === 0, "completo");
// INCERTO exige observacao
assert(N.pendencias(Object.assign({}, cheio, { q4: "INCERTO" })).length === 1, "INCERTO sem obs");
assert(N.pendencias(Object.assign({}, cheio, { q4: "INCERTO", observacao: "  " })).length === 1, "INCERTO obs em branco");
assert(N.pendencias(Object.assign({}, cheio, { q4: "INCERTO", observacao: "duvida" })).length === 0, "INCERTO com obs");
assert(N.pendencias({ q1: "INCERTO" }).length === 1 && N.pendencias({ q1: "INCERTO", observacao: "x" }).length === 0, "Q1 INCERTO");
// INCERTO em Q2 guardado, mas Q1 mudou para CORTADA: nao exige obs
assert(N.pendencias(Object.assign({}, cheio, { q1: "CORTADA", q2: "INCERTO" })).length === 0, "Q2 inaplicavel");
// comRotulo nao muta e grava hora
const a = { q1: "OK" }; const b = N.comRotulo(a, "q2", "CORPO", "2026-11-14T00:00:00Z");
assert(!a.q2 && b.q2 === "CORPO" && b.atualizado_em, "comRotulo");
// CSV: Q2-Q5 em branco quando Q1 != OK, aspas, BOM, CRLF
const dados = [{ item: "1", verificacao: "aa" }, { item: "2", verificacao: "bb" }];
const est = { "1": Object.assign({}, cheio, { q1: "GRUDADAS", observacao: 'diz "x"' }), "2": cheio };
const csv = N.gerarCSV(dados, est, "calibracao_B", "v1:abc");
assert(csv.charCodeAt(0) === 0xfeff, "BOM");
const L = csv.slice(1).split("\r\n");
assert(L[0] === N.CABECALHO_CSV.map(c => '"' + c + '"').join(","), "cabecalho");
assert(L[1] === '"calibracao_B","1","aa","GRUDADAS","","","","","diz ""x""","","v1:abc"', "linha 1: " + L[1]);
assert(L[2].startsWith('"calibracao_B","2","bb","OK","CORPO","FACTUAL","NEUTRA","NAO_PROSPECTIVA"'), "linha 2");
assert(L.length === 4 && L[3] === "", "fim CRLF");
// rotulos unicos por pergunta e INCERTO em todas
for (const q of N.PERGUNTAS) { const r = q.rotulos.map(x => x[0]); assert(new Set(r).size === r.length && r.includes("INCERTO"), q.id); assert(r.length <= 7, "atalho 1-7"); }
console.log("NUCLEO_JS: APROVADO");
