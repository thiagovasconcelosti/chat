const API_BASE = "http://localhost:8000";

const dom = {};
let currentGuild = null;
let currentChannel = null;
let currentUser = null;
let guilds = [];
let messages = new Map(); // channelId -> messages[]
let wsManager = null; // WebSocketManager instance
let ionClient = null; // IonClient instance for WebRTC
let isIonInitialized = false;

// Tornar disponível globalmente
window.API_BASE = API_BASE;
window.currentChannel = null;
window.currentUser = null;

function cacheDom() {
    dom.app = document.getElementById("app");
    dom.servers = document.getElementById("servers");
    dom.channels = document.getElementById("channels");
    dom.chatPanel = document.getElementById("chat-panel");
    dom.mediaControls = document.getElementById("media-controls");
    dom.statusBanner = document.getElementById("status-banner");
    dom.loginModal = document.getElementById("login-modal");
    dom.loginForm = document.getElementById("login-form");
    dom.loginEmail = document.getElementById("login-email");
    dom.loginPassword = document.getElementById("login-password");
    dom.loginSubmit = document.getElementById("login-submit");
    dom.loginError = document.getElementById("login-error");
}

function bridgeAvailable() {
    return typeof window.pywebview !== "undefined" && window.pywebview?.api;
}

function registerGlobalErrorHandlers() {
    const report = (message, type = "error") => {
        showBanner(message, type, 5000);
    };

    window.addEventListener("error", (event) => {
        console.error("Uncaught error:", event.error || event.message);
        report(event.message || "Erro inesperado no frontend");
    });

    window.addEventListener("unhandledrejection", (event) => {
        console.error("Unhandled rejection:", event.reason);
        const message = event.reason?.message || event.reason || "Falha em operação assíncrona";
        report(message);
    });
}

function showBanner(message, type = "success", timeout = 3000) {
    dom.statusBanner.textContent = message;
    dom.statusBanner.classList.remove("hidden", "error");
    if (type === "error") {
        dom.statusBanner.classList.add("error");
    }
    if (timeout) {
        setTimeout(() => {
            dom.statusBanner.classList.add("hidden");
        }, timeout);
    }
}

function showLogin(message = "Faça login para continuar.") {
    dom.loginError.textContent = message;
    dom.loginError.classList.remove("hidden");
    dom.loginModal.classList.remove("hidden");
    dom.loginEmail.focus();
}

function hideLogin() {
    console.log("Hiding login modal");
    dom.loginModal.classList.add("hidden");
    dom.loginError.classList.add("hidden");
    dom.loginError.textContent = "";
    dom.loginEmail.value = "";
    dom.loginPassword.value = "";
}

async function loginViaBridge(email, password) {
    try {
        const data = await window.pywebview.api.login(email, password);
        window.localStorage.setItem("access_token", data.access_token);
        window.localStorage.setItem("refresh_token", data.refresh_token);
        return data;
    } catch (error) {
        throw new Error(error.message || "Falha no login");
    }
}

async function loginViaHttp(email, password) {
    const response = await fetch(`${API_BASE}/auth/login`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ email, password }),
    });
    if (!response.ok) {
        const detail = await response.json().catch(() => ({}));
        throw new Error(detail.detail || "Credenciais inválidas");
    }
    const data = await response.json();
    window.localStorage.setItem("access_token", data.access_token);
    window.localStorage.setItem("refresh_token", data.refresh_token);
    
    // Armazenar informações do usuário globalmente
    if (data.user) {
        window.currentUser = data.user;
    }
    
    return data;
}

async function handleLogin(event) {
    event.preventDefault();
    dom.loginSubmit.disabled = true;
    dom.loginError.classList.add("hidden");
    try {
        const email = dom.loginEmail.value.trim();
        const password = dom.loginPassword.value.trim();
        console.log("Attempting login for:", email);
        if (!email || !password) {
            throw new Error("Informe email e senha.");
        }
        if (bridgeAvailable()) {
            console.log("Using PyWebview bridge for login");
            await loginViaBridge(email, password);
        } else {
            console.log("Using HTTP for login");
            const loginData = await loginViaHttp(email, password);
            
            // Se o login retornou dados do usuário, armazenar
            if (loginData.user) {
                window.currentUser = loginData.user;
                currentUser = loginData.user;
            } else {
                // Fallback: buscar dados do usuário
                await fetchCurrentUser();
            }
        }
        console.log("Login successful, current user:", window.currentUser);
        hideLogin();
        
        // Inicializar criptografia Ed25519
        await initializeCrypto();
        
        console.log("Loading guilds...");
        await loadGuilds();
        showBanner("Login realizado com sucesso");
    } catch (error) {
        console.error("Login failed:", error);
        dom.loginError.textContent = error.message || "Falha no login";
        dom.loginError.classList.remove("hidden");
    } finally {
        dom.loginSubmit.disabled = false;
    }
}

