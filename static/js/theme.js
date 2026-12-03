(() => {
    const key = "blog-theme";
    const root = document.documentElement;
    const systemDark = window.matchMedia("(prefers-color-scheme: dark)");

    function restoreTheme() {
        try {
            const saved = localStorage.getItem(key);
            if (saved === "dark" || saved === "light") {
                root.dataset.theme = saved;
            } else {
                delete root.dataset.theme;
            }
        } catch {
            // The current page still works when browser storage is unavailable.
        }
    }

    restoreTheme();

    document.addEventListener("DOMContentLoaded", () => {
        const button = document.querySelector(".theme-toggle");

        function nextTheme() {
            const current = root.dataset.theme || (systemDark.matches ? "dark" : "light");
            return current === "dark" ? "light" : "dark";
        }

        function updateLabel() {
            button.textContent = nextTheme() === "dark" ? "切换到深色" : "切换到浅色";
        }

        button.addEventListener("click", () => {
            const theme = nextTheme();
            root.dataset.theme = theme;
            updateLabel();
            try {
                localStorage.setItem(key, theme);
            } catch {
                // Keep the manual selection for this page.
            }
        });

        function syncTheme() {
            restoreTheme();
            updateLabel();
        }

        window.addEventListener("storage", event => {
            if (event.key === key || event.key === null) syncTheme();
        });
        window.addEventListener("pageshow", syncTheme);
        systemDark.addEventListener("change", updateLabel);
        updateLabel();
        button.hidden = false;
    });
})();
