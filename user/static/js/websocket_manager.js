/* static/js/websocket_manager.js */
class WebSocketManager {
    constructor() {
        this.socket = null;
        this.listeners = {}; // Stores event callbacks
        this.reconnectInterval = 5000;
        this.isConnected = false;
    }

    // Connect to the Django Channels WebSocket
    connect(url) {
        if (this.socket && (this.socket.readyState === WebSocket.OPEN || this.socket.readyState === WebSocket.CONNECTING)) {
            console.log("WebSocket already connected or connecting");
            return;
        }

        console.log(`Connecting to WebSocket at ${url}...`);
        this.socket = new WebSocket(url);

        this.socket.onopen = (e) => {
            console.log("WebSocket Connected");
            this.isConnected = true;
            this.emit('connected', { message: "Real-time connection established." });
        };

        this.socket.onmessage = (e) => {
            try {
                const data = JSON.parse(e.data);
                console.log("FULL RESPONSE:", data);
                this.handleMessage(data);
            } catch (error) {
                console.error("Error parsing WebSocket message:", error);
            }
        };

        this.socket.onclose = (e) => {
            console.log("WebSocket Disconnected", e);
            this.isConnected = false;
            // Auto-reconnect logic
            setTimeout(() => this.connect(url), this.reconnectInterval);
        };

        this.socket.onerror = (e) => {
            console.error("WebSocket Error", e);
        };
    }

    // Route incoming messages to registered listeners
    handleMessage(data) {
        // 1. Handle specific action responses (Direct replies to requests)
        if (data.action) {
            const eventName = `action_response_${data.action}`;
            this.emit(eventName, data);
        }

        // 2. Handle broadcast events
        if (data.status === "success" && data.data && data.data.event) {
            const eventType = data.data.event;
            console.log("eventType :",eventType)
            const eventData = data.data.data;
            this.emit(eventType, eventData);
        }
    }

    // Register an event listener
    on(event, callback) {
        if (!this.listeners[event]) {
            this.listeners[event] = [];
        }
        this.listeners[event].push(callback);
    }

    // Remove an event listener
    off(event, callback) {
        if (!this.listeners[event]) return;
        this.listeners[event] = this.listeners[event].filter(cb => cb !== callback);
    }

    // Trigger an event
    emit(event, data) {
        if (this.listeners[event]) {
            this.listeners[event].forEach(callback => callback(data));
        }
    }

    // Send data to the server
    send(action, data = {}) {
        if (this.socket && this.socket.readyState === WebSocket.OPEN) {
            const payload = {
                action: action,
                data: data
            };
            this.socket.send(JSON.stringify(payload));
        } else {
            console.error("WebSocket is not connected. Message not sent:", action);
        }
    }

    // Helper: Send action and wait for specific response (Promise based)
    request(action, data, responseAction = null) {
        return new Promise((resolve, reject) => {
            const targetEvent = `action_response_${responseAction || action}`;
            
            // One-time listener for the response
            const handler = (response) => {
                if (response.status === 'success') {
                    resolve(response.data);
                } else {
                    reject(response.error || 'Unknown error');
                }
                this.off(targetEvent, handler);
            };

            this.on(targetEvent, handler);
            
            // Send the request
            this.send(action, data);

            // Timeout handling
            setTimeout(() => {
                this.off(targetEvent, handler);
                reject('Request timeout');
            }, 10000);
        });
    }
}

// Initialize a global instance
const wsManager = new WebSocketManager();