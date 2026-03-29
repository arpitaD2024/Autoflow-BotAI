export const connectWebSocket = (onMessage) => {
  let ws = null;
  let reconnectTimer = null;
  let closed = false;

  const connect = () => {
    const protocol = window.location.protocol === "https:" ? "wss:" : "ws:";
    const wsUrl = `${protocol}//${window.location.host}/ws`;
    ws = new WebSocket(wsUrl);

    ws.onmessage = (event) => {
      try {
        const data = JSON.parse(event.data);
        onMessage(data);
      } catch (error) {
        console.error("WebSocket message error:", error);
      }
    };

    ws.onopen = () => console.log("WebSocket connected");

    ws.onclose = () => {
      console.log("WebSocket disconnected");
      if (!closed) {
        reconnectTimer = setTimeout(connect, 2000);
      }
    };

    ws.onerror = (error) => console.error("WebSocket error:", error);
  };

  connect();

  return {
    close: () => {
      closed = true;
      clearTimeout(reconnectTimer);
      if (ws) ws.close();
    },
  };
};
