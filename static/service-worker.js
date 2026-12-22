self.addEventListener("push", (event) => {
  let payload = {};

  try {
    payload = event.data ? event.data.json() : {};
  } catch (error) {
    payload = {
      title: "Pengingat Faloma",
      body: event.data?.text() || "Kamu punya jadwal mendatang.",
    };
  }

  const title = payload.title || "Pengingat Faloma";
  const options = {
    body: payload.body || "Jadwalmu akan dimulai satu jam lagi.",
    tag: payload.tag || "faloma-schedule-reminder",
    renotify: false,
    requireInteraction: true,
    vibrate: [250, 150, 250],
    data: {
      url: payload.url || "/",
    },
  };

  event.waitUntil(
    self.registration.showNotification(title, options)
  );
});

self.addEventListener("notificationclick", (event) => {
  event.notification.close();

  const targetUrl = new URL(
    event.notification.data?.url || "/",
    self.location.origin
  );

  event.waitUntil(
    self.clients
      .matchAll({
        type: "window",
        includeUncontrolled: true,
      })
      .then((clients) => {
        const existingClient = clients.find(
          (client) =>
            new URL(client.url).origin === targetUrl.origin
        );

        if (existingClient) {
          return existingClient
            .navigate(targetUrl.href)
            .then(() => existingClient.focus());
        }

        return self.clients.openWindow(targetUrl.href);
      })
  );
});