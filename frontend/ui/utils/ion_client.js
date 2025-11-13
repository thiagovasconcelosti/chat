/**
 * Ion SFU WebRTC Client
 * 
 * Manages WebRTC connections to Ion SFU for real-time chat and media.
 * Uses Data Channels for text message delivery and MediaStreams for audio/video.
 */

class IonClient {
    constructor(apiUrl, token) {
        this.apiUrl = apiUrl;
        this.token = token;
        this.peerConnection = null;
        this.dataChannel = null;
        this.channelId = null;
        this.messageHandlers = [];
        this.stateHandlers = [];
        this.iceServers = [
            { urls: 'stun:stun.l.google.com:19302' },
            { urls: 'stun:stun1.l.google.com:19302' }
        ];
    }

    /**
     * Join a text channel via Data Channel
     * @param {number} channelId - Channel ID to join
     * @returns {Promise<void>}
     */
    async joinTextChannel(channelId) {
        this.channelId = channelId;
        
        try {
            // 1. Request WebRTC session from backend
            const response = await fetch(
                `${this.apiUrl}/media/channels/${channelId}/join/text`,
                {
                    method: 'POST',
                    headers: {
                        'Authorization': `Bearer ${this.token}`,
                        'Content-Type': 'application/json'
                    }
                }
            );

            if (!response.ok) {
                throw new Error(`Failed to join channel: ${response.statusText}`);
            }

            const { sdp, ice_servers } = await response.json();
            
            // Use provided ICE servers if available
            if (ice_servers && ice_servers.length > 0) {
                this.iceServers = ice_servers;
            }

            // 2. Create peer connection
            this.peerConnection = new RTCPeerConnection({
                iceServers: this.iceServers
            });

            // 3. Setup ICE candidate handling
            this.peerConnection.onicecandidate = (event) => {
                if (event.candidate) {
                    console.log('New ICE candidate:', event.candidate);
                }
            };

            // 4. Monitor connection state
            this.peerConnection.onconnectionstatechange = () => {
                console.log('Connection state:', this.peerConnection.connectionState);
                this._notifyStateChange(this.peerConnection.connectionState);
            };

            // 5. Create Data Channel for chat
            this.dataChannel = this.peerConnection.createDataChannel('chat', {
                ordered: true,
                maxRetransmits: 5
            });

            this._setupDataChannel();

            // 6. Set remote description (offer from SFU)
            await this.peerConnection.setRemoteDescription(
                new RTCSessionDescription(sdp)
            );

            // 7. Create answer
            const answer = await this.peerConnection.createAnswer();
            await this.peerConnection.setLocalDescription(answer);

            // 8. Send answer to backend (which forwards to Ion SFU)
            await this._publishSDP(answer);

            console.log('✅ Successfully joined text channel:', channelId);

        } catch (error) {
            console.error('❌ Failed to join text channel:', error);
            throw error;
        }
    }

    /**
     * Join a voice channel (audio/video)
     * @param {number} channelId - Channel ID to join
     * @param {boolean} withVideo - Include video track
     * @returns {Promise<MediaStream>}
     */
    async joinVoiceChannel(channelId, withVideo = false) {
        this.channelId = channelId;

        try {
            // 1. Get local media stream
            const stream = await navigator.mediaDevices.getUserMedia({
                audio: true,
                video: withVideo
            });

            // 2. Request WebRTC session
            const response = await fetch(
                `${this.apiUrl}/media/channels/${channelId}/join/voice`,
                {
                    method: 'POST',
                    headers: {
                        'Authorization': `Bearer ${this.token}`,
                        'Content-Type': 'application/json'
                    }
                }
            );

            if (!response.ok) {
                throw new Error(`Failed to join voice channel: ${response.statusText}`);
            }

            const { sdp, ice_servers } = await response.json();

            if (ice_servers && ice_servers.length > 0) {
                this.iceServers = ice_servers;
            }

            // 3. Create peer connection
            this.peerConnection = new RTCPeerConnection({
                iceServers: this.iceServers
            });

            // 4. Add local tracks to peer connection
            stream.getTracks().forEach(track => {
                this.peerConnection.addTrack(track, stream);
            });

            // 5. Setup event handlers
            this.peerConnection.onicecandidate = (event) => {
                if (event.candidate) {
                    console.log('ICE candidate:', event.candidate);
                }
            };

            this.peerConnection.ontrack = (event) => {
                console.log('Received remote track:', event.track.kind);
                // Emit event for UI to handle remote stream
                this._notifyRemoteTrack(event.streams[0]);
            };

            this.peerConnection.onconnectionstatechange = () => {
                console.log('Connection state:', this.peerConnection.connectionState);
                this._notifyStateChange(this.peerConnection.connectionState);
            };

            // 6. Set remote description
            await this.peerConnection.setRemoteDescription(
                new RTCSessionDescription(sdp)
            );

            // 7. Create answer
            const answer = await this.peerConnection.createAnswer();
            await this.peerConnection.setLocalDescription(answer);

            // 8. Publish SDP
            await this._publishSDP(answer);

            console.log('✅ Successfully joined voice channel:', channelId);

            return stream;

        } catch (error) {
            console.error('❌ Failed to join voice channel:', error);
            throw error;
        }
    }

