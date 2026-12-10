/* Menu disclosure: la navigazione rimane disponibile senza JavaScript. */
(() => {
    const header = document.querySelector('.site-header');
    const pulsante = header?.querySelector('.menu-toggle');
    const menu = document.getElementById('menu-principale');
    if (!pulsante || !menu) { return; }
    const glifo = pulsante.querySelector('.menu-glyph');
    const mobile = matchMedia('(max-width: 1000px)');
    function impostaMenu(aperto) {
        pulsante.setAttribute('aria-expanded', String(aperto));
        menu.dataset.collapsed = String(!aperto);
        if (glifo) { glifo.textContent = aperto ? '×' : '☰'; }
    }
    function aggiornaViewport() {
        if (mobile.matches && menu.contains(document.activeElement)) { pulsante.focus(); }
        if (!mobile.matches && document.activeElement === pulsante) { menu.querySelector('a')?.focus(); }
        impostaMenu(!mobile.matches);
    }
    pulsante.addEventListener('click', () => impostaMenu(pulsante.getAttribute('aria-expanded') !== 'true'));
    header.addEventListener('keydown', (evento) => {
        if (evento.key === 'Escape' && mobile.matches && pulsante.getAttribute('aria-expanded') === 'true') {
            impostaMenu(false);
            pulsante.focus();
        }
    });
    mobile.addEventListener('change', aggiornaViewport);
    pulsante.hidden = false;
    header.classList.add('menu-ready');
    aggiornaViewport();
})();