/**
 * Buscar dados do usuário logado
 */
async function fetchCurrentUser() {
    try {
        const token = window.localStorage.getItem("access_token");
        if (!token) return;
        
        const response = await fetch(`${API_BASE}/auth/me`, {
            headers: { Authorization: `Bearer ${token}` }
        });
        
        if (response.ok) {
            const user = await response.json();
            window.currentUser = user;
            currentUser = user;
            console.log("Current user fetched:", user);
        }
    } catch (error) {
        console.error("Failed to fetch current user:", error);
    }
}

async function fetchGuilds() {
    console.log("fetchGuilds called, bridge available:", bridgeAvailable());
    if (bridgeAvailable()) {
        console.log("Using PyWebview bridge to fetch guilds");
        const guilds = await window.pywebview.api.fetch_guilds();
        console.log("Guilds from bridge:", guilds);
        return guilds;
    }
    const token = window.localStorage.getItem("access_token");
    console.log("Token from localStorage:", token ? `${token.substring(0, 20)}...` : "null");
    if (!token) {
        throw new Error("missing_token");
    }
    console.log("Fetching guilds via HTTP...");
    const response = await fetch(`${API_BASE}/guilds/`, {
        headers: { Authorization: `Bearer ${token}` },
    });
    console.log("HTTP response status:", response.status);
    if (response.status === 401) {
        throw new Error("unauthorized");
    }
    if (!response.ok) {
        const errorText = await response.text();
        console.error("Error response:", errorText);
        throw new Error("Falha ao carregar servidores");
    }
    const data = await response.json();
    console.log("Guilds from HTTP:", data);
    return data;
}

function renderServers(guildsList) {
    console.log("Rendering servers, received:", guildsList);
    guilds = guildsList || [];
    if (!guilds || guilds.length === 0) {
        dom.servers.innerHTML = '<div class="placeholder-message">Nenhum servidor disponível.</div>';
        return;
    }
    
    // Gerar iniciais para cada servidor (até 2 letras)
    dom.servers.innerHTML = guilds
        .map((guild) => {
            const initials = guild.name.split(' ')
                .map(word => word[0])
                .join('')
                .toUpperCase()
                .slice(0, 2);
            
            return `<div class="server" data-guild-id="${guild.id}" data-tooltip="${guild.name}">${initials}</div>`;
        })
        .join("");
    
    // Adicionar event listeners aos servidores
    document.querySelectorAll(".server").forEach(serverEl => {
        serverEl.addEventListener("click", () => {
            const guildId = parseInt(serverEl.dataset.guildId);
            selectGuild(guildId);
        });
    });
    
    console.log("Servers rendered successfully");
    
    // Selecionar automaticamente o primeiro servidor
    if (guilds.length > 0) {
        selectGuild(guilds[0].id);
    }
}

function selectGuild(guildId) {
    console.log("Selecting guild:", guildId);
    currentGuild = guilds.find(g => g.id === guildId);
    if (!currentGuild) {
        console.error("Guild not found:", guildId);
        return;
    }
    
    // Destacar servidor selecionado
    document.querySelectorAll(".server").forEach(el => {
        el.classList.remove("selected");
        if (parseInt(el.dataset.guildId) === guildId) {
            el.classList.add("selected");
        }
    });
    
    renderChannels(currentGuild.channels || []);
}

function renderChannels(channels) {
    console.log("Rendering channels:", channels);
    if (!channels || channels.length === 0) {
        dom.channels.innerHTML = '<div class="placeholder-message">Nenhum canal disponível.</div>';
        return;
    }
    
    let html = `<div class="guild-header" title="${currentGuild.name}">${currentGuild.name}</div>`;
    
    const textChannels = channels.filter(ch => ch.type === "text");
    const voiceChannels = channels.filter(ch => ch.type === "voice");
    
    if (textChannels.length > 0) {
        html += '<div class="channel-category">Salas</div>';
        textChannels.forEach(channel => {
            html += `<div class="channel" data-channel-id="${channel.id}" data-channel-type="text">
                <span class="channel-icon">#</span>
                <span class="channel-name">${channel.name}</span>
            </div>`;
        });
    }
    
    if (voiceChannels.length > 0) {
        html += '<div class="channel-category">Canais</div>';
        voiceChannels.forEach(channel => {
            html += `<div class="channel" data-channel-id="${channel.id}" data-channel-type="voice">
                <span class="channel-icon">🔊</span>
                <span class="channel-name">${channel.name}</span>
            </div>`;
        });
    }
    
    dom.channels.innerHTML = html;
    
    // Adicionar event listeners aos canais
    document.querySelectorAll(".channel").forEach(channelEl => {
        channelEl.addEventListener("click", () => {
            const channelId = parseInt(channelEl.dataset.channelId);
            const channelType = channelEl.dataset.channelType;
            selectChannel(channelId, channelType);
        });
    });
    
    console.log("Channels rendered successfully");
}

async function loadGuilds() {
    console.log("loadGuilds called");
    try {
        const guilds = await fetchGuilds();
        console.log("Guilds fetched successfully:", guilds);
        renderServers(guilds);
        hideLogin();
    } catch (error) {
        console.error("Failed to load guilds:", error);
        if (error.message === "missing_token" || error.message === "unauthorized") {
            showLogin("Sessão expirada, faça login novamente.");
            window.localStorage.removeItem("access_token");
            window.localStorage.removeItem("refresh_token");
        } else {
            console.error(error);
            showBanner("Não foi possível carregar os servidores", "error");
        }
        renderServers([]);
    }
}

/**
 * Inicializar serviço de criptografia Ed25519
 */
async function initializeCrypto() {
    if (!window.cryptoService) {
        console.warn("CryptoService not available");
        return;
    }
    
    try {
        const token = window.localStorage.getItem("access_token");
        await cryptoService.initialize(API_BASE, token);
        console.log("✅ Crypto service initialized");
    } catch (error) {
        console.error("❌ Failed to initialize crypto:", error);
        showBanner("Erro ao inicializar criptografia", "error");
    }
}

/**
 * Obter informações de mensagens offline
 */
async function checkOfflineMessages() {
    try {
        const token = window.localStorage.getItem("access_token");
        const response = await fetch(`${API_BASE}/messages/offline/count`, {
            headers: { Authorization: `Bearer ${token}` }
        });
        
        if (response.ok) {
            const data = await response.json();
            if (data.count > 0) {
                showBanner(`Você tem ${data.count} mensagem(ns) não lida(s)`, "success", 5000);
            }
        }
    } catch (error) {
        console.error("Failed to check offline messages:", error);
    }
}

function bootstrap() {
    cacheDom();
    registerGlobalErrorHandlers();
    
    // Inicializar managers
    if (window.notificationManager) {
        window.notificationManager.initialize();
    }
    
    if (window.messageActionsManager) {
        window.messageActionsManager.attachActionListeners();
    }
    
    dom.loginForm.addEventListener("submit", handleLogin);
    
    const token = window.localStorage.getItem("access_token");
    if (token) {
        // Buscar dados do usuário primeiro
        fetchCurrentUser().then(() => {
            // Inicializar crypto se já tiver token
            return initializeCrypto();
        }).then(() => {
            return loadGuilds();
        }).catch(error => {
            console.error("Failed during bootstrap:", error);
            loadGuilds(); // Continuar mesmo se algo falhar
        });
    } else {
        showLogin("Faça login para continuar.");
    }
}

/**
 * Cleanup ao trocar de canal
 */
function cleanupConnections() {
    // Desconectar Ion SFU
    if (ionClient) {
        ionClient.disconnect();
        ionClient = null;
        isIonInitialized = false;
    }
    
    // Desconectar WebSocket
    if (wsManager) {
        wsManager.close();
        wsManager = null;
    }
}

async function selectChannel(channelId, channelType) {
    console.log(`Selecting channel ${channelId} (${channelType})`);
    
    // Cleanup conexões anteriores
    cleanupConnections();
    
    // Destacar canal selecionado
    document.querySelectorAll(".channel").forEach(el => {
        el.classList.remove("selected");
        if (parseInt(el.dataset.channelId) === channelId) {
            el.classList.add("selected");
        }
    });
    
    currentChannel = currentGuild.channels.find(ch => ch.id === channelId);
    
    if (channelType === "text") {
        await loadTextChannel(channelId);
    } else if (channelType === "voice") {
        loadVoiceChannel(channelId);
    }
}

async function loadTextChannel(channelId) {
    console.log("Loading text channel:", channelId);
    
    // Renderizar interface de chat
    renderChatInterface();
    
    // Carregar mensagens do histórico
    try {
        const channelMessages = await fetchChannelMessages(channelId);
        messages.set(channelId, channelMessages);
        renderMessages(channelMessages);
        
        // Conectar WebSocket para eventos (presence, typing)
        connectWebSocket(channelId);
        
        // Conectar ao Ion SFU via WebRTC Data Channel para mensagens
        await connectIonSFU(channelId);
        
        // Verificar mensagens offline
        await checkOfflineMessages();
        
    } catch (error) {
        console.error("Failed to load channel:", error);
        showBanner("Erro ao carregar canal", "error");
    }
}

/**
 * Conectar ao Ion SFU via WebRTC Data Channel
 */
