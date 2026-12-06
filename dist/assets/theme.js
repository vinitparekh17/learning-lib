(() => {
  const key = "sde-foundations.theme";
  let choice = "system";

  function apply(value) {
    choice = value === "light" || value === "dark" ? value : "system";
    document.documentElement.style.colorScheme = choice === "system" ? "" : choice;
  }

  try {
    apply(localStorage.getItem(key));
  } catch {
    // CSS follows the system preference when browser storage is unavailable.
  }

  document.addEventListener("DOMContentLoaded", () => {
    const select = document.getElementById("theme-choice");
    select.value = choice;
    select.parentElement.hidden = false;
    select.addEventListener("change", () => {
      apply(select.value);
      try {
        if (choice === "system") localStorage.removeItem(key);
        else localStorage.setItem(key, choice);
      } catch {
        // The selection still applies to the current page.
      }
    });
    window.addEventListener("storage", event => {
      if (event.key === key || event.key === null) {
        apply(event.newValue);
        select.value = choice;
      }
    });
  });
})();
