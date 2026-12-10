/* Preferenza grafica del solo portale. */
(() => {
    const controllo = document.getElementById('tema');
    if (!controllo) { return; }
    const chiave = 'salvemini-lab.portal.theme';
    controllo.value = document.documentElement.dataset.theme || 'auto';
    controllo.addEventListener('change', () => {
        const preferenza = controllo.value;
        if (preferenza === 'auto') { delete document.documentElement.dataset.theme; }
        else { document.documentElement.dataset.theme = preferenza; }
        try { localStorage.setItem(chiave, preferenza); }
        catch (errore) { /* La selezione resta valida nella pagina corrente. */ }
    });
    controllo.closest('.theme-control').hidden = false;
})();
