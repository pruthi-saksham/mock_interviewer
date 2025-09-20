/**
 * Session Manager - Handles session creation, switching, and management
 */
class SessionManager {
    constructor() {
        this.currentSessionId = 'default';
        this.sessions = new Map();
        this.apiBaseUrl = '';
        
        this.initializeElements();
        this.bindEvents();
        this.loadSessions();
    }

    /**
     * Initialize DOM elements
     */
    initializeElements() {
        this.newSessionBtn = document.getElementById('newSessionBtn');
        this.sessionModal = document.getElementById('sessionModal');
        this.sessionForm = document.getElementById('sessionForm');
        this.cancelSessionBtn = document.getElementById('cancelSessionBtn');
        this.sessionList = document.getElementById('sessionList');
        this.currentSessionName = document.getElementById('currentSessionName');
        this.sessionNameInput = document.getElementById('sessionName');
        this.sessionModeSelect = document.getElementById('sessionMode');
    }

    /**
     * Bind event listeners
     */
    bindEvents() {
        // New session button
        this.newSessionBtn.addEventListener('click', () => this.showCreateSessionModal());
        
        // Modal cancel button
        this.cancelSessionBtn.addEventListener('click', () => this.hideCreateSessionModal());
        
        // Modal background click
        this.sessionModal.addEventListener('click', (e) => {
            if (e.target === this.sessionModal) {
                this.hideCreateSessionModal();
            }
        });
        
        // Session form submission
        this.sessionForm.addEventListener('submit', (e) => {
            e.preventDefault();
            this.createNewSession();
        });
        
        // Escape key to close modal
        document.addEventListener('keydown', (e) => {
            if (e.key === 'Escape' && this.sessionModal.classList.contains('active')) {
                this.hideCreateSessionModal();
            }
        });
    }

    /**
     * Show the create session modal
     */
    showCreateSessionModal() {
        this.sessionModal.classList.add('active');
        this.sessionNameInput.focus();
    }

    /**
     * Hide the create session modal
     */
    hideCreateSessionModal() {
        this.sessionModal.classList.remove('active');
        this.sessionForm.reset();
    }

    /**
     * Load all sessions from the server
     */
    async loadSessions() {
        try {
            this.showSessionLoading();
            
            const response = await fetch('/sessions');
            const data = await response.json();
            
            if (response.ok) {
                this.updateSessionList(data.sessions);
            } else {
                console.error('Failed to load sessions:', data);
                this.showSessionError('Failed to load sessions');
            }
        } catch (error) {
            console.error('Error loading sessions:', error);
            this.showSessionError('Error loading sessions');
        }
    }

    /**
     * Create a new session
     */
    async createNewSession() {
        try {
            const sessionName = this.sessionNameInput.value.trim();
            const mode = this.sessionModeSelect.value;
            
            const requestBody = {
                mode: mode
            };
            
            if (sessionName) {
                requestBody.session_id = sessionName;
            }
            
            const response = await fetch('/sessions/create', {
                method: 'POST',
                headers: {
                    'Content-Type': 'application/json'
                },
                body: JSON.stringify(requestBody)
            });
            
            const data = await response.json();
            
            if (response.ok) {
                this.hideCreateSessionModal();
                this.switchToSession(data.session_id);
                this.loadSessions(); // Refresh session list
                this.showNotification(`Session "${data.session_id}" created successfully!`, 'success');
            } else {
                this.showNotification(data.error || 'Failed to create session', 'error');
            }
        } catch (error) {
            console.error('Error creating session:', error);
            this.showNotification('Error creating session', 'error');
        }
    }

