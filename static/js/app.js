document.addEventListener("DOMContentLoaded", () => {
  const repeatType = document.getElementById("id_repeat_type");
  const repeatDays = document.getElementById("id_repeat_days");
  const repeatDaysLabel = document.querySelector(
    'label[for="id_repeat_days"]'
  );

  if (repeatType && repeatDays) {
    const updateRepeatDaysVisibility = () => {
      const shouldHide = repeatType.value !== "weekly";
      repeatDays.hidden = shouldHide;

      if (repeatDaysLabel?.parentElement) {
        repeatDaysLabel.parentElement.hidden = shouldHide;
      }
    };

    repeatType.addEventListener("change", updateRepeatDaysVisibility);
    updateRepeatDaysVisibility();
  }

  document.querySelectorAll("[data-open-modal]").forEach((button) => {
    button.addEventListener("click", () => {
      const modal = document.getElementById(
        button.dataset.openModal
      );

      if (modal) {
        modal.classList.add("is-open");
        modal.setAttribute("aria-hidden", "false");
      }
    });
  });

  document.querySelectorAll("[data-close-modal]").forEach((button) => {
    button.addEventListener("click", () => {
      const modal = document.getElementById(
        button.dataset.closeModal
      );

      if (modal) {
        modal.classList.remove("is-open");
        modal.setAttribute("aria-hidden", "true");
      }
    });
  });

  const mediaViewer = document.getElementById("memoryMediaViewer");
  const mediaViewerImage = document.getElementById("mediaViewerImage");
  const mediaViewerVideo = document.getElementById("mediaViewerVideo");
  const mediaViewerTitle = document.getElementById("mediaViewerTitle");
  let lastOpenedMediaButton = null;

  const closeMediaViewer = () => {
    if (!mediaViewer) {
      return;
    }

    mediaViewer.classList.remove("is-open");
    mediaViewer.setAttribute("aria-hidden", "true");

    if (mediaViewerVideo) {
      mediaViewerVideo.pause();
      mediaViewerVideo.removeAttribute("src");
      mediaViewerVideo.load();
      mediaViewerVideo.hidden = true;
    }

    if (mediaViewerImage) {
      mediaViewerImage.removeAttribute("src");
      mediaViewerImage.hidden = true;
    }

    lastOpenedMediaButton?.focus();
  };

  document.querySelectorAll("[data-memory-open]").forEach((button) => {
    button.addEventListener("click", () => {
      if (
        !mediaViewer ||
        !mediaViewerImage ||
        !mediaViewerVideo ||
        !mediaViewerTitle
      ) {
        return;
      }

      lastOpenedMediaButton = button;
      mediaViewerTitle.textContent = button.dataset.mediaTitle || "";

      if (button.dataset.mediaType === "video") {
        mediaViewerVideo.src = button.dataset.mediaUrl;
        mediaViewerVideo.hidden = false;
        mediaViewerImage.hidden = true;
        mediaViewerVideo.load();
      } else {
        mediaViewerImage.src = button.dataset.mediaUrl;
        mediaViewerImage.alt = button.dataset.mediaTitle || "";
        mediaViewerImage.hidden = false;
        mediaViewerVideo.hidden = true;
      }

      mediaViewer.classList.add("is-open");
      mediaViewer.setAttribute("aria-hidden", "false");
      mediaViewer.querySelector("[data-close-media-viewer]")?.focus();
    });
  });

  document
    .querySelectorAll("[data-close-media-viewer]")
    .forEach((button) => {
      button.addEventListener("click", closeMediaViewer);
    });

  mediaViewer?.addEventListener("click", (event) => {
    if (event.target === mediaViewer) {
      closeMediaViewer();
    }
  });

  document.querySelectorAll(".modal-backdrop").forEach((modal) => {
    modal.addEventListener("click", (event) => {
      if (event.target === modal) {
        modal.classList.remove("is-open");
        modal.setAttribute("aria-hidden", "true");
      }
    });
  });

  document.addEventListener("keydown", (event) => {
    if (
      event.key === "Escape" &&
      mediaViewer?.classList.contains("is-open")
    ) {
      closeMediaViewer();
      return;
    }

    if (event.key !== "Escape") {
      return;
    }

    document
      .querySelectorAll(".modal-backdrop.is-open")
      .forEach((modal) => {
        modal.classList.remove("is-open");
        modal.setAttribute("aria-hidden", "true");
      });
  });

  const eyeOpen = `
    <svg viewBox="0 0 24 24" aria-hidden="true">
      <path d="M2 12s3.6-7 10-7 10 7 10 7-3.6 7-10 7-10-7-10-7Z"></path>
      <circle cx="12" cy="12" r="3"></circle>
    </svg>
  `;

  const eyeClosed = `
    <svg viewBox="0 0 24 24" aria-hidden="true">
      <path d="m3 3 18 18"></path>
      <path d="M10.6 10.6a2 2 0 0 0 2.8 2.8"></path>
      <path d="M9.9 5.2A10.7 10.7 0 0 1 12 5c6.4 0 10 7 10 7a15.8 15.8 0 0 1-3.1 3.9"></path>
      <path d="M6.2 6.2C3.5 8 2 12 2 12s3.6 7 10 7a10.7 10.7 0 0 0 4-.8"></path>
    </svg>
  `;

  document
    .querySelectorAll('input[type="password"]')
    .forEach((input) => {
      const wrapper = document.createElement("span");
      wrapper.className = "password-input-wrap";

      input.parentNode.insertBefore(wrapper, input);
      wrapper.appendChild(input);

      const toggle = document.createElement("button");
      toggle.type = "button";
      toggle.className = "password-toggle";
      toggle.innerHTML = eyeOpen;
      toggle.setAttribute("aria-label", "Tampilkan password");

      toggle.addEventListener("click", () => {
        const show = input.type === "password";

        input.type = show ? "text" : "password";
        toggle.innerHTML = show ? eyeClosed : eyeOpen;
        toggle.setAttribute(
          "aria-label",
          show
            ? "Sembunyikan password"
            : "Tampilkan password"
        );
      });

      wrapper.appendChild(toggle);
    });
});