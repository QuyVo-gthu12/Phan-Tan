// ========== static/js/chat.js ==========
class ChatApp {
    constructor() {
        this.socket = null;
        this.username = window.currentUsername;
        this.userId = window.currentUserId;
        this.activeUserId = null;
        this.activeRoom = null;

        this.isTyping = false;
        this.typingTimeout = null;

        this.initializeElements();
        this.attachEventListeners();
        this.initializeSocket();
    }

    initializeElements() {
        this.messageInput = document.getElementById('messageInput');
        this.sendButton = document.querySelector('.send-button');
        this.messagesContainer = document.getElementById('messagesArea');
        this.searchInput = document.getElementById('searchInput');
    }

    attachEventListeners() {
        if (this.sendButton) {
            this.sendButton.addEventListener('click', (e) => {
                e.preventDefault();
                this.sendMessage();
            });
        }

        if (this.messageInput) {
            this.messageInput.addEventListener('keypress', (e) => {
                if (e.key === 'Enter' && !e.shiftKey) {
                    e.preventDefault();
                    this.sendMessage();
                }
            });
        }

        const userItems = document.querySelectorAll('.user-item');
        userItems.forEach(item => {
            item.addEventListener('click', () => {
                this.activeUserId = parseInt(item.dataset.userId);

                document.getElementById('chatName').textContent =
                    item.querySelector('.user-name').textContent;
                document.getElementById('chatAvatar').textContent =
                    item.querySelector('.avatar').textContent;

                document.getElementById('welcomeScreen').style.display = 'none';
                document.getElementById('chatScreen').style.display = 'flex';

                this.loadMessages(this.activeUserId);
            });
        });

        if (this.searchInput) {
            this.searchInput.addEventListener('input', (e) => {
                const searchTerm = e.target.value.toLowerCase();
                this.filterUsers(searchTerm);
            });
        }
    }

    initializeSocket() {
        this.socket = io("/chat");


        this.socket.on("connect", () => {
            console.log("✅ Socket.IO connected for user:", this.userId);
        });

        this.socket.on("receive_message", (msg) => {
            console.log("Received message:", msg, "Active room:", this.activeRoom);
            if (msg.conversation_id && this.activeRoom === `conversation_${msg.conversation_id}`) {
                if (msg.sender_id !== this.userId) {
                    this.addMessage(msg.sender_username, msg.content, msg.sender_id === this.userId, msg.timestamp, msg.id);
                }
            } else if (msg.sender_id !== this.userId) {
                // Hiển thị thông báo tin nhắn mới nếu không ở đúng phòng
                this.showNewMessageNotification(msg.sender_username, msg.conversation_id);
            }
        });

        this.socket.on("join_room_if_needed", (data) => {
            console.log("Received join_room_if_needed:", data);
            if (!this.activeRoom || this.activeRoom !== data.room) {
                this.activeRoom = data.room;
                this.socket.emit("join_room", { room: data.room });
                this.loadMessagesForConversation(data.conversation_id);
            }
        });

        this.socket.on("message_deleted", (data) => {
            this.removeMessage(data.message_id);
        });

        this.socket.on("status", (data) => {
            console.log("📢 Status:", data.msg);
        });

        this.socket.on("new_message_notification", (data) => {
            console.log("New message notification:", data);
            this.loadMessagesForConversation(data.conversation_id);
        });
    }

    async loadMessages(userId) {
        try {
            const res = await fetch(`/conversation/${userId}`);
            const data = await res.json();
            console.log("📋 Loaded messages:", data);

            this.messagesContainer.innerHTML = "";
            data.messages.forEach(msg => {
                if (msg) {
                    this.addMessage(msg.sender_username, msg.content, msg.sender_id === this.userId, msg.created_at, msg.id);
                }
            });

            const conversationId = data.conversation_id;
            this.activeRoom = `conversation_${conversationId}`;
            this.socket.emit("join_room", { room: this.activeRoom });
            console.log(`👥 Joined room: ${this.activeRoom}`);

            this.scrollToBottom();
        } catch (err) {
            console.error("❌ Lỗi load messages:", err);
        }
    }