async function connectIonSFU(channelId) {
    if (!window.IonClient) {
        console.warn("IonClient not available - messages will use HTTP fallback");
        return;
    }
    
    if (!window.cryptoService || !cryptoService.isInitialized()) {
        console.warn("CryptoService not initialized - cannot connect to Ion SFU");
        showBanner("Criptografia não inicializada", "error");
        return;
    }
    
    try {
        const token = window.localStorage.getItem("access_token");
        
        // Desconectar cliente anterior se existir
        if (ionClient) {
            ionClient.disconnect();
        }
        
        // Criar novo cliente Ion SFU
        ionClient = new IonClient(API_BASE, token);
        
        // Registrar handler de mensagens recebidas
        ionClient.onMessage((data) => {
            handleIonMessage(data);
        });
        
        // Registrar handler de estado de conexão
        ionClient.onStateChange((state) => {
            handleIonStateChange(state);
        });
        
        // Conectar ao canal de texto via Data Channel
        console.log("🔌 Connecting to Ion SFU...");
        await ionClient.joinTextChannel(channelId);
        
        isIonInitialized = true;
        console.log("✅ Connected to Ion SFU successfully");
        
    } catch (error) {
        console.error("❌ Failed to connect to Ion SFU:", error);
        showBanner("Não foi possível conectar ao chat em tempo real via WebRTC", "error");
        isIonInitialized = false;
    }
}

/**
 * Handler para mensagens recebidas via Ion SFU Data Channel
 */
function handleIonMessage(data) {
    console.log("📥 Message received from Ion SFU:", data);
    
    if (!data.message) return;
    
    const message = data.message;
    const channelMessages = messages.get(currentChannel.id) || [];
    
    // Evitar duplicatas
    if (!channelMessages.find(m => m.id === message.id)) {
        channelMessages.push(message);
        messages.set(currentChannel.id, channelMessages);
        
        // Adicionar mensagem ao DOM
        const messagesContainer = document.getElementById("chat-messages");
        if (messagesContainer) {
            const noMessages = messagesContainer.querySelector(".no-messages");
            if (noMessages) {
                messagesContainer.innerHTML = "";
            }
            
            messagesContainer.insertAdjacentHTML("beforeend", createMessageHTML(message));
            messagesContainer.scrollTop = messagesContainer.scrollHeight;
        }
        
        // Notificação se necessário
        if (window.notificationManager && currentChannel) {
            const hasMention = currentUser && 
                message.content?.includes(`@${currentUser.username}`);
            
            if (hasMention) {
                window.notificationManager.notifyMention(message, currentChannel);
            } else {
                window.notificationManager.notifyNewMessage(message, currentChannel);
            }
        }
    }
}

/**
 * Handler para mudanças de estado da conexão Ion SFU
 */
function handleIonStateChange(state) {
    console.log("Ion SFU state:", state);
    
    const statusEl = document.getElementById("connection-status");
    if (!statusEl) return;
    
    switch (state) {
        case "connected":
            statusEl.textContent = "Conectado (WebRTC)";
            statusEl.className = "connection-status status-connected";
            break;
        case "data-channel-open":
            statusEl.textContent = "Chat em tempo real ativo";
            statusEl.className = "connection-status status-connected";
            break;
        case "data-channel-closed":
            statusEl.textContent = "Chat desconectado";
            statusEl.className = "connection-status status-disconnected";
            break;
        case "failed":
            statusEl.textContent = "Falha na conexão";
            statusEl.className = "connection-status status-error";
            break;
        default:
            statusEl.textContent = "Conectando...";
            statusEl.className = "connection-status status-connecting";
    }
}

function loadVoiceChannel(channelId) {
    console.log("Loading voice channel:", channelId);
    
    dom.chatPanel.innerHTML = `
        <div class="voice-channel-interface">
            <div class="voice-header">
                <h2>🔊 ${currentChannel.name}</h2>
                <p>Canal de voz</p>
            </div>
            <div class="voice-controls">
                <button class="voice-btn" id="join-voice">Participar da Chamada</button>
            </div>
            <div class="voice-participants">
                <h3>Ninguém conectado ainda</h3>
            </div>
        </div>
    `;
    
    document.getElementById("join-voice")?.addEventListener("click", () => {
        showBanner("Funcionalidade de voz em desenvolvimento", "error", 3000);
    });
}

