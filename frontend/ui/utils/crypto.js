/**
 * Ed25519 Crypto Service for Message Signing
 * 
 * Uses TweetNaCl library for Ed25519 digital signatures.
 * Manages keypair generation, storage, and message signing.
 * 
 * SECURITY WARNING: Private keys are stored in localStorage which is vulnerable
 * to XSS attacks. In production, consider using more secure storage methods.
 */

// Import TweetNaCl - make sure to include this in your HTML:
// <script src="https://cdn.jsdelivr.net/npm/tweetnacl@1.0.3/nacl-fast.min.js"></script>
// <script src="https://cdn.jsdelivr.net/npm/tweetnacl-util@0.15.1/nacl-util.min.js"></script>

class CryptoService {
    constructor() {
        this.keyPair = null;
        this.publicKeyId = null;
        this.PRIVATE_KEY_STORAGE = 'ed25519_private_key';
        this.PUBLIC_KEY_ID_STORAGE = 'ed25519_public_key_id';
    }

    /**
     * Generate a new Ed25519 keypair
     * @returns {string} Public key in base64 format
     */
    generateKeyPair() {
        // Generate Ed25519 keypair
        this.keyPair = nacl.sign.keyPair();
        
        // Convert to base64 for storage and transmission
        const publicKeyB64 = nacl.util.encodeBase64(this.keyPair.publicKey);
        const secretKeyB64 = nacl.util.encodeBase64(this.keyPair.secretKey);
        
        // Store private key in localStorage (SECURITY WARNING: vulnerable to XSS)
        localStorage.setItem(this.PRIVATE_KEY_STORAGE, secretKeyB64);
        
        console.log('🔑 Generated new Ed25519 keypair');
        console.log('Public key:', publicKeyB64);
        
        return publicKeyB64;
    }

    /**
     * Load existing keypair from localStorage
     * @returns {boolean} True if keypair was loaded successfully
     */
    loadKeyPair() {
        const secretKeyB64 = localStorage.getItem(this.PRIVATE_KEY_STORAGE);
        const publicKeyId = localStorage.getItem(this.PUBLIC_KEY_ID_STORAGE);
        
        if (!secretKeyB64) {
            console.log('⚠️  No keypair found in localStorage');
            return false;
        }

        try {
            // Decode secret key from base64
            const secretKey = nacl.util.decodeBase64(secretKeyB64);
            
            // Recreate keypair from secret key
            this.keyPair = nacl.sign.keyPair.fromSecretKey(secretKey);
            
            if (publicKeyId) {
                this.publicKeyId = parseInt(publicKeyId, 10);
            }
            
            console.log('🔑 Loaded existing keypair from localStorage');
            return true;
        } catch (error) {
            console.error('❌ Failed to load keypair:', error);
            return false;
        }
    }

    /**
     * Sign a message object with Ed25519
     * @param {object} message - Message object to sign (will be JSON stringified)
     * @returns {string} Signature in base64 format
     */
    signMessage(message) {
        if (!this.keyPair) {
            throw new Error('No keypair loaded. Call loadKeyPair() or generateKeyPair() first.');
        }

        // Stringify message to ensure consistent signing
        const messageStr = JSON.stringify(message);
        
        // Convert to Uint8Array
        const messageBytes = nacl.util.decodeUTF8(messageStr);
        
        // Sign the message (creates detached signature)
        const signature = nacl.sign.detached(messageBytes, this.keyPair.secretKey);
        
        // Convert to base64 for transmission
        const signatureB64 = nacl.util.encodeBase64(signature);
        
        console.log('✍️  Message signed');
        return signatureB64;
    }

    /**
     * Verify a message signature (for testing)
     * @param {object} message - Original message object
     * @param {string} signatureB64 - Signature in base64
     * @param {string} publicKeyB64 - Public key in base64
     * @returns {boolean} True if signature is valid
     */
    verifySignature(message, signatureB64, publicKeyB64) {
        try {
            const messageStr = JSON.stringify(message);
            const messageBytes = nacl.util.decodeUTF8(messageStr);
            const signature = nacl.util.decodeBase64(signatureB64);
            const publicKey = nacl.util.decodeBase64(publicKeyB64);
            
            const isValid = nacl.sign.detached.verify(
                messageBytes,
                signature,
                publicKey
            );
            
            console.log('🔍 Signature verification:', isValid ? '✅ Valid' : '❌ Invalid');
            return isValid;
        } catch (error) {
            console.error('❌ Signature verification failed:', error);
            return false;
        }
    }

    /**
     * Register public key with backend
     * @param {string} apiUrl - Backend API URL
     * @param {string} token - JWT authentication token
     * @returns {Promise<number>} Public key ID from backend
     */
    async registerPublicKey(apiUrl, token) {
        if (!this.keyPair) {
            throw new Error('No keypair loaded. Call loadKeyPair() or generateKeyPair() first.');
        }

        const publicKeyB64 = nacl.util.encodeBase64(this.keyPair.publicKey);
        
        try {
            const response = await fetch(`${apiUrl}/auth/public-key`, {
                method: 'POST',
                headers: {
                    'Authorization': `Bearer ${token}`,
                    'Content-Type': 'application/json'
                },
                body: JSON.stringify({
                    public_key: publicKeyB64
                })
            });

            if (!response.ok) {
                const error = await response.json();
                throw new Error(error.detail || 'Failed to register public key');
            }

            const data = await response.json();
            this.publicKeyId = data.id;
            
            // Store public key ID in localStorage
            localStorage.setItem(this.PUBLIC_KEY_ID_STORAGE, data.id.toString());
            
            console.log('✅ Public key registered with backend');
            console.log('Public key ID:', data.id);
            
            return data.id;
        } catch (error) {
            console.error('❌ Failed to register public key:', error);
            throw error;
        }
    }

    /**
     * Get current public key in base64 format
     * @returns {string|null} Public key in base64 or null if no keypair
     */
    getPublicKey() {
        if (!this.keyPair) {
            return null;
        }
        return nacl.util.encodeBase64(this.keyPair.publicKey);
    }

    /**
     * Get stored public key ID
     * @returns {number|null} Public key ID or null if not registered
     */
    getPublicKeyId() {
        return this.publicKeyId;
    }

    /**
     * Check if keypair is initialized
     * @returns {boolean} True if keypair exists
     */
    isInitialized() {
        return this.keyPair !== null;
    }

    /**
     * Clear all stored keys (logout)
     */
    clearKeys() {
        localStorage.removeItem(this.PRIVATE_KEY_STORAGE);
        localStorage.removeItem(this.PUBLIC_KEY_ID_STORAGE);
        this.keyPair = null;
        this.publicKeyId = null;
        console.log('🗑️  All keys cleared');
    }

    /**
     * Initialize crypto service (load or generate keys)
     * @param {string} apiUrl - Backend API URL
     * @param {string} token - JWT authentication token
     * @returns {Promise<void>}
     */
    async initialize(apiUrl, token) {
        // Try to load existing keypair
        if (!this.loadKeyPair()) {
            // No keypair found, generate new one
            console.log('🔐 No keypair found, generating new one...');
            this.generateKeyPair();
        }

        // Register with backend if not already registered
        if (!this.publicKeyId) {
            console.log('📝 Registering public key with backend...');
            await this.registerPublicKey(apiUrl, token);
        } else {
            console.log('✅ Using existing public key ID:', this.publicKeyId);
        }
    }
}

// Create singleton instance
const cryptoService = new CryptoService();

// Export for use in modules
if (typeof module !== 'undefined' && module.exports) {
    module.exports = cryptoService;
}
