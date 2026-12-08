(function () {
    function showShareBox(url, copied) {
        let box = document.getElementById("share-toast-box");
        if (!box) {
            box = document.createElement("div");
            box.id = "share-toast-box";
            box.className = "share-toast-box";
            document.body.appendChild(box);
        }
        box.innerHTML = "";

        const header = document.createElement("div");
        header.className = "share-toast-header";

        const title = document.createElement("strong");
        title.textContent = copied ? "Ссылка скопирована в буфер обмена" : "Скопируйте ссылку";

        const closeBtn = document.createElement("button");
        closeBtn.type = "button";
        closeBtn.className = "skill-remove-btn";
        closeBtn.textContent = "✕";
        closeBtn.setAttribute("aria-label", "Закрыть");
        closeBtn.addEventListener("click", () => box.remove());

        header.appendChild(title);
        header.appendChild(closeBtn);
        box.appendChild(header);

        const row = document.createElement("div");
        row.className = "share-toast-row";

        const input = document.createElement("input");
        input.type = "text";
        input.readOnly = true;
        input.value = url;
        input.className = "share-toast-input";
        input.addEventListener("focus", () => input.select());

        const copyBtn = document.createElement("button");
        copyBtn.type = "button";
        copyBtn.className = "btn btn-small";
        copyBtn.textContent = "Копировать";
        copyBtn.addEventListener("click", () => {
            input.select();
            document.execCommand("copy");
            title.textContent = "Ссылка скопирована!";
        });

        row.appendChild(input);
        row.appendChild(copyBtn);
        box.appendChild(row);
    }

    function isSafariBrowser() {
        const ua = navigator.userAgent;
        return /Safari/i.test(ua) && !/Chrome|Chromium|Edg|OPR|Firefox/i.test(ua);
    }

    document.addEventListener("click", async (event) => {
        const btn = event.target.closest("[data-share-url]");
        if (!btn) return;
        event.preventDefault();

        const relativeOrFull = btn.getAttribute("data-share-url");
        const fullUrl = new URL(relativeOrFull, window.location.origin).href;

        if (!isSafariBrowser() && navigator.clipboard && navigator.clipboard.writeText) {
            try {
                await navigator.clipboard.writeText(fullUrl);
                showShareBox(fullUrl, true);
                return;
            } catch (e) {
                // fallback to visible copy box
            }
        }
        showShareBox(fullUrl, false);
    });
})();
