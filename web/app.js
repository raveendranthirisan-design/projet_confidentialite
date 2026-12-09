// Interface web du registre : appelle l'API de web.py et affiche les résultats.
// Tout le texte est inséré avec textContent (jamais innerHTML) : aucun risque d'injection.

const NOMS_NIVEAUX = ["Non classifié", "Secret", "Très secret"];
const ROLES = { "Sous-traitant": "Fournisseur externe", "Ingénieur": "Bureau d’études", "Chef défense": "Direction programme" };

const etat = { personnes: [], personne: null, niveau: 0, fichier: null, lignesDocument: [] };
const $ = (id) => document.getElementById(id);

function el(tag, attributs = {}, texte) {
  const n = document.createElement(tag);
  for (const [cle, valeur] of Object.entries(attributs)) n.setAttribute(cle, valeur);
  if (texte !== undefined) n.textContent = texte;
  return n;
}

function tampon(niveau, classe = "") {
  return el("span", { class: `tampon ${classe}`.trim(), "data-niveau": niveau }, NOMS_NIVEAUX[niveau]);
}

async function api(url, options) {
  const reponse = await fetch(url, options);
  const donnees = await reponse.json().catch(() => ({}));
  return { ok: reponse.ok, donnees };
}

function poster(url, corps) {
  return api(url, { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(corps) });
}

// ---------- Habilitation ----------
function afficherBadges() {
  const zone = $("badges");
  zone.replaceChildren();
  for (const p of etat.personnes) {
    const bouton = el("button", { type: "button", class: "badge", role: "radio", "aria-checked": String(p.nom === etat.personne), "data-nom": p.nom });
    bouton.append(el("span", { class: "badge-nom" }, p.nom), el("span", { class: "badge-role" }, ROLES[p.nom] || ""), tampon(p.niveau));
    zone.append(bouton);
  }
}

async function choisirPersonne(nom) {
  const personne = etat.personnes.find((p) => p.nom === nom);
  etat.personne = nom;
  etat.niveau = personne.niveau;
  etat.fichier = null;
  document.body.dataset.niveau = String(personne.niveau);
  $("bandeau-niveau").textContent = `Habilitation : ${personne.niveau_nom}`;
  $("bandeau-qui").textContent = `Session : ${nom}`;
  afficherBadges();
  viderPiece();
  viderPV();
  $("regards").hidden = true;
  await chargerEnclaves();
  majBoutons();
}

// ---------- Archives ----------
const VERROU_SVG = '<svg viewBox="0 0 16 16" aria-hidden="true"><rect x="3" y="7" width="10" height="7" rx="1"/><path d="M5 7V5a3 3 0 0 1 6 0v2"/></svg>';

async function chargerEnclaves() {
  const { donnees } = await api(`/api/enclaves?personne=${encodeURIComponent(etat.personne)}`);
  const zone = $("tiroirs");
  zone.replaceChildren();
  const visibles = [];

  for (const enclave of donnees) {
    const tiroir = el("div", { class: `tiroir${enclave.accessible ? "" : " verrouille"}` });
    const tete = el("div", { class: "tiroir-tete" });
    tete.append(tampon(enclave.niveau));
    tete.append(el("span", { class: "tiroir-compte" }, enclave.accessible ? `${enclave.fichiers.length} pièce(s)` : "—"));
    tiroir.append(tete);

    if (enclave.accessible) {
      const liste = el("ul");
      for (const nom of enclave.fichiers) {
        visibles.push(nom);
        const li = el("li");
        li.append(el("button", { type: "button", class: "fichier", "data-fichier": nom, "aria-current": "false" }, nom.split("/")[1]));
        liste.append(li);
      }
      tiroir.append(liste);
    } else {
      const verrou = el("p", { class: "verrou" });
      verrou.innerHTML = VERROU_SVG; // icône statique, aucun texte venant du serveur
      verrou.append(el("span", {}, "Hors habilitation"));
      tiroir.append(verrou);
    }
    zone.append(tiroir);
  }

  const select = $("reference");
  select.replaceChildren(el("option", { value: "" }, "Sans comparaison"));
  for (const nom of visibles) select.append(el("option", { value: nom }, nom));
}

// ---------- Pièce ----------
function viderPiece() {
  $("document").replaceChildren(el("p", { class: "vide" }, "Choisissez une pièce dans les archives."));
  $("tampon-piece").hidden = true;
  etat.lignesDocument = [];
}

async function ouvrirFichier(nom) {
  etat.fichier = nom;
  document.querySelectorAll(".fichier").forEach((b) => b.setAttribute("aria-current", String(b.dataset.fichier === nom)));
  const { ok, donnees } = await api(`/api/document?personne=${encodeURIComponent(etat.personne)}&fichier=${encodeURIComponent(nom)}`);
  viderPV();
  $("regards").hidden = true;
  if (!ok) {
    viderPiece();
    afficherPV([{ type: "ACCÈS REFUSÉ", lieu: "", texte: "vous n’avez pas l’habilitation pour ouvrir cette pièce" }]);
    return;
  }
  etat.lignesDocument = donnees.lignes;
  const zone = $("document");
  zone.replaceChildren();
  donnees.lignes.forEach((ligne, i) => {
    const div = el("div", { class: "ligne", "data-num": i + 1 });
    div.append(el("span", { class: "ligne-num" }, String(i + 1)), el("span", {}, ligne));
    zone.append(div);
  });
  const t = $("tampon-piece");
  t.dataset.niveau = donnees.niveau;
  t.textContent = NOMS_NIVEAUX[donnees.niveau];
  t.hidden = false;
  t.classList.remove("frappe");
  void t.offsetWidth; // relance l'animation du tampon
  t.classList.add("frappe");
  majBoutons();
}

