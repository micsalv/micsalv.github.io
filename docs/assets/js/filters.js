/* SALVEMINI / LAB — miglioramento progressivo del catalogo. */
(() => {
    'use strict';
    const list = document.getElementById('catalog-list');
    const controls = document.getElementById('catalog-controls');
    const select = document.getElementById('catalog-filter');
    const reset = document.getElementById('catalog-reset');
    const count = document.getElementById('catalog-count');
    const message = document.getElementById('catalog-message');
    const empty = document.getElementById('catalog-empty');
    const api = window.SalveminiCatalog;
    if (!list || !controls || !select || !reset || !count || !message || !empty || !api) { return; }
    const originalGroups = Array.from(list.children);
    const cards = Array.from(list.querySelectorAll('.resource-card')).map(node => ({
        node, id: node.id, ambito: node.dataset.ambito, tipologia: node.dataset.tipologia,
        annualita: node.dataset.annualita.split(',').filter(Boolean), ordine: Number(node.dataset.ordine),
        stato: node.dataset.stato, details: node.querySelector('details'), group: node.parentElement
    }));
    const labels = { ambito: { tutti: 'Tutti gli ambiti disciplinari' }, tipo: { tutti: 'Tutte le tipologie' }, anno: { tutti: 'Tutte le annualità' } };
    document.querySelectorAll('#catalog-options span').forEach(node => { labels[node.dataset.mode][node.dataset.value] = node.textContent; });
    for (let year = 1; year <= 5; year++) { labels.anno[String(year)] = 'Classe ' + year; }
    labels.anno['non-specificato'] = 'Non specificata';
    const options = Object.fromEntries(Object.entries(labels).map(([key, value]) => [key, Object.keys(value)]));
    const buttons = Array.from(controls.querySelectorAll('button[data-mode]'));
    let lastUrl = null;
    let state;
    function restore() {
        for (const card of cards) { card.node.hidden = false; card.details.open = false; }
        for (const group of originalGroups) {
            cards.filter(card => card.group === group).forEach(card => group.append(card.node));
            group.hidden = false;
        }
        list.replaceChildren(...originalGroups);
        controls.hidden = true; reset.hidden = true; empty.hidden = true; message.hidden = true;
        count.textContent = cards.length + ' risorse nel catalogo';
    }
    function display(next, focusTarget) {
        const visible = cards.filter(card => api.matches(card, next.mode, next.value));
        const available = visible.filter(card => card.stato === 'attiva').length;
        const suspended = visible.length - available;
        count.textContent = `${available} ${available === 1 ? 'risorsa disponibile' : 'risorse disponibili'}` + (suspended ? ` · ${suspended} sospese` : '');
        empty.hidden = visible.length !== 0;
        for (const card of cards) { card.node.hidden = !visible.includes(card); card.details.open = false; }
        if (next.mode === 'ambito') {
            for (const group of originalGroups) {
                cards.filter(card => card.group === group).forEach(card => group.append(card.node));
                group.hidden = !visible.some(card => card.group === group);
            }
            list.replaceChildren(...originalGroups);
        } else {
            const groups = [];
            const values = next.mode === 'tipo' ? options.tipo.filter(v => v !== 'tutti') : ['tutti'];
            for (const value of values) {
                const members = visible.filter(card => next.mode !== 'tipo' || card.tipologia === value).sort((a,b) => a.ordine - b.ordine || a.id.localeCompare(b.id));
                if (!members.length) { continue; }
                const group = document.createElement('section'); group.className = 'catalog-group';
                const heading = document.createElement('h2'); heading.textContent = next.mode === 'tipo' ? labels.tipo[value] : (next.value === 'tutti' ? 'Tutte le annualità' : labels.anno[next.value]);
                group.append(heading, ...members.map(card => card.node)); groups.push(group);
            }
            list.replaceChildren(...groups);
        }
        buttons.forEach(button => button.setAttribute('aria-pressed', String(button.dataset.mode === next.mode)));
        select.replaceChildren();
        for (const value of options[next.mode]) {
            if (value !== 'tutti' && !cards.some(card => api.matches(card, next.mode, value)) && value !== next.value) { continue; }
            const option = document.createElement('option'); option.value = value; option.textContent = labels[next.mode][value];
            if (value !== 'tutti' && !cards.some(card => api.matches(card, next.mode, value))) { option.disabled = true; }
            select.append(option);
        }
        select.value = next.value;
        message.textContent = next.message; message.hidden = !next.message;
        const target = cards.find(card => card.id === next.target);
        if (target) { target.details.open = true; if (focusTarget) { target.node.focus({preventScroll:true}); target.node.scrollIntoView({block:'start'}); } }
        else if (next.anchor && focusTarget) { document.getElementById(next.anchor)?.scrollIntoView({block:'start'}); }
    }
    function apply(force = false, focusTarget = true) {
        const current = new URL(location.href);
        const key = current.pathname + current.search + current.hash;
        if (!force && key === lastUrl) { return; }
        const next = api.resolve(current, options, cards);
        if (next.url !== key) { history.replaceState(null, '', next.url); }
        display(next, focusTarget); state = next; lastUrl = next.url;
    }
    function safeApply(force = false, focusTarget = true) {
        try { apply(force, focusTarget); } catch (error) { restore(); console.error('Catalogo: miglioramento non disponibile', error); }
    }
    function navigate(mode, value, hash = '', focusTarget = true) {
        const url = new URL(location.href); url.search = ''; url.hash = hash;
        if (mode !== 'ambito' || value !== 'tutti') { url.searchParams.set(mode, value); }
        const destination = url.pathname + url.search + url.hash;
        if (destination !== location.pathname + location.search + location.hash) { history.pushState(null, '', destination); }
        safeApply(true, focusTarget);
    }
    try {
        apply(true); controls.hidden = false; reset.hidden = false;
        buttons.forEach(button => button.addEventListener('click', () => navigate(button.dataset.mode, 'tutti', '', false)));
        select.addEventListener('change', () => navigate(state.mode, select.value, '', false));
        reset.addEventListener('click', () => navigate('ambito', 'tutti', '', false));
        list.addEventListener('click', event => {
            const link = event.target.closest('a.related-resource');
            if (!link || event.button !== 0 || event.ctrlKey || event.metaKey || event.shiftKey || event.altKey) { return; }
            event.preventDefault(); navigate(state.mode, state.value, new URL(link.href).hash);
        });
        window.addEventListener('popstate', () => safeApply());
        window.addEventListener('hashchange', () => safeApply());
    } catch (error) { restore(); console.error('Catalogo: inizializzazione non disponibile', error); }
})();