function renderChatInterface() {
    const channelIcon = currentChannel.type === 'voice' ? '🔊' : '#';
    
    dom.chatPanel.innerHTML = `
        <div class="chat-header">
            <div class="chat-header-info">
                <span class="chat-header-icon">${channelIcon}</span>
                <span class="chat-header-name">${currentChannel.name}</span>
            </div>
        </div>
        <div class="chat-messages" id="chat-messages">
            <div class="loading-messages">
                <div class="loading-spinner"></div>
                <p>Carregando mensagens...</p>
            </div>
        </div>
        <div id="typing-indicator" class="typing-indicator"></div>
        <div class="chat-input-wrapper">
            <div class="chat-formatting-toolbar">
                <button class="format-btn" data-format="bold" title="Negrito (Ctrl+B)"><strong>B</strong></button>
                <button class="format-btn" data-format="italic" title="Itálico (Ctrl+I)"><em>I</em></button>
                <button class="format-btn" data-format="underline" title="Sublinhado (Ctrl+U)"><u>U</u></button>
                <button class="format-btn" data-format="strike" title="Riscado"><s>S</s></button>
                <span class="toolbar-separator"></span>
                <button class="format-btn" data-format="link" title="Inserir link">🔗</button>
                <button class="format-btn" data-format="code" title="Código inline">&lt;/&gt;</button>
                <button class="format-btn" data-format="codeblock" title="Bloco de código">{ }</button>
                <span class="toolbar-separator"></span>
                <button class="format-btn" data-format="ul" title="Lista">• • •</button>
                <button class="format-btn" data-format="ol" title="Lista numerada">1. 2. 3.</button>
                <button class="format-btn" data-format="quote" title="Citação">❝ ❞</button>
            </div>
            <form id="chat-form" class="chat-form">
                <div class="chat-input-container">
                    <textarea 
                        id="chat-input" 
                        class="chat-input" 
                        placeholder="Enviar mensagem para #${currentChannel.name}"
                        maxlength="2000"
                        autocomplete="off"
                        rows="1"
                    ></textarea>
                    <button type="submit" class="input-send-btn" title="Enviar">
                        <svg width="18" height="18" viewBox="0 0 20 20" fill="currentColor">
                            <path d="M1.5 2L18.5 10L1.5 18L1.5 11.5L13 10L1.5 8.5L1.5 2Z"/>
                        </svg>
                    </button>
                </div>
            </form>
        </div>
    `;
    
    // Event listener para enviar mensagens
    document.getElementById("chat-form")?.addEventListener("submit", handleSendMessage);
    
    // Auto-resize textarea
    const chatInput = document.getElementById("chat-input");
    if (chatInput) {
        chatInput.addEventListener("input", (e) => {
            e.target.style.height = 'auto';
            e.target.style.height = Math.min(e.target.scrollHeight, 200) + 'px';
            
            // Typing indicator
            if (window.typingIndicatorManager && wsManager) {
                window.typingIndicatorManager.startTyping(currentChannel.id, wsManager.ws);
            }
        });
        
        // Enter para enviar, Shift+Enter para nova linha
        chatInput.addEventListener("keydown", (e) => {
            if (e.key === 'Enter' && !e.shiftKey) {
                e.preventDefault();
                document.getElementById("chat-form").dispatchEvent(new Event('submit'));
            }
        });
    }
    
    // Event listeners para toolbar de formatação
    document.querySelectorAll('.format-btn').forEach(btn => {
        btn.addEventListener('click', (e) => {
            e.preventDefault();
            const format = btn.dataset.format;
            applyFormatting(format, chatInput);
        });
    });
    
    // Inicializar busca
    if (window.searchManager) {
        window.searchManager.initialize();
    }
}

async function fetchChannelMessages(channelId) {
    console.log("Fetching messages for channel:", channelId);
    const token = window.localStorage.getItem("access_token");
    
    const response = await fetch(`${API_BASE}/channels/${channelId}/messages`, {
        headers: { Authorization: `Bearer ${token}` }
    });
    
    if (!response.ok) {
        throw new Error("Failed to fetch messages");
    }
    
    const data = await response.json();
    console.log("Messages fetched:", data);
    return data;
}

function renderMessages(channelMessages) {
    const messagesContainer = document.getElementById("chat-messages");
    if (!messagesContainer) return;
    
    if (!channelMessages || channelMessages.length === 0) {
        messagesContainer.innerHTML = `
            <div class="no-messages">
                <p>Nenhuma mensagem ainda.</p>
                <p>Seja o primeiro a enviar uma mensagem em #${currentChannel.name}!</p>
            </div>
        `;
        return;
    }
    
    // Agrupar mensagens por data e autor
    let html = '';
    let lastDate = null;
    let lastAuthorId = null;
    let lastMessageTime = null;
    
    channelMessages.forEach((msg, index) => {
        const msgDate = new Date(msg.created_at);
        const dateKey = msgDate.toLocaleDateString('pt-BR', { 
            weekday: 'long', 
            day: 'numeric', 
            month: 'long' 
        });
        
        // Adicionar separador de data
        if (dateKey !== lastDate) {
            html += `<div class="date-separator">
                <span class="date-separator-line"></span>
                <span class="date-separator-text">${dateKey.charAt(0).toUpperCase() + dateKey.slice(1)}</span>
                <span class="date-separator-line"></span>
            </div>`;
            lastDate = dateKey;
            lastAuthorId = null; // Reset agrupamento ao mudar de data
        }
        
        // Verificar se deve agrupar (mesmo autor, menos de 5 min de diferença)
        const shouldGroup = lastAuthorId === msg.author?.id && 
                          lastMessageTime && 
                          (msgDate - lastMessageTime) < 300000; // 5 minutos
        
        html += createMessageHTML(msg, shouldGroup);
        
        lastAuthorId = msg.author?.id;
        lastMessageTime = msgDate;
    });
    
    messagesContainer.innerHTML = html;
    
    // Scroll to bottom
    messagesContainer.scrollTop = messagesContainer.scrollHeight;
}

