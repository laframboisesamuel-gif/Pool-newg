(function () {
  // Format actuel de data.js : un seul objet de saison (window.POOL_DATA).
  // Format futur accepté sans casser la génération automatique :
  // { saisonCourante: "2027-28", saisons: { "2026-27": {...}, "2027-28": {...} } }
  var raw = window.POOL_DATA;
  var saisons = {};
  if (raw.saisons) {
    saisons = raw.saisons;
  } else if (raw.saison) {
    saisons[raw.saison] = raw;
  }
  var saisonCourante = raw.saisonCourante || raw.saison || Object.keys(saisons).sort().pop();

  function fmt(n, dec) {
    return n.toFixed(dec).replace(".", ",");
  }
  function rythme(dg) { return dg.points / dg.pj; }
  function esc(s) {
    return String(s).replace(/[&<>"']/g, function (c) {
      return { "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c];
    });
  }
  function saisonLabel(code) {
    var m = /^(\d{4})-(\d{2})$/.exec(code || "");
    return m ? m[1] + "-" + (parseInt(m[1], 10) + 1) : code;
  }
  function dateLabel(iso) {
    var mois = ["janvier", "février", "mars", "avril", "mai", "juin",
      "juillet", "août", "septembre", "octobre", "novembre", "décembre"];
    var m = /^(\d{4})-(\d{2})-(\d{2})$/.exec(iso || "");
    if (!m) return iso || "";
    return parseInt(m[3], 10) + " " + mois[parseInt(m[2], 10) - 1] + " " + m[1];
  }
  // Dernier import : horodatage de génération inscrit par le générateur
  // (heure de Toronto, lu tel quel sans conversion). Repli sur la date de
  // photo pour les data.js générés avant l'ajout de l'horodatage.
  function majLabel(data) {
    var m = /^(\d{4}-\d{2}-\d{2})T(\d{2}):(\d{2})/.exec(data.genereLe || "");
    if (m) {
      return "Stats mises à jour à " + parseInt(m[2], 10) + " h " + m[3] +
        ", le " + dateLabel(m[1]);
    }
    if (data.photo) return "Stats mises à jour le " + data.photo;
    if (data.coupure) return "Stats mises à jour le " + dateLabel(data.coupure);
    return "";
  }

  // Sélecteur de saison : saisons avec données seulement, plus la prochaine
  // saison en option inactive tant qu'elle n'a pas de données.
  var select = document.getElementById("saison-select");
  var codes = Object.keys(saisons).sort().reverse();
  codes.forEach(function (code) {
    var opt = document.createElement("option");
    opt.value = code;
    opt.textContent = saisonLabel(code);
    select.appendChild(opt);
  });
  var derniere = codes[0];
  var mDerniere = /^(\d{4})-(\d{2})$/.exec(derniere || "");
  if (mDerniere) {
    var anneeSuivante = parseInt(mDerniere[1], 10) + 1;
    var codeSuivant = anneeSuivante + "-" + String((anneeSuivante + 1) % 100).padStart(2, "0");
    if (!saisons[codeSuivant]) {
      var optFuture = document.createElement("option");
      optFuture.value = codeSuivant;
      optFuture.textContent = saisonLabel(codeSuivant) + " (à venir)";
      optFuture.disabled = true;
      select.insertBefore(optFuture, select.firstChild);
    }
  }
  select.value = saisonCourante;
  select.addEventListener("change", function () {
    if (saisons[select.value]) render(saisons[select.value]);
  });

  function render(data) {
    var dgs = data.dgs.slice().sort(function (a, b) { return b.points - a.points; });
    var leader = dgs[0];

    document.getElementById("maj").textContent = majLabel(data);
    document.getElementById("plafond").textContent = fmt(data.plafond, 1);

    // Sommaire : classement de saison
    document.getElementById("classement-body").innerHTML = dgs.map(function (dg, i) {
      var ecart = leader.points - dg.points;
      var rang = i + 1;
      var medaille = rang === 1 ? " rank-gold" : rang === 2 ? " rank-silver" :
        rang === 3 ? " rank-bronze" : "";
      return "<tr>" +
        '<td class="rank-cell"><span class="rank-circle' + medaille + '">' + rang + "</span></td>" +
        '<td class="name-cell">' + esc(dg.nom) +
          '<div class="bar"><i style="width:' + Math.round(dg.points / leader.points * 100) + '%"></i></div></td>' +
        '<td class="pts-cell">' + dg.points + "</td>" +
        "<td>" + dg.pj + "</td>" +
        "<td>" + fmt(rythme(dg), 2) + "</td>" +
        "<td>" + (ecart === 0 ? "-" : "-" + ecart) + "</td></tr>";
    }).join("");

    // La soirée, sous le classement. Sans données de soirée dans
    // data.js, la section reste cachée.
    var soiree = data.soiree;
    var soireeEl = document.getElementById("soiree");
    if (soiree && soiree.classement && soiree.joueurs) {
      soireeEl.hidden = false;
      document.getElementById("soiree-date").textContent = soiree.dateLabel;

      // Rangs de compétition, égalités au même rang.
      var rangSoiree = {};
      soiree.classement.forEach(function (row, i) {
        rangSoiree[row.nom] = i > 0 && row.points === soiree.classement[i - 1].points
          ? rangSoiree[soiree.classement[i - 1].nom] : i + 1;
      });
      document.getElementById("soiree-classement-body").innerHTML =
        soiree.classement.map(function (row) {
          return '<tr' + (row.nom === "Sam" ? ' class="me"' : "") + ">" +
            '<td class="name-cell">' + rangSoiree[row.nom] + " · " + esc(row.nom) + "</td>" +
            '<td class="pts-cell">' + row.points + "</td>" +
            "<td>" + row.mj + "</td>" +
            "<td>" + (row.mj ? fmt(row.points / row.mj, 2) : "-") + "</td></tr>";
        }).join("");

      var termines = 0, enCours = 0, aVenir = 0;
      document.getElementById("soiree-matchs").innerHTML = soiree.matchs.map(function (m) {
        if (/^Final/.test(m.statut)) termines++;
        else if (m.statut === m.heure) aVenir++;
        else enCours++;
        var score = m.scoreVisiteur == null ? "" :
          " " + m.scoreVisiteur + " - " + m.scoreLocal + " ";
        return '<div class="match"><span>' + esc(m.visiteur) + score + esc(m.local) +
          '</span><span class="match-statut">' + esc(m.statut) + "</span></div>";
      }).join("");
      document.getElementById("soiree-matchs-synthese").textContent =
        soiree.matchs.length + " matchs au calendrier · " + termines +
        " terminés · " + enCours + " en cours · " + aVenir + " à venir";

      var ordrePastilles = ["Sam", "Max", "Marco", "Jé", "Alex", "Raf", "Gab", "Dan"];
      var parNom = {};
      soiree.classement.forEach(function (row) { parNom[row.nom] = row; });
      var totalSoiree = soiree.classement.reduce(function (s, r) { return s + r.points; }, 0);
      var chipsSoiree = document.getElementById("soiree-chips");
      chipsSoiree.innerHTML = "";

      function eveningStat(label, value, sub) {
        return '<div class="stat"><div class="label">' + label + '</div><div class="value">' +
          value + '</div><div class="stat-sub">' + sub + "</div></div>";
      }
      function playerRows(rows) {
        return rows.map(function (p) {
          var posLabel = { "A": "Attaquant", "D": "Défenseur", "G": "Gardien", "Éq": "Équipe" }[p.pos] || p.pos;
          var sub = posLabel + " · " + esc(p.club) +
            (p.detail ? " · " + esc(p.detail) : "") +
            (!p.joue ? " · " + esc(p.heure) + " c. " + esc(p.adversaire) : "");
          var bv = p.pos === "G" ? (p.victoires || "-") : (p.buts == null ? "-" : p.buts);
          var ad = p.pos === "G" ? (p.defaitesProlongation || "-") : (p.passes == null ? "-" : p.passes);
          var tdcBl = p.pos === "G" ? (p.blanchissage || "-") : (p.tourDuChapeau || "-");
          var teinte = p.pos === "D" ? " row-def" : p.pos === "G" ? " row-goalie" :
            p.pos === "Éq" ? " row-team" : "";
          return '<tr class="' + teinte.trim() + '">' +
            '<td class="left player-cell">' + esc(p.nom) +
              '<span class="player-sub">' + sub + "</span></td>" +
            "<td>" + bv + "</td><td>" + ad + "</td><td>" + tdcBl + "</td>" +
            '<td class="pts-cell">' + p.points + "</td>" +
            "<td>" + (p.tirs == null ? "-" : p.tirs) + "</td>" +
            '<td class="tg-cell">' + esc(p.tg || p.statut) + "</td></tr>";
        }).join("");
      }
      function playerTable(title, rows, emptyLabel) {
        var head = '<h3 class="roster-title">' + title + "</h3>";
        if (!rows.length) return head + '<p class="empty">' + emptyLabel + "</p>";
        return head + '<div class="card"><table class="evening-players">' +
          '<colgroup><col class="p-name"><col><col><col><col><col><col class="p-tg"></colgroup>' +
          "<thead><tr><th class=\"left\">Joueur</th><th>B / V</th><th>A / D</th>" +
          "<th>TDC</th><th>PTS</th><th>Tirs</th><th>TG</th></tr></thead>" +
          "<tbody>" + playerRows(rows) + "</tbody></table></div>";
      }
      function showSoireeDg(nom) {
        var row = parNom[nom];
        var dgSaison = dgs.filter(function (d) { return d.nom === nom; })[0];
        var rang = rangSoiree[nom];
        document.getElementById("soiree-resume").textContent =
          totalSoiree + " points ce soir : " + row.points + " points pour " + nom +
          ", au " + rang + (rang === 1 ? "er" : "e") + " rang de la soirée";
        var ecartSaison = dgSaison.nom === leader.nom
          ? eveningStat("Écart · saison", "Meneur",
              "+" + (leader.points - dgs[1].points) + " points sur " + dgs[1].nom)
          : eveningStat("Écart · saison", "-" + (leader.points - dgSaison.points) + " pts",
              dgSaison.points + " points, " + dgSaison.pj + " MJ");
        document.getElementById("soiree-stats").innerHTML =
          eveningStat("Pts · soirée", row.points, rang + (rang === 1 ? "er" : "e") + " rang") +
          eveningStat("M · soirée", row.mj, "matchs joués") +
          eveningStat("Pts/m · soirée", row.mj ? fmt(row.points / row.mj, 2) : "-", "ce soir-là seulement") +
          ecartSaison;
        var joueursDg = soiree.joueurs.filter(function (p) { return p.dg === nom; });
        document.getElementById("soiree-joueurs").innerHTML =
          playerTable("Alignement",
            joueursDg.filter(function (p) { return p.groupe === "jeu"; }),
            "Aucun joueur de l'alignement n'a joué.") +
          playerTable("Banc",
            joueursDg.filter(function (p) { return p.groupe === "banc"; }),
            "Aucun joueur du banc n'a joué.") +
          playerTable("Prospects",
            joueursDg.filter(function (p) { return p.groupe === "prospects"; }),
            "Aucun prospect n'a joué.");
        Array.prototype.forEach.call(chipsSoiree.children, function (btn) {
          btn.setAttribute("aria-selected", btn.dataset.dg === nom ? "true" : "false");
        });
      }
      ordrePastilles.filter(function (nom) { return parNom[nom]; }).forEach(function (nom) {
        var btn = document.createElement("button");
        btn.dataset.dg = nom;
        btn.setAttribute("role", "tab");
        btn.innerHTML = esc(nom) + ' <span class="chip-pts">' + parNom[nom].points + "</span>";
        btn.addEventListener("click", function () { showSoireeDg(nom); });
        chipsSoiree.appendChild(btn);
      });
      showSoireeDg(parNom.Sam ? "Sam" : soiree.classement[0].nom);
    } else {
      soireeEl.hidden = true;
    }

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
        '<td class="left picks">' + (dg.choix2027.map(esc).join(", ") || "-") + "</td>" +
        '<td class="left picks">' + (dg.choix2028.map(esc).join(", ") || "-") + "</td></tr>";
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
    chips.innerHTML = "";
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
    var masses = dgs.slice().sort(function (a, b) { return a.masse - b.masse; });
    var masseMin = masses[0];
    var masseMax = masses[masses.length - 1];
    function showDg(dg, rang) {
      var rangMasse = masses.slice().reverse().findIndex(function (d) {
        return d.nom === dg.nom;
      }) + 1;
      var positionMasse = masseMax.masse === masseMin.masse ? 50 :
        Math.max(0, Math.min(100,
          (dg.masse - masseMin.masse) / (masseMax.masse - masseMin.masse) * 100));
      detail.innerHTML =
        "<h2>" + esc(dg.nom) + "</h2>" +
        '<p class="sub">' + rang + (rang === 1 ? "er" : "e") + " au classement · " +
          (rang === 1 ? "en tête" : (leader.points - dg.points) + " pts derrière " + esc(leader.nom)) +
          " · Équipe " + esc(dg.equipe) + "</p>" +
        '<div class="masse-panel">' +
          '<div class="masse-head"><span class="masse-label">Masse salariale</span>' +
          '<span class="masse-rank">' + rangMasse + (rangMasse === 1 ? "er" : "e") +
            " / " + dgs.length + "</span></div>" +
          '<div class="masse-value">' + fmt(dg.masse, 1) + " M$</div>" +
          '<div class="masse-range"><i style="left:' + positionMasse + '%"></i></div>' +
          '<div class="masse-minmax">' +
            "<span>Min <strong>" + fmt(masseMin.masse, 1) + " M$</strong> · " +
              esc(masseMin.nom) + "</span>" +
            '<span class="masse-max">Max <strong>' + fmt(masseMax.masse, 1) +
              " M$</strong> · " + esc(masseMax.nom) + "</span>" +
          "</div>" +
        "</div>" +
        '<div class="stats">' +
          stat("Points", dg.points) +
          stat("Pts/m", fmt(rythme(dg), 2)) +
          stat("PJ", dg.pj) +
          stat("Marge", fmt(data.plafond - dg.masse, 1) + " M$") +
          stat("Changements utilisés", dg.changements) +
          stat("Crédits 2027", dg.credits2027) +
        "</div>" +
        rosterTable("Sur le jeu", dg.alignement.jeu) +
        rosterTable("Banc", dg.alignement.banc) +
        rosterTable("LTIR", dg.alignement.ltir);
      Array.prototype.forEach.call(chips.children, function (btn) {
        btn.setAttribute("aria-selected", btn.dataset.dg === dg.nom ? "true" : "false");
      });
    }
    var ordreDg = ["Sam", "Max", "Marco", "Jé", "Alex", "Raf", "Gab", "Dan"];
    ordreDg.forEach(function (nom) {
      var rang = dgs.findIndex(function (d) { return d.nom === nom; });
      if (rang < 0) return;
      var dg = dgs[rang];
      var btn = document.createElement("button");
      btn.textContent = dg.nom;
      btn.dataset.dg = dg.nom;
      btn.setAttribute("role", "tab");
      btn.addEventListener("click", function () { showDg(dg, rang + 1); });
      chips.appendChild(btn);
    });
    showDg(dgs[0], 1);
  }

  // Onglets
  var tabButtons = document.querySelectorAll(".tabs button");
  Array.prototype.forEach.call(tabButtons, function (btn) {
    btn.addEventListener("click", function () {
      Array.prototype.forEach.call(tabButtons, function (b) {
        b.setAttribute("aria-selected", b === btn ? "true" : "false");
      });
      ["sommaire", "dgs", "actifs", "historique"].forEach(function (name) {
        document.getElementById("tab-" + name).hidden = name !== btn.dataset.tab;
      });
      window.scrollTo(0, 0);
    });
  });

  var backTop = document.getElementById("back-top");
  function toggleBackTop() {
    var visible = window.scrollY > 500;
    backTop.hidden = false;
    backTop.classList.toggle("visible", visible);
  }
  window.addEventListener("scroll", toggleBackTop, { passive: true });
  backTop.addEventListener("click", function () {
    window.scrollTo({ top: 0, behavior: "smooth" });
  });
  toggleBackTop();

  render(saisons[saisonCourante]);
})();
