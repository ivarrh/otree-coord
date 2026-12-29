(function () {
  var box = document.getElementById("exit-box");
  if (!box) {
    return;
  }
  var key = box.getAttribute("data-key");
  var limit = parseInt(box.getAttribute("data-limit"), 10);
  var start = null;
  try {
    start = parseInt(sessionStorage.getItem(key), 10);
  } catch (e) {}
  if (!start) {
    start = Date.now();
    try {
      sessionStorage.setItem(key, String(start));
    } catch (e) {}
  }
  function check() {
    if (Date.now() - start >= limit) {
      box.style.display = "block";
    }
  }
  check();
  setInterval(check, 1000);
})();