function createMessageHTML(message, isGrouped = false) {
    const timestamp = new Date(message.created_at).toLocaleTimeString('pt-BR', {
        hour: '2-digit',
        minute: '2-digit'
    });
    
    // Parse markdown se disponível
    const contentHTML = window.markdownParser 
        ? window.markdownParser.parse(message.content)
        : escapeHtml(message.content);
    
    const userId = message.author?.id || 0;
    const username = message.author?.username || 'Unknown';
    const userRole = message.author?.role || 'member';
    const isBot = message.author?.is_bot || false;
    
    // Gerar iniciais do avatar
    const initials = username.split(' ').map(n => n[0]).join('').toUpperCase().slice(0, 2);
    
    // Indicador de presença se disponível
    const presenceIndicator = window.presenceManager
        ? window.presenceManager.createPresenceIndicator(userId, 'sm')
        : '';
    
    // Badges baseados em roles e verificação
    let badges = '';
    if (message.signature_verified) {
        badges += '<span class="verified-badge" title="Mensagem verificada">✓ VERIFIED</span>';
    }
    if (isBot) {
        badges += '<span class="bot-badge" title="Bot">BOT</span>';
    }
    if (userRole === 'admin') {
        badges += '<span class="admin-badge" title="Administrador">ADMIN</span>';
    }
    
    // Renderizar mensagem respondida se existir
    let repliedMessageHTML = '';
    if (message.replied_message) {
        const repliedAuthor = message.replied_message.author?.username || 'Unknown';
        const repliedContent = message.replied_message.content.length > 50 
            ? message.replied_message.content.substring(0, 50) + '...'
            : message.replied_message.content;
        repliedMessageHTML = `
            <div class="message-reply" data-reply-id="${message.replied_message.id}" onclick="scrollToMessage(${message.replied_message.id})">
                <div class="message-reply-indicator"></div>
                <div class="message-reply-content">
                    <span class="message-reply-author">${escapeHtml(repliedAuthor)}</span>
                    <span class="message-reply-text">${escapeHtml(repliedContent)}</span>
                </div>
            </div>
        `;
    }
    
    // Reações mockadas (exemplo)
    const reactionsHTML = message.reactions ? `
        <div class="message-reactions">
            ${Object.entries(message.reactions).map(([emoji, count]) => `
                <div class="reaction" data-emoji="${emoji}">
                    <span class="reaction-emoji">${emoji}</span>
                    <span class="reaction-count">${count}</span>
                </div>
            `).join('')}
        </div>
    ` : '';
    
    // Tag de editado se a mensagem foi editada
    const editedTag = message.edited_at 
        ? `<span class="edited-tag" title="Editado em ${new Date(message.edited_at).toLocaleString()}">(editada)</span>` 
        : '';
    
    // Mensagem agrupada (sem avatar e header)
    if (isGrouped) {
        return `
            <div class="message message-grouped" 
                 data-message-id="${message.id}" 
                 data-author-id="${userId}"
                 data-created-at="${message.created_at}">
                <div class="message-timestamp-hover">${timestamp} ${editedTag}</div>
                <div class="message-content-grouped">
                    ${repliedMessageHTML}
                    <div class="message-text">${contentHTML}</div>
                    ${reactionsHTML}
                </div>
            </div>
        `;
    }
    
    // Mensagem completa (com avatar e header)
    return `
        <div class="message" 
             data-message-id="${message.id}" 
             data-author-id="${userId}"
             data-created-at="${message.created_at}">
            <div class="message-avatar" data-role="${userRole}">
                ${initials}
                ${presenceIndicator}
            </div>
            <div class="message-content">
                <div class="message-header">
                    <span class="message-author">${escapeHtml(username)}</span>
                    ${badges}
                    <span class="message-timestamp">${timestamp} ${editedTag}</span>
                </div>
                ${repliedMessageHTML}
                <div class="message-text">${contentHTML}</div>
                ${reactionsHTML}
            </div>
        </div>
    `;
}

function escapeHtml(text) {
    const div = document.createElement('div');
    div.textContent = text;
    return div.innerHTML;
}

/**
 * Aplicar formatação ao texto selecionado
 */
