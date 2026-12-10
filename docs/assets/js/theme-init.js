/* Inizializzazione anticipata, senza dipendenze o richieste esterne. */
(() => {
    try {
        const preferenza = localStorage.getItem('salvemini-lab.portal.theme');
        if (preferenza === 'light' || preferenza === 'dark') {
            document.documentElement.dataset.theme = preferenza;
        }
    } catch (errore) { /* CSS gestisce il tema automatico. */ }
})();
