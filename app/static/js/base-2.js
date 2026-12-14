    // Every tap reacts. A sent form's button shows a spinner (and "Saving…" for Save) and can't send twice;
    // forms and buttons marked data-heavy dim the page with a card that says what's happening.
    (() => {
      const WORDS = {Save: "Saving…", Add: "Adding…", Move: "Moving…", Delete: "Deleting…", Remove: "Removing…", Update: "Updating…",
                     Import: "Importing…", Send: "Sending…", Rename: "Renaming…", Restore: "Restoring…", Create: "Creating…", "Log in": "Signing in…"};
      const over = document.getElementById("ds-over"), text = over.querySelector("#ds-over-text"),
            note = over.querySelector("[data-over-note]"), bar = over.querySelector("[data-over-bar]"),
            act = over.querySelector("[data-over-act]"), act2 = over.querySelector("[data-over-act2]");
      window.dsOverlay = (what, more, opts = {}) => {
        text.textContent = what;
        note.textContent = more || "Please stay on this page.";
        bar.classList.add("loose"); bar.firstElementChild.style.width = "";
        over.classList.toggle("see-through", !!opts.seeThrough);
        over.hidden = false;
        act.hidden = true;
        act2.hidden = true;
        over.querySelector(".ds-spin").hidden = false;
        return {
          action(label, fn) { act.textContent = label; act.hidden = false; act.onclick = fn; },
          // A second way out ("Later"), so a card that can't finish never traps the page.
          second(label, fn) { act2.textContent = label; act2.hidden = false; act2.onclick = fn; },
          spinning(on) { over.querySelector(".ds-spin").hidden = !on; },
          progress(n, total, line) {
            bar.classList.remove("loose"); bar.firstElementChild.style.width = (total ? Math.round(100 * n / total) : 0) + "%";
            if (line) text.textContent = line;
          },
          note(t) { note.textContent = t; },
          hide() { over.hidden = true; },
        };
      };
      window.dsIdle = (form, btn) => {
        if (form) delete form.dataset.sending;
        if (btn) { btn.classList.remove("ds-working"); if (btn.dataset.label) { btn.textContent = btn.dataset.label; delete btn.dataset.label; } }
      };
      window.dsBusy = (form, btn) => {
        form.dataset.sending = "1";
        const heavy = btn?.dataset.heavy || form.dataset.heavy;
        if (heavy) dsOverlay(heavy, btn?.dataset.heavyNote || form.dataset.heavyNote);
        if (btn && btn.tagName === "BUTTON") {
          btn.classList.add("ds-working");
          if (!btn.textContent.trim() && btn.querySelector("svg")) btn.classList.add("ds-icon-only");
          const t = btn.textContent.trim();
          if (btn.children.length === 0 && WORDS[t]) { btn.dataset.label = btn.textContent; btn.textContent = WORDS[t]; }
        }
        if (!heavy) setTimeout(() => dsIdle(form, btn), 20000);  // a download, or the page stayed: let it be used again
        if (!form.hasAttribute("target")) document.querySelector(".ds-load").classList.add("go");
      };
      document.addEventListener("submit", e => {
        const form = e.target;
        if (form.dataset.sending) { e.preventDefault(); e.stopImmediatePropagation(); return; }  // a second tap
        if (e.defaultPrevented || form.hasAttribute("data-no-busy")) return;
        dsBusy(form, e.submitter);
      });
      document.addEventListener("htmx:beforeRequest", e => {
        const el = e.detail.elt;
        // An htmx button, or the one icon button of an htmx form (Find's ★).
        const btns = el.matches?.("button") ? [el] : el.matches?.("form") ? [...el.querySelectorAll("button")] : [];
        const b = btns.length === 1 ? btns[0] : null;
        if (b && (b === el || (!b.textContent.trim() && b.querySelector("svg")))) {
          b.classList.add("ds-working"); if (!b.textContent.trim() && b.querySelector("svg")) b.classList.add("ds-icon-only");
        }
      });
      document.addEventListener("htmx:afterRequest", e => {
        const el = e.detail.elt;
        [el, ...(el.querySelectorAll?.(".ds-working") || [])].forEach(x => x.classList?.remove("ds-working"));
      });
      // Page loads: the thin bar along the top.
      document.addEventListener("click", e => {
        const a = e.target.closest("a[href]");
        if (!a || e.defaultPrevented || e.metaKey || e.ctrlKey || e.shiftKey || a.target || a.hasAttribute("download")) return;
        const u = new URL(a.href, location.href);
        if (u.origin !== location.origin || (u.pathname === location.pathname && u.search === location.search && u.hash)) return;
        if (a.getAttribute("href").startsWith("#") || a.getAttribute("href").startsWith("javascript:")) return;
        document.querySelector(".ds-load").classList.add("go");
      });
      // The back button: one page back, always. With nothing of ours to go back to, Home.
      let seen = false;
      try { seen = sessionStorage.getItem("ds-seen") === "1"; sessionStorage.setItem("ds-seen", "1"); } catch (err) {}
      let fromHere = false;
      try { fromHere = !!document.referrer && new URL(document.referrer).origin === location.origin; } catch (err) {}
      document.addEventListener("click", e => {
        const b = e.target.closest("a.back-fab, a[data-go-back]");
        if (!b || e.metaKey || e.ctrlKey || e.shiftKey) return;
        e.preventDefault();
        if (b.hasAttribute("data-up")) {  // a workflow step: back to its own screen (one step back when that's where we came from)
          if (fromHere && document.referrer.split("#")[0] === b.href) history.back(); else location.href = b.href;
          return;
        }
        if ((fromHere || seen) && history.length > 1) history.back();
        else location.href = "/";
      });
    })();
  

    // #125 L6: every tap shows at once. iPhone only shows a pressed look on pages that listen for touches, and a quick
    // tap can end before it's painted, so the pressed look (ds-pressed) is added on touch and kept for a beat.
    (() => {
      const TAPPABLE = "a, button, summary, label.chip, [role=button], .tile, .ctile > a, input[type=checkbox] + label";
      let held = null, since = 0;
      const let_go = () => {
        const el = held; held = null;
        if (el) setTimeout(() => el.classList.remove("ds-pressed"), Math.max(0, 140 - (performance.now() - since)));
      };
      document.addEventListener("pointerdown", e => {
        const el = e.target.closest(TAPPABLE);
        if (!el || el.disabled || el.closest("[data-no-press]")) return;
        let_go();
        held = el; since = performance.now();
        el.classList.add("ds-pressed");
      }, {passive: true});
      ["pointerup", "pointercancel", "dragstart"].forEach(t => document.addEventListener(t, let_go, {passive: true}));
      document.addEventListener("scroll", let_go, {passive: true, capture: true});  // a scroll isn't a tap
      document.addEventListener("touchstart", () => {}, {passive: true});
    })();

    // #125 L14: on iPhone (iOS 26, in Safari and in apps such as DuckDuckGo that use its engine) the tab bar can stay
    // stuck part way up the screen after the browser's own bar hides or the keyboard closes, with cards showing below
    // it. A known WebKit bug, so after every scroll and resize this measures where the visible screen ends and moves
    // the bar back down when it sits too high. It never moves it up, and leaves it alone while typing or zoomed in.
    (() => {
      const bar = document.querySelector("nav.tabs"), vv = window.visualViewport;
      if (!bar || !vv) return;
      const phone = matchMedia("(max-width: 819px)");
      const typing = () => document.activeElement?.matches?.("input:not([type=checkbox]):not([type=radio]), textarea, select, [contenteditable]");
      let shift = 0, queued = false, readout = null;
      try {
        if (location.hash === "#vv") sessionStorage.setItem("ds-vv", "1");
        if (location.hash === "#novv") sessionStorage.removeItem("ds-vv");
        if (sessionStorage.getItem("ds-vv") === "1") {  // a testing readout; taken out before the release
          readout = document.createElement("pre");
          readout.style.cssText = "position:fixed;z-index:99;top:env(safe-area-inset-top);left:4px;margin:0;padding:4px 6px;"
            + "font:11px/1.3 ui-monospace,monospace;background:rgba(0,0,0,.75);color:#fff;border-radius:6px;pointer-events:none";
          document.body.append(readout);
        }
      } catch (err) {}
      const fit = () => {
        queued = false;
        if (!phone.matches || getComputedStyle(bar).display === "none") return;
        const bottom = bar.getBoundingClientRect().bottom - shift;       // where the bar would be without our help
        const seen = Math.max(vv.offsetTop + vv.height, window.innerHeight);  // where the visible screen ends
        let gap = Math.round(seen - bottom);
        if (gap < 2 || gap > 240 || vv.scale > 1.01 || typing()) gap = 0;  // in place, or something we shouldn't follow
        if (gap !== shift) { shift = gap; bar.style.transform = gap ? `translateY(${gap}px)` : ""; }
        if (readout) readout.textContent = `inner ${window.innerHeight}  client ${document.documentElement.clientHeight}\n`
          + `vv ${Math.round(vv.height)} @${Math.round(vv.offsetTop)} x${vv.scale.toFixed(2)}\n`
          + `bar bottom ${Math.round(bottom)}  moved ${shift}`;
      };
      const soon = () => { if (!queued) { queued = true; requestAnimationFrame(fit); } };
      ["scroll", "resize"].forEach(t => { vv.addEventListener(t, soon); window.addEventListener(t, soon, {passive: true}); });
      document.addEventListener("focusout", () => setTimeout(soon, 350));  // after the keyboard has gone
      window.addEventListener("pageshow", soon);
      document.addEventListener("scrollend", soon);
      soon();
    })();