function applyFormatting(format, textarea) {
    if (!textarea) return;
    
    const start = textarea.selectionStart;
    const end = textarea.selectionEnd;
    const selectedText = textarea.value.substring(start, end);
    const beforeText = textarea.value.substring(0, start);
    const afterText = textarea.value.substring(end);
    
    let formattedText = '';
    let cursorOffset = 0;
    
    switch(format) {
        case 'bold':
            formattedText = `**${selectedText}**`;
            cursorOffset = 2;
            break;
        case 'italic':
            formattedText = `*${selectedText}*`;
            cursorOffset = 1;
            break;
        case 'underline':
            formattedText = `__${selectedText}__`;
            cursorOffset = 2;
            break;
        case 'strike':
            formattedText = `~~${selectedText}~~`;
            cursorOffset = 2;
            break;
        case 'code':
            formattedText = `\`${selectedText}\``;
            cursorOffset = 1;
            break;
        case 'codeblock':
            formattedText = `\`\`\`\n${selectedText}\n\`\`\``;
            cursorOffset = 4;
            break;
        case 'ul':
            formattedText = `\n- ${selectedText}`;
            cursorOffset = 3;
            break;
        case 'ol':
            formattedText = `\n1. ${selectedText}`;
            cursorOffset = 4;
            break;
        case 'quote':
            formattedText = `\n> ${selectedText}`;
            cursorOffset = 3;
            break;
        case 'link':
            const url = prompt('Digite a URL:');
            if (url) {
                formattedText = `[${selectedText || 'link'}](${url})`;
                cursorOffset = 1;
            } else {
                return;
            }
            break;
        default:
            return;
    }
    
    textarea.value = beforeText + formattedText + afterText;
    
    // Reposicionar cursor
    const newPosition = start + (selectedText ? formattedText.length : cursorOffset);
    textarea.setSelectionRange(newPosition, newPosition);
    textarea.focus();
    
    // Trigger input event para auto-resize
    textarea.dispatchEvent(new Event('input'));
}

async function handleSendMessage(event) {
    event.preventDefault();
    
    const input = document.getElementById("chat-input");
    const content = input.value.trim();
    
    if (!content || !currentChannel) return;
    
    try {
        // Sanitizar conteúdo antes de enviar
        if (window.contentSanitizer) {
            const validation = window.contentSanitizer.validateTextInput(content);
            if (!validation.valid) {
                showBanner(validation.errors.join(', '), "error");
                return;
            }
        }
        
        input.disabled = true;
        
        // Se Ion SFU está conectado, usar Data Channel
        if (isIonInitialized && ionClient && window.cryptoService && cryptoService.isInitialized()) {
            await sendMessageViaIon(content);
        } else {
            // Fallback para HTTP
            console.warn("Ion SFU not available, using HTTP fallback");
            await sendMessageViaHttp(content);
        }
        
        // Limpar input
        input.value = "";
        
    } catch (error) {
        console.error("Failed to send message:", error);
        showBanner(error.message || "Erro ao enviar mensagem", "error");
    } finally {
        input.disabled = false;
        input.focus();
    }
}

/**
 * Enviar mensagem via Ion SFU Data Channel com assinatura Ed25519
 */
async function sendMessageViaIon(content) {
    const chatForm = document.getElementById("chat-form");
    const replyToId = chatForm?.dataset.replyTo ? parseInt(chatForm.dataset.replyTo) : null;
    
    const message = {
        content: content,
        channel_id: currentChannel.id,
        timestamp: Date.now()
    };
    
    if (replyToId) {
        message.reply_to_id = replyToId;
    }
    
    try {
        // Assinar mensagem com Ed25519
        const signature = cryptoService.signMessage(message);
        const publicKeyId = cryptoService.getPublicKeyId();
        
        if (!publicKeyId) {
            throw new Error("Public key not registered");
        }
        
        console.log("📤 Sending message via Ion SFU Data Channel");
        
        // Enviar via Data Channel
        ionClient.sendMessage(message, signature, publicKeyId);
        
        console.log("✅ Message sent via Ion SFU");
        
        // Limpar reply preview se existir
        if (replyToId) {
            const replyPreview = document.querySelector('.reply-preview');
            if (replyPreview) {
                replyPreview.remove();
            }
            delete chatForm.dataset.replyTo;
        }
        
        // Nota: A mensagem aparecerá quando o webhook do Ion processar
        // e retornar via broadcast. Não adicionamos localmente aqui.
        
    } catch (error) {
        console.error("Failed to send via Ion:", error);
        throw error;
    }
}

/**
 * Enviar mensagem via HTTP (fallback)
 */
