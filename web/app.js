// Interface web du registre : appelle l'API de web.py et affiche les résultats.
// Tout le texte est inséré avec textContent (jamais innerHTML) : aucun risque d'injection.

const NIVEAUX = ["Non classifié", "Secret", "Très secret"];
const DOSSIERS = ["non_classifie", "secret", "tres_secret"];

const etat = { personnes: [], personne: null, niveau: 0, fichier: null, lignes: [] };
const $ = (id) => document.getElementById(id);

function el(tag, attributs = {}, texte) {
  const n = document.createElement(tag);
  for (const [cle, valeur] of Object.entries(attributs)) n.setAttribute(cle, valeur);
  if (texte !== undefined) n.textContent = texte;
  return n;
}

async function api(url, options) {
  const reponse = await fetch(url, options);
  const donnees = await reponse.json().catch(() => ({}));
  return { ok: reponse.ok, donnees };
}

function poster(url, corps) {
  return api(url, { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(corps) });
}

// ---------- Utilisateur ----------
async function choisirPersonne(nom) {
  const personne = etat.personnes.find((p) => p.nom === nom);
  etat.personne = nom;
  etat.niveau = personne.niveau;
  etat.fichier = null;
  etat.lignes = [];

  document.body.dataset.niveau = String(personne.niveau);
  const bandeau = `${NIVEAUX[personne.niveau].toUpperCase()} — session ${nom}`;
  $("classif-haut").textContent = bandeau;
  $("classif-bas").textContent = bandeau;
  $("etat-utilisateur").textContent = `${nom} · habilitation ${NIVEAUX[personne.niveau]}`;

  fermerFichier();
  afficherProblemes([]);
  $("vues").replaceChildren();
  ouvrirOnglet("problemes");
  await chargerArbre();
  majBoutons();
}

// ---------- Explorateur ----------
async function chargerArbre() {
  const { donnees } = await api(`/api/enclaves?personne=${encodeURIComponent(etat.personne)}`);
  const arbre = $("arbre");
  arbre.replaceChildren();
  const visibles = [];

  for (const enclave of donnees) {
    const li = el("li", { class: enclave.accessible ? "" : "verrouille" });
    const tete = el("button", { type: "button", class: "dossier", "aria-expanded": String(enclave.accessible) });
    tete.append(el("span", { class: "chevron", "aria-hidden": "true" }, enclave.accessible ? "▾" : "▸"));
    tete.append(el("span", { class: "pastille", "data-niveau": enclave.niveau }));
    tete.append(el("span", {}, DOSSIERS[enclave.niveau]));
    if (enclave.accessible) {
      tete.append(el("span", { class: "nombre" }, String(enclave.fichiers.length)));
    } else {
      tete.disabled = true;
      tete.append(el("span", { class: "refus" }, "accès refusé"));
    }
    li.append(tete);

    if (enclave.accessible) {
      const ul = el("ul");
      for (const nom of enclave.fichiers) {
        visibles.push(nom);
        const item = el("li");
        item.append(el("button", { type: "button", class: "fichier", "data-fichier": nom, "aria-current": "false" }, nom.split("/")[1]));
        ul.append(item);
      }
      li.append(ul);
    }
    arbre.append(li);
  }

  const reference = $("reference");
  reference.replaceChildren(el("option", { value: "" }, "(aucune)"));
  for (const nom of visibles) reference.append(el("option", { value: nom }, nom));
}

// ---------- Éditeur ----------
function fermerFichier() {
  $("onglet-fichier").textContent = "Aucun fichier ouvert";
  $("code").replaceChildren(el("p", { class: "indication" }, "Sélectionnez un fichier dans l’explorateur."));
  $("etat-fichier").textContent = "—";
  $("etat-resultat").textContent = "";
}

