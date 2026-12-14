document.addEventListener("DOMContentLoaded", function () {
  const pills = document.querySelectorAll("[data-problem-fill]");
  const input = document.getElementById("problemQueryInput");
  if (!pills.length || !input) return;
  pills.forEach((pill) => {
    pill.addEventListener("click", function (e) {
      e.preventDefault();
      input.value = this.getAttribute("data-problem-fill");
      input.focus();
    });
  });
});
