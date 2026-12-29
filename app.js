(function () {
  var data = window.POOL_DATA;
  var dgs = data.dgs.slice().sort(function (a, b) { return b.points - a.points; });
  var leader = dgs[0];

  function fmt(n, dec) {
    return n.toFixed(dec).replace(".", ",");
  }
  function rythme(dg) { return dg.points / dg.pj; }
  function esc(s) {
    return String(s).replace(/[&<>"']/g, function (c) {
      return { "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c];
    });
  }

  document.getElementById("saison").textContent = data.saison;
  document.getElementById("photo").textContent = data.photo;
  document.getElementById("source").textContent = data.source;
  document.getElementById("plafond").textContent = fmt(data.plafond, 1);

  // Podium : 2e, 1er, 3e
  var order = [dgs[1], dgs[0], dgs[2]];
  var ranks = ["2e", "1er", "3e"];
  document.getElementById("podium").innerHTML = order.map(function (dg, i) {
    return '<div class="place' + (i === 1 ? " first" : "") + '">' +
      '<div class="rank">' + ranks[i] + '</div>' +
      '<div class="name">' + esc(dg.nom) + '</div>' +
      '<div class="pts"><strong>' + dg.points + '</strong> pts · ' + fmt(rythme(dg), 2) + '/match</div>' +
      "</div>";
  }).join("");

  // Classement
  document.getElementById("classement-body").innerHTML = dgs.map(function (dg, i) {
    var ecart = leader.points - dg.points;
    return '<tr' + (i === 0 ? ' class="leader"' : "") + ">" +
      '<td class="rank-cell">' + (i + 1) + "</td>" +
      '<td class="name-cell">' + esc(dg.nom) +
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
      '<td class="name-cell">' + esc(dg.nom) + "</td>" +
      "<td>" + fmt(dg.masse, 1) + " M$</td>" +
      "<td>" + fmt(data.plafond - dg.masse, 1) + " M$</td>" +
      "<td>" + dg.changements + "</td>" +
      '<td class="pts-cell">' + dg.credits2027 + "</td></tr>";
  }).join("");

  // Choix de repêchage, dans l'ordre du classement
  document.getElementById("choix-body").innerHTML = dgs.map(function (dg) {
    return "<tr>" +
      '<td class="name-cell">' + esc(dg.nom) + "</td>" +
      '<td class="left picks">' + (dg.choix2027.map(esc).join(", ") || "—") + "</td>" +
      '<td class="left picks">' + (dg.choix2028.map(esc).join(", ") || "—") + "</td></tr>";
  }).join("");

  // Historique des mouvements
  document.getElementById("historique-list").innerHTML = data.historique.map(function (m) {
    return "<li>" +
      '<div class="h-head"><span class="h-type">' + esc(m.type) + "</span>" +
      '<span class="h-date">' + esc(m.dateLabel) + "</span></div>" +
      '<div class="h-title">' + esc(m.titre) + "</div>" +
      '<div class="h-detail">' + esc(m.detail) + "</div></li>";
  }).join("");

  // Fiches DG avec alignement
  var chips = document.getElementById("dg-chips");
  var detail = document.getElementById("dg-detail");
  function stat(label, value) {
    return '<div class="stat"><div class="label">' + label + '</div><div class="value">' + value + "</div></div>";
  }
  function rosterTable(title, rows) {
    if (!rows.length) return "";
    return '<h3 class="roster-title">' + title + "</h3>" +
      '<table class="roster"><thead><tr>' +
      '<th class="left">Joueur</th><th>Pos</th><th>PJ</th><th>Pts</th></tr></thead><tbody>' +
      rows.map(function (p) {
        return "<tr>" +
          '<td class="left">' + esc(p.nom) +
            (p.salaire != null ? '<span class="salary">' + fmt(p.salaire, 1) + " M$</span>" : "") +
          "</td><td>" + esc(p.pos) + "</td><td>" + p.pj +
          '</td><td class="pts-cell">' + p.points + "</td></tr>";
      }).join("") +
      "</tbody></table>";
  }
  function showDg(dg, rang) {
    detail.innerHTML =
      "<h2>" + esc(dg.nom) + "</h2>" +
      '<p class="sub">' + rang + (rang === 1 ? "er" : "e") + " au classement · " +
        (rang === 1 ? "en tête" : (leader.points - dg.points) + " pts derrière " + esc(leader.nom)) +
        " · Équipe " + esc(dg.equipe) + "</p>" +
      '<div class="stats">' +
        stat("Points", dg.points) +
        stat("Pts / match", fmt(rythme(dg), 2)) +
        stat("Matchs joués (PJ)", dg.pj) +
        stat("Masse salariale", fmt(dg.masse, 1) + " M$") +
        stat("Changements utilisés", dg.changements) +
        stat("Crédits 2027", dg.credits2027) +
      "</div>" +
      rosterTable("Sur le jeu", dg.alignement.jeu) +
      rosterTable("Banc", dg.alignement.banc) +
      rosterTable("LTIR", dg.alignement.ltir) +
      '<p class="note">PJ et points : matchs sur le jeu pour ce DG cette saison, calcul maison.</p>';
    Array.prototype.forEach.call(chips.children, function (btn) {
      btn.setAttribute("aria-selected", btn.textContent === dg.nom ? "true" : "false");
    });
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
      ["classement", "dgs", "actifs", "historique"].forEach(function (name) {
        document.getElementById("tab-" + name).hidden = name !== btn.dataset.tab;
      });
    });
  });
})();
