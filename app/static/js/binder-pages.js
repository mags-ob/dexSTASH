    // A binder's pages. Swipe (the pages snap) or the arrows on the binder's edges; on a wide screen, or a phone's
    // Spread, two pages show side by side and an arrow moves two. The page is kept in the address, so Back comes
    // back to it. The pages take the screen's height, or less when the pockets are narrower, so nothing scrolls up
    // and down.
    (() => {
      const openFind = document.querySelector("[data-bp-find-open]"), findForm = document.querySelector("[data-bp-find]");
      openFind?.addEventListener("click", () => {
        findForm.hidden = !findForm.hidden;
        if (!findForm.hidden) findForm.querySelector("input").focus();
        fit();
      });
      // "Search your entire stash" puts the cursor in the picker's search.
      document.addEventListener("click", e => {
        const b = e.target.closest("[data-bp-focus]");
        if (b) document.querySelector(b.dataset.bpFocus)?.focus();
      });
      const bp = document.querySelector("[data-bp]");
      if (!bp) return;
      const box = bp.querySelector("[data-bp-pages]"), at = bp.querySelector("[data-bp-at]");
      const prev = bp.querySelector("[data-bp-prev]"), next = bp.querySelector("[data-bp-next]");
      const count = Number(bp.dataset.count), first = box.querySelector(".bp-page:not([data-bp-cover])");
      const bar = document.querySelector(".bp-wait-bar");
      // The card picked up from Not placed yet stays in sight along the strip.
      document.querySelector(".bp-wait-card.held")?.scrollIntoView({ block: "nearest", inline: "nearest" });
      // The height left for the pages: the window less everything else on the page. Too short for pockets 52 px
      // wide, the Not placed yet strip folds into one button and we measure again.
      // Measured from what's above the pages, what's below them in the page, and the tab bar when it shows.
      function fit() {
        box.style.setProperty("--bp-h", "240px");
        const main = document.getElementById("main"), r = box.getBoundingClientRect();
        let bottom = r.bottom;
        for (const el of main.children) {
          if (el.matches("script, dialog, link, [hidden]") || !el.offsetHeight) continue;
          bottom = Math.max(bottom, el.getBoundingClientRect().bottom);
        }
        const tabs = document.querySelector(".tabs"), tabsH = tabs && getComputedStyle(tabs).display !== "none" ? tabs.offsetHeight : 0;
        const room = Math.max(240, innerHeight - (r.top + scrollY) - (bottom - r.bottom) - tabsH - 12);
        box.style.setProperty("--bp-h", `${room}px`);
        // A narrow screen limits the pockets by width, leaving the page taller than they are: hand the spare
        // height back, so there's no empty band above and below the pockets.
        const grid = first?.querySelector(".bp-grid"), cells = grid ? [...grid.children] : [];
        if (cells.length) {
          const boxes = cells.map(c => c.getBoundingClientRect());
          const spare = grid.clientHeight - (Math.max(...boxes.map(b => b.bottom)) - Math.min(...boxes.map(b => b.top)));
          if (spare > 4) box.style.setProperty("--bp-h", `${Math.max(160, room - spare + 2)}px`);
        }
        const pocket = box.querySelector(".bp-grid > *");
        if (bar && pocket && !bar.classList.contains("tight") && pocket.getBoundingClientRect().width <= 52) {
          bar.classList.add("tight");
          fit();
          return;
        }
        // The edge arrows sit at the screen's middle, not the page's, so they stay put from one tap to the
        // next even when the page's height changes (a Holding line, the strip folding).
        const stage = box.closest(".bp-stage"), s = stage?.getBoundingClientRect();
        if (s) stage.style.setProperty("--bp-edge-y", `${Math.round(Math.max(30, Math.min(s.height - 30, innerHeight / 2 - (s.top + scrollY))))}px`);
      }
      // #59: with page 1 on the right, two-up shows the inside cover beside it, so spreads pair 2-3, 4-5.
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
      const jumps = [...bp.querySelectorAll("[data-bp-go]")];
      const label = () => {
        const n = current(), two = perView() === 2;
        const slot = Math.round(box.scrollLeft / width()), left = slot + 1 - lead(), right = left + 1;
        const shown = two ? [left, right].filter(p => p >= 1 && p <= count) : [n];
        at.textContent = shown.length === 2 ? `Pages ${shown[0]} and ${shown[1]} of ${count}` : `Page ${shown[0] || 1} of ${count}`;
        prev.disabled = two ? left <= 1 : n <= 1;
        next.disabled = two ? right >= count : n >= count;
        // Jump to section: the section of the page in view is marked.
        let on = null;
        jumps.forEach(j => { if (Number(j.dataset.bpGo) <= (shown[0] || n)) on = j; });
        jumps.forEach(j => j.toggleAttribute("aria-current", j === on));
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
      jumps.forEach(j => j.addEventListener("click", () => go(Number(j.dataset.bpGo), true)));
      box.addEventListener("keydown", e => {
        if (e.key === "ArrowRight") { e.preventDefault(); step(1); }
        if (e.key === "ArrowLeft") { e.preventDefault(); step(-1); }
      });
      const refit = () => { const n = current(); fit(); go(n, false); };
      addEventListener("resize", refit);
      addEventListener("load", refit);  // pictures below the pages change their height once loaded
      fit();
      go(Number(bp.dataset.start) || 1, false);
      label();
      bp.querySelector(".bp-pocket.hit")?.focus({preventScroll: true});
    })();