async function ouvrirFichier(nom) {
  const { ok, donnees } = await api(`/api/document?personne=${encodeURIComponent(etat.personne)}&fichier=${encodeURIComponent(nom)}`);
  if (!ok) {
    fermerFichier();
    afficherProblemes([{ type: "ACCÈS REFUSÉ", lieu: "", texte: "Vous n’avez pas l’habilitation pour ouvrir ce fichier." }]);
    return;
  }
  etat.fichier = nom;
  etat.lignes = donnees.lignes;
  document.querySelectorAll(".fichier").forEach((b) => b.setAttribute("aria-current", String(b.dataset.fichier === nom)));

  const onglet = $("onglet-fichier");
  onglet.replaceChildren(el("span", {}, nom), el("span", { class: "niveau", "data-niveau": donnees.niveau }, NIVEAUX[donnees.niveau]));

  const code = $("code");
  code.replaceChildren();
  donnees.lignes.forEach((texte, i) => {
    const ligne = el("div", { class: "ligne", "data-num": i + 1 });
    ligne.append(el("span", { class: "num" }, String(i + 1)), el("span", {}, texte));
    code.append(ligne);
  });

  $("etat-fichier").textContent = nom;
  $("etat-resultat").textContent = "";
  afficherProblemes([]);
  majBoutons();
}

function numeroDeLigne(constat) {
  const parLigne = /ligne (\d+)/.exec(constat.texte);
  if (parLigne) return Number(parLigne[1]);
  if (!constat.lieu.includes(".")) return null;
  const [element, attribut] = constat.lieu.split(".");
  const index = etat.lignes.findIndex((l) => l.includes(`<${element}`) && l.includes(`${attribut}=`));
  return index >= 0 ? index + 1 : null;
}

function surligner(constats) {
  document.querySelectorAll(".ligne").forEach((l) => { l.removeAttribute("data-type"); l.classList.remove("active"); });
  for (const c of constats) {
    const ligne = document.querySelector(`.ligne[data-num="${numeroDeLigne(c)}"]`);
    if (ligne && !ligne.dataset.type) ligne.dataset.type = c.type;
  }
}

function allerALaLigne(numero) {
  document.querySelectorAll(".ligne.active").forEach((l) => l.classList.remove("active"));
  const ligne = document.querySelector(`.ligne[data-num="${numero}"]`);
  if (ligne) {
    ligne.classList.add("active");
    ligne.scrollIntoView({ block: "nearest" });
  }
}

// ---------- Panneau des résultats ----------
function ouvrirOnglet(nom) {
  const problemes = nom === "problemes";
  $("tab-problemes").setAttribute("aria-selected", String(problemes));
  $("tab-vues").setAttribute("aria-selected", String(!problemes));
  $("vue-problemes").hidden = !problemes;
  $("vue-vues").hidden = problemes;
}

function afficherProblemes(constats, messageVide = "Aucune analyse lancée.") {
  const corps = $("problemes");
  corps.replaceChildren();
  const vrais = constats.filter((c) => !["CONFORME", "PROPAGÉ"].includes(c.type));
  $("compteur").textContent = String(vrais.length);

  if (constats.length === 0) {
    const tr = el("tr", { class: "vide" });
    tr.append(el("td", { colspan: "4" }, messageVide));
    corps.append(tr);
    return;
  }
  for (const c of constats) {
    const numero = numeroDeLigne(c);
    const tr = el("tr");
    if (numero) {
      tr.dataset.ligne = String(numero);
      tr.tabIndex = 0;
    }
    const type = el("td");
    type.append(el("span", { class: "type", "data-type": c.type }, libelle(c.type)));
    tr.append(type, el("td", { class: "lieu" }, c.lieu || "—"), el("td", {}, phrase(c.texte)), el("td", { class: "num" }, numero ? String(numero) : ""));
    corps.append(tr);
  }
}

function phrase(texte) {
  return texte ? texte.charAt(0).toUpperCase() + texte.slice(1) : texte;
}

function libelle(type) {
  return { "FUITE": "Fuite", "NON AUTORISÉ": "Non autorisé", "INCOHÉRENCE": "Incohérence", "FORME": "Forme",
           "ACCÈS REFUSÉ": "Accès refusé", "CONFORME": "Conforme", "PROPAGÉ": "Propagé" }[type] || type;
}

