(() => {
  'use strict';

  const $ = id => document.getElementById(id);
  const sleep = ms => new Promise(resolve => setTimeout(resolve, ms));
  const UML_TYPES = ['classes', 'cas_utilisation', 'sequence', 'etats', 'activite', 'objets', 'communication', 'composants', 'deploiement'];

  async function lireErreur(reponse) {
    let data = null;
    try { data = await reponse.json(); } catch (_) {}
    const detail = data && (data.detail || data.error);
    if (Array.isArray(detail)) return detail.map(x => x.msg || String(x)).join(' ');
    if (typeof detail === 'string') return detail;
    return 'Erreur HTTP ' + reponse.status;
  }
  async function post(path, body) {
    const r = await fetch(path, { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(body || {}) });
    if (!r.ok) throw new Error(await lireErreur(r));
    return r.json();
  }
  async function get(path) {
    const r = await fetch(path, { cache: 'no-store' });
    if (!r.ok) throw new Error(await lireErreur(r));
    return r.json();
  }

  // ---------------------------------------------------------------------
  // Petits utilitaires d'état et de notification
  // ---------------------------------------------------------------------
  let minuteurToast = null;
  function notifier(message) {
    const boite = $('botToast'), texte = $('botToastText');
    if (!boite || !texte) return;
    texte.textContent = message;
    boite.classList.remove('nx-masque');
    boite.classList.add('nx-affiche-flex');
    clearTimeout(minuteurToast);
    minuteurToast = setTimeout(() => { boite.classList.add('nx-masque'); boite.classList.remove('nx-affiche-flex'); }, 4500);
  }
  function settingsKey() { return [state.method, state.level, state.umlType, state.mode].join('|'); }
  function currentPayload(extra) {
    return Object.assign({ sessionId: state.sessionId || null, method: state.method, level: state.level, type: state.umlType, mode: state.mode }, extra || {});
  }
  function erreursReelles() { return (state.auditErrors || []).filter(e => e && e.gravite === 'erreur'); }
  function avertissements() { return (state.auditErrors || []).filter(e => e && e.gravite !== 'erreur'); }
  function updateModelStatus() {
    const cible = $('modelStatusText');
    if (cible) cible.textContent = "Modèle d'IA : " + (state.modeleIA || '-');
  }
  function errorText(exception) { return exception && exception.message ? exception.message : String(exception); }
  function messageErreur(texte) { return '<div class="nx-texte-petit" style="color: var(--error);">' + esc(texte) + '</div>'; }

  Object.assign(state, {
    sessionId: null,
    serverSnapshot: null,
    auditReport: '',
    auditReportHtml: '',
    auditJournal: [],
    auditErrors: [],
    auditRunning: false,
    auditError: '',
    diagramCode: '',
    diagramText: '',
    sqlResult: null,
    sqlLoading: false,
    bilanHtml: '',
    mentorStarted: false,
    etatServeur: 'CLARIFIER',
    modeleIA: '',
    modelJson: '',
    opToken: 0,
    _settingsKey: null,
    configAlerte: '',
    bureau: false,
    messageLocal: '',
    modeLocal: false,
    modelesOllama: [],
    optionsModeles: [],
    fournisseursBureau: [],
    ollamaJoignable: false,
    fournisseurActif: '',
    modeleActif: ''
  });
  state._settingsKey = settingsKey();

  // Le prototype de l'équipe sauvegardait seulement son état visuel. On ajoute
  // les champs du moteur réel pour que « Historique » restitue un audit complet.
  ['sessionId', 'serverSnapshot', 'auditReport', 'auditReportHtml', 'auditJournal',
   'auditErrors', 'diagramCode', 'diagramText', 'bilanHtml', 'sqlResult',
   'mentorStarted', 'etatServeur', 'modeleIA', 'modelJson'].forEach(k => {
    if (!KEEP.includes(k)) KEEP.push(k);
  });

  // Styles pour le rapport Markdown réel (le prototype n'affichait que du texte fixe).
  const styleRapport = document.createElement('style');
  styleRapport.textContent = `
    .nx-rich { line-height: 1.65; }
    .nx-rich h1 { font-size: 1.38rem; font-weight: 800; margin: 0.9rem 0 0.45rem; }
    .nx-rich h2 { font-size: 1.18rem; font-weight: 800; margin: 0.9rem 0 0.4rem; }
    .nx-rich h3 { font-size: 0.98rem; font-weight: 700; margin: 0.75rem 0 0.35rem; }
    .nx-rich h4, .nx-rich h5, .nx-rich h6 { font-size: 0.88rem; font-weight: 700; margin: 0.7rem 0 0.3rem; }
    .nx-rich p { margin: 0.5rem 0; }
    .nx-rich ul, .nx-rich ol { margin: 0.45rem 0 0.55rem 1.15rem; padding-left: 1rem; }
    .nx-rich ul { list-style: disc; } .nx-rich ol { list-style: decimal; }
    .nx-rich li { margin: 0.16rem 0; }
    .nx-rich pre { margin: 0.6rem 0; padding: 0.8rem; border-radius: 0.7rem; background: var(--code-bg); color: var(--code-text); overflow: auto; white-space: pre; font-size: 0.71rem; line-height: 1.55; }
    .nx-rich code { font-family: ui-monospace, SFMono-Regular, Menlo, Consolas, monospace; font-size: 0.86em; }
    .nx-rich :not(pre) > code { background: var(--surface); border: 1px solid var(--border); padding: 0.08rem 0.28rem; border-radius: 0.3rem; }
    .nx-rich table { width: 100%; border-collapse: collapse; display: block; overflow-x: auto; margin: 0.55rem 0; }
    .nx-rich th, .nx-rich td { border: 1px solid var(--border); padding: 0.35rem 0.5rem; text-align: left; vertical-align: top; }
    .nx-rich th { background: var(--surface); font-weight: 700; }
    .nx-rich blockquote { margin: 0.6rem 0; padding-left: 0.75rem; border-left: 3px solid var(--primary); color: var(--muted); }
    .nx-rich a { color: var(--primary); text-decoration: underline; }
    .nx-rich hr { margin: 0.8rem 0; border-color: var(--border); }
    .nx-diagram-svg { display: block; width: 100%; height: auto; }
    .nx-diagram-svg svg { display: block; width: 100%; height: auto; max-width: 100%; }
    #canvasDiagramPreview svg { display: block; width: 100%; height: auto; max-height: 200px; }
    .nx-empty-diagram { display:flex; min-height:300px; align-items:center; justify-content:center; flex-direction:column; gap:0.65rem; color:var(--soft); font-size:0.78rem; text-align:center; padding:1.5rem; }
  `;
  document.head.appendChild(styleRapport);

  // ---------------------------------------------------------------------
  // Synchronisation de l'état client avec la réponse du serveur
  // ---------------------------------------------------------------------
  function applyPublic(pub) {
    if (!pub) return;
    state.sessionId = pub.sessionId || state.sessionId;
    state.serverSnapshot = pub.snapshot || state.serverSnapshot;
    state.etatServeur = pub.etat || 'CLARIFIER';
    state.method = pub.methode || state.method;
    state.level = pub.niveau || state.level;
    if (UML_TYPES.includes(pub.type_diagramme)) state.umlType = pub.type_diagramme;
    state.auditReport = pub.rapport || '';
    state.auditReportHtml = pub.rapportHtml || '';
    state.auditJournal = Array.isArray(pub.journal) ? pub.journal : [];
    state.auditErrors = Array.isArray(pub.erreurs) ? pub.erreurs : [];
    state.diagramCode = pub.diagramme || '';
    state.diagramText = pub.diagrammeTextuel || '';
    state.diagramReady = !!pub.diagrammePret;
    state.diagramCorrected = !!pub.diagrammeCorrige;
    state.hasAuditReport = !!pub.auditFait;
    state.bilanHtml = pub.bilanHtml || '';
    state.modeleIA = pub.modeleIA || state.modeleIA || '';
    state.modelJson = typeof pub.modeleJson === 'string' ? pub.modeleJson : state.modelJson;
    if (typeof pub.modeleJson === 'string') $('jsonEditor').value = pub.modeleJson;
    state._settingsKey = settingsKey();
    updateModelStatus();
  }

  function clearServerFields() {
    state.sessionId = null;
    state.serverSnapshot = null;
    state.auditReport = '';
    state.auditReportHtml = '';
    state.auditJournal = [];
    state.auditErrors = [];
    state.auditRunning = false;
    state.auditError = '';
    state.diagramCode = '';
    state.diagramText = '';
    state.sqlResult = null;
    state.sqlLoading = false;
    state.sqlGenerated = false;
    state.bilanHtml = '';
    state.mentorStarted = false;
    state.etatServeur = 'CLARIFIER';
    state.modelJson = '';
    state.hasAuditReport = false;
    state.diagramReady = false;
    state.diagramCorrected = false;
    state.thinking = false;
    state.opToken++;
  }

  // ---------------------------------------------------------------------
  // Rendu du rapport d'audit avec les données réelles
  // ---------------------------------------------------------------------
  function ligneJournal(phrase, courant) {
    return `<div class="nx-ligne-journal" style="border-color: var(--border); background: var(--surface);">
      <span style="color: ${courant ? 'var(--accent)' : 'var(--success)'};">${ic(courant ? 'spinner' : 'circle-check', 'nx-icone-taille-14')}</span>
      <span>${esc(phrase)}</span>
    </div>`;
  }

  function embellirRapportAudit(conteneur) {
    const racine = conteneur.querySelector('.nx-rich');
    if (!racine || racine.dataset.rapportStyle === '1') return;
    racine.dataset.rapportStyle = '1';
    racine.classList.add('nx-rapport');

    // 1. Découper le rapport en sections numérotées.
    const enfants = Array.from(racine.children);
    let sectionCourante = null;
    for (const enfant of enfants) {
      if (enfant.tagName === 'H2') {
        const numero = (enfant.textContent || '').trim().match(/^(\d+)\.\s/);
        if (numero) {
          sectionCourante = document.createElement('section');
          sectionCourante.className = 'nx-rapport-section';
          sectionCourante.dataset.section = numero[1];
          racine.insertBefore(sectionCourante, enfant);
          enfant.classList.add('nx-rapport-section-titre');
          sectionCourante.appendChild(enfant);
          continue;
        }
      }
      if (sectionCourante) sectionCourante.appendChild(enfant);
    }

    // 2. Le niveau de l'étudiant devient une pastille discrète.
    const meta = Array.from(racine.children).find(el =>
      el.tagName === 'P' && /^Niveau de l'étudiant/.test((el.textContent || '').trim()));
    if (meta) meta.classList.add('nx-rapport-niveau');

    // 3. Les longs blocs techniques sont repliables pour revenir aux erreurs.
    const pliages = [
      ['1', 'Voir le modèle JSON compris'],
      ['2', 'Voir le code Mermaid de secours'],
    ];
    for (const [num, libelle] of pliages) {
      const sec = racine.querySelector(`.nx-rapport-section[data-section="${num}"]`);
      const pre = sec && sec.querySelector(':scope > pre');
      if (!pre) continue;
      const nbLignes = pre.textContent.split('\n').length;
      const details = document.createElement('details');
      details.className = 'nx-rapport-pli';
      const summary = document.createElement('summary');
      summary.innerHTML = `<span class="nx-rapport-pli-titre">${esc(libelle)}</span><span class="nx-rapport-pli-meta">${nbLignes} lignes</span>`;
      pre.replaceWith(details);
      details.appendChild(summary);
      details.appendChild(pre);
    }

    // 4. Les erreurs deviennent des cartes lisibles : code, gravité, éléments,
    //    question et indice distincts.
    const secErreurs = racine.querySelector('.nx-rapport-section[data-section="3"]');
    if (secErreurs) {
      const titres = Array.from(secErreurs.children).filter(el => el.tagName === 'H3');
      const enteteErreurs = secErreurs.querySelector(':scope > .nx-rapport-section-titre');
      if (!titres.length) {
        const message = secErreurs.querySelector(':scope > p');
        if (message) message.classList.add('nx-rapport-succes');
      } else if (enteteErreurs) {
        const compteur = document.createElement('span');
        compteur.className = 'nx-rapport-compteur';
        compteur.textContent = `${titres.length} constat${titres.length > 1 ? 's' : ''}`;
        enteteErreurs.appendChild(compteur);
      }

      for (const titre of titres) {
        const morceaux = (titre.textContent || '').trim().match(/^(\d+\.\d+)\s+\[([^\]]+)\]\s+([^\s]+)\s+-\s+(.+)$/);
        if (!morceaux) continue;
        const [, numero, graviteBrute, codeConstat, message] = morceaux;
        const gravite = /avert/i.test(graviteBrute) ? 'avertissement' : 'erreur';
        const libelle = gravite === 'avertissement' ? 'Avertissement' : 'Erreur';
        const icone = ic(gravite === 'avertissement' ? 'triangle-exclamation' : 'circle-xmark', 'nx-icone-taille-12');

        const suivants = [];
        let suivant = titre.nextElementSibling;
        while (suivant && !['H3', 'H2'].includes(suivant.tagName)) {
          suivants.push(suivant);
          suivant = suivant.nextElementSibling;
        }
        const valeurApresLabel = (debut) => {
          const p = suivants.find(el => el.tagName === 'P' && (el.textContent || '').trim().toLowerCase().startsWith(debut));
          if (!p) return '';
          const texte = (p.textContent || '').trim();
          const separateur = texte.indexOf(':');
          return separateur >= 0 ? texte.slice(separateur + 1).trim() : texte;
        };
        const elements = valeurApresLabel('éléments concernés');
        const question = valeurApresLabel('question (niveau 1)');
        const indice = valeurApresLabel('indice (niveau 2)');
        const explication = valeurApresLabel('explication complète');

        const puces = elements
          .split(/\s*,\s*/)
          .filter(Boolean)
          .map(el => `<span class="nx-rapport-element">${esc(el)}</span>`)
          .join('');
        const blocQuestion = question
          ? `<div class="nx-rapport-eclairage nx-rapport-eclairage--question"><span class="nx-rapport-micro-label">Question - niveau 1</span><p>${esc(question)}</p></div>`
          : '';
        const blocIndice = indice
          ? `<div class="nx-rapport-eclairage nx-rapport-eclairage--indice"><span class="nx-rapport-micro-label">Indice - niveau 2</span><p>${esc(indice)}</p></div>`
          : '';
        const blocExplication = explication
          ? `<div class="nx-rapport-eclairage nx-rapport-eclairage--explication"><span class="nx-rapport-micro-label">Explication complète - niveau 4</span><p>${esc(explication)}</p></div>`
          : '';

        const carte = document.createElement('article');
        carte.className = `nx-rapport-constat nx-rapport-constat--${gravite}`;
        carte.innerHTML = `
          <div class="nx-rapport-constat-entete">
            <span class="nx-rapport-constat-numero">${esc(numero)}</span>
            <span class="nx-rapport-constat-code">${esc(codeConstat)}</span>
            <span class="nx-rapport-constat-gravite">${icone} ${libelle}</span>
          </div>
          <h4 class="nx-rapport-constat-titre">${esc(message)}</h4>
          <div class="nx-rapport-constat-elements">
            <span class="nx-rapport-micro-label">Éléments concernés</span>${puces}
          </div>
          <div class="nx-rapport-constat-corps">${blocQuestion}${blocIndice}${blocExplication}</div>
        `;
        titre.replaceWith(carte);
        for (const noeud of suivants) noeud.remove();
      }
    }

    // 5. Les extraits de cours : transformer le titre fourni par le Markdown
    //    (parfois long et mal hiérarchisé) en en-tête code + source + phrase.
    const secCours = racine.querySelector('.nx-rapport-section[data-section="4"]');
    if (secCours) {
      const titresCours = Array.from(secCours.children).filter(el =>
        el.tagName === 'H2' && !el.classList.contains('nx-rapport-section-titre'));
      for (const titre of titresCours) {
        const texte = (titre.textContent || '').replace(/\s+/g, ' ').trim();
        const morceaux = texte.match(/^(.+?)\s+-\s+\[([^\]]+)\]\s*(.+)$/);
        if (!morceaux) continue;
        const [, codeCours, source, phrase] = morceaux;
        titre.classList.add('nx-rapport-cours-titre');
        titre.innerHTML = `<span class="nx-rapport-cours-code">${esc(codeCours.trim())}</span><span class="nx-rapport-cours-source">${esc(source)}</span>`;
        const paragraphe = document.createElement('p');
        paragraphe.className = 'nx-rapport-cours-phrase';
        paragraphe.textContent = phrase.trim();
        titre.insertAdjacentElement('afterend', paragraphe);
      }
    }
  }

  renderAudit = function () {
    const log = $('actionLogBody'), rep = $('auditReportBody'), status = $('journalStatus'), badge = $('reportBadge');
    if (!log || !rep || !status || !badge) return;
    if (state.auditRunning) {
      status.innerHTML = `<span class="nx-groupe-inline" style="color: var(--accent);">${ic('spinner', 'nx-icone-taille-12')} En cours…</span>`;
      const lignes = (state.auditJournal || []).slice(-7);
      log.innerHTML = lignes.length ? lignes.map((p, i) => ligneJournal(p, i === lignes.length - 1)).join('')
        : `<div class="nx-ligne-journal-audit" style="border-color: var(--border); background: var(--surface);"><span style="color: var(--accent);">${ic('spinner', 'nx-icone-taille-14')}</span><span>Préparation de l'audit (analyse de l'énoncé et règles déterministes)…</span></div>`;
      badge.innerHTML = `<span style="color: var(--accent);">Vérification</span>`;
      rep.innerHTML = `<div class="nx-cadre-vide-audit" style="border-color: var(--border-strong); color: var(--muted);">Génération du rapport d'audit…</div>`;
      return;
    }
    if (state.auditError) {
      status.innerHTML = `<span style="color: var(--error);">Erreur</span>`;
      log.innerHTML = `<div class="nx-ligne-journal" style="border-color: var(--error); background: var(--error-soft);"><span style="color: var(--error);">${ic('circle-xmark', 'nx-icone-taille-14')}</span><span>${esc(state.auditError)}</span></div>`;
      badge.innerHTML = `<span class="nx-gras" style="color: var(--error);">Interrompu</span>`;
      rep.innerHTML = `<div class="nx-cadre-audit-erreur" style="border-color: var(--error); border-left-color: var(--error); background: var(--error-soft);">${esc(state.auditError)}</div>`;
      return;
    }
    if (!state.hasAuditReport && !state.auditReportHtml) {
      status.innerHTML = `<span style="color: var(--muted);">En attente</span>`;
      log.innerHTML = `<div class="nx-cadre-attente-audit" style="border-color: var(--border-strong); color: var(--soft);">Lance un audit pour suivre le journal des actions en direct.</div>`;
      badge.innerHTML = '';
      rep.innerHTML = `<div class="nx-cadre-vide-audit" style="border-color: var(--border-strong); color: var(--muted);">Les erreurs et points validés apparaîtront ici.</div>`;
      return;
    }
    const nbErr = erreursReelles().length, nbWarn = avertissements().length;
    status.innerHTML = `<span style="color: var(--success);">Terminé</span>`;
    const lignes = (state.auditJournal || []).slice(-8);
    log.innerHTML = lignes.length ? lignes.map(p => ligneJournal(p, false)).join('')
      : `<div class="nx-ligne-journal-audit" style="border-color: var(--border); background: var(--surface);"><span style="color: var(--success);">${ic('circle-check', 'nx-icone-taille-14')}</span><span>Audit terminé.</span></div>`;
    if (nbErr) {
      badge.innerHTML = `<span class="nx-badge-audit" style="border-color: var(--error); background: var(--error-soft); color: var(--error);">${nbErr} erreur${nbErr > 1 ? 's' : ''}</span>`;
    } else if (nbWarn) {
      badge.innerHTML = `<span class="nx-badge-audit" style="border-color: var(--warning); background: var(--warning-soft); color: var(--warning);">${nbWarn} point${nbWarn > 1 ? 's' : ''} à vérifier</span>`;
    } else {
      badge.innerHTML = `<span class="nx-badge-audit" style="border-color: var(--success); background: var(--success-soft); color: var(--success);">Aucune erreur</span>`;
    }
    rep.innerHTML = state.auditReportHtml
      ? `<div class="nx-rich">${state.auditReportHtml}</div>`
      : `<div class="nx-cadre-vide-audit" style="border-color: var(--border-strong); color: var(--muted);">Rapport indisponible.</div>`;
    embellirRapportAudit(rep);
  };

  // ---------------------------------------------------------------------
  // Rendu Mermaid réel du diagramme et du canvas
  // ---------------------------------------------------------------------
  let sequenceDiagramme = 0;
  function svgDeMermaid(resultat) {
    if (typeof resultat === 'string') return resultat;
    return resultat && typeof resultat.svg === 'string' ? resultat.svg : '';
  }
  async function rendreMermaid(cible, code, prefixe) {
    if (!window.mermaid) throw new Error('Mermaid n’est pas chargé.');
    const r = await window.mermaid.render(prefixe + '-' + (++sequenceDiagramme), code);
    const svg = svgDeMermaid(r);
    if (!svg) throw new Error('Mermaid n’a pas produit de SVG.');
    cible.innerHTML = svg;
  }
  function resumeCanvas() {
    const zone = $('canvasQuickAudit');
    if (!zone) return;
    if (!state.hasAuditReport) {
      zone.innerHTML = `<div style="color: var(--soft);">Le résumé de l'audit et le diagramme mis à jour après correction apparaîtront ici en direct.</div>`;
      return;
    }
    const nbErr = erreursReelles().length, nbWarn = avertissements().length;
    const titre = nbErr ? `${nbErr} erreur${nbErr > 1 ? 's' : ''} à corriger` : (nbWarn ? `${nbWarn} point${nbWarn > 1 ? 's' : ''} à vérifier` : 'Modèle vérifié');
    const couleur = nbErr ? 'var(--error)' : (nbWarn ? 'var(--warning)' : 'var(--success)');
    const errs = (state.auditErrors || []).slice(0, 4).map(e => `<div class="nx-ligne-constat"><span style="color:${e.gravite === 'erreur' ? 'var(--error)' : 'var(--warning)'};">${ic(e.gravite === 'erreur' ? 'circle-xmark' : 'triangle-exclamation', 'nx-icone-taille-12')}</span><span>${esc(e.code || e.message || '')}${e.elements && e.elements.length ? ' : ' + esc(Array.isArray(e.elements) ? e.elements.join(', ') : e.elements) : ''}</span></div>`).join('');
    zone.innerHTML = `<div class="nx-titre-liste" style="color: ${couleur};">Synthèse rapide</div>
      <div class="nx-pile-compacte"><div class="nx-groupe-icone-texte"><span style="color:${couleur};">${ic(nbErr ? 'circle-xmark' : 'circle-check', 'nx-icone-taille-12')}</span><span>${titre}</span></div>${errs}</div>`;
  }

  renderDiagramAndCanvas = function () {
    const main = $('diagramMainBody'), preview = $('canvasDiagramPreview');
    const badge = $('diagramMainBadge'), canvasBadge = $('canvasStatusBadge');
    if (!main || !preview || !badge || !canvasBadge) return;
    $('mermaidBox').value = state.diagramCode || '';
    $('planBList').innerHTML = state.diagramText
      ? `<pre class="nx-texte-diagramme" style="font-family:inherit;">${esc(state.diagramText)}</pre>`
      : `<p style="color:var(--soft);">Aucune description textuelle pour le moment.</p>`;
    if (!state.diagramReady || !state.diagramCode) {
      main.innerHTML = `<div class="nx-empty-diagram"><span class="nx-icone-vide-diagramme" style="background:var(--surface);color:var(--primary);">${ic('diagram-project', 'nx-icone-taille-20')}</span><div>Aucun diagramme pour le moment. Lance un audit ou décris ton modèle en mode mentor.</div></div>`;
      preview.innerHTML = `<div class="nx-texte-petit" style="color:var(--soft);text-align:center;padding:1rem;">Aucun diagramme pour le moment.</div>`;
      badge.classList.add('nx-masque'); badge.classList.remove('nx-affiche-inline-flex');
      canvasBadge.textContent = 'En attente';
      canvasBadge.style.cssText = 'border-color: var(--border); color: var(--soft); background: var(--card);';
      resumeCanvas();
      return;
    }
    if (state.diagramCorrected) {
      badge.classList.remove('nx-masque'); badge.classList.add('nx-affiche-inline-flex');
      badge.style.cssText = 'border-color: var(--success); background: var(--success-soft); color: var(--success);';
      badge.innerHTML = `${ic('circle-check', 'nx-icone-taille-14')} <span>Diagramme corrigé</span>`;
      canvasBadge.textContent = 'Corrigé';
      canvasBadge.style.cssText = 'border-color: var(--success); background: var(--success-soft); color: var(--success);';
    } else {
      const nbErr = erreursReelles().length;
      badge.classList.remove('nx-masque'); badge.classList.add('nx-affiche-inline-flex');
      badge.style.cssText = 'border-color: var(--warning); background: var(--warning-soft); color: var(--warning);';
      badge.innerHTML = `${ic('triangle-exclamation', 'nx-icone-taille-14')} <span>${nbErr ? nbErr + ' point' + (nbErr > 1 ? 's' : '') + ' à corriger' : 'À vérifier'}</span>`;
      canvasBadge.textContent = nbErr ? nbErr + ' alerte' + (nbErr > 1 ? 's' : '') : 'À vérifier';
      canvasBadge.style.cssText = 'border-color: var(--warning); background: var(--warning-soft); color: var(--warning);';
    }
    main.innerHTML = `<div class="nx-empty-diagram">${ic('spinner', 'nx-icone-taille-20')}<div>Rendu du diagramme…</div></div>`;
    preview.innerHTML = `<div class="nx-texte-petit" style="color:var(--soft);text-align:center;padding:1rem;">Rendu du diagramme…</div>`;
    resumeCanvas();
    const code = state.diagramCode;
    Promise.all([rendreMermaid(main, code, 'nx-diagramme'), rendreMermaid(preview, code, 'nx-apercu')])
      .catch(err => {
        main.innerHTML = `<div class="nx-cadre-remarque" style="border-color:var(--error);border-left-color:var(--error);background:var(--error-soft);color:var(--text);">Le rendu Mermaid a échoué : ${esc(errorText(err))}</div>` + `<pre class="nx-cadre-erreur-diagramme" style="background:var(--code-bg);color:var(--code-text);overflow:auto;">${esc(code)}</pre>`;
        preview.innerHTML = `<div class="nx-texte-petit" style="color:var(--error);text-align:center;padding:1rem;">Rendu indisponible.</div>`;
      });
  };

  // ---------------------------------------------------------------------
  // Rendu du MLD / SQL réel
  // ---------------------------------------------------------------------
  function htmlTableSql(table) {
    const cles = table.cles || [], cols = table.colonnes || [], etr = table.cles_etrangeres || [];
    const lignes = [];
    cles.forEach(c => lignes.push(`<div><strong style="color:var(--accent);">PK</strong> ${esc(c)}</div>`));
    cols.forEach(c => lignes.push(`<div>${esc(c)}</div>`));
    etr.forEach(e => lignes.push(`<div style="color:var(--muted);"><strong>FK</strong> ${esc((e.colonnes || []).join(', '))} → ${esc(e.table || '')}(${esc((e.colonnes_table || []).join(', '))})</div>`));
    return `<div class="nx-carte-entite" style="background:var(--card);border-color:var(--border);">
      <div class="nx-titre-entite" style="color:var(--primary);">${esc(table.nom || 'Table')}</div>
      <div class="mono nx-liste-champs-entite">${lignes.join('') || '<div style="color:var(--soft);">Aucune colonne.</div>'}</div>
    </div>`;
  }
  renderSql = function () {
    const area = $('sqlResultsArea'), box = $('sqlBox');
    if (!area || !box) return;
    if (state.sqlLoading) {
      area.innerHTML = `<div class="nx-cadre-vide" style="border-color:var(--border-strong);color:var(--muted);">Calcul des tables et du SQL…</div>`;
      box.value = '-- Calcul en cours…';
      return;
    }
    const resultat = state.sqlResult;
    if (!state.sqlGenerated || !resultat) {
      area.innerHTML = `<div class="nx-cadre-vide" style="border-color:var(--border-strong);color:var(--muted);">Clique sur <strong>Proposer le MLD et le SQL</strong> pour afficher les tables, clés primaires et clés étrangères.</div>`;
      box.value = '-- Aucun SQL proposé pour le moment.';
      return;
    }
    const tables = resultat.tables || [];
    const remarques = resultat.remarques || [];
    let html = '';
    if (tables.length) html += `<div class="nx-grille-cartes-trois">${tables.map(htmlTableSql).join('')}</div>`;
    if (remarques.length) html += `<div class="nx-cadre-remarque" style="border-color:var(--border);border-left-color:var(--warning);background:var(--card);"><div class="nx-gras" style="color:var(--warning);">Remarques à vérifier</div><ul class="nx-liste-remarques" style="color:var(--muted);">${remarques.map(r => `<li>${esc(r)}</li>`).join('')}</ul></div>`;
    if (!html) html = `<div class="nx-cadre-vide" style="border-color:var(--border-strong);color:var(--muted);">Aucune table n'a été déduite de ce modèle.</div>`;
    area.innerHTML = html;
    box.value = resultat.sql || '-- Aucun SQL généré.';
  };

  // ---------------------------------------------------------------------
  // Actions serveur
  // ---------------------------------------------------------------------
  async function runAudit() {
    if (state.auditRunning) return;
    const description = $('exerciseInput').value.trim();
    if (!description) {
      state.auditError = "Écris d'abord une description (ou choisis un exemple), puis relance l'audit.";
      state.activeTab = 'audit';
      renderAll();
      return;
    }
    const token = ++state.opToken;
    state.auditRunning = true;
    state.thinking = true;
    state.viewState = 'running';
    state.activeTab = 'audit';
    state.auditError = '';
    state.auditJournal = [];
    state.auditReportHtml = '';
    state.auditReport = '';
    state.auditErrors = [];
    state.hasAuditReport = false;
    state.diagramReady = false;
    state.diagramCorrected = false;
    state.diagramCode = '';
    state.diagramText = '';
    state.sqlResult = null; state.sqlGenerated = false;
    state.bilanHtml = '';
    state.mentorStarted = false;
    state.messages = [welcomeMsg];
    $('jsonEditor').value = '';
    renderAll();
    try {
      const debut = await post('/api/audit/start', currentPayload({ description }));
      if (token !== state.opToken) return;
      state.sessionId = debut.sessionId;
      while (true) {
        await sleep(450);
        if (token !== state.opToken) return;
        const statut = await get('/api/audit/status/' + encodeURIComponent(debut.jobId));
        if (token !== state.opToken) return;
        state.auditJournal = statut.journal || [];
        if (statut.status === 'running') { renderAudit(); continue; }
        if (statut.status === 'error') throw new Error(statut.error || "L'audit a échoué.");
        if (statut.status === 'done' && statut.state) {
          applyPublic(statut.state);
          state.auditJournal = statut.state.journal || statut.journal || [];
          state.auditRunning = false;
          state.thinking = false;
          state.viewState = 'done';
          state.auditError = '';
          state.mentorStarted = false;
          renderAll();
          saveSession();
          return;
        }
        throw new Error("Réponse d'audit inattendue.");
      }
    } catch (err) {
      if (token !== state.opToken) return;
      state.auditRunning = false;
      state.thinking = false;
      state.viewState = 'error';
      state.auditError = errorText(err);
      renderAll();
      notifier(state.auditError);
    }
  }

  async function validateJson() {
    if (state.thinking) return;
    const brut = $('jsonEditor').value.trim();
    if (!brut) {
      state.messages.push({ role: 'assistant', text: messageErreur("Le champ JSON est vide. Colle un modèle avant de valider.") });
      state.activeTab = 'mentor';
      renderAll();
      return;
    }
    state.messages.push({ role: 'user', text: 'Je valide ce modèle JSON.' });
    state.thinking = true;
    renderMentor();
    try {
      const data = await post('/api/validate', currentPayload({ json: brut }));
      applyPublic(data.state);
      state.messages.push({ role: 'assistant', text: data.replyHtml || esc(data.reply) });
      state.mentorStarted = true;
      const reste = (data.state.erreurs || []).some(e => e.gravite === 'erreur');
      state.activeTab = data.state.etat === 'BILAN' && !reste ? 'diagram' : 'mentor';
      state.viewState = state.hasAuditReport ? 'done' : 'empty';
    } catch (err) {
      state.messages.push({ role: 'assistant', text: messageErreur(errorText(err)) });
      notifier(errorText(err));
    }
    state.thinking = false;
    renderAll();
    saveSession();
  }

  async function ensureMentorStarted() {
    if (state.thinking || state.mentorStarted) return;
    if (!state.sessionId || !state.hasAuditReport) return;
    state.mentorStarted = true;
    state.thinking = true;
    renderMentor();
    try {
      const data = await post('/api/mentor/start', currentPayload());
      applyPublic(data.state);
      state.messages.push({ role: 'assistant', text: data.replyHtml || esc(data.reply) });
    } catch (err) {
      state.mentorStarted = false;
      state.messages.push({ role: 'assistant', text: messageErreur(errorText(err)) });
      notifier(errorText(err));
    }
    state.thinking = false;
    renderAll();
    saveSession();
  }

  async function sendMentor() {
    const inp = $('mentorInput');
    const texte = inp.value.trim();
    if (!texte || state.thinking) return;
    const messageUtilisateur = { role: 'user', text: texte };
    state.messages.push(messageUtilisateur);
    inp.value = '';
    nxAjusterChampMessage(inp);
    state.thinking = true;
    state.mentorStarted = true;
    renderMentor();
    try {
      const data = await post('/api/mentor/message', currentPayload({ message: texte }));
      applyPublic(data.state);
      const verdict = data.feedback && data.feedback !== 'neutral' ? data.feedback : '';
      const messageAssistant = { role: 'assistant', text: data.replyHtml || esc(data.reply) };
      if (verdict) {
        messageUtilisateur.verdict = verdict;
        messageAssistant.verdict = verdict;
      }
      state.messages.push(messageAssistant);
    } catch (err) {
      state.messages.push({ role: 'assistant', text: messageErreur(errorText(err)) });
      notifier(errorText(err));
    }
    state.thinking = false;
    renderAll();
    if (state.messages[state.messages.length - 1]?.verdict === 'incorrect') inp.focus();
    saveSession();
  }

  async function lancerJury() {
    if (state.thinking) return;
    state.thinking = true;
    state.activeTab = 'mentor';
    state.mentorStarted = true;
    renderAll();
    try {
      const data = await post('/api/jury/start', currentPayload());
      applyPublic(data.state);
      state.messages.push({ role: 'assistant', text: data.replyHtml || esc(data.reply) });
    } catch (err) {
      state.messages.push({ role: 'assistant', text: messageErreur(errorText(err)) });
      notifier(errorText(err));
    }
    state.thinking = false;
    renderAll();
    saveSession();
  }

  async function proposerSql() {
    if (state.sqlLoading) return;
    state.sqlLoading = true;
    state.activeTab = 'sql';
    renderAll();
    try {
      const data = await post('/api/sql', currentPayload());
      applyPublic(data.state);
      state.sqlResult = data.result;
      state.sqlGenerated = true;
      state.sqlLoading = false;
      renderAll();
    } catch (err) {
      state.sqlLoading = false;
      state.sqlGenerated = true;
      state.sqlResult = { tables: [], remarques: [errorText(err)], sql: '' };
      renderAll();
      notifier(errorText(err));
    }
  }

  sendFreeChat = async function (override) {
    const inp = $('freeChatInput');
    const texte = (override !== undefined && override !== null ? String(override) : inp.value).trim();
    if ((!texte && !state.freeChatAttachments.length) || state.freeChatThinking) return;
    const noms = state.freeChatAttachments.map(f => f.name).join(', ');
    const pieces = state.freeChatAttachments.map(f => f.texte
      ? ("### Fichier joint : " + f.name + "\n" + f.texte)
      : ("### Fichier joint : " + f.name + "\n(Contenu non disponible.)"));
    const question = texte || 'Peux-tu analyser ce ou ces fichiers ?';
    const message = (question + (pieces.length ? "\n\nDOCUMENTS JOINTS :\n" + pieces.join("\n\n") : '')).trim();
    state.freeChatMessages.push({ role: 'user', text: question + (noms ? ' (' + noms + ')' : '') });
    state.freeChatAttachments = [];
    if (override === undefined || override === null) inp.value = '';
    nxAjusterChampMessage(inp);
    state.freeChatThinking = true;
    renderFreeChat();
    try {
      const data = await post('/api/chat', currentPayload({ message }));
      applyPublic(data.state);
      state.freeChatMessages.push({ role: 'assistant', text: data.replyHtml || esc(data.reply) });
    } catch (err) {
      state.freeChatMessages.push({ role: 'assistant', text: messageErreur(errorText(err)) });
      notifier(errorText(err));
    }
    state.freeChatThinking = false;
    renderAll();
    saveSession();
  };

  // ---------------------------------------------------------------------
  // Écouteurs des boutons
  // ---------------------------------------------------------------------
  $('runAuditBtn').onclick = runAudit;
  $('validateJsonBtn').onclick = validateJson;
  $('proposeSqlBtn').onclick = proposerSql;
  $('juryBtn').onclick = lancerJury;
  $('sendMentorBtn').onclick = sendMentor;
  $('sendFreeChatBtn').onclick = () => sendFreeChat();
  document.querySelectorAll('.chat-sug').forEach(b => b.onclick = () => sendFreeChat(b.dataset.chatQ));

  $('goMentorBtn').onclick = () => { state.activeTab = 'mentor'; renderTabsAndJourney(); ensureMentorStarted(); };
  $('tabBar').addEventListener('click', e => {
    const b = e.target.closest('[data-tab]');
    if (b && b.dataset.tab === 'mentor') setTimeout(ensureMentorStarted, 0);
  });

  $('clearFreeChatBtn').onclick = () => {
    state.freeChatMessages = [{ role: 'assistant', text: "Nouvelle conversation libre ouverte. De quoi veux-tu discuter ?" }];
    state.freeChatAttachments = [];
    if (state.sessionId) post('/api/chat/reset', currentPayload()).catch(() => {});
    renderFreeChat();
  };

  // Rétablit la session serveur quand un ancien historique local est ouvert.
  const ancienOpenSession = openSession;
  openSession = function (id) {
    ancienOpenSession(id);
    const sid = state.sessionId;
    if (!sid) return;
    post('/api/session/restore', { sessionId: sid, snapshot: state.serverSnapshot || null })
      .then(data => {
        if (state.sessionId !== sid) return;
        applyPublic(data.state);
        renderAll();
      })
      .catch(() => {
        if (state.sessionId !== sid) return;
        state.sessionId = null;
        renderAll();
        notifier("Cette session n'est plus disponible sur le serveur. Relance un audit pour continuer.");
      });
  };

  // Nouvelle session : on garde les réglages choisis et on oublie la session serveur.
  const ancienStartNewSession = startNewSession;
  startNewSession = function () {
    const garde = { method: state.method, level: state.level, umlType: state.umlType, mode: state.mode };
    ancienStartNewSession();
    Object.assign(state, garde);
    clearServerFields();
    state._settingsKey = settingsKey();
    state.messages = [welcomeMsg];
    state.activeTab = 'audit';
    state.apiMissing = !!state.configAlerte;
    renderAll();
    renderAttachments();
    renderHistory();
  };
  $('newSessionBtn').onclick = () => { saveSession(); startNewSession(); closeSb(); };

  // Changement de réglage : on garde du texte et on repart d'une session vide.
  function reinitialiserApresReglage() {
    const garde = { method: state.method, level: state.level, umlType: state.umlType, mode: state.mode };
    const description = $('exerciseInput').value;
    applyScenario('empty');
    Object.assign(state, garde);
    clearServerFields();
    state._settingsKey = settingsKey();
    state.activeTab = 'audit';
    state.mentorStarted = false;
    state.messages = [welcomeMsg];
    $('jsonEditor').value = '';
    if (description.trim()) $('exerciseInput').value = description;
    state.apiMissing = !!state.configAlerte;
    renderAll();
    notifier('Réglages modifiés : relance l’audit pour repartir sur cette configuration.');
  }
  function verifierReglages() {
    const cle = settingsKey();
    if (cle === state._settingsKey) return;
    reinitialiserApresReglage();
  }
  document.addEventListener('click', e => {
    if (e.target.closest('[data-level],[data-method],[data-mode]')) setTimeout(verifierReglages, 0);
  });
  $('umlTypeSelect').addEventListener('change', () => setTimeout(verifierReglages, 0));

  // ---------------------------------------------------------------------
  // Extraction réelle des fichiers (TXT, Markdown, JSON, CSV, PDF, DOCX)
  // ---------------------------------------------------------------------
  function nomFichierLisible(file) { return (file.name || 'fichier'); }
  function lireFichierTexte(file) {
    return new Promise((resolve, reject) => {
      const lecteur = new FileReader();
      lecteur.onload = () => resolve(String(lecteur.result || ''));
      lecteur.onerror = () => reject(new Error('Lecture du fichier impossible.'));
      lecteur.readAsText(file);
    });
  }
  function lireFichierBase64(file) {
    return new Promise((resolve, reject) => {
      const lecteur = new FileReader();
      lecteur.onload = () => {
        const s = String(lecteur.result || '');
        resolve(s.slice(s.indexOf(',') + 1));
      };
      lecteur.onerror = () => reject(new Error('Lecture du fichier impossible.'));
      lecteur.readAsDataURL(file);
    });
  }
  async function extraireTexte(file) {
    const ext = (file.name.split('.').pop() || '').toLowerCase();
    if (['txt', 'md', 'markdown', 'json', 'csv', 'xml', 'yml', 'yaml', 'py', 'js', 'html', 'htm'].includes(ext)) {
      return (await lireFichierTexte(file)).trim();
    }
    if (['pdf', 'docx'].includes(ext)) {
      const data = await lireFichierBase64(file);
      const rep = await post('/api/extract', { filename: file.name, data });
      return (rep.texte || '').trim();
    }
    throw new Error("Extraction automatique non disponible pour ce format. Formats acceptés : TXT, Markdown, JSON, CSV, PDF, DOCX.");
  }
  async function traiterFichiers(filesList) {
    for (const file of Array.from(filesList || [])) {
      addFiles([file]);
      const att = state.attachments.find(a => a.name === file.name && a.size === file.size);
      if (att && att._extrait) continue;
      try {
        const texte = await extraireTexte(file);
        if (!texte) throw new Error('Le fichier ne contient aucun texte lisible.');
        const box = $('exerciseInput');
        box.value = box.value.trim() ? box.value.trim() + '\n\n' + texte : texte;
        if (att) att._extrait = true;
        const hint = $('attachmentHint');
        if (hint) hint.textContent = "Texte extrait ajouté ci-dessous : vérifie-le avant de lancer l'audit.";
        notifier('Texte extrait de ' + nomFichierLisible(file));
      } catch (err) {
        if (att) att._extrait = false;
        notifier(errorText(err));
      }
    }
    renderAttachments();
  }
  const champFichier = $('exerciseFileInput');
  champFichier.onchange = async e => { const fs = Array.from(e.target.files || []); champFichier.value = ''; await traiterFichiers(fs); };
  $('auditComposer').addEventListener('drop', e => { if (e.dataTransfer && e.dataTransfer.files) traiterFichiers(e.dataTransfer.files); });
  const fauxExtraire = $('simulateExtractBtn');
  if (fauxExtraire) fauxExtraire.style.display = 'none';

  // Fichiers joints dans l'onglet Questions : lecture locale du texte pour l'envoyer au modèle.
  const champChat = $('freeChatFileInput');
  $('freeChatFileBtn').onclick = () => champChat.click();
  champChat.onchange = async e => {
    const fs = Array.from(e.target.files || []);
    champChat.value = '';
    for (const file of fs) {
      try {
        const texte = await extraireTexte(file);
        state.freeChatAttachments.push({ name: file.name, size: file.size, texte: texte.slice(0, 12000) });
      } catch (err) {
        notifier(errorText(err));
      }
    }
    renderFreeChat();
  };

  // ---------------------------------------------------------------------
  // Dictée vocale : MediaRecorder, aperçu en direct et Whisper côté serveur
  // ---------------------------------------------------------------------
  let enregistreur = null, fluxMicro = null, morceauxAudio = [], minuteurRec = null;
  let minuteurLive = null, envoiLiveEnCours = false, generationDictee = 0;
  let dicteeActive = false, ouvertureMicro = false;
  // Quota Groq : 10 requêtes par minute. On réserve 2 requêtes pour la
  // transcription finale et on espace les aperçus d'au moins 6,5 secondes.
  const STT_FENETRE_MS = 60000;
  const STT_INTERVALLE_MS = 6500;
  const STT_APERCUS_MAX = 8;
  let appelsSTT = [];

  function mimeAudioChoisi() {
    if (!window.MediaRecorder || typeof MediaRecorder.isTypeSupported !== 'function') return '';
    const candidats = ['audio/webm;codecs=opus', 'audio/webm', 'audio/ogg;codecs=opus', 'audio/mp4'];
    return candidats.find(m => MediaRecorder.isTypeSupported(m)) || '';
  }
  function nettoyerFluxMicro() {
    if (fluxMicro) fluxMicro.getTracks().forEach(track => { try { track.stop(); } catch (_) {} });
    fluxMicro = null;
  }
  function angleAudio(blob) {
    return new Promise((resolve, reject) => {
      const lecteur = new FileReader();
      lecteur.onload = () => { const r = String(lecteur.result || ''); resolve(r.slice(r.indexOf(',') + 1)); };
      lecteur.onerror = () => reject(new Error("Lecture de l'enregistrement impossible."));
      lecteur.readAsDataURL(blob);
    });
  }
  function panneauLive(pourChat) {
    return pourChat ? [$('chatVoiceLive'), $('chatVoiceLiveText')] : [$('voiceLive'), $('voiceLiveText')];
  }
  function afficherLive(pourChat, texte) {
    const [boite, zone] = panneauLive(pourChat);
    if (!boite || !zone) return;
    boite.classList.remove('nx-masque');
    zone.textContent = texte || 'En attente de parole…';
  }
  function cacherLive(pourChat) {
    const [boite, zone] = panneauLive(pourChat);
    if (boite) boite.classList.add('nx-masque');
    if (zone) zone.textContent = 'En attente de parole…';
  }
  function finDictee() {
    state.recording = false;
    state.freeChatRecording = false;
    state.transcribing = false;
    updateMicUi();
    renderFreeChat();
  }

  function appelsRecentsSTT() {
    const maintenant = Date.now();
    appelsSTT = appelsSTT.filter(t => maintenant - t < STT_FENETRE_MS);
    return appelsSTT;
  }
  function marquerAppelSTT() {
    appelsRecentsSTT();
    appelsSTT.push(Date.now());
  }
  function peutEnvoyerApercuSTT() {
    const recents = appelsRecentsSTT();
    if (recents.length >= STT_APERCUS_MAX) return false;
    const dernier = recents.length ? recents[recents.length - 1] : 0;
    return !dernier || Date.now() - dernier >= STT_INTERVALLE_MS;
  }
  async function attendreCreneauFinalSTT() {
    for (let essai = 0; essai < 30; essai++) {
      const recents = appelsRecentsSTT();
      const maintenant = Date.now();
      const dernier = recents.length ? recents[recents.length - 1] : 0;
      let attente = Math.max(0, STT_INTERVALLE_MS - (maintenant - dernier));
      if (recents.length >= 10) {
        attente = Math.max(attente, STT_FENETRE_MS - (maintenant - recents[0]) + 100);
      }
      if (attente <= 0) return;
      await sleep(Math.min(attente, STT_INTERVALLE_MS));
    }
  }

  async function envoyerApercuLive(gen, pourChat, type) {
    if (!dicteeActive || gen !== generationDictee || envoiLiveEnCours || !morceauxAudio.length) return;
    const blob = new Blob(morceauxAudio.slice(), { type });
    if (blob.size < 800) return;
    if (!peutEnvoyerApercuSTT()) return;
    envoiLiveEnCours = true;
    marquerAppelSTT();
    try {
      const donnees = await angleAudio(blob);
      const reponse = await post('/api/transcribe', { data: donnees, mime: type, language: 'fr' });
      if (!dicteeActive || gen !== generationDictee) return;
      const texte = String(reponse.texte || '').trim();
      if (texte) afficherLive(pourChat, texte);
    } catch (_) {
      // Un échec ponctuel de l'aperçu ne doit pas arrêter l'enregistrement.
      // La transcription finale affichera l'erreur s'il y en a encore une.
    } finally {
      envoiLiveEnCours = false;
    }
  }

  function arreterDictee() {
    if (!enregistreur) return;
    dicteeActive = false;
    if (minuteurRec) clearInterval(minuteurRec);
    if (minuteurLive) clearInterval(minuteurLive);
    minuteurRec = null;
    minuteurLive = null;
    state.recording = false;
    state.freeChatRecording = false;
    state.transcribing = true;
    updateMicUi();
    renderFreeChat();
    try { if (enregistreur.state !== 'inactive') enregistreur.stop(); }
    catch (_) { nettoyerFluxMicro(); enregistreur = null; finDictee(); notifier("L'arrêt de l'enregistrement a échoué. Réessaie."); }
  }

  async function demarrerDictee(pourChat) {
    if (state.transcribing) { notifier('Transcription en cours… attends un instant.'); return; }
    if (enregistreur || ouvertureMicro) return;
    if (!navigator.mediaDevices || !navigator.mediaDevices.getUserMedia || !window.MediaRecorder) {
      notifier("L'enregistrement vocal n'est pas pris en charge par ce navigateur.");
      return;
    }
    ouvertureMicro = true;
    try {
      fluxMicro = await navigator.mediaDevices.getUserMedia({ audio: true });
    } catch (err) {
      ouvertureMicro = false;
      if (err && (err.name === 'NotAllowedError' || err.name === 'SecurityError')) {
        notifier("Le micro n'est pas autorisé. Clique sur l'icône de cadenas du navigateur, autorise le micro, puis réessaie.");
      } else if (err && (err.name === 'NotFoundError' || err.name === 'DevicesNotFoundError')) {
        notifier('Aucun microphone détecté sur cet appareil.');
      } else if (err && err.name === 'NotReadableError') {
        notifier('Le microphone est utilisé par une autre application.');
      } else {
        notifier("Impossible d'accéder au micro : " + errorText(err));
      }
      return;
    }
    ouvertureMicro = false;
    const type = mimeAudioChoisi();
    try {
      enregistreur = type ? new MediaRecorder(fluxMicro, { mimeType: type }) : new MediaRecorder(fluxMicro);
    } catch (err) {
      nettoyerFluxMicro();
      enregistreur = null;
      notifier("L'enregistrement audio n'a pas pu démarrer : " + errorText(err));
      return;
    }
    morceauxAudio = [];
    const pourChatCopie = !!pourChat;
    const typeCopie = enregistreur.mimeType || type || 'audio/webm';
    const gen = ++generationDictee;
    dicteeActive = true;
    envoiLiveEnCours = false;
    enregistreur.ondataavailable = event => { if (event.data && event.data.size) morceauxAudio.push(event.data); };
    enregistreur.onerror = event => {
      dicteeActive = false;
      nettoyerFluxMicro();
      if (minuteurRec) clearInterval(minuteurRec);
      if (minuteurLive) clearInterval(minuteurLive);
      minuteurRec = null; minuteurLive = null;
      enregistreur = null;
      cacherLive(pourChatCopie);
      finDictee();
      notifier("Erreur pendant l'enregistrement : " + (event && event.error ? event.error.name : 'inconnue'));
    };
    enregistreur.onstop = async () => {
      dicteeActive = false;
      if (minuteurRec) clearInterval(minuteurRec);
      if (minuteurLive) clearInterval(minuteurLive);
      minuteurRec = null; minuteurLive = null;
      const morceaux = morceauxAudio.slice();
      morceauxAudio = [];
      enregistreur = null;
      nettoyerFluxMicro();
      state.recording = false;
      state.freeChatRecording = false;
      state.transcribing = true;
      updateMicUi();
      renderFreeChat();
      if (!morceaux.length) { cacherLive(pourChatCopie); finDictee(); notifier('Aucun son enregistré. Réessaie en parlant plus près du micro.'); return; }
      const blob = new Blob(morceaux, { type: typeCopie });
      try {
        const donnees = await angleAudio(blob);
        await attendreCreneauFinalSTT();
        marquerAppelSTT();
        const reponse = await post('/api/transcribe', { data: donnees, mime: typeCopie, language: 'fr' });
        const texte = String(reponse.texte || '').trim();
        if (!texte) throw new Error('Aucun texte reconnu.');
        const champ = $(pourChatCopie ? 'freeChatInput' : 'exerciseInput');
        const avant = champ.value.trim();
        champ.value = avant ? avant + '\n' + texte : texte;
        nxAjusterChampMessage(champ);
        notifier('Texte transcrit ajouté.');
      } catch (err) {
        notifier('Transcription impossible : ' + errorText(err));
      }
      cacherLive(pourChatCopie);
      state.transcribing = false;
      updateMicUi();
      renderFreeChat();
    };
    state.recSeconds = 0;
    if (pourChat) state.freeChatRecording = true; else state.recording = true;
    updateMicUi();
    renderFreeChat();
    afficherLive(pourChat, '');
    minuteurRec = setInterval(() => {
      state.recSeconds += 1;
      const chrono = $('recTimer');
      if (chrono) chrono.textContent = Math.floor(state.recSeconds / 60) + ':' + String(state.recSeconds % 60).padStart(2, '0');
      if (state.recSeconds >= 90) arreterDictee();
    }, 1000);
    minuteurLive = setInterval(() => { envoyerApercuLive(gen, pourChatCopie, typeCopie); }, 1200);
    try { enregistreur.start(500); }
    catch (err) {
      dicteeActive = false;
      if (minuteurRec) clearInterval(minuteurRec);
      if (minuteurLive) clearInterval(minuteurLive);
      minuteurRec = null; minuteurLive = null;
      nettoyerFluxMicro();
      enregistreur = null;
      cacherLive(pourChatCopie);
      finDictee();
      notifier("L'enregistrement audio n'a pas pu démarrer : " + errorText(err));
    }
  }

  $('micBtn').onclick = () => { if (state.recording) arreterDictee(); else demarrerDictee(false); };
  $('stopRecBtn').onclick = arreterDictee;
  $('freeChatMicBtn').onclick = () => { if (state.freeChatRecording) arreterDictee(); else demarrerDictee(true); };
  $('stopFreeChatRecBtn').onclick = arreterDictee;

  // ---------------------------------------------------------------------
  // Démarrage, thème, config, historique et premier contact
  // ---------------------------------------------------------------------
  const ancienEnterMain = enterMain;
  enterMain = function (target) {
    ancienEnterMain(target);
    clearServerFields();
    state.mentorStarted = false;
    setTimeout(() => {
      state._settingsKey = settingsKey();
      state.apiMissing = !!state.configAlerte;
      updateModelStatus();
      renderAll();
    }, 450);
  };

  // ---------------------------------------------------------------------
  // Champs de dialogue qui grandissent avec le texte (Mentor et Questions)
  // ---------------------------------------------------------------------
  function nxAjusterChampMessage(champ) {
    if (!champ) return;
    if (!champ.classList.contains('nx-champ-message-extensible') &&
        !champ.classList.contains('nx-champ-dialogue-extensible')) return;
    champ.style.height = 'auto';
    const hauteurMax = 192; // 12rem
    const hauteur = Math.min(champ.scrollHeight, hauteurMax);
    champ.style.height = hauteur + 'px';
    champ.style.overflowY = champ.scrollHeight > hauteurMax ? 'auto' : 'hidden';
  }
  function nxAjusterChampsMessages() {
    ['mentorInput', 'freeChatInput'].forEach(id => nxAjusterChampMessage($(id)));
    nxMettreAJourBoutonHaut();
  }
  for (const id of ['mentorInput', 'freeChatInput']) {
    const champ = $(id);
    if (champ) champ.addEventListener('input', () => nxAjusterChampMessage(champ));
  }
  window.addEventListener('resize', nxAjusterChampsMessages);

  // Le bouton « retour en haut » apparaît dès que l'utilisateur a descendu la page.
  function nxMettreAJourBoutonHaut() {
    const bouton = $('backToTopBtn');
    if (!bouton) return;
    const defilable = document.documentElement.scrollHeight > window.innerHeight + 4;
    // Sur un grand écran, la page ne défile parfois que de quelques pixels.
    // On affiche le bouton dès que l'utilisateur a commencé à descendre.
    const visible = defilable && window.scrollY > 4;
    bouton.classList.toggle('est-visible', visible);
    bouton.setAttribute('aria-hidden', visible ? 'false' : 'true');
    bouton.tabIndex = visible ? 0 : -1;
  }
  const nxBoutonHaut = $('backToTopBtn');
  if (nxBoutonHaut) {
    nxBoutonHaut.addEventListener('click', () => {
      const reduire = window.matchMedia && window.matchMedia('(prefers-reduced-motion: reduce)').matches;
      window.scrollTo({ top: 0, behavior: reduire ? 'auto' : 'smooth' });
      const titre = document.querySelector('h1');
      if (titre) { titre.setAttribute('tabindex', '-1'); titre.focus({ preventScroll: true }); }
    });
    window.addEventListener('scroll', nxMettreAJourBoutonHaut, { passive: true });
    nxMettreAJourBoutonHaut();
  }

  // Après chaque rendu (changement d'onglet, nouveau message, etc.), on recalcule
  // la hauteur des textareas car elles peuvent passer de masquées à visibles.
  const nxRenderAllAvantMessages = renderAll;
  renderAll = function (...args) {
    nxRenderAllAvantMessages(...args);
    nxAjusterChampsMessages();
  };
  requestAnimationFrame(nxAjusterChampsMessages);

  function appliquerConfiguration(cfg) {
    if (!cfg) return;
    state.configAlerte = cfg.alerte || '';
    state.bureau = !!cfg.bureau;
    const boutonConfiguration = $('desktopConfigBtn');
    if (boutonConfiguration) boutonConfiguration.classList.toggle('nx-masque', !state.bureau);
    state.modeLocal = !!cfg.mode_local;
    state.messageLocal = cfg.message_local || '';
    state.modelesOllama = Array.isArray(cfg.modeles_ollama) ? cfg.modeles_ollama : [];
    state.ollamaJoignable = !!cfg.ollama_joignable;
    if (cfg.modele) { state.modeleIA = cfg.modele; updateModelStatus(); }
    state.optionsModeles = Array.isArray(cfg.options_modeles) ? cfg.options_modeles : [];
    state.fournisseursBureau = Array.isArray(cfg.fournisseurs_bureau) ? cfg.fournisseurs_bureau : [];
    state.fournisseurActif = cfg.fournisseur_actif || '';
    state.modeleActif = cfg.modele_actif || '';
    state.apiMissing = !!cfg.alerte;
    const alerte = $('apiAlert');
    if (alerte) {
      alerte.classList.toggle('nx-masque', !cfg.alerte);
      alerte.classList.toggle('nx-affiche-flex', !!cfg.alerte);
    }
    if (cfg.alerte) {
      const p = document.querySelector('#apiAlert p');
      if (p) p.textContent = cfg.alerte;
    }
    const note = $('ollamaNotice');
    if (note) {
      note.style.display = state.messageLocal ? 'flex' : 'none';
      const txt = $('ollamaNoticeText');
      if (txt) txt.textContent = state.messageLocal;
    }
  }

  async function chargerConfiguration() {
    const cfg = await get('/api/config');
    appliquerConfiguration(cfg);
    return cfg;
  }

  function rendreListeModeles() {
    const boite = $('modelPickerList');
    const etat = $('modelPickerEtat');
    if (!boite) return;
    const options = state.optionsModeles || [];
    const locaux = options.filter(m => m.local);
    const clouds = options.filter(m => !m.local);

    const carteConfiguration = (f) => `<button type="button" class="nx-carte-modele" data-configurer-fournisseur="${esc(f.id)}" title="Configurer ${esc(f.libelle)}">
      <span class="nx-carte-modele-corps">
        <span class="nx-carte-modele-nom">${esc(f.libelle)}</span>
        <span class="nx-carte-modele-details"><span class="nx-etiquette-modele">Ajouter une clé API</span></span>
      </span>
      <span class="nx-carte-modele-check" style="color: var(--muted);">${ic('arrow-right', 'nx-icone-taille-14')}</span>
    </button>`;

    const carte = (m) => {
      const details = [`<span class="nx-etiquette-modele nx-etiquette-modele--fournisseur">${esc(m.libelle || m.fournisseur)}</span>`];
      if (m.parametres) details.push(`<span class="nx-etiquette-modele">${esc(String(m.parametres))}</span>`);
      if (m.quantisation) details.push(`<span class="nx-etiquette-modele">${esc(String(m.quantisation))}</span>`);
      if (m.taille_go) details.push(`<span class="nx-etiquette-modele">${esc(Number(m.taille_go).toLocaleString('fr-FR') + ' Go')}</span>`);
      if ((m.capacites || []).includes('tools')) details.push('<span class="nx-etiquette-modele">outils</span>');
      return `<button type="button" class="nx-carte-modele" data-fournisseur="${esc(m.fournisseur)}" data-modele="${esc(m.modele)}" ${m.actif ? 'aria-current="true"' : ''}>
        <span class="nx-carte-modele-corps">
          <span class="nx-carte-modele-nom">${esc(m.modele)}</span>
          <span class="nx-carte-modele-details">${details.join('')}</span>
        </span>
        <span class="nx-carte-modele-check">${m.actif ? ic('circle-check', 'nx-icone-taille-14') : ''}</span>
      </button>`;
    };

    let html = '';
    if (locaux.length) {
      html += `<section class="nx-groupe-options-modele"><h3 class="nx-groupe-options-titre">Ollama local <span>${locaux.length}</span></h3><div class="nx-groupe-options-liste">${locaux.map(carte).join('')}</div></section>`;
    } else if (!state.ollamaJoignable) {
      html += `<div class="nx-liste-modeles-vide"><div class="nx-liste-modeles-vide-titre">Ollama ne répond pas</div><p>Lance l'application Ollama ou la commande <code>ollama serve</code>, puis actualise cette liste.</p></div>`;
    } else {
      html += `<div class="nx-liste-modeles-vide"><div class="nx-liste-modeles-vide-titre">Aucun modèle local installé</div><p>Dans un terminal, lance par exemple <code>ollama pull qwen2.5:3b</code>, puis actualise cette liste.</p></div>`;
    }
    if (clouds.length) {
      html += `<section class="nx-groupe-options-modele"><h3 class="nx-groupe-options-titre">Fournisseurs cloud configurés <span>${clouds.length}</span></h3><div class="nx-groupe-options-liste">${clouds.map(carte).join('')}</div></section>`;
    }
    if (state.bureau) {
      const fournisseursCloud = (state.fournisseursBureau || []).filter(f => !f.local);
      const nonConfigures = fournisseursCloud.filter(f => !f.cle_configuree);
      if (nonConfigures.length) {
        html += `<section class="nx-groupe-options-modele">
          <h3 class="nx-groupe-options-titre">Ajouter un fournisseur cloud <span>${nonConfigures.length}</span></h3>
          <p class="nx-aide-config-bureau">Choisis le fournisseur, son modèle puis sa clé API. Tout se fait dans l'application, sans modifier de fichier.</p>
          <div class="nx-groupe-options-liste">${nonConfigures.map(carteConfiguration).join('')}</div>
        </section>`;
      }
      html += `<section class="nx-groupe-options-modele">
        <button type="button" class="nx-bouton-outil nx-bouton-config-modele" data-ouvrir-config="1">Choisir un fournisseur, un modèle et une clé API</button>
      </section>`;
    }
    boite.innerHTML = html;
    if (etat) {
      const actif = options.find(m => m.actif);
      etat.textContent = options.length
        ? options.length + ' modèle' + (options.length > 1 ? 's' : '') + ' disponible' + (options.length > 1 ? 's' : '') +
          (actif ? ' · actif : ' + actif.libelle + ' - ' + actif.modele : '')
        : 'Aucun modèle disponible.';
    }
  }

  async function rafraichirListeModeles() {
    const boite = $('modelPickerList');
    if (boite) boite.innerHTML = '<p class="nx-liste-modeles-chargement">Lecture des modèles disponibles…</p>';
    try {
      await chargerConfiguration();
      rendreListeModeles();
    } catch (err) {
      if (boite) boite.innerHTML = `<div class="nx-liste-modeles-vide"><div class="nx-liste-modeles-vide-titre">Lecture impossible</div><p>${esc(errorText(err))}</p></div>`;
    }
  }

  // -------------------------------------------------------------------
  // Application de bureau : fournisseur, modèle et clé API
  // -------------------------------------------------------------------
  const dialogueConfig = $('desktopConfigDialog');
  let configBureau = null;
  let configurationEnCours = false;

  function retourConfiguration(message, estErreur) {
    const zone = $('desktopConfigEtat');
    if (!zone) return;
    zone.textContent = message || '';
    if (estErreur) zone.style.color = 'var(--error)';
    else if (message) zone.style.color = 'var(--success)';
    else zone.style.removeProperty('color');
  }

  function fournisseurBureau(identifiant) {
    if (!configBureau || !Array.isArray(configBureau.fournisseurs)) return null;
    return configBureau.fournisseurs.find(f => f.id === identifiant) || null;
  }

  function afficherEtatDictee(fournisseur) {
    const prete = !!(configBureau && configBureau.dictee_configuree);
    const badge = $('desktopDictationBadge');
    if (badge) {
      badge.textContent = prete ? 'prête' : 'clé Groq requise';
      badge.style.color = prete ? 'var(--success)' : 'var(--muted)';
    }
    const champ = $('desktopDictationKey');
    if (champ) champ.placeholder = prete ? 'Clé déjà enregistrée, laisse vide pour la conserver' : 'gsk_...';
    const formulaire = $('desktopDictationForm');
    const etat = $('desktopDictationEtat');
    if (!formulaire || !etat) return;
    if (fournisseur && fournisseur.id === 'groq') {
      if (champ) champ.value = '';
      formulaire.classList.add('nx-masque');
      etat.textContent = prete
        ? "La clé Groq du fournisseur actif sert aussi à la dictée vocale."
        : "La clé saisie ci-dessus servira aussi à la dictée vocale après enregistrement.";
    } else {
      formulaire.classList.remove('nx-masque');
      etat.textContent = prete
        ? "Une clé Groq est déjà enregistrée pour la dictée. Tu peux la laisser ou la remplacer."
        : "La dictée vocale utilise Groq. Ajoute sa clé ici, même si l'audit utilise un autre fournisseur.";
    }
  }

  function mettreAJourBoutonConfiguration() {
    const bouton = $('desktopConfigSave');
    if (!bouton) return;
    if (!configBureau) { bouton.disabled = true; return; }
    const select = $('desktopProviderSelect');
    const fournisseur = select ? fournisseurBureau(select.value) : null;
    let possible = !!fournisseur;
    if (fournisseur && fournisseur.local) {
      const liste = $('desktopOllamaModel');
      possible = !!(liste && !liste.disabled && liste.value);
    }
    bouton.disabled = configurationEnCours || !possible;
  }

  function afficherFournisseurBureau() {
    const select = $('desktopProviderSelect');
    const fournisseur = select ? fournisseurBureau(select.value) : null;
    if (!fournisseur) return;

    const description = $('desktopProviderDescription');
    if (description) description.textContent = fournisseur.description || '';
    const blocCloud = $('desktopCloudModelBloc');
    const blocOllama = $('desktopOllamaModelBloc');
    const sectionCle = $('desktopCleSection');
    const champCleGlobal = $('desktopApiKey');
    if (champCleGlobal) champCleGlobal.value = '';
    if (blocCloud) blocCloud.classList.toggle('nx-masque', !!fournisseur.local);
    if (blocOllama) blocOllama.classList.toggle('nx-masque', !fournisseur.local);
    if (sectionCle) sectionCle.classList.toggle('nx-masque', !!fournisseur.local);

    if (fournisseur.local) {
      const liste = $('desktopOllamaModel');
      const etatOllama = $('desktopOllamaEtat');
      const infos = configBureau && Array.isArray(configBureau.modeles_ollama) ? configBureau.modeles_ollama : [];
      if (liste) {
        liste.innerHTML = infos.length
          ? infos.map(m => `<option value="${esc(m.nom)}">${esc(m.nom)}${m.taille_go ? ' · ' + esc(String(m.taille_go).replace('.', ',')) + ' Go' : ''}</option>`).join('')
          : '<option value="">Aucun modèle installé</option>';
        liste.disabled = !infos.length;
        const cible = infos.find(m => m.nom === fournisseur.modele) || infos[0];
        if (cible) liste.value = cible.nom;
      }
      if (etatOllama) {
        if (configBureau && !configBureau.ollama_joignable) {
          etatOllama.textContent = "Ollama ne répond pas sur cet ordinateur. Installe-le et lance-le, puis rouvre ces paramètres.";
        } else if (!infos.length) {
          etatOllama.textContent = "Ollama répond, mais aucun modèle n'est installé. Lance ollama pull qwen2.5:3b.";
        } else {
          etatOllama.textContent = infos.length + (infos.length > 1 ? ' modèles installés.' : ' modèle installé.');
        }
      }
    } else {
      const liste = $('desktopCloudModelSelect');
      const personnalise = $('desktopCloudModelCustom');
      const proposes = [];
      const ajouter = valeur => { if (valeur && !proposes.includes(valeur)) proposes.push(valeur); };
      ajouter(fournisseur.modele_par_defaut);
      (fournisseur.modeles || []).forEach(ajouter);
      ajouter(fournisseur.modele);
      if (liste) {
        liste.innerHTML = proposes.map(m => `<option value="${esc(m)}">${esc(m)}</option>`).join('');
        liste.value = fournisseur.modele || fournisseur.modele_par_defaut || proposes[0] || '';
      }
      if (personnalise) personnalise.value = '';
      const champCle = $('desktopApiKey');
      if (champCle) {
        champCle.value = '';
        champCle.placeholder = fournisseur.cle_configuree
          ? 'Clé déjà enregistrée, laisse vide pour la conserver'
          : (fournisseur.exemple_cle || 'Colle ta clé API');
      }
      const etiquette = $('desktopCleLabel');
      if (etiquette) etiquette.textContent = 'Clé API ' + fournisseur.libelle;
      const aide = $('desktopCleAide');
      if (aide) aide.textContent = 'Obtiens ta clé sur';
      const lien = $('desktopConsoleLink');
      if (lien) {
        lien.href = fournisseur.console_url || '#';
        try {
          lien.textContent = new URL(fournisseur.console_url).hostname;
        } catch (_) {
          lien.textContent = 'la page du fournisseur';
        }
      }
      const etatCle = $('desktopCleEtat');
      if (etatCle) {
        etatCle.textContent = fournisseur.cle_configuree
          ? 'Une clé ' + fournisseur.libelle + ' est déjà enregistrée. Laisse ce champ vide pour la conserver.'
          : 'Aucune clé ' + fournisseur.libelle + ' enregistrée sur cet ordinateur.';
      }
    }
    afficherEtatDictee(fournisseur);
    mettreAJourBoutonConfiguration();
  }

  function remplirConfigurationBureau(info, fournisseurChoisi) {
    configBureau = info;
    const fournisseurs = Array.isArray(info.fournisseurs) ? info.fournisseurs : [];
    const select = $('desktopProviderSelect');
    if (select) {
      select.innerHTML = fournisseurs.map(f => `<option value="${esc(f.id)}">${esc(f.libelle)}</option>`).join('');
      let cible = fournisseurChoisi || info.fournisseur_propose || (fournisseurs[0] && fournisseurs[0].id) || '';
      if (!fournisseurs.some(f => f.id === cible)) cible = fournisseurs[0] ? fournisseurs[0].id : '';
      select.value = cible;
    }
    const champCle = $('desktopApiKey');
    if (champCle) champCle.value = '';
    const champDictee = $('desktopDictationKey');
    if (champDictee) champDictee.value = '';
    afficherFournisseurBureau();
  }

  async function rafraichirConfigurationBureau(fournisseurChoisi) {
    if (!dialogueConfig) return;
    retourConfiguration('Lecture de la configuration...', false);
    const bouton = $('desktopConfigSave');
    if (bouton) bouton.disabled = true;
    try {
      remplirConfigurationBureau(await get('/api/desktop/config'), fournisseurChoisi);
      retourConfiguration('', false);
    } catch (err) {
      retourConfiguration('Lecture impossible : ' + errorText(err), true);
    }
  }

  async function ouvrirConfigurationBureau(fournisseurChoisi) {
    if (!dialogueConfig || !state.bureau) return;
    if (typeof dialogueConfig.showModal === 'function') dialogueConfig.showModal();
    else dialogueConfig.setAttribute('open', '');
    retourConfiguration('', false);
    await rafraichirConfigurationBureau(fournisseurChoisi);
  }

  async function enregistrerConfigurationBureau() {
    if (configurationEnCours || !configBureau) return;
    const select = $('desktopProviderSelect');
    const fournisseur = select ? fournisseurBureau(select.value) : null;
    if (!fournisseur || !select) return;
    const bouton = $('desktopConfigSave');
    const boutonDictee = $('desktopDictationSave');
    const champCle = $('desktopApiKey');
    const champDictee = $('desktopDictationKey');
    const choixOllama = $('desktopOllamaModel');
    const choixCloud = $('desktopCloudModelSelect');
    const modelePersonnalise = $('desktopCloudModelCustom');
    configurationEnCours = true;
    select.disabled = true;
    if (bouton) bouton.disabled = true;
    if (boutonDictee) boutonDictee.disabled = true;
    retourConfiguration('Enregistrement de la configuration...', false);
    try {
      const corps = { fournisseur: fournisseur.id };
      if (fournisseur.local) {
        if (!choixOllama || choixOllama.disabled || !choixOllama.value) {
          throw new Error("Aucun modèle Ollama n'est disponible. Installe-le puis rouvre les paramètres.");
        }
        corps.modele = choixOllama.value;
      } else {
        corps.modele = (modelePersonnalise && modelePersonnalise.value.trim())
          || (choixCloud && choixCloud.value)
          || '';
        if (!corps.modele) throw new Error("Choisis un modèle pour continuer.");
        corps.cle = champCle ? champCle.value.trim() : '';
      }
      const resultat = await post('/api/desktop/config', corps);
      if (champCle) champCle.value = '';
      if (modelePersonnalise) modelePersonnalise.value = '';
      appliquerConfiguration(resultat.config);
      configBureau = Object.assign({}, configBureau, resultat.etat || {});
      notifier(resultat.message || 'Configuration enregistrée.');
      const dicteeEnAttente = !!(champDictee && champDictee.value.trim() && fournisseur.id !== 'groq');
      if (dicteeEnAttente) {
        afficherEtatDictee(fournisseur);
        retourConfiguration(fournisseur.libelle + ' est enregistré. Clique maintenant sur « Enregistrer pour la dictée » pour la clé Groq.', false);
      } else {
        retourConfiguration(resultat.message || 'Configuration enregistrée.', false);
        if (dialogueConfig && typeof dialogueConfig.close === 'function') dialogueConfig.close();
      }
    } catch (err) {
      retourConfiguration(errorText(err), true);
    } finally {
      configurationEnCours = false;
      select.disabled = false;
      if (boutonDictee) boutonDictee.disabled = false;
      mettreAJourBoutonConfiguration();
    }
  }

  async function enregistrerDicteeBureau() {
    if (configurationEnCours) return;
    const bouton = $('desktopDictationSave');
    const champ = $('desktopDictationKey');
    const etat = $('desktopDictationEtat');
    const select = $('desktopProviderSelect');
    const fournisseur = select ? fournisseurBureau(select.value) : null;
    configurationEnCours = true;
    if (bouton) bouton.disabled = true;
    if (etat) {
      etat.textContent = "Enregistrement de la clé de dictée...";
      etat.style.removeProperty('color');
    }
    try {
      const resultat = await post('/api/desktop/dictation', { cle: champ ? champ.value.trim() : '' });
      if (champ) champ.value = '';
      configBureau = Object.assign({}, configBureau, resultat.etat || {});
      notifier(resultat.message || 'La dictée vocale est prête.');
      afficherEtatDictee(fournisseur);
      const zone = $('desktopDictationEtat');
      if (zone) {
        zone.textContent = "Dictée vocale prête avec Groq. La clé est enregistrée sur cet ordinateur.";
        zone.style.color = 'var(--success)';
      }
    } catch (err) {
      if (etat) {
        etat.textContent = errorText(err);
        etat.style.color = 'var(--error)';
      }
    } finally {
      configurationEnCours = false;
      if (bouton) bouton.disabled = false;
      mettreAJourBoutonConfiguration();
    }
  }

  const boutonConfiguration = $('desktopConfigBtn');
  if (boutonConfiguration) {
    boutonConfiguration.addEventListener('click', async () => {
      if (state.auditRunning || state.thinking || state.transcribing) {
        notifier("Attends la fin de l'action en cours avant de changer de configuration.");
        return;
      }
      await ouvrirConfigurationBureau();
    });
  }
  if (dialogueConfig) {
    const fermerConfiguration = $('desktopConfigCloseBtn');
    if (fermerConfiguration) fermerConfiguration.addEventListener('click', () => dialogueConfig.close());
    dialogueConfig.addEventListener('close', () => {
      const cle = $('desktopApiKey');
      const dictee = $('desktopDictationKey');
      const autre = $('desktopCloudModelCustom');
      if (cle) cle.value = '';
      if (dictee) dictee.value = '';
      if (autre) autre.value = '';
      retourConfiguration('', false);
    });
    dialogueConfig.addEventListener('click', (event) => {
      if (event.target !== dialogueConfig) return;
      const r = dialogueConfig.getBoundingClientRect();
      if (event.clientX < r.left || event.clientX > r.right || event.clientY < r.top || event.clientY > r.bottom) {
        dialogueConfig.close();
      }
    });
    const selectFournisseur = $('desktopProviderSelect');
    if (selectFournisseur) selectFournisseur.addEventListener('change', () => {
      retourConfiguration('', false);
      afficherFournisseurBureau();
    });
    const selectModele = $('desktopCloudModelSelect');
    const modelePersonnalise = $('desktopCloudModelCustom');
    if (selectModele && modelePersonnalise) selectModele.addEventListener('change', () => {
      modelePersonnalise.value = '';
    });
    const boutonEnregistrer = $('desktopConfigSave');
    if (boutonEnregistrer) boutonEnregistrer.addEventListener('click', enregistrerConfigurationBureau);
    const boutonDictee = $('desktopDictationSave');
    if (boutonDictee) boutonDictee.addEventListener('click', enregistrerDicteeBureau);
  }

  const dialogueModele = $('modelPickerDialog');
  if (dialogueModele) {
    const boutonModele = $('modelPickerBtn');
    if (boutonModele) {
      boutonModele.addEventListener('click', async () => {
        if (state.auditRunning || state.thinking || state.transcribing) {
          notifier("Attends la fin de l'action en cours avant de changer de modèle.");
          return;
        }
        if (typeof dialogueModele.showModal === 'function') dialogueModele.showModal();
        else dialogueModele.setAttribute('open', '');
        await rafraichirListeModeles();
      });
    }
    const fermerModele = $('modelPickerCloseBtn');
    if (fermerModele) fermerModele.addEventListener('click', () => dialogueModele.close());
    dialogueModele.addEventListener('click', (event) => {
      if (event.target !== dialogueModele) return;
      const r = dialogueModele.getBoundingClientRect();
      if (event.clientX < r.left || event.clientX > r.right || event.clientY < r.top || event.clientY > r.bottom) {
        dialogueModele.close();
      }
    });
    const actualiser = $('modelPickerRefreshBtn');
    if (actualiser) actualiser.addEventListener('click', rafraichirListeModeles);
    const liste = $('modelPickerList');
    if (liste) liste.addEventListener('click', async (event) => {
      const boutonConfig = event.target.closest('[data-ouvrir-config]');
      if (boutonConfig) {
        dialogueModele.close();
        await ouvrirConfigurationBureau();
        return;
      }
      const carte = event.target.closest('.nx-carte-modele');
      if (!carte || carte.disabled) return;
      if (carte.dataset.configurerFournisseur) {
        const fournisseur = carte.dataset.configurerFournisseur;
        dialogueModele.close();
        await ouvrirConfigurationBureau(fournisseur);
        return;
      }
      const nom = carte.dataset.modele;
      const etat = $('modelPickerEtat');
      for (const b of liste.querySelectorAll('.nx-carte-modele')) b.disabled = true;
      if (etat) etat.textContent = 'Activation de ' + nom + '...';
      try {
        const resultat = await post('/api/model/select', {
          fournisseur: carte.dataset.fournisseur || 'ollama', modele: nom
        });
        appliquerConfiguration(resultat.config);
        notifier(resultat.message || ('Modèle activé : ' + nom));
        dialogueModele.close();
      } catch (err) {
        if (etat) etat.textContent = 'Changement impossible : ' + errorText(err);
        for (const b of liste.querySelectorAll('.nx-carte-modele')) b.disabled = false;
      }
    });
  }

  get('/api/config').then(appliquerConfiguration).catch(() => {});

  const boutonDemarrer = $('startAppBtn');
  if (boutonDemarrer) {
    boutonDemarrer.addEventListener('click', () => {
      if (!state.bureau || !state.configAlerte) return;
      window.setTimeout(() => {
        if (!dialogueConfig || !dialogueConfig.open) ouvrirConfigurationBureau();
      }, 600);
    });
  }

  if (typeof renderHistory === 'function') renderHistory();
})();
