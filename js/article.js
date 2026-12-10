{
  // Reading progress bar
  const bar = document.querySelector('.progress');
  const onScroll = () => {
    const h = document.documentElement;
    const max = h.scrollHeight - h.clientHeight;
    if (bar) bar.style.width = (max > 0 ? (h.scrollTop / max) * 100 : 0) + '%';
  };
  document.addEventListener('scroll', onScroll, { passive: true });
  onScroll();

  // Click an image to see it full size
  const box = document.createElement('div');
  box.className = 'lightbox';
  box.innerHTML = '<img alt="">';
  document.body.appendChild(box);
  box.addEventListener('click', () => box.classList.remove('open'));
  document.addEventListener('keydown', e => { if (e.key === 'Escape') box.classList.remove('open'); });
  for (const img of document.querySelectorAll('figure img')) {
    img.addEventListener('click', () => {
      box.querySelector('img').src = img.src;
      box.querySelector('img').alt = img.alt;
      box.classList.add('open');
    });
  }

  // Altair charts: load each spec when it gets close to the screen
  const draw = async el => {
    try {
      const res = await fetch(el.dataset.spec);
      const spec = await res.json();
      el.textContent = '';
      await vegaEmbed(el, spec, {
        renderer: 'svg',
        actions: { export: true, source: false, compiled: false, editor: false }
      });
    } catch (err) {
      el.textContent = 'This chart could not load. Try reloading the page.';
      console.error(err);
    }
  };
  const charts = document.querySelectorAll('.chart[data-spec]');
  if ('IntersectionObserver' in window) {
    const seen = new IntersectionObserver(entries => {
      for (const e of entries) {
        if (e.isIntersecting) { seen.unobserve(e.target); draw(e.target); }
      }
    }, { rootMargin: '600px 0px' });
    charts.forEach(c => seen.observe(c));
  } else {
    charts.forEach(draw);
  }
}
