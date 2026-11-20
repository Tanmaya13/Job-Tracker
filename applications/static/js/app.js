(function () {
  function getCookie(name) {
    var match = document.cookie.split("; ").find(function (row) {
      return row.indexOf(name + "=") === 0;
    });
    return match ? decodeURIComponent(match.substring(name.length + 1)) : "";
  }

  // fetch() wrapper that sends the Django CSRF token.
  window.csrfFetch = function (url, options) {
    options = options || {};
    var headers = new Headers(options.headers || {});
    if (!headers.has("X-CSRFToken")) {
      var el = document.querySelector("[name=csrfmiddlewaretoken]");
      headers.set("X-CSRFToken", getCookie("csrftoken") || (el ? el.value : ""));
    }
    options.headers = headers;
    options.credentials = options.credentials || "same-origin";
    return fetch(url, options);
  };

  // Material 3 snackbar built on a Bootstrap toast.
  window.showSnackbar = function (message, actionLabel, onAction) {
    var el = document.getElementById("snackbar");
    if (!el) { return; }
    document.getElementById("snackbar-message").textContent = message;
    var btn = document.getElementById("snackbar-action");
    var fresh = btn.cloneNode(false); // drops old click listeners
    btn.parentNode.replaceChild(fresh, btn);
    var toast = bootstrap.Toast.getOrCreateInstance(el, { delay: 5000 });
    if (actionLabel) {
      fresh.textContent = actionLabel;
      fresh.classList.remove("d-none");
      fresh.addEventListener("click", function () {
        if (onAction) { onAction(); }
        toast.hide();
      });
    } else {
      fresh.classList.add("d-none");
    }
    toast.show();
  };
})();
