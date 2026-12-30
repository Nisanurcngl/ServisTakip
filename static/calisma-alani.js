const menuButton = document.querySelector(".mobile-menu");
const sidebar = document.querySelector(".sidebar-panel");
const closeButton = sidebar.querySelector(".sidebar-close");
const overlay = document.querySelector(".sidebar-overlay");
const content = document.querySelector(".workspace-main");
const skipLink = document.querySelector(".skip-link");
const desktop = window.matchMedia("(min-width: 1024px)");
const root = document.documentElement;
let scrollPosition = 0;

function openDrawer() {
    if (desktop.matches || root.classList.contains("drawer-open")) return;

    scrollPosition = Math.max(0, window.scrollY);
    root.style.setProperty("--drawer-scroll-offset", `${-scrollPosition}px`);
    root.classList.add("drawer-open");
    sidebar.classList.add("is-open");
    sidebar.inert = false;
    sidebar.setAttribute("role", "dialog");
    sidebar.setAttribute("aria-modal", "true");
    sidebar.setAttribute("aria-label", "Çalışma alanı menüsü");
    menuButton.setAttribute("aria-expanded", "true");
    closeButton.focus({ preventScroll: true });
    content.inert = true;
    skipLink.inert = true;
}

function closeDrawer(restoreFocus = true) {
    if (!root.classList.contains("drawer-open")) return;

    sidebar.removeAttribute("role");
    sidebar.removeAttribute("aria-modal");
    sidebar.removeAttribute("aria-label");
    content.inert = false;
    skipLink.inert = false;
    menuButton.setAttribute("aria-expanded", "false");
    if (restoreFocus) menuButton.focus({ preventScroll: true });
    sidebar.inert = !desktop.matches;
    sidebar.classList.remove("is-open");
    root.classList.remove("drawer-open");
    root.style.removeProperty("--drawer-scroll-offset");
    window.scrollTo({ top: scrollPosition, behavior: "instant" });
}

function syncMenuMode() {
    closeDrawer(false);
    sidebar.inert = !desktop.matches;
}

menuButton.addEventListener("click", openDrawer);
closeButton.addEventListener("click", () => closeDrawer());
overlay.addEventListener("click", () => closeDrawer());
sidebar.addEventListener("click", (event) => {
    if (event.target.closest("a[href]")) closeDrawer();
});
document.addEventListener("keydown", (event) => {
    if (!root.classList.contains("drawer-open")) return;

    if (event.key === "Escape") {
        event.preventDefault();
        closeDrawer();
    }
    if (event.key === "Tab") {
        const focusable = sidebar.querySelectorAll("a[href], button");
        const first = focusable[0];
        const last = focusable[focusable.length - 1];
        if (event.shiftKey && document.activeElement === first) {
            event.preventDefault();
            last.focus();
        } else if (!event.shiftKey && document.activeElement === last) {
            event.preventDefault();
            first.focus();
        }
    }
});
desktop.addEventListener("change", syncMenuMode);
window.addEventListener("pageshow", (event) => {
    if (event.persisted) syncMenuMode();
});
syncMenuMode();

function normalizeSearch(value) {
    return value.toLocaleLowerCase("tr-TR").normalize("NFD")
        .replace(/\p{Diacritic}/gu, "").replace(/ı/g, "i").replace(/\s+/g, " ").trim();
}

for (const list of document.querySelectorAll("[data-record-list]")) {
    const rows = Array.from(list.querySelectorAll("[data-record]"), (row) => ({
        element: row,
        text: normalizeSearch(row.textContent),
    }));
    const search = list.querySelector("[data-record-search]");
    const filter = list.querySelector("[data-record-filter]");
    const count = list.querySelector("[data-record-count]");
    const empty = list.querySelector("[data-record-empty]");

    function updateList() {
        const words = normalizeSearch(search?.value || "").split(" ");
        const selected = filter?.value || "";
        let visible = 0;

        for (const { element, text } of rows) {
            const matches = (!selected || element.dataset.group === selected || element.dataset.extraGroup === selected)
                && words.every((word) => text.includes(word));
            element.hidden = !matches;
            if (matches) visible += 1;
        }

        if (count) count.textContent = visible;
        if (empty) empty.hidden = visible > 0;
    }

    search?.addEventListener("input", updateList);
    filter?.addEventListener("change", updateList);
    updateList();
}
