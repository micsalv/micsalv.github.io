/* SALVEMINI / LAB — risoluzione pura dello stato URL, senza storage o rete. */
(() => {
    'use strict';
    const modes = ['ambito', 'tipo', 'anno'];
    function matches(card, mode, value) {
        if (value === 'tutti') { return true; }
        if (mode === 'ambito') { return card.ambito === value; }
        if (mode === 'tipo') { return card.tipologia === value; }
        return value === 'non-specificato' ? card.annualita.length === 0 : card.annualita.includes(value);
    }
    function resolve(url, options, cards) {
        const selected = modes.filter(mode => url.searchParams.has(mode));
        let mode = selected.length === 1 ? selected[0] : 'ambito';
        let value = selected.length === 1 ? url.searchParams.get(mode) : 'tutti';
        if (!options[mode].includes(value)) { mode = 'ambito'; value = 'tutti'; }
        let hash;
        try { hash = decodeURIComponent(url.hash.slice(1)); } catch (_) { hash = url.hash.slice(1); }
        const target = cards.find(card => card.id === hash);
        const areaAnchor = options.ambito.filter(v => v !== 'tutti').some(v => hash === 'ambito-' + v);
        let message = '';
        if (target && !matches(target, mode, value)) {
            mode = 'ambito'; value = 'tutti'; message = 'Filtro ripristinato per mostrare la risorsa richiesta.';
        } else if (hash && !target && !areaAnchor && hash !== 'contenuto') {
            message = 'La risorsa richiesta non è stata trovata.';
        }
        const query = new URLSearchParams();
        if (mode !== 'ambito' || value !== 'tutti') { query.set(mode, value); }
        return { mode, value, target: target?.id || '', anchor: areaAnchor || hash === 'contenuto' ? hash : '', message, url: url.pathname + (query.size ? '?' + query.toString() : '') + url.hash };
    }
    // Esportazione CommonJS soltanto per i test della logica pura.
    if (typeof module !== 'undefined' && module.exports) { module.exports = { matches, resolve }; }
    else { window.SalveminiCatalog = Object.freeze({ matches, resolve }); }
})();
