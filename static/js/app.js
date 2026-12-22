document.addEventListener("DOMContentLoaded", () => {
  const enableNotifications = document.getElementById(
    "enableNotifications"
  );
  const disableNotifications = document.getElementById(
    "disableNotifications"
  );
  const notificationStatus = document.getElementById(
    "notificationStatus"
  );

  const setNotificationStatus = (message) => {
    if (notificationStatus) {
      notificationStatus.textContent = message;
    }
  };

  const getCsrfToken = () =>
    document.querySelector(
      'input[name="csrfmiddlewaretoken"]'
    )?.value;

  const sendSubscription = async (url, subscription) => {
    const response = await fetch(url, {
      method: "POST",
      credentials: "same-origin",
      headers: {
        "Content-Type": "application/json",
        "X-CSRFToken": getCsrfToken(),
      },
      body: JSON.stringify(subscription),
    });

    const result = await response.json();

    if (!response.ok) {
      throw new Error(
        result.error || "Permintaan notifikasi gagal."
      );
    }

    return result;
  };

  const decodeApplicationServerKey = (encodedKey) => {
    const padding = "=".repeat((4 - (encodedKey.length % 4)) % 4);
    const base64 = (encodedKey + padding)
      .replace(/-/g, "+")
      .replace(/_/g, "/");
    const rawData = window.atob(base64);

    return Uint8Array.from(rawData, (character) =>
      character.charCodeAt(0)
    );
  };

  if (enableNotifications && disableNotifications) {
    const refreshNotificationButtons = async () => {
      if (
        !("serviceWorker" in navigator) ||
        !("PushManager" in window) ||
        !("Notification" in window)
      ) {
        setNotificationStatus(
          "Browser ini belum mendukung service worker untuk notifikasi."
        );
        enableNotifications.disabled = true;
        return;
      }

      const registration =
        await navigator.serviceWorker.getRegistration();
      const subscription =
        await registration?.pushManager.getSubscription();

      enableNotifications.hidden = Boolean(subscription);
      disableNotifications.hidden = !subscription;

      if (subscription) {
        setNotificationStatus(
          "Notifikasi jadwal aktif di perangkat ini."
        );
      }
    };

    refreshNotificationButtons().catch((error) => {
      setNotificationStatus(error.message);
    });

    enableNotifications.addEventListener("click", async () => {
      enableNotifications.disabled = true;
      setNotificationStatus("Meminta izin notifikasi...");

      try {
        if (
          !("Notification" in window) ||
          !("serviceWorker" in navigator) ||
          !("PushManager" in window)
        ) {
          throw new Error(
            "Browser ini tidak mendukung notifikasi push."
          );
        }

        if (!enableNotifications.dataset.publicKey) {
          throw new Error(
            "Kunci push belum dikonfigurasi di server."
          );
        }

        const permission =
          await Notification.requestPermission();

        if (permission !== "granted") {
          throw new Error(
            "Izin notifikasi belum diberikan di browser."
          );
        }

        const registration =
          await navigator.serviceWorker.register(
            enableNotifications.dataset.serviceWorkerUrl
          );

        let subscription =
          await registration.pushManager.getSubscription();

        if (!subscription) {
          subscription =
            await registration.pushManager.subscribe({
              userVisibleOnly: true,
              applicationServerKey:
                decodeApplicationServerKey(
                  enableNotifications.dataset.publicKey
                ),
            });
        }

        await sendSubscription(
          enableNotifications.dataset.subscribeUrl,
          subscription.toJSON()
        );

        setNotificationStatus(
          "Notifikasi jadwal aktif di perangkat ini."
        );

        await refreshNotificationButtons();
      } catch (error) {
        setNotificationStatus(error.message);
        enableNotifications.disabled = false;
      }
    });

    disableNotifications.addEventListener("click", async () => {
      disableNotifications.disabled = true;

      try {
        const registration =
          await navigator.serviceWorker.getRegistration();
        const subscription =
          await registration?.pushManager.getSubscription();

        if (subscription) {
          await sendSubscription(
            enableNotifications.dataset.unsubscribeUrl,
            { endpoint: subscription.endpoint }
          );
          await subscription.unsubscribe();
        }

        setNotificationStatus("Notifikasi jadwal dimatikan.");
        await refreshNotificationButtons();
      } catch (error) {
        setNotificationStatus(error.message);
      } finally {
        disableNotifications.disabled = false;
      }
    });
  }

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

    repeatType.addEventListener(
      "change",
      updateRepeatDaysVisibility
    );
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
  const mediaViewerImage =
    document.getElementById("mediaViewerImage");
  const mediaViewerVideo =
    document.getElementById("mediaViewerVideo");
  const mediaViewerTitle =
    document.getElementById("mediaViewerTitle");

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
      mediaViewerTitle.textContent =
        button.dataset.mediaTitle || "";

      if (button.dataset.mediaType === "video") {
        mediaViewerVideo.src = button.dataset.mediaUrl;
        mediaViewerVideo.hidden = false;
        mediaViewerImage.hidden = true;
        mediaViewerVideo.load();
      } else {
        mediaViewerImage.src = button.dataset.mediaUrl;
        mediaViewerImage.alt =
          button.dataset.mediaTitle || "";
        mediaViewerImage.hidden = false;
        mediaViewerVideo.hidden = true;
      }

      mediaViewer.classList.add("is-open");
      mediaViewer.setAttribute("aria-hidden", "false");
      mediaViewer
        .querySelector("[data-close-media-viewer]")
        ?.focus();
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
      toggle.setAttribute(
        "aria-label",
        "Tampilkan password"
      );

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