const menuButton = document.querySelector(".mobile-menu");
const sidebar = document.querySelector(".sidebar-panel");

function setMenu(open) {
    menuButton.setAttribute("aria-expanded", String(open));
    sidebar.classList.toggle("is-open", open);
}

if (menuButton && sidebar) {
    menuButton.addEventListener("click", () => {
        setMenu(menuButton.getAttribute("aria-expanded") !== "true");
    });
    document.addEventListener("keydown", (event) => {
        if (event.key === "Escape" && menuButton.getAttribute("aria-expanded") === "true") {
            setMenu(false);
            menuButton.focus();
        }
    });
}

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