// ---------- Actions ----------
function majBoutons() {
  const ouvert = Boolean(etat.fichier);
  $("btn-analyser").disabled = !ouvert;
  $("btn-vues").disabled = !ouvert;
  $("btn-propager").disabled = !ouvert || etat.fichier.startsWith("non_classifie/");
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

async function analyser() {
  const reference = $("reference").value || null;
  const { ok, donnees } = await poster("/api/analyser", { personne: etat.personne, fichier: etat.fichier, reference });
  ouvrirOnglet("problemes");
  if (!ok) {
    afficherProblemes([{ type: "ACCÈS REFUSÉ", lieu: "", texte: "Vous n’avez pas l’habilitation pour cette analyse." }]);
    return;
  }
  afficherProblemes(donnees.lignes, "Aucun problème détecté.");
  surligner(donnees.lignes);
  const n = donnees.lignes.length;
  $("etat-resultat").textContent = n === 0 ? "Analyse : conforme" : `Analyse : ${n} problème${n > 1 ? "s" : ""}`;
}

async function comparerLesVues() {
  const reference = $("reference").value || null;
  const colonnes = [];
  for (const p of etat.personnes) {
    const vue = el("section", { class: "vue" });
    const titre = el("h3");
    titre.append(el("span", { class: "pastille", "data-niveau": p.niveau }), el("span", {}, p.nom),
                 el("span", { class: "niveau", "data-niveau": p.niveau }, NIVEAUX[p.niveau]));
    vue.append(titre);

    const { ok, donnees } = await poster("/api/analyser", { personne: p.nom, fichier: etat.fichier, reference });
    const constats = !ok
      ? [{ type: "ACCÈS REFUSÉ", lieu: "", texte: "Fichier hors habilitation." }]
      : donnees.lignes.length ? donnees.lignes : [{ type: "CONFORME", lieu: "", texte: "Aucun problème détecté." }];

    const liste = el("ul");
    for (const c of constats) {
      const li = el("li");
      li.append(el("span", { class: "type", "data-type": c.type }, libelle(c.type)));
      if (c.lieu) li.append(el("div", { class: "lieu" }, c.lieu));
      li.append(el("div", { class: "message" }, phrase(c.texte)));
      liste.append(li);
    }
    vue.append(liste);
    colonnes.push(vue);
  }
  $("vues").replaceChildren(...colonnes);
  ouvrirOnglet("vues");
}

async function propager() {
  const { ok, donnees } = await poster("/api/propager", { personne: etat.personne, fichier: etat.fichier });
  ouvrirOnglet("problemes");
  if (!ok) {
    afficherProblemes([{ type: "ACCÈS REFUSÉ", lieu: "", texte: donnees.erreur || "Propagation impossible." }]);
    return;
  }
  const fichier = etat.fichier;
  await chargerArbre();
  document.querySelectorAll(".fichier").forEach((b) => b.setAttribute("aria-current", String(b.dataset.fichier === fichier)));
  afficherProblemes(donnees.ecrits.map((nom) => ({ type: "PROPAGÉ", lieu: nom, texte: "Version régénérée sans information de niveau supérieur." })));
  $("etat-resultat").textContent = `Propagation : ${donnees.ecrits.length} fichier(s) régénéré(s)`;
}

// ---------- Événements ----------
$("utilisateur").addEventListener("change", (e) => choisirPersonne(e.target.value));
$("arbre").addEventListener("click", (e) => {
  const bouton = e.target.closest(".fichier");
  if (bouton) ouvrirFichier(bouton.dataset.fichier);
});
$("problemes").addEventListener("click", (e) => {
  const tr = e.target.closest("tr[data-ligne]");
  if (!tr) return;
  document.querySelectorAll(".problemes tr[aria-selected]").forEach((r) => r.removeAttribute("aria-selected"));
  tr.setAttribute("aria-selected", "true");
  allerALaLigne(tr.dataset.ligne);
});
$("problemes").addEventListener("keydown", (e) => {
  if (e.key === "Enter" && e.target.matches("tr[data-ligne]")) e.target.click();
});
$("tab-problemes").addEventListener("click", () => ouvrirOnglet("problemes"));
$("tab-vues").addEventListener("click", () => ouvrirOnglet("vues"));
$("btn-analyser").addEventListener("click", (e) => avecAttente(e.currentTarget, analyser));
$("btn-vues").addEventListener("click", (e) => avecAttente(e.currentTarget, comparerLesVues));
$("btn-propager").addEventListener("click", (e) => avecAttente(e.currentTarget, propager));

(async function demarrer() {
  const { donnees } = await api("/api/personnes");
  etat.personnes = donnees;
  const select = $("utilisateur");
  for (const p of donnees) select.append(el("option", { value: p.nom }, `${p.nom} (${p.niveau_nom})`));
  await choisirPersonne(donnees[0].nom);
})();
