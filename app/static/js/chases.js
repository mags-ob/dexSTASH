  // Each line's tile spans as many columns as it has Pokémon, up to a full row. On Chases (data-rows) only the
  // families that fit in that many rows of Pokémon show, in today's order; a family is never cut in half.
  (() => {
    const grid = document.getElementById("mon-grid");
    const rows = +(document.currentScript && document.currentScript.dataset.rows) || 0;
    const fit = () => {
      const cols = getComputedStyle(grid).gridTemplateColumns.split(" ").length;
      const free = Array(rows).fill(cols);  // room left in each row of Pokémon
      grid.querySelectorAll(".mtile").forEach(t => {
        const n = +t.dataset.n;
        t.style.setProperty("--s", Math.min(n, cols));
        if (!rows) return;
        let at = -1;
        if (n < cols) at = free.findIndex(f => f >= n);
        else {
          const need = Math.ceil(n / cols);  // a big family takes whole rows of its own
          for (let i = 0; i + need <= rows && at < 0; i++) if (free.slice(i, i + need).every(f => f === cols)) at = i;
          if (at >= 0) free.fill(0, at, at + need);
        }
        if (at >= 0 && n < cols) free[at] -= n;
        t.hidden = at < 0;
      });
    };
    fit(); addEventListener("resize", fit);
  })();
