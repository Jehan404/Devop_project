(function () {
  function showAlert(container, message, type) {
    if (!container) return;
    container.innerHTML = "";
    var alert = document.createElement("div");
    alert.className = "alert " + (type === "success" ? "alert-success" : "alert-warn");
    alert.textContent = message;
    container.appendChild(alert);
  }

  function initUpload() {
    var form = document.getElementById("upload-form");
    if (!form) return;

    var status = document.getElementById("upload-status");
    var alertStack = document.querySelector(".alert-stack");
    var button = form.querySelector("button[type='submit']");
    var dropZone = document.getElementById("drop-zone");
    var fileInput = document.getElementById("file");
    var fileLabel = document.getElementById("drop-file");

    function updateFileLabel(files) {
      if (!fileLabel) return;
      if (!files || !files.length) {
        fileLabel.textContent = "No file selected";
        return;
      }
      fileLabel.textContent = files[0].name;
    }

    if (fileInput) {
      fileInput.addEventListener("change", function (event) {
        updateFileLabel(event.target.files);
      });
    }

    if (dropZone && fileInput) {
      ["dragenter", "dragover"].forEach(function (eventName) {
        dropZone.addEventListener(eventName, function (event) {
          event.preventDefault();
          dropZone.classList.add("is-active");
        });
      });

      ["dragleave", "drop"].forEach(function (eventName) {
        dropZone.addEventListener(eventName, function () {
          dropZone.classList.remove("is-active");
        });
      });

      dropZone.addEventListener("drop", function (event) {
        event.preventDefault();
        var files = event.dataTransfer.files;
        if (files && files.length) {
          fileInput.files = files;
          updateFileLabel(files);
        }
      });
    }

    form.addEventListener("submit", function (event) {
      event.preventDefault();

      var data = new FormData(form);
      if (status) status.textContent = "Uploading to HDFS...";
      if (button) button.disabled = true;

      fetch("/upload", {
        method: "POST",
        headers: { "X-Requested-With": "XMLHttpRequest" },
        body: data,
      })
        .then(function (response) {
          return response.json().then(function (payload) {
            return { ok: response.ok, payload: payload };
          });
        })
        .then(function (result) {
          if (result.ok && result.payload.ok) {
            showAlert(alertStack, result.payload.message, "success");
            form.reset();
            updateFileLabel([]);
            if (status) status.textContent = "Upload complete.";
          } else {
            showAlert(alertStack, result.payload.message || "Upload failed.", "warn");
            if (status) status.textContent = "Upload failed.";
          }
        })
        .catch(function () {
          showAlert(alertStack, "Upload failed due to a network error.", "warn");
          if (status) status.textContent = "Upload failed.";
        })
        .finally(function () {
          if (button) button.disabled = false;
        });
    });
  }

  function initFilter() {
    var input = document.querySelector("[data-filter='file-list']");
    var list = document.getElementById("file-list");
    if (!input || !list) return;

    input.addEventListener("input", function (event) {
      var value = event.target.value.toLowerCase();
      var items = list.querySelectorAll(".file-item");
      items.forEach(function (item) {
        var name = item.querySelector(".file-name");
        if (!name) return;
        var match = name.textContent.toLowerCase().includes(value);
        item.style.display = match ? "flex" : "none";
      });
    });
  }

  document.addEventListener("DOMContentLoaded", function () {
    initUpload();
    initFilter();
  });
})();
