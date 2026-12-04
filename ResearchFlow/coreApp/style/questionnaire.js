document.addEventListener("DOMContentLoaded", () => {
    const form = document.getElementById("questionnaire-form");
    if (!form) {
        return;
    }

    const steps = Array.from(form.querySelectorAll(".question-step"));
    const previousButton = document.getElementById("previous-button");
    const nextButton = document.getElementById("next-button");
    const submitButton = document.getElementById("submit-button");
    const stepError = document.getElementById("step-error");
    const progressFill = document.getElementById("progress-fill");
    const progressTrack = document.getElementById("progress-track");
    const progressPercent = document.getElementById("progress-percent");
    const progressStep = document.getElementById("progress-step");
    const progressMessage = document.getElementById("progress-message");
    const inlinePickers = Array.from(form.querySelectorAll(".inline-picker"));
    const evidenceSelectedTags = document.getElementById("evidence-selected-tags");
    const messages = [
        "Let's start with your idea, sources, audience, and AI role.",
        "Final step — choose your deliverables and areas to cover.",
    ];
    let activeStep = 0;

    function isControlInactive(control, ignoreStepVisibility = false) {
        let el = control.parentElement;
        while (el && el !== form) {
            const isPickerMenu = el.classList.contains("inline-picker-menu");
            const isQuestionStep = ignoreStepVisibility && el.classList.contains("question-step");
            if (el.hidden && !isPickerMenu && !isQuestionStep) {
                return true;
            }
            el = el.parentElement;
        }
        return false;
    }

    function setPickerOpen(picker, isOpen) {
        const toggleButton = picker.querySelector(".inline-picker-pill");
        const menu = picker.querySelector(".inline-picker-menu");
        if (!toggleButton || !menu) {
            return;
        }
        picker.classList.toggle("is-open", isOpen);
        menu.hidden = !isOpen;
        toggleButton.setAttribute("aria-expanded", String(isOpen));
    }

    function closeAllPickers(exceptPicker = null) {
        inlinePickers.forEach((picker) => {
            if (picker !== exceptPicker) {
                setPickerOpen(picker, false);
            }
        });
    }

    function updateMultiPickerTags(picker, checkedBoxes) {
        if (picker.id !== "evidence-picker" || !evidenceSelectedTags) {
            return;
        }
        evidenceSelectedTags.innerHTML = "";
        checkedBoxes.forEach((box) => {
            const labelText = box.dataset.shortLabel || box.value;
            const tagBtn = document.createElement("button");
            tagBtn.type = "button";
            tagBtn.className = "selected-tag";
            tagBtn.title = `Click to remove ${labelText}`;
            tagBtn.setAttribute("aria-label", `Remove ${labelText}`);

            const text = document.createElement("span");
            text.textContent = labelText;

            const icon = document.createElement("span");
            icon.className = "selected-tag-icon";
            icon.setAttribute("aria-hidden", "true");
            icon.textContent = "×";

            tagBtn.addEventListener("click", () => {
                box.checked = false;
                updateConditionalInputs();
                updatePickerLabel(picker);
            });

            tagBtn.appendChild(text);
            tagBtn.appendChild(icon);
            evidenceSelectedTags.appendChild(tagBtn);
        });

        if (checkedBoxes.length >= 2) {
            const clearAllBtn = document.createElement("button");
            clearAllBtn.type = "button";
            clearAllBtn.className = "clear-all-tags";
            clearAllBtn.textContent = "Clear all";
            clearAllBtn.addEventListener("click", () => {
                checkedBoxes.forEach((box) => {
                    box.checked = false;
                });
                updateConditionalInputs();
                updatePickerLabel(picker);
            });
            evidenceSelectedTags.appendChild(clearAllBtn);
        }
    }

    function updatePickerLabel(picker) {
        const labelEl = picker.querySelector(".inline-picker-label");
        if (!labelEl) {
            return;
        }

        const checkboxName = picker.dataset.checkboxName;
        if (checkboxName) {
            const checkedBoxes = Array.from(picker.querySelectorAll(`input[name="${checkboxName}"]:checked`));
            updateMultiPickerTags(picker, checkedBoxes);

            if (checkedBoxes.length === 0) {
                labelEl.textContent = picker.dataset.placeholder || "Select options";
            } else if (checkedBoxes.length === 1) {
                labelEl.textContent = checkedBoxes[0].dataset.shortLabel || "1 selected";
            } else {
                labelEl.textContent = `${checkedBoxes.length} sources selected`;
            }
            return;
        }

        const radioName = picker.dataset.radioName;
        if (!radioName) {
            return;
        }
        const selected = picker.querySelector(`input[name="${radioName}"]:checked`);
        if (!selected) {
            if (picker.dataset.placeholder) {
                labelEl.textContent = picker.dataset.placeholder;
            }
            return;
        }

        if (selected.value === "custom" && picker.dataset.customInput) {
            const customInput = document.getElementById(picker.dataset.customInput);
            const customValue = customInput ? customInput.value.trim() : "";
            const unit = picker.dataset.customUnit || "";
            if (customValue) {
                labelEl.textContent = unit ? `${customValue} ${unit}` : customValue;
                return;
            }
        }

        if (selected.dataset.shortLabel) {
            labelEl.textContent = selected.dataset.shortLabel;
        }
    }

    inlinePickers.forEach((picker) => {
        const toggleButton = picker.querySelector(".inline-picker-pill");
        const menu = picker.querySelector(".inline-picker-menu");
        const radioName = picker.dataset.radioName;
        const checkboxName = picker.dataset.checkboxName;
        if (!toggleButton || !menu || (!radioName && !checkboxName)) {
            return;
        }

        toggleButton.addEventListener("click", (event) => {
            event.preventDefault();
            event.stopPropagation();
            const isCurrentlyOpen = !menu.hidden;
            closeAllPickers(picker);
            setPickerOpen(picker, !isCurrentlyOpen);
        });

        menu.addEventListener("click", (event) => {
            event.stopPropagation();
        });

        if (radioName) {
            picker.querySelectorAll(`input[name="${radioName}"]`).forEach((radio) => {
                const handleSelect = () => {
                    updateConditionalInputs();
                    updatePickerLabel(picker);
                    setPickerOpen(picker, false);
                    if (radio.value === "custom" && picker.dataset.customInput) {
                        const customInput = document.getElementById(picker.dataset.customInput);
                        if (customInput && !customInput.hidden) {
                            customInput.focus();
                        }
                    } else if (radio.dataset.otherToggle) {
                        const otherInput = document.getElementById(radio.dataset.otherToggle);
                        if (otherInput && !otherInput.hidden) {
                            otherInput.focus();
                        }
                    }
                };
                radio.addEventListener("change", handleSelect);
                radio.addEventListener("click", handleSelect);
            });
        }

        if (checkboxName) {
            picker.querySelectorAll(`input[name="${checkboxName}"]`).forEach((box) => {
                box.addEventListener("change", () => {
                    updateConditionalInputs();
                    updatePickerLabel(picker);
                    if (box.value === "other" && box.checked) {
                        const otherInput = document.getElementById(box.dataset.otherToggle);
                        if (otherInput && !otherInput.hidden) {
                            setPickerOpen(picker, false);
                            otherInput.focus();
                        }
                    }
                });
            });
        }

        if (picker.dataset.customInput) {
            const customInput = document.getElementById(picker.dataset.customInput);
            if (customInput) {
                customInput.addEventListener("input", () => {
                    updatePickerLabel(picker);
                });
            }
        }

        updatePickerLabel(picker);
        setPickerOpen(picker, false);
    });

    document.addEventListener("click", (event) => {
        const clickedInsidePicker = inlinePickers.some((picker) => picker.contains(event.target));
        if (!clickedInsidePicker) {
            closeAllPickers();
        }
    });

    document.addEventListener("keydown", (event) => {
        if (event.key === "Escape") {
            closeAllPickers();
        }
    });

    function updateConditionalInputs() {
        form.querySelectorAll("[data-other-toggle]").forEach((control) => {
            const target = document.getElementById(control.dataset.otherToggle);
            if (!target) {
                return;
            }

            const inactive = isControlInactive(control, true);
            const selected = !inactive && (control.type === "radio"
                ? control.checked
                : form.querySelector(`[name="${control.name}"][value="${control.value}"]`).checked);
            target.hidden = !selected;

            if (!selected && target.classList.contains("inline-picker")) {
                setPickerOpen(target, false);
            }
        });
    }

    function updateView() {
        steps.forEach((step, index) => {
            const isActive = index === activeStep;
            step.hidden = !isActive;
            step.classList.toggle("is-active", isActive);
        });
        previousButton.hidden = activeStep === 0;
        nextButton.hidden = activeStep === steps.length - 1;
        submitButton.hidden = activeStep !== steps.length - 1;

        const progress = Math.round(((activeStep + 1) / steps.length) * 100);
        progressFill.style.width = `${progress}%`;
        progressTrack.setAttribute("aria-valuenow", String(progress));
        progressPercent.textContent = `${progress}%`;
        progressStep.textContent = `Section ${activeStep + 1} of ${steps.length}`;
        progressMessage.textContent = messages[activeStep] || "";
        stepError.hidden = true;
        closeAllPickers();
        updateConditionalInputs();
    }

    function focusControlOrPicker(control) {
        const picker = control.closest(".inline-picker");
        if (picker) {
            const pill = picker.querySelector(".inline-picker-pill");
            if (pill) {
                pill.focus();
            }
            setPickerOpen(picker, true);
        } else {
            control.focus();
        }
    }

    function validateActiveStep() {
        updateConditionalInputs();
        const activePane = steps[activeStep];
        const requiredFields = Array.from(activePane.querySelectorAll("[data-required], [data-required-when]"))
            .filter((field) => !field.hidden && !isControlInactive(field));

        for (const field of requiredFields) {
            if (field.type === "radio") {
                const selected = activePane.querySelector(`input[name="${field.name}"]:checked`);
                if (!selected) {
                    focusControlOrPicker(field);
                    showError("Please choose an option before continuing.");
                    return false;
                }
            } else if (!field.value.trim()) {
                field.focus();
                showError("Please complete the required fields before continuing.");
                return false;
            }
        }

        for (const name of ["audience", "critical_analysis", "report_word_count", "slide_count"]) {
            const group = activePane.querySelector(`input[type="radio"][name="${name}"]`);
            if (group && !isControlInactive(group)
                && !activePane.querySelector(`input[type="radio"][name="${name}"]:checked`)) {
                focusControlOrPicker(group);
                showError("Please choose an option before continuing.");
                return false;
            }
        }

        for (const name of ["scope", "evidence", "outputs"]) {
            const group = activePane.querySelector(`input[type="checkbox"][name="${name}"]`);
            if (group && !isControlInactive(group)
                && !activePane.querySelector(`input[type="checkbox"][name="${name}"]:checked`)) {
                focusControlOrPicker(group);
                showError("Please select at least one option in each question.");
                return false;
            }
        }

        showError("");
        return true;
    }

    function showError(message) {
        stepError.textContent = message;
        stepError.hidden = !message;
    }

    form.addEventListener("change", updateConditionalInputs);
    nextButton.addEventListener("click", () => {
        if (validateActiveStep()) {
            activeStep += 1;
            updateView();
            window.scrollTo({ top: 0, behavior: "smooth" });
        }
    });
    previousButton.addEventListener("click", () => {
        activeStep -= 1;
        updateView();
        window.scrollTo({ top: 0, behavior: "smooth" });
    });
    form.addEventListener("submit", (event) => {
        if (!validateActiveStep()) {
            event.preventDefault();
        }
    });

    updateConditionalInputs();
    updateView();
});