(function () {
    const editor = document.getElementById("skills-editor");
    if (!editor) return;

    const projectId = editor.dataset.projectId || "";
    const isCreateMode = !projectId;
    const addUrl = editor.dataset.addUrl || "";
    const removeUrl = editor.dataset.removeUrl || "";
    const autocompleteUrl = editor.dataset.autocompleteUrl || "";

    const addForm = document.getElementById("skill-add-form");
    const projectForm = document.getElementById("project-main-form");
    const hiddenSkillsContainer = document.getElementById("hidden-skills-inputs");
    const skillInput = document.getElementById("skill-input");
    const suggestionsBox = document.getElementById("skills-suggestions");
    const skillsContainer = document.getElementById("project-skills-container");
    const errorMsg = document.getElementById("skill-error-msg");

    let debounceTimer = null;

    function getCsrfToken() {
        const input = addForm
            ? addForm.querySelector("input[name='csrfmiddlewaretoken']")
            : (projectForm ? projectForm.querySelector("input[name='csrfmiddlewaretoken']") : null);
        return input ? input.value : "";
    }

    function showError(text) {
        if (!errorMsg) return;
        if (!text) {
            errorMsg.hidden = true;
            errorMsg.textContent = "";
            return;
        }
        errorMsg.textContent = text;
        errorMsg.hidden = false;
    }

    function hideSuggestions() {
        if (!suggestionsBox) return;
        suggestionsBox.innerHTML = "";
        suggestionsBox.hidden = true;
    }

    function syncDraftHiddenInputs() {
        if (!hiddenSkillsContainer || !skillsContainer) return;
        hiddenSkillsContainer.innerHTML = "";
        skillsContainer.querySelectorAll(".skill-tag-editable").forEach((chip) => {
            const name = chip.dataset.skillName || "";
            if (!name) return;
            const inp = document.createElement("input");
            inp.type = "hidden";
            inp.name = "skills_list";
            inp.value = name;
            hiddenSkillsContainer.appendChild(inp);
        });
    }

    function createSkillChip(skill) {
        const chipId = String(skill.id || skill.name);
        const chip = document.createElement("span");
        chip.className = "skill-tag skill-tag-editable";
        chip.dataset.skillId = chipId;
        chip.dataset.skillName = skill.name;

        const label = document.createElement("span");
        label.textContent = skill.name;

        const btn = document.createElement("button");
        btn.type = "button";
        btn.className = "skill-remove-btn";
        btn.dataset.skillId = chipId;
        btn.dataset.skillName = skill.name;
        btn.setAttribute("aria-label", "Удалить навык " + skill.name);
        btn.title = "Удалить навык";
        btn.textContent = "✕";

        chip.appendChild(label);
        chip.appendChild(btn);
        return chip;
    }

    function appendChipToUi(skill) {
        const emptyMsg = document.getElementById("no-skills-msg");
        if (emptyMsg) {
            emptyMsg.remove();
        }
        const chipId = String(skill.id || skill.name);
        const existing = Array.from(skillsContainer.querySelectorAll(".skill-tag-editable")).find(
            (el) =>
                el.dataset.skillId === chipId ||
                (el.dataset.skillName || "").toLowerCase() === skill.name.toLowerCase()
        );
        if (!existing) {
            skillsContainer.appendChild(createSkillChip(skill));
        }
        if (skillInput) skillInput.value = "";
        hideSuggestions();
        if (isCreateMode) {
            syncDraftHiddenInputs();
        }
    }

    async function submitAddSkill(payload) {
        showError("");
        const cleanName = (payload.name || "").trim();
        if (!cleanName && !payload.skillId) {
            showError("Введите название навыка.");
            return;
        }

        if (isCreateMode) {
            appendChipToUi({ id: cleanName, name: cleanName });
            return;
        }

        const formData = new URLSearchParams();
        formData.append("project_id", projectId);
        if (payload.skillId) {
            formData.append("skill_id", payload.skillId);
        }
        if (cleanName) {
            formData.append("name", cleanName);
        }

        try {
            const response = await fetch(addUrl, {
                method: "POST",
                headers: {
                    "Content-Type": "application/x-www-form-urlencoded",
                    "X-CSRFToken": getCsrfToken(),
                    "X-Requested-With": "XMLHttpRequest",
                },
                body: formData.toString(),
            });
            const data = await response.json();
            if (!response.ok) {
                showError(data.error || "Не удалось добавить навык.");
                return;
            }
            appendChipToUi(data);
        } catch (e) {
            showError("Ошибка сети при добавлении навыка.");
        }
    }

    if (skillInput && suggestionsBox && autocompleteUrl) {
        skillInput.addEventListener("input", () => {
            clearTimeout(debounceTimer);
            const term = skillInput.value.trim();
            if (!term) {
                hideSuggestions();
                return;
            }
            debounceTimer = setTimeout(async () => {
                try {
                    const response = await fetch(
                        autocompleteUrl + "?term=" + encodeURIComponent(term),
                        { headers: { "X-Requested-With": "XMLHttpRequest" } }
                    );
                    if (!response.ok) return;
                    const data = await response.json();
                    const skills = data.skills || [];
                    suggestionsBox.innerHTML = "";

                    let exactMatch = false;
                    skills.forEach((s) => {
                        if (s.name.toLowerCase() === term.toLowerCase()) {
                            exactMatch = true;
                        }
                        const item = document.createElement("button");
                        item.type = "button";
                        item.className = "suggestion-item";
                        item.textContent = s.name;
                        item.addEventListener("click", () => {
                            submitAddSkill({ skillId: String(s.id), name: s.name });
                        });
                        suggestionsBox.appendChild(item);
                    });

                    if (!exactMatch) {
                        const createItem = document.createElement("button");
                        createItem.type = "button";
                        createItem.className = "suggestion-item suggestion-item-create";
                        createItem.textContent = `Создать «${term}»`;
                        createItem.addEventListener("click", () => {
                            submitAddSkill({ name: term });
                        });
                        suggestionsBox.appendChild(createItem);
                    }

                    suggestionsBox.hidden = suggestionsBox.children.length === 0;
                } catch (e) {
                    hideSuggestions();
                }
            }, 200);
        });

        document.addEventListener("click", (event) => {
            if (!editor.contains(event.target)) {
                hideSuggestions();
            }
        });
    }

    if (addForm) {
        addForm.addEventListener("submit", async (event) => {
            event.preventDefault();
            const name = skillInput ? skillInput.value.trim() : "";
            await submitAddSkill({ name });
        });
    }

    if (skillsContainer) {
        skillsContainer.addEventListener("click", async (event) => {
            const btn = event.target.closest(".skill-remove-btn");
            if (!btn) return;
            event.preventDefault();
            showError("");

            const skillId = btn.dataset.skillId;
            if (isCreateMode) {
                const chip = btn.closest(".skill-tag-editable");
                if (chip) chip.remove();
                syncDraftHiddenInputs();
                if (!skillsContainer.querySelector(".skill-tag-editable")) {
                    const p = document.createElement("p");
                    p.id = "no-skills-msg";
                    p.className = "project-meta";
                    p.textContent = "Навыки пока не указаны.";
                    skillsContainer.appendChild(p);
                }
                return;
            }

            const formData = new URLSearchParams();
            formData.append("project_id", projectId);
            formData.append("skill_id", skillId);

            try {
                const response = await fetch(removeUrl, {
                    method: "POST",
                    headers: {
                        "Content-Type": "application/x-www-form-urlencoded",
                        "X-CSRFToken": getCsrfToken(),
                        "X-Requested-With": "XMLHttpRequest",
                    },
                    body: formData.toString(),
                });
                const data = await response.json();
                if (!response.ok) {
                    showError(data.error || "Не удалось удалить навык.");
                    return;
                }

                const chip = skillsContainer.querySelector(`[data-skill-id="${skillId}"]`);
                if (chip) {
                    chip.remove();
                }

                if (!skillsContainer.querySelector(".skill-tag-editable")) {
                    const p = document.createElement("p");
                    p.id = "no-skills-msg";
                    p.className = "project-meta";
                    p.textContent = "Навыки пока не указаны.";
                    skillsContainer.appendChild(p);
                }
            } catch (e) {
                showError("Ошибка сети при удалении навыка.");
            }
        });
    }
})();