    /**
     * Switch to a different session with proper state isolation
     */
    async switchToSession(sessionId) {
        try {
            console.log(`Switching from session "${this.currentSessionId}" to "${sessionId}"`);
            
            // Clear current chat UI completely
            if (window.clearChatMessages) {
                window.clearChatMessages();
            }
            
            // Update current session ID first
            const previousSessionId = this.currentSessionId;
            this.currentSessionId = sessionId;
            this.currentSessionName.textContent = sessionId;
            
            // Update global session ID for chat API calls
            if (window.updateCurrentSession) {
                window.updateCurrentSession(sessionId);
            }
            
            // Load session history for the new session
            await this.loadSessionHistory(sessionId);
            
            // Update session list to show active session
            this.updateActiveSession(sessionId);
            
            // Show success notification
            this.showNotification(`Switched to session "${sessionId}"`, 'success');
            
            console.log(`Successfully switched from "${previousSessionId}" to "${sessionId}"`);
            
        } catch (error) {
            console.error('Error switching session:', error);
            this.showNotification('Error switching session', 'error');
            
            // Revert session ID on error
            this.currentSessionId = previousSessionId;
            this.currentSessionName.textContent = previousSessionId;
        }
    }

    /**
     * Load conversation history for a session with proper error handling
     */
    async loadSessionHistory(sessionId) {
        try {
            console.log(`Loading history for session: ${sessionId}`);
            
            const response = await fetch(`/history/${sessionId}`);
            const data = await response.json();
            
            if (response.ok) {
                if (data.messages && data.messages.length > 0) {
                    console.log(`Loaded ${data.messages.length} messages for session ${sessionId}`);
                    
                    // Display conversation history
                    if (window.displayConversationHistory) {
                        window.displayConversationHistory(data.messages);
                    }
                } else {
                    console.log(`No messages found for session ${sessionId}, showing welcome message`);
                    
                    // Show welcome message for empty sessions
                    if (window.chatBot && window.chatBot.showWelcomeMessage) {
                        window.chatBot.showWelcomeMessage();
                    }
                }
            } else {
                console.warn(`Failed to load history for session ${sessionId}:`, data);
                
                // Show welcome message on error
                if (window.chatBot && window.chatBot.showWelcomeMessage) {
                    window.chatBot.showWelcomeMessage();
                }
            }
        } catch (error) {
            console.error(`Error loading session history for ${sessionId}:`, error);
            
            // Show welcome message on error
            if (window.chatBot && window.chatBot.showWelcomeMessage) {
                window.chatBot.showWelcomeMessage();
            }
        }
    }

    /**
     * Delete a session completely
     */
    async deleteSession(sessionId) {
        if (sessionId === 'default') {
            this.showNotification('Cannot delete the default session', 'error');
            return;
        }
        
        if (!confirm(`Are you sure you want to delete session "${sessionId}"?`)) {
            return;
        }
        
        try {
            const response = await fetch(`/sessions/${sessionId}`, {
                method: 'DELETE'
            });
            
            if (response.ok) {
                // If we're deleting the current session, switch to default
                if (sessionId === this.currentSessionId) {
                    this.switchToSession('default');
                }
                
                this.loadSessions(); // Refresh session list
                this.showNotification(`Session "${sessionId}" deleted`, 'success');
            } else {
                const errorData = await response.json();
                this.showNotification(errorData.detail || 'Failed to delete session', 'error');
            }
        } catch (error) {
            console.error('Error deleting session:', error);
            this.showNotification('Error deleting session', 'error');
        }
    }

    /**
     * Update the session list display
     */
    updateSessionList(sessions) {
        this.sessionList.innerHTML = '';
        
        if (sessions.length === 0) {
            this.showSessionEmpty();
            return;
        }
        
        // Always show default session first
        const defaultSession = {
            session_id: 'default',
            created_at: new Date().toISOString(),
            last_activity: new Date().toISOString(),
            mode: 'general',
            message_count: 0
        };
        
        const allSessions = [defaultSession, ...sessions.filter(s => s.session_id !== 'default')];
        
        allSessions.forEach(session => {
            const sessionElement = this.createSessionElement(session);
            this.sessionList.appendChild(sessionElement);
        });
    }