    /**
     * Send a chat message via Data Channel
     * @param {object} message - Message object with content, timestamp
     * @param {string} signature - Ed25519 signature (base64)
     * @param {number} publicKeyId - Public key ID from backend
     */
    sendMessage(message, signature, publicKeyId) {
        if (!this.dataChannel || this.dataChannel.readyState !== 'open') {
            throw new Error('Data Channel is not open');
        }

        const payload = {
            message,
            signature,
            public_key_id: publicKeyId
        };

        try {
            this.dataChannel.send(JSON.stringify(payload));
            console.log('📤 Message sent via Data Channel');
        } catch (error) {
            console.error('❌ Failed to send message:', error);
            throw error;
        }
    }

    /**
     * Register a handler for incoming messages
     * @param {Function} handler - Callback function(message)
     */
    onMessage(handler) {
        this.messageHandlers.push(handler);
    }

    /**
     * Register a handler for connection state changes
     * @param {Function} handler - Callback function(state)
     */
    onStateChange(handler) {
        this.stateHandlers.push(handler);
    }

    /**
     * Disconnect from current channel
     */
    disconnect() {
        if (this.dataChannel) {
            this.dataChannel.close();
            this.dataChannel = null;
        }

        if (this.peerConnection) {
            this.peerConnection.close();
            this.peerConnection = null;
        }

        this.channelId = null;
        console.log('🔌 Disconnected from Ion SFU');
    }

    /**
     * Setup Data Channel event handlers
     * @private
     */
    _setupDataChannel() {
        this.dataChannel.onopen = () => {
            console.log('📡 Data Channel opened');
            this._notifyStateChange('data-channel-open');
        };

        this.dataChannel.onclose = () => {
            console.log('📡 Data Channel closed');
            this._notifyStateChange('data-channel-closed');
        };

        this.dataChannel.onerror = (error) => {
            console.error('📡 Data Channel error:', error);
        };

        this.dataChannel.onmessage = (event) => {
            try {
                const data = JSON.parse(event.data);
                console.log('📥 Message received via Data Channel:', data);
                this._notifyMessage(data);
            } catch (error) {
                console.error('❌ Failed to parse message:', error);
            }
        };
    }

    /**
     * Publish SDP answer to backend
     * @private
     */
    async _publishSDP(sdpAnswer) {
        const response = await fetch(
            `${this.apiUrl}/media/channels/${this.channelId}/publish`,
            {
                method: 'POST',
                headers: {
                    'Authorization': `Bearer ${this.token}`,
                    'Content-Type': 'application/json'
                },
                body: JSON.stringify({
                    type: 'answer',
                    sdp: sdpAnswer.sdp
                })
            }
        );

        if (!response.ok) {
            throw new Error(`Failed to publish SDP: ${response.statusText}`);
        }

        const result = await response.json();
        console.log('✅ SDP published:', result);
    }

    /**
     * Notify message handlers
     * @private
     */
    _notifyMessage(message) {
        this.messageHandlers.forEach(handler => {
            try {
                handler(message);
            } catch (error) {
                console.error('Error in message handler:', error);
            }
        });
    }

    /**
     * Notify state change handlers
     * @private
     */
    _notifyStateChange(state) {
        this.stateHandlers.forEach(handler => {
            try {
                handler(state);
            } catch (error) {
                console.error('Error in state handler:', error);
            }
        });
    }

    /**
     * Notify remote track handlers (for voice/video)
     * @private
     */
    _notifyRemoteTrack(stream) {
        // Emit custom event for UI to handle
        window.dispatchEvent(new CustomEvent('ion-remote-stream', {
            detail: { stream, channelId: this.channelId }
        }));
    }
}

// Export for use in modules
if (typeof module !== 'undefined' && module.exports) {
    module.exports = IonClient;
}
