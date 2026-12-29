// Photo du pool. Ce fichier est la seule source de données de l'app :
// les passes de rafraîchissement le réécrivent, puis le site se redéploie.
// Aucune donnée personnelle : prénoms des DG et chiffres du pool seulement.
window.POOL_DATA = {
  saison: "2026-27",
  photo: "29 décembre 2026, au matin",
  source: "PoolExpert, concordance exacte à la passe de 3 h",
  plafond: 156.0,
  // points / PJ : classement après la soirée du 28 décembre 2026
  // masse : en millions, changements : utilisés, credits2027, semaine13 : points
  dgs: [
    { nom: "Sam",   points: 677, pj: 558, masse: 154.1, changements: 4, credits2027: 205, semaine13: 32 },
    { nom: "Max",   points: 644, pj: 531, masse: 155.9, changements: 3, credits2027: 110, semaine13: 37 },
    { nom: "Gab",   points: 636, pj: 539, masse: 153.2, changements: 4, credits2027: 91,  semaine13: 33 },
    { nom: "Alex",  points: 589, pj: 570, masse: 130.7, changements: 0, credits2027: 334, semaine13: 31 },
    { nom: "Marco", points: 511, pj: 528, masse: 121.8, changements: 3, credits2027: 84,  semaine13: 29 },
    { nom: "Dan",   points: 504, pj: 523, masse: 143.5, changements: 3, credits2027: 257, semaine13: 17 },
    { nom: "Jé",    points: 487, pj: 543, masse: 151.0, changements: 3, credits2027: 156, semaine13: 21 },
    { nom: "Raf",   points: 470, pj: 506, masse: 141.7, changements: 1, credits2027: 233, semaine13: 19 }
  ]
};