    /**
     * Create a session list item element
     */
    createSessionElement(session) {
        const sessionItem = document.createElement('div');
        sessionItem.className = `session-item ${session.session_id === this.currentSessionId ? 'active' : ''}`;
        sessionItem.dataset.sessionId = session.session_id;
        
        const lastActivity = new Date(session.last_activity);
        const timeAgo = this.getTimeAgo(lastActivity);
        
        sessionItem.innerHTML = `
            <div class="session-info">
                <div class="session-name">${session.session_id}</div>
                <div class="session-meta">
                    <span><i class="fas fa-clock"></i> ${timeAgo}</span>
                    <span><i class="fas fa-comments"></i> ${session.message_count}</span>
                    <span><i class="fas fa-tag"></i> ${session.mode}</span>
                </div>
            </div>
            <div class="session-actions">
                ${session.session_id !== 'default' ? `
                    <button class="delete-btn" title="Delete Session">
                        <i class="fas fa-trash"></i>
                    </button>
                ` : ''}
            </div>
        `;
        
        // Add click handler for session switching
        sessionItem.addEventListener('click', (e) => {
            if (!e.target.closest('.session-actions')) {
                this.switchToSession(session.session_id);
            }
        });
        
        // Add delete handler
        const deleteBtn = sessionItem.querySelector('.delete-btn');
        if (deleteBtn) {
            deleteBtn.addEventListener('click', (e) => {
                e.stopPropagation();
                this.deleteSession(session.session_id);
            });
        }
        
        return sessionItem;
    }

    /**
     * Update active session in the list
     */
    updateActiveSession(sessionId) {
        this.sessionList.querySelectorAll('.session-item').forEach(item => {
            item.classList.remove('active');
            if (item.dataset.sessionId === sessionId) {
                item.classList.add('active');
            }
        });
    }

    /**
     * Show loading state for sessions
     */
    showSessionLoading() {
        this.sessionList.innerHTML = `
            <div class="session-loading">
                <i class="fas fa-spinner"></i>
                Loading sessions...
            </div>
        `;
    }

    /**
     * Show empty state for sessions
     */
    showSessionEmpty() {
        this.sessionList.innerHTML = `
            <div class="session-empty">
                <i class="fas fa-comments"></i>
                <div>No sessions yet</div>
                <div>Create your first session to get started</div>
            </div>
        `;
    }

    /**
     * Show session error
     */
    showSessionError(message) {
        this.sessionList.innerHTML = `
            <div class="session-empty">
                <i class="fas fa-exclamation-triangle"></i>
                <div>${message}</div>
            </div>
        `;
    }

    /**
     * Get time ago string
     */
    getTimeAgo(date) {
        const now = new Date();
        const diffMs = now - date;
        const diffMins = Math.floor(diffMs / 60000);
        const diffHours = Math.floor(diffMins / 60);
        const diffDays = Math.floor(diffHours / 24);
        
        if (diffMins < 1) return 'Just now';
        if (diffMins < 60) return `${diffMins}m ago`;
        if (diffHours < 24) return `${diffHours}h ago`;
        if (diffDays < 7) return `${diffDays}d ago`;
        
        return date.toLocaleDateString();
    }

    /**
     * Show notification
     */
    showNotification(message, type = 'info') {
        if (window.showNotification) {
            window.showNotification(message, type);
        } else {
            console.log(`${type.toUpperCase()}: ${message}`);
        }
    }

    /**
     * Get current session ID
     */
    getCurrentSessionId() {
        return this.currentSessionId;
    }

    /**
     * Refresh sessions (called from external scripts)
     */
    refresh() {
        this.loadSessions();
    }
}

// Initialize session manager when DOM is loaded
document.addEventListener('DOMContentLoaded', () => {
    window.sessionManager = new SessionManager();
    
    // Expose functions for use by other scripts
    window.getCurrentSessionId = () => window.sessionManager.getCurrentSessionId();
    window.refreshSessions = () => window.sessionManager.refresh();
});