import sys
src, dst = sys.argv[1], sys.argv[2]
h = open(src, encoding="utf-8").read()
teste = r'''
<pre id="resultado"></pre>
<script>
(async () => {
  const R = {}; const tecla = k => document.dispatchEvent(new KeyboardEvent("keydown", { key: k, bubbles: true }));
  try { localStorage.clear(); } catch (e) {}
  R.diretrizes_abertas_no_inicio = !document.getElementById("sobre").hidden;
  document.getElementById("fecharDiretrizes").click();
  R.diretrizes_fechadas = document.getElementById("sobre").hidden;
  // item 1: OK, CORPO, FACTUAL, NEUTRA, NAO_PROSPECTIVA so com teclas
  ["1","1","2","3","2"].forEach(tecla);
  R.item1 = Object.assign({}, estado[DADOS[0].item]); delete R.item1.atualizado_em;
  R.item1_estado = document.getElementById("estadoItem").textContent;
  tecla("ArrowRight");
  tecla("2");  // CORTADA
  R.item2 = estado[DADOS[1].item].q1;
  R.item2_botoes_q2_desativados = [...document.querySelectorAll(".q")][1].querySelectorAll("button:disabled").length;
  R.item2_estado = document.getElementById("estadoItem").textContent;
  tecla("ArrowRight");
  // item 3: clique Q1 OK e Q4 INCERTO
  const qs = () => [...document.querySelectorAll(".q")];
  qs()[0].querySelectorAll("button")[0].click();
  qs()[3].querySelectorAll("button")[4].click();
  R.item3_pend_sem_obs = document.getElementById("estadoItem").textContent;
  R.foco_obs = document.activeElement && document.activeElement.id;
  ["1","2","1"].forEach(tecla);   // ativa volta para Q2 (CORPO), Q3 (AVALIATIVA), Q5 (PROSPECTIVA)
  const obs = document.getElementById("obs"); obs.value = "duvida sobre o efeito"; obs.dispatchEvent(new Event("input"));
  R.item3 = Object.assign({}, estado[DADOS[2].item]); delete R.item3.atualizado_em;
  R.item3_estado = document.getElementById("estadoItem").textContent;
  // download com pendencias
  document.getElementById("baixar").click();
  R.msg_incompleto = document.getElementById("msg").textContent;
  // completar o resto com CORTADA
  for (let k = 3; k < DADOS.length; k++) { tecla("ArrowRight"); tecla("2"); }
  R.progresso = document.getElementById("progresso").textContent;
  // salvar no navegador
  R.salvo = JSON.parse(localStorage.getItem(CHAVE) || "{}")[DADOS[0].item].q5;
  let blob = null; const orig = URL.createObjectURL; URL.createObjectURL = b => { blob = b; return "blob:teste"; };
  HTMLAnchorElement.prototype.click = function () { R.download = this.download; };
  document.getElementById("baixar").click();
  R.msg_final = document.getElementById("msg").textContent;
  const t = await blob.text();
  R.csv_linhas = t.split("\r\n").slice(0, 4);
  R.csv_n = t.split("\r\n").length;
  document.getElementById("resultado").textContent = "RESULTADO " + JSON.stringify(R);
})().catch(e => { document.getElementById("resultado").textContent = "ERRO " + e + " " + e.stack; });
</script>
'''
h = h.replace("</body>", teste + "</body>")
open(dst, "w", encoding="utf-8").write(h)
