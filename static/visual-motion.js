(() => {
    const reducedMotion = window.matchMedia("(prefers-reduced-motion: reduce)").matches;
    const finePointer = window.matchMedia("(hover: hover) and (pointer: fine)").matches;

    const scenes = document.querySelectorAll("[data-3d-scene]");
    if (reducedMotion || !("IntersectionObserver" in window)) {
        scenes.forEach((scene) => scene.classList.add("is-in-view"));
    } else {
        const sceneObserver = new IntersectionObserver((entries) => {
            entries.forEach((entry) => {
                entry.target.classList.toggle("is-in-view", entry.isIntersecting);
            });
        }, { threshold: 0.12 });
        scenes.forEach((scene) => sceneObserver.observe(scene));
    }

    const revealTargets = document.querySelectorAll(
        ".page-heading, .workspace-main > .workspace-section, .workspace-main > .overview-grid"
    );
    if (revealTargets.length) {
        revealTargets.forEach((element, index) => {
            element.classList.add("reveal-item");
            element.style.setProperty("--reveal-delay", `${Math.min(index * 55, 275)}ms`);
        });

        if (reducedMotion || !("IntersectionObserver" in window)) {
            revealTargets.forEach((element) => element.classList.add("is-visible"));
        } else {
            const revealObserver = new IntersectionObserver((entries, observer) => {
                entries.forEach((entry) => {
                    if (!entry.isIntersecting) return;
                    entry.target.classList.add("is-visible");
                    observer.unobserve(entry.target);
                });
            }, { threshold: 0.08, rootMargin: "0px 0px -8% 0px" });
            revealTargets.forEach((element) => revealObserver.observe(element));
        }
    }

    if (reducedMotion) return;

    for (const number of document.querySelectorAll(".metric strong")) {
        const raw = number.textContent.trim();
        if (!/^\d{1,7}$/.test(raw)) continue;
        const target = Number(raw);
        if (!target) continue;

        const start = performance.now();
        const duration = 460;
        const tick = (now) => {
            const progress = Math.min((now - start) / duration, 1);
            const eased = 1 - Math.pow(1 - progress, 3);
            number.textContent = Math.round(target * eased).toLocaleString("tr-TR");
            if (progress < 1) requestAnimationFrame(tick);
        };
        number.textContent = "0";
        requestAnimationFrame(tick);
    }

    if (!finePointer) return;
    const tiltSurfaces = document.querySelectorAll(".metric, .overview-hero, .flow-column");
    for (const surface of tiltSurfaces) {
        surface.classList.add("tilt-surface");
        const reset = () => {
            surface.classList.remove("is-tilting");
            surface.style.setProperty("--tilt-x", "0deg");
            surface.style.setProperty("--tilt-y", "0deg");
            surface.style.setProperty("--glare-opacity", "0");
        };
        surface.addEventListener("pointermove", (event) => {
            if (event.pointerType === "touch") return;
            const bounds = surface.getBoundingClientRect();
            const x = Math.min(Math.max((event.clientX - bounds.left) / bounds.width, 0), 1);
            const y = Math.min(Math.max((event.clientY - bounds.top) / bounds.height, 0), 1);
            surface.style.setProperty("--tilt-x", `${((x - 0.5) * 4).toFixed(2)}deg`);
            surface.style.setProperty("--tilt-y", `${((0.5 - y) * 4).toFixed(2)}deg`);
            surface.style.setProperty("--glare-x", `${(x * 100).toFixed(1)}%`);
            surface.style.setProperty("--glare-y", `${(y * 100).toFixed(1)}%`);
            surface.style.setProperty("--glare-opacity", "0.72");
            surface.classList.add("is-tilting");
        });
        surface.addEventListener("pointerleave", reset);
        surface.addEventListener("pointercancel", reset);
    }
})();
