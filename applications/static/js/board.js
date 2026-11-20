(function () {
  var board = document.getElementById("board");
  if (!board || typeof Sortable === "undefined") { return; }

  function updateCounts() {
    board.querySelectorAll(".m3-col").forEach(function (col) {
      col.querySelector(".count").textContent = col.querySelectorAll(".m3-jc").length;
    });
  }

  function revert(evt) {
    var ref = evt.from.children[evt.oldIndex] || null;
    evt.from.insertBefore(evt.item, ref);
    updateCounts();
  }

  function offerReminder(appId, followUp) {
    window.showSnackbar("Add follow-up reminder in 10 days?", "Add", function () {
      var body = new URLSearchParams({
        application: appId, title: followUp.title, due_at: followUp.due_at
      });
      window.csrfFetch(board.dataset.reminderUrl, {
        method: "POST", body: body, headers: { Accept: "application/json" }
      }).then(function (r) {
        window.showSnackbar(r.ok ? "Reminder added" : "Could not add reminder");
      }).catch(function () { window.showSnackbar("Could not add reminder"); });
    });
  }

  function onDrop(evt) {
    var item = evt.item;
    var status = evt.to.dataset.status;
    updateCounts();
    if (evt.from === evt.to) { return; }
    var appId = item.dataset.id;
    var body = new URLSearchParams({ application_id: appId, status: status });
    window.csrfFetch(board.dataset.moveUrl, {
      method: "POST", body: body, headers: { Accept: "application/json" }
    }).then(function (r) {
      if (!r.ok) { throw new Error("move failed"); }
      return r.json();
    }).then(function (data) {
      var days = item.querySelector(".days");
      if (days && typeof data.days_in_stage === "number") { days.textContent = data.days_in_stage + "d"; }
      if (data.follow_up) { offerReminder(appId, data.follow_up); }
    }).catch(function () {
      revert(evt);
      window.showSnackbar("Could not move the card. Try again.");
    });
  }

  board.querySelectorAll(".m3-col-body").forEach(function (el) {
    Sortable.create(el, { group: "board", animation: 150, ghostClass: "m3-jc-ghost", onEnd: onDrop });
  });
})();