async function sendMessageViaHttp(content) {
    const token = window.localStorage.getItem("access_token");
    const chatForm = document.getElementById("chat-form");
    const replyToId = chatForm?.dataset.replyTo ? parseInt(chatForm.dataset.replyTo) : null;
    
    const payload = { content };
    if (replyToId) {
        payload.reply_to_id = replyToId;
    }
    
    const response = await fetch(`${API_BASE}/channels/${currentChannel.id}/messages`, {
        method: "POST",
        headers: {
            "Content-Type": "application/json",
            "Authorization": `Bearer ${token}`
        },
        body: JSON.stringify(payload)
    });
    
    if (!response.ok) {
        const error = await response.json().catch(() => ({}));
        throw new Error(error.detail || "Failed to send message");
    }
    
    const newMessage = await response.json();
    console.log("Message sent via HTTP:", newMessage);
    
    // Limpar reply preview se existir
    if (replyToId) {
        const replyPreview = document.querySelector('.reply-preview');
        if (replyPreview) {
            replyPreview.remove();
        }
        delete chatForm.dataset.replyTo;
    }
    
    // Adicionar mensagem localmente
    const channelMessages = messages.get(currentChannel.id) || [];
    channelMessages.push(newMessage);
    messages.set(currentChannel.id, channelMessages);
    
    // Re-renderizar mensagens
    renderMessages(channelMessages);
}

function connectWebSocket(channelId) {
    // Desconectar WebSocket anterior se existir
    if (wsManager) {
        console.log("Closing previous WebSocket connection");
        wsManager.close();
        wsManager = null;
    }
    
    const token = window.localStorage.getItem("access_token");
    if (!token) {
        console.error("No token available for WebSocket");
        return;
    }
    
    const wsUrl = `ws://localhost:8000/ws/channels/${channelId}?token=${token}`;
    console.log("Connecting to WebSocket:", wsUrl);
    
    try {
        // Criar novo WebSocketManager
        wsManager = new WebSocketManager();
        
        // Registrar handlers
        wsManager.on('connected', () => {
            console.log("WebSocket connected");
            showBanner("Conectado ao chat em tempo real", "success", 2000);
        });
        
        wsManager.on('message', (data) => {
            handleWebSocketMessage(data);
        });
        
        wsManager.on('typing', (data) => {
            if (window.typingIndicatorManager) {
                window.typingIndicatorManager.handleTypingEvent(data);
            }
        });
        
        wsManager.on('presence_update', (data) => {
            if (window.presenceManager) {
                window.presenceManager.handleWebSocketPresence(data);
            }
        });
        
        wsManager.on('error', (error) => {
            console.error("WebSocket error:", error);
        });
        
        wsManager.on('disconnected', (event) => {
            console.log("WebSocket disconnected");
        });
        
        // Conectar
        wsManager.connect(wsUrl);
        
    } catch (error) {
        console.error("Failed to create WebSocket:", error);
        showBanner("Não foi possível conectar ao chat em tempo real", "error");
    }
}

function handleWebSocketMessage(data) {
    console.log("Handling WebSocket message:", data);
    
    if (data.type === "message" && data.message) {
        // Nova mensagem recebida
        const channelMessages = messages.get(currentChannel.id) || [];
        
        // Evitar duplicatas
        if (!channelMessages.find(m => m.id === data.message.id)) {
            channelMessages.push(data.message);
            messages.set(currentChannel.id, channelMessages);
            
            // Adicionar mensagem ao DOM
            const messagesContainer = document.getElementById("chat-messages");
            if (messagesContainer) {
                const noMessages = messagesContainer.querySelector(".no-messages");
                if (noMessages) {
                    messagesContainer.innerHTML = "";
                }
                
                messagesContainer.insertAdjacentHTML("beforeend", createMessageHTML(data.message));
                messagesContainer.scrollTop = messagesContainer.scrollHeight;
            }
            
            // Notificar se não é mensagem própria e janela não está focada
            if (window.notificationManager && currentChannel) {
                // Verificar se contém menção ao usuário
                const hasMention = currentUser && 
                    data.message.content?.includes(`@${currentUser.username}`);
                
                if (hasMention) {
                    window.notificationManager.notifyMention(data.message, currentChannel);
                } else {
                    window.notificationManager.notifyNewMessage(data.message, currentChannel);
                }
            }
        }
    } else if (data.type === "presence") {
        console.log("Presence update:", data);
        if (window.presenceManager) {
            window.presenceManager.handleWebSocketPresence(data);
        }
    } else if (data.type === "snapshot") {
        console.log("Channel snapshot:", data);
        // Snapshot inicial com histórico e presença
    } else if (data.type === "error") {
        console.error("WebSocket error message:", data.error);
        showBanner(data.error || "Erro no chat", "error");
    }
}

/**
 * Scroll suave até uma mensagem específica e destaca ela
 */
function scrollToMessage(messageId) {
    const messageElement = document.querySelector(`[data-message-id="${messageId}"]`);
    if (!messageElement) {
        console.warn(`Message ${messageId} not found in DOM`);
        return;
    }
    
    // Scroll suave
    messageElement.scrollIntoView({ behavior: 'smooth', block: 'center' });
    
    // Adiciona highlight temporário
    messageElement.classList.add('message-highlighted');
    setTimeout(() => {
        messageElement.classList.remove('message-highlighted');
    }, 2000);
}

document.addEventListener("DOMContentLoaded", bootstrap);
