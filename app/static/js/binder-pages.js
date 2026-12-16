    // A binder's pages. Swipe (the pages snap) or Turn page; on a wide screen two pages show side by
    // side and Turn page moves two. The page is kept in the address, so Back comes back to it.
    (() => {
      const openFind = document.querySelector("[data-bp-find-open]"), findForm = document.querySelector("[data-bp-find]");
      openFind?.addEventListener("click", () => {
        findForm.hidden = !findForm.hidden;
        if (!findForm.hidden) findForm.querySelector("input").focus();
      });
      const bp = document.querySelector("[data-bp]");
      if (!bp) return;
      const box = bp.querySelector("[data-bp-pages]"), at = bp.querySelector("[data-bp-at]");
      const prev = bp.querySelector("[data-bp-prev]"), next = bp.querySelector("[data-bp-next]");
      const count = Number(bp.dataset.count), first = box.querySelector(".bp-page:not([data-bp-cover])");
      // #59: with page 1 on the right, a wide screen shows the inside cover beside it, so spreads pair 2-3, 4-5.
      const cover = box.querySelector("[data-bp-cover]");
      const lead = () => (cover && getComputedStyle(cover).display !== "none" ? 1 : 0);
      const width = () => first.getBoundingClientRect().width + parseFloat(getComputedStyle(box).columnGap || 0);
      const perView = () => (box.clientWidth >= 2 * first.getBoundingClientRect().width ? 2 : 1);
      // Slots count the inside cover when it shows; pages are numbered from 1 without it.
      const current = () => Math.max(1, Math.min(count, Math.round(box.scrollLeft / width()) + 1 - lead()));
      const go = (n, smooth) => {
        n = Math.max(1, Math.min(n, count));
        let slot = n - 1 + lead();
        if (perView() === 2 && slot % 2 === 1) slot -= 1;  // a spread starts on an even slot
        box.scrollTo({left: slot * width(), behavior: smooth ? "smooth" : "auto"});
      };
      const label = () => {
        const n = current(), two = perView() === 2;
        const slot = Math.round(box.scrollLeft / width()), left = slot + 1 - lead(), right = left + 1;
        const shown = two ? [left, right].filter(p => p >= 1 && p <= count) : [n];
        at.textContent = shown.length === 2 ? `Pages ${shown[0]}–${shown[1]} of ${count}` : `Page ${shown[0] || 1} of ${count}`;
        prev.disabled = two ? left <= 1 : n <= 1;
        next.disabled = two ? right >= count : n >= count;
        const u = new URL(location.href);
        if (u.searchParams.get("page") !== String(n)) {
          u.searchParams.set("page", n);
          history.replaceState(history.state, "", u);
        }
      };
      let settle;
      box.addEventListener("scroll", () => { clearTimeout(settle); settle = setTimeout(label, 90); }, {passive: true});
      const step = d => {
        if (perView() === 1) return go(current() + d, true);
        const slot = Math.round(box.scrollLeft / width()) + 2 * d;  // a whole spread at a time
        box.scrollTo({left: Math.max(0, slot) * width(), behavior: "smooth"});
      };
      prev.addEventListener("click", () => step(-1));
      next.addEventListener("click", () => step(1));
      box.addEventListener("keydown", e => {
        if (e.key === "ArrowRight") { e.preventDefault(); step(1); }
        if (e.key === "ArrowLeft") { e.preventDefault(); step(-1); }
      });
      addEventListener("resize", () => go(current(), false));
      go(Number(bp.dataset.start) || 1, false);
      label();
      bp.querySelector(".bp-pocket.hit")?.focus({preventScroll: true});
    })();