function surligner(constats) {
  document.querySelectorAll(".ligne").forEach((l) => l.removeAttribute("data-type"));
  for (const c of constats) {
    let numero = null;
    const parLigne = /ligne (\d+)/.exec(c.texte);
    if (parLigne) {
      numero = Number(parLigne[1]);
    } else if (c.lieu.includes(".")) {
      const [element, attribut] = c.lieu.split(".");
      const index = etat.lignesDocument.findIndex((l) => l.includes(`<${element}`) && l.includes(`${attribut}=`));
      if (index >= 0) numero = index + 1;
    }
    const ligne = numero && document.querySelector(`.ligne[data-num="${numero}"]`);
    if (ligne && !ligne.dataset.type) ligne.dataset.type = c.type;
  }
}

// ---------- Procès-verbal ----------
function viderPV() {
  $("pv").replaceChildren();
}

function afficherPV(constats) {
  const pv = $("pv");
  pv.replaceChildren();
  if (constats.length === 0) {
    constats = [{ type: "CONFORME", lieu: "", texte: "aucun problème trouvé" }];
  }
  for (const c of constats) {
    const li = el("li");
    li.append(el("span", { class: "tampon constat", "data-type": c.type }, c.type));
    const texte = el("div", { class: "pv-texte" });
    if (c.lieu) texte.append(el("div", { class: "pv-lieu" }, c.lieu));
    texte.append(el("div", { class: "pv-detail" }, c.texte));
    li.append(texte);
    pv.append(li);
  }
}

// ---------- Actions ----------
function majBoutons() {
  const fichier = Boolean(etat.fichier);
  $("btn-analyser").disabled = !fichier;
  $("btn-regards").disabled = !fichier;
  $("btn-propager").disabled = !fichier || etat.fichier.startsWith("non_classifie/");
}

async function avecAttente(bouton, action) {
  bouton.setAttribute("aria-busy", "true");
  bouton.disabled = true;
  try {
    await action();
  } finally {
    bouton.removeAttribute("aria-busy");
    majBoutons();
  }
}

async function analyserPiece() {
  const reference = $("reference").value || null;
  const { ok, donnees } = await poster("/api/analyser", { personne: etat.personne, fichier: etat.fichier, reference });
  if (!ok) {
    afficherPV([{ type: "ACCÈS REFUSÉ", lieu: "", texte: "vous n’avez pas l’habilitation pour cette analyse" }]);
    return;
  }
  afficherPV(donnees.lignes);
  surligner(donnees.lignes);
}

async function troisRegards() {
  const zone = $("regards");
  const grille = el("div", { class: "regards-grille" });
  const reference = $("reference").value || null;
  for (const p of etat.personnes) {
    const bloc = el("section", { class: "regard" });
    const titre = el("h3");
    titre.append(el("span", {}, p.nom), tampon(p.niveau));
    bloc.append(titre);
    const { ok, donnees } = await poster("/api/analyser", { personne: p.nom, fichier: etat.fichier, reference });
    const liste = el("ul");
    const constats = !ok
      ? [{ type: "ACCÈS REFUSÉ", lieu: "", texte: "pièce hors habilitation" }]
      : donnees.lignes.length ? donnees.lignes : [{ type: "CONFORME", lieu: "", texte: "aucun problème trouvé" }];
    for (const c of constats) {
      const li = el("li");
      li.append(el("span", { class: "tampon constat", "data-type": c.type }, c.type));
      li.append(el("span", { class: "pv-detail" }, c.lieu ? `${c.lieu} — ${c.texte}` : c.texte));
      liste.append(li);
    }
    bloc.append(liste);
    grille.append(bloc);
  }
  zone.replaceChildren(el("h2", {}, "Les trois regards sur la même pièce"), grille);
  zone.hidden = false;
}

async function propager() {
  const { ok, donnees } = await poster("/api/propager", { personne: etat.personne, fichier: etat.fichier });
  if (!ok) {
    afficherPV([{ type: "ACCÈS REFUSÉ", lieu: "", texte: donnees.erreur || "propagation impossible" }]);
    return;
  }
  const fichier = etat.fichier;
  await chargerEnclaves();
  document.querySelectorAll(".fichier").forEach((b) => b.setAttribute("aria-current", String(b.dataset.fichier === fichier)));
  afficherPV(donnees.ecrits.map((nom) => ({ type: "PROPAGÉ", lieu: nom, texte: "version régénérée, sans information de niveau supérieur" })));
}

// ---------- Événements ----------
$("badges").addEventListener("click", (e) => {
  const badge = e.target.closest(".badge");
  if (badge) choisirPersonne(badge.dataset.nom);
});
$("tiroirs").addEventListener("click", (e) => {
  const bouton = e.target.closest(".fichier");
  if (bouton) ouvrirFichier(bouton.dataset.fichier);
});
$("btn-analyser").addEventListener("click", (e) => avecAttente(e.currentTarget, analyserPiece));
$("btn-regards").addEventListener("click", (e) => avecAttente(e.currentTarget, troisRegards));
$("btn-propager").addEventListener("click", (e) => avecAttente(e.currentTarget, propager));

(async function demarrer() {
  const { donnees } = await api("/api/personnes");
  etat.personnes = donnees;
  await choisirPersonne(donnees[0].nom);
})();