    async loadMessagesForConversation(conversationId) {
        try {
            const res = await fetch(`/conversation/${this.activeUserId}`);
            const data = await res.json();
            console.log("📋 Loaded messages for conversation:", data);
            if (data.conversation_id === conversationId) {
                this.messagesContainer.innerHTML = "";
                data.messages.forEach(msg => {
                    if (msg) {
                        this.addMessage(msg.sender_username, msg.content, msg.sender_id === this.userId, msg.created_at, msg.id);
                    }
                });
                this.scrollToBottom();
            }
        } catch (err) {
            console.error("❌ Error loading messages:", err);
        }
    }

    showNewMessageNotification(senderUsername, conversationId) {
        const notification = document.createElement('div');
        notification.className = 'notification';
        notification.innerHTML = `New message from ${senderUsername}! <a href="#" onclick="chatApp.loadMessagesForConversation(${conversationId})">View</a>`;
        document.body.appendChild(notification);
        setTimeout(() => notification.remove(), 5000);
    }

    sendMessage() {
        const message = this.messageInput.value.trim();
        if (!message || !this.activeUserId) return;

        const timestamp = new Date().toISOString();
        this.addMessage(this.username, message, true, timestamp);

        this.socket.emit("send_message", {
            sender_id: this.userId,
            username: this.username,
            recipient_id: this.activeUserId,
            content: message,
            timestamp: timestamp,
            room: this.activeRoom
        });

        this.messageInput.value = "";
    }

    addMessage(username, text, isOwn = false, timestamp = new Date().toISOString(), messageId = null) {
        if (!this.messagesContainer) return;

        const messageRow = document.createElement('div');
        messageRow.className = `message-row ${isOwn ? 'sent' : 'received'}`;
        messageRow.setAttribute('data-message-id', messageId || Date.now());  // Sử dụng messageId từ server nếu có

        const currentTime = new Date(timestamp).toLocaleTimeString('vi-VN', {
            hour: '2-digit',
            minute: '2-digit'
        });

        messageRow.innerHTML = `
            <div class="avatar">${username.charAt(0).toUpperCase()}</div>
            <div class="message-bubble">${this.escapeHtml(text)}
                <div class="message-timestamp">${currentTime}</div>
                ${isOwn ? '<button class="delete-button">Xóa</button>' : ''}
            </div>
        `;

        if (isOwn) {
            const deleteButton = messageRow.querySelector('.delete-button');
            deleteButton.style.display = 'none'; // Ẩn nút mặc định
            messageRow.addEventListener('mouseenter', () => {
                deleteButton.style.display = 'inline-block';
            });
            messageRow.addEventListener('mouseleave', () => {
                deleteButton.style.display = 'none';
            });
            deleteButton.addEventListener('click', () => this.deleteMessage(messageRow));
        }

        this.messagesContainer.appendChild(messageRow);
        this.scrollToBottom();
    }

    deleteMessage(messageElement) {
        const messageId = messageElement.getAttribute('data-message-id');
        this.socket.emit('delete_message', { message_id: messageId });
    }

    removeMessage(messageId) {
        const messageElement = this.messagesContainer.querySelector(`[data-message-id="${messageId}"]`);
        if (messageElement) {
            messageElement.remove();
        }
    }

    scrollToBottom() {
        if (this.messagesContainer) {
            this.messagesContainer.scrollTop = this.messagesContainer.scrollHeight;
        }
    }

    escapeHtml(text) {
        const div = document.createElement("div");
        div.textContent = text;
        return div.innerHTML;
    }

    filterUsers(searchTerm) {
        const userItems = document.querySelectorAll('.user-item');
        userItems.forEach(item => {
            const username = item.querySelector('.user-name').textContent.toLowerCase();
            if (username.includes(searchTerm)) {
                item.style.display = 'flex';
            } else {
                item.style.display = 'none';
            }
        });
    }
}

// Khởi chạy app
document.addEventListener('DOMContentLoaded', () => {
    new ChatApp();
});