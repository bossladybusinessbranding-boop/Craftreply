(function() {
    const WIDGET_ID = 'craftreply-chat-widget';
    if (document.getElementById(WIDGET_ID)) return;

    // Configuration
    const config = window.CraftReplyConfig || {
        shopId: 'craftreply-demo',
        apiUrl: 'http://localhost:8000/chat',
        mock: true,
        primaryColor: '#7c3aed', // Purple
        accentColor: '#db2777', // Pink
        secondaryColor: '#0d9488', // Teal
        title: 'CraftReply Assistant',
        welcomeMessage: 'Hi there! I am CraftReply — the AI Receptionist for Crafters. 🧶 I can handle your DMs, answer customer questions, and even close sales. How can I help you today?'
    };

    // Style
    const style = `
        @import url('https://fonts.googleapis.com/css2?family=Pacifico&family=Inter:wght@400;500;600&display=swap');

        :host {
            --primary-color: ${config.primaryColor};
            --accent-color: ${config.accentColor};
            --secondary-color: ${config.secondaryColor};
            --font-family: 'Inter', sans-serif;
            --header-font: 'Pacifico', cursive;
            position: fixed;
            bottom: 20px;
            right: 20px;
            z-index: 9999;
            font-family: var(--font-family);
        }

        .chat-bubble {
            width: 60px;
            height: 60px;
            border-radius: 50%;
            background: linear-gradient(135deg, var(--primary-color) 0%, var(--secondary-color) 100%);
            box-shadow: 0 4px 15px rgba(0,0,0,0.2);
            cursor: pointer;
            display: flex;
            align-items: center;
            justify-content: center;
            transition: all 0.3s cubic-bezier(0.175, 0.885, 0.32, 1.275);
        }

        .chat-bubble:hover {
            transform: scale(1.1) rotate(5deg);
        }

        .chat-bubble svg {
            width: 30px;
            height: 30px;
            fill: white;
        }

        .chat-window {
            position: absolute;
            bottom: 80px;
            right: 0;
            width: 380px;
            height: 600px;
            background: white;
            border-radius: 20px;
            box-shadow: 0 10px 40px rgba(0,0,0,0.15);
            display: none;
            flex-direction: column;
            overflow: hidden;
            transition: all 0.3s ease;
            transform-origin: bottom right;
            transform: scale(0.9);
            opacity: 0;
            border: 1px solid rgba(0,0,0,0.05);
        }

        .chat-window.open {
            display: flex;
            transform: scale(1);
            opacity: 1;
        }

        .chat-header {
            background: linear-gradient(135deg, var(--primary-color) 0%, var(--accent-color) 100%);
            padding: 25px 20px;
            color: white;
            display: flex;
            align-items: center;
            justify-content: space-between;
        }

        .chat-header h2 {
            margin: 0;
            font-size: 1.3rem;
            font-family: var(--header-font);
            font-weight: 400;
            text-shadow: 0 2px 4px rgba(0,0,0,0.1);
        }

        .close-btn {
            cursor: pointer;
            font-size: 24px;
            opacity: 0.8;
        }

        .close-btn:hover {
            opacity: 1;
        }

        .messages-container {
            flex: 1;
            padding: 20px;
            overflow-y: auto;
            display: flex;
            flex-direction: column;
            gap: 12px;
            background: #fdfcfe;
        }

        .message {
            max-width: 85%;
            padding: 12px 16px;
            border-radius: 18px;
            font-size: 0.95rem;
            line-height: 1.5;
            box-shadow: 0 2px 5px rgba(0,0,0,0.02);
        }

        .message.bot {
            align-self: flex-start;
            background: #ffffff;
            color: #374151;
            border-bottom-left-radius: 4px;
            border: 1px solid #f3f4f6;
        }

        .message.user {
            align-self: flex-end;
            background: var(--primary-color);
            color: white;
            border-bottom-right-radius: 4px;
        }

        .chat-input-area {
            padding: 20px;
            background: white;
            border-top: 1px solid #f3f4f6;
            display: flex;
            gap: 10px;
            align-items: center;
        }

        .chat-input {
            flex: 1;
            border: 1px solid #e5e7eb;
            border-radius: 25px;
            padding: 10px 18px;
            outline: none;
            font-size: 0.95rem;
        }

        .chat-input:focus {
            border-color: var(--primary-color);
        }

        .send-btn {
            background: var(--primary-color);
            border: none;
            border-radius: 50%;
            width: 40px;
            height: 40px;
            cursor: pointer;
            display: flex;
            align-items: center;
            justify-content: center;
            color: white;
        }

        .typing-indicator {
            font-size: 0.8rem;
            color: #9ca3af;
            margin-bottom: 8px;
            padding-left: 20px;
            display: none;
            font-style: italic;
        }

        .feature-tag {
            display: inline-block;
            margin: 4px;
            padding: 4px 10px;
            background: #f3f4f6;
            border-radius: 12px;
            font-size: 0.8rem;
            color: var(--secondary-color);
            font-weight: 600;
        }

        @media (max-width: 480px) {
            .chat-window {
                width: calc(100vw - 20px);
                height: calc(100vh - 100px);
            }
        }
    `;

    // Widget HTML
    const template = `
        <div class="chat-window" id="chatWindow">
            <div class="chat-header">
                <h2>CraftReply AI</h2>
                <div class="close-btn" id="closeBtn">&times;</div>
            </div>
            <div class="messages-container" id="messagesContainer">
                <!-- Messages will appear here -->
            </div>
            <div id="typingIndicator" class="typing-indicator">CraftReply is thinking...</div>
            <form class="chat-input-area" id="chatForm">
                <input type="text" class="chat-input" id="chatInput" placeholder="Ask about CraftReply features..." autocomplete="off">
                <button type="submit" class="send-btn">
                    <svg viewBox="0 0 24 24" width="20" height="20" fill="currentColor"><path d="M2.01 21L23 12 2.01 3 2 10l15 2-15 2z"></path></svg>
                </button>
            </form>
        </div>
        <div class="chat-bubble" id="chatBubble">
            <svg viewBox="0 0 24 24"><path d="M20 2H4c-1.1 0-2 .9-2 2v18l4-4h14c1.1 0 2-.9 2-2V4c0-1.1-.9-2-2-2z"></path></svg>
        </div>
    `;

    class CraftReplyWidget extends HTMLElement {
        constructor() {
            super();
            this.attachShadow({ mode: 'open' });
            this.isOpen = false;
            this.messages = JSON.parse(sessionStorage.getItem('craftreply_demo_messages')) || [
                { role: 'bot', text: config.welcomeMessage }
            ];
        }

        connectedCallback() {
            this.render();
            this.initEventListeners();
            this.renderMessages();
        }

        render() {
            this.shadowRoot.innerHTML = `
                <style>${style}</style>
                ${template}
            `;
        }

        initEventListeners() {
            const bubble = this.shadowRoot.getElementById('chatBubble');
            const closeBtn = this.shadowRoot.getElementById('closeBtn');
            const form = this.shadowRoot.getElementById('chatForm');
            const input = this.shadowRoot.getElementById('chatInput');

            bubble.onclick = () => this.toggleChat();
            closeBtn.onclick = () => this.toggleChat();
            
            form.onsubmit = (e) => {
                e.preventDefault();
                const text = input.value.trim();
                if (text) {
                    this.handleUserInput(text);
                    input.value = '';
                }
            };
        }

        toggleChat() {
            this.isOpen = !this.isOpen;
            const window = this.shadowRoot.getElementById('chatWindow');
            if (this.isOpen) {
                window.classList.add('open');
                this.shadowRoot.getElementById('chatInput').focus();
            } else {
                window.classList.remove('open');
            }
        }

        renderMessages() {
            const container = this.shadowRoot.getElementById('messagesContainer');
            container.innerHTML = this.messages.map(msg => `
                <div class="message ${msg.role}">
                    ${msg.text}
                </div>
            `).join('');
            container.scrollTop = container.scrollHeight;
        }

        async handleUserInput(text) {
            this.messages.push({ role: 'user', text });
            this.renderMessages();
            this.saveState();

            this.showTyping(true);

            if (config.mock) {
                setTimeout(() => {
                    this.handleMockResponse(text);
                    this.showTyping(false);
                }, 1000);
            } else {
                // Future API integration
                this.showTyping(false);
            }
        }

        handleMockResponse(text) {
            let response = "I'm CraftReply, your AI receptionist! I can handle DMs on Instagram and Etsy, answer questions about your products, and send payment links to close sales automagically.";
            
            const input = text.toLowerCase();
            if (input.includes('how') || input.includes('work')) {
                response = "It's simple! You connect your Instagram or Etsy shop, and I start watching your DMs. When a customer asks a question, I use AI to give them a friendly, accurate answer based on your shop's policies.";
            } else if (input.includes('price') || input.includes('cost')) {
                response = "CraftReply has tiered pricing to fit your business, starting at $29/mo for our Starter plan. It pays for itself by saving you hours of typing and capturing sales you might have missed!";
            } else if (input.includes('stripe') || input.includes('pay') || input.includes('payment')) {
                response = "Yes! I integrate with Stripe to generate secure payment links directly in the chat. Your customers can pay instantly without you lifting a finger.";
            } else if (input.includes('human') || input.includes('escalate')) {
                response = "If I ever get stumped or a customer asks for a real person, I'll instantly notify you so you can jump in and take over the conversation.";
            } else if (input.includes('custom')) {
                response = "Custom orders are my specialty! I can ask customers for the details you need and then provide them with a quote or a link to pay.";
            }

            this.messages.push({ role: 'bot', text: response });
            this.renderMessages();
            this.saveState();
        }

        showTyping(show) {
            this.shadowRoot.getElementById('typingIndicator').style.display = show ? 'block' : 'none';
            const container = this.shadowRoot.getElementById('messagesContainer');
            container.scrollTop = container.scrollHeight;
        }

        saveState() {
            sessionStorage.setItem('craftreply_demo_messages', JSON.stringify(this.messages));
        }
    }

    customElements.define('craftreply-widget', CraftReplyWidget);
    const widget = document.createElement('craftreply-widget');
    document.body.appendChild(widget);
})();
