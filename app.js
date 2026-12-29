(function () {
  var data = window.POOL_DATA;
  var dgs = data.dgs.slice().sort(function (a, b) { return b.points - a.points; });
  var leader = dgs[0];

  function fmt(n, dec) {
    return n.toFixed(dec).replace(".", ",");
  }
  function rythme(dg) { return dg.points / dg.pj; }

  document.getElementById("saison").textContent = data.saison;
  document.getElementById("photo").textContent = data.photo;
  document.getElementById("source").textContent = data.source + ".";
  document.getElementById("plafond").textContent = fmt(data.plafond, 1);

  // Podium : 2e, 1er, 3e
  var order = [dgs[1], dgs[0], dgs[2]];
  var ranks = ["2e", "1er", "3e"];
  document.getElementById("podium").innerHTML = order.map(function (dg, i) {
    return '<div class="place' + (i === 1 ? " first" : "") + '">' +
      '<div class="rank">' + ranks[i] + '</div>' +
      '<div class="name">' + dg.nom + '</div>' +
      '<div class="pts"><strong>' + dg.points + '</strong> pts · ' + fmt(rythme(dg), 2) + '/match</div>' +
      "</div>";
  }).join("");

  // Classement
  document.getElementById("classement-body").innerHTML = dgs.map(function (dg, i) {
    var ecart = leader.points - dg.points;
    return '<tr' + (i === 0 ? ' class="leader"' : "") + ">" +
      '<td class="rank-cell">' + (i + 1) + "</td>" +
      '<td class="name-cell">' + dg.nom +
        '<div class="bar"><i style="width:' + Math.round(dg.points / leader.points * 100) + '%"></i></div></td>' +
      '<td class="pts-cell">' + dg.points + "</td>" +
      "<td>" + dg.pj + "</td>" +
      "<td>" + fmt(rythme(dg), 2) + "</td>" +
      "<td>" + (ecart === 0 ? "—" : "-" + ecart) + "</td></tr>";
  }).join("");

  // Actifs, triés par crédits décroissants
  var actifs = dgs.slice().sort(function (a, b) { return b.credits2027 - a.credits2027; });
  document.getElementById("actifs-body").innerHTML = actifs.map(function (dg) {
    return "<tr>" +
      '<td class="name-cell">' + dg.nom + "</td>" +
      "<td>" + fmt(dg.masse, 1) + " M$</td>" +
      "<td>" + fmt(data.plafond - dg.masse, 1) + " M$</td>" +
      "<td>" + dg.changements + "</td>" +
      '<td class="pts-cell">' + dg.credits2027 + "</td></tr>";
  }).join("");

  // Fiches DG
  var chips = document.getElementById("dg-chips");
  var detail = document.getElementById("dg-detail");
  function showDg(dg, rang) {
    detail.innerHTML =
      "<h2>" + dg.nom + "</h2>" +
      '<p class="sub">' + rang + (rang === 1 ? "er" : "e") + " au classement · " +
        (rang === 1 ? "en tête" : (leader.points - dg.points) + " pts derrière " + leader.nom) + "</p>" +
      '<div class="stats">' +
        stat("Points", dg.points) +
        stat("Pts / match", fmt(rythme(dg), 2)) +
        stat("Matchs joués (PJ)", dg.pj) +
        stat("Semaine 13", dg.semaine13 + " pts") +
        stat("Masse salariale", fmt(dg.masse, 1) + " M$") +
        stat("Crédits 2027", dg.credits2027) +
      "</div>";
    Array.prototype.forEach.call(chips.children, function (btn) {
      btn.setAttribute("aria-selected", btn.textContent === dg.nom ? "true" : "false");
    });
  }
  function stat(label, value) {
    return '<div class="stat"><div class="label">' + label + '</div><div class="value">' + value + "</div></div>";
  }
  dgs.forEach(function (dg, i) {
    var btn = document.createElement("button");
    btn.textContent = dg.nom;
    btn.setAttribute("role", "tab");
    btn.addEventListener("click", function () { showDg(dg, i + 1); });
    chips.appendChild(btn);
  });
  showDg(dgs[0], 1);

  // Onglets
  var tabButtons = document.querySelectorAll(".tabs button");
  Array.prototype.forEach.call(tabButtons, function (btn) {
    btn.addEventListener("click", function () {
      Array.prototype.forEach.call(tabButtons, function (b) {
        b.setAttribute("aria-selected", b === btn ? "true" : "false");
      });
      ["classement", "dgs", "actifs"].forEach(function (name) {
        document.getElementById("tab-" + name).hidden = name !== btn.dataset.tab;
      });
    });
  });
})();
