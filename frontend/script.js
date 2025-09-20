/**
 * Enhanced Excel Mock Interviewer Chat Application
 * Features: Dark mode, smooth animations, better UX, session management
 */

class ChatBot {
    constructor() {
        // Initialize properties
        this.sessionId = 'default_session';
        this.apiUrl = '/chat';
        this.healthUrl = '/health';
        this.maxRetries = 3;
        this.retryDelay = 1000;
        this.isTyping = false;
        this.messageQueue = [];
        this.currentTheme = localStorage.getItem('theme') || 'light';
        
        // Initialize DOM elements
        this.initializeElements();
        
        // Initialize event listeners
        this.initializeEventListeners();
        
        // Initialize theme
        this.initializeTheme();
        
        // Quick actions will be initialized when mode is selected
        
        // Check API health on startup
        this.checkHealth();
        
        // Auto-resize textarea
        this.setupAutoResize();
        
        console.log('ChatBot initialized successfully');
    }

    /**
     * Set the current session ID and update UI with proper state isolation
     * @param {string} sessionId - The new session ID
     */
    setSessionId(sessionId) {
        const previousSessionId = this.sessionId;
        this.sessionId = sessionId;
        
        console.log(`ChatBot session updated from "${previousSessionId}" to "${sessionId}"`);
        
        // Clear any pending message queue for the previous session
        this.messageQueue = [];
        
        // Reset typing state
        this.isTyping = false;
        this.hideTyping();
        
        // Update UI elements that might show session info
        this.updateSessionUI();
    }

    /**
     * Update UI elements related to session state
     */
    updateSessionUI() {
        // Update any session-specific UI elements here
        // For example, update mode indicators, session name displays, etc.
        
        // Reset input field
        if (this.elements.messageInput) {
            this.elements.messageInput.value = '';
            this.updateCharCount();
            this.updateSendButton();
        }
        
        // Clear any error states
        this.clearErrors();
    }

    /**
     * Clear the current chat messages
     */
    clearChatMessages() {
        if (this.elements.chatMessages) {
            this.elements.chatMessages.innerHTML = '';
            this.showWelcomeMessage();
        }
    }

    /**
     * Load conversation history for the current session
     * @param {Array} messages - Array of message objects
     */
    loadConversationHistory(messages) {
        this.clearChatMessages();
        
        if (messages && messages.length > 0) {
            messages.forEach(msg => {
                this.addMessage(msg.content, msg.role === 'user' ? 'user' : 'bot', false);
            });
        } else {
            this.showWelcomeMessage();
        }
        
        // Scroll to bottom
        this.scrollToBottom();
    }

    /**
     * Show welcome message
     */
    showWelcomeMessage() {
        const welcomeDiv = document.createElement('div');
        welcomeDiv.className = 'message bot-message welcome-message';
        welcomeDiv.innerHTML = `
            <div class="message-content">
                <p>👋 Welcome to Excel Mock Interviewer!</p>
                <p>I'm here to help you practice Excel skills and prepare for interviews. Choose a mode to get started:</p>
                <ul>
                    <li><strong>Learning Mode:</strong> Ask questions and learn Excel concepts</li>
                    <li><strong>Mock Interview:</strong> Practice with interview-style questions</li>
                </ul>
                <p>What would you like to work on today?</p>
            </div>
        `;
        this.elements.chatMessages.appendChild(welcomeDiv);
    }

    /**
     * Initialize DOM element references
     */
    initializeElements() {
        this.elements = {
            chatMessages: document.getElementById('chatMessages'),
            messageInput: document.getElementById('messageInput'),
            sendBtn: document.getElementById('sendBtn'),
            clearBtn: document.getElementById('clearChat'),
            typingIndicator: document.getElementById('typingIndicator'),
            loadingOverlay: document.getElementById('loadingOverlay'),
            errorToast: document.getElementById('errorToast'),
            charCount: document.getElementById('charCount'),
            themeToggle: document.getElementById('themeToggle'),
            notificationContainer: document.getElementById('notificationContainer')
        };
    }

    /**
     * Initialize all event listeners
     */
    initializeEventListeners() {
        // Send button click
        this.elements.sendBtn.addEventListener('click', () => this.sendMessage());
        
        // Clear chat button
        this.elements.clearBtn.addEventListener('click', () => this.clearChat());
        
        // Theme toggle
        this.elements.themeToggle.addEventListener('click', () => this.toggleTheme());
        
        // Input field events
        this.elements.messageInput.addEventListener('input', (e) => this.handleInput(e));
        this.elements.messageInput.addEventListener('keydown', (e) => this.handleKeyDown(e));
        this.elements.messageInput.addEventListener('paste', () => {
            setTimeout(() => this.updateCharCount(), 0);
        });
        
        // Error toast close
        const toastClose = document.querySelector('.toast-close');
        if (toastClose) {
            toastClose.addEventListener('click', () => this.hideError());
        }
        
        // Window events
        window.addEventListener('beforeunload', () => this.saveState());
        window.addEventListener('load', () => this.loadState());
    }

    /**
     * Initialize theme system
     */
    initializeTheme() {
        document.documentElement.setAttribute('data-theme', this.currentTheme);
        this.updateThemeIcon();
    }

    /**
     * Toggle between light and dark themes
     */
    toggleTheme() {
        this.currentTheme = this.currentTheme === 'light' ? 'dark' : 'light';
        document.documentElement.setAttribute('data-theme', this.currentTheme);
        localStorage.setItem('theme', this.currentTheme);
        this.updateThemeIcon();
        
        // Show notification
        this.showNotification(`Switched to ${this.currentTheme} mode`, 'success');
    }

    /**
     * Update theme toggle icon
     */
    updateThemeIcon() {
        const icon = this.elements.themeToggle.querySelector('i');
        icon.className = this.currentTheme === 'light' ? 'fas fa-moon' : 'fas fa-sun';
    }

    /**
     * Initialize quick action buttons
     */
    /**
     * Handle input events with enhanced visual feedback
     */
    handleInput(e) {
        this.updateCharCount();
        this.updateSendButton();
        this.autoResize();
        this.updateInputVisualState();
    }

    /**
     * Handle keyboard events
     */
    handleKeyDown(e) {
        if (e.key === 'Enter' && !e.shiftKey) {
            e.preventDefault();
            this.sendMessage();
        }
    }

    /**
     * Update character counter and send button state
     */
    updateCharCount() {
        const length = this.elements.messageInput.value.length;
        this.elements.charCount.textContent = length;
        
        // Color coding for character count
        if (length > 900) {
            this.elements.charCount.style.color = '#ef4444';
        } else if (length > 800) {
            this.elements.charCount.style.color = '#f59e0b';
        } else {
            this.elements.charCount.style.color = '';
        }
    }

    /**
     * Update send button state
     */
    updateSendButton() {
        const hasText = this.elements.messageInput.value.trim().length > 0;
        this.elements.sendBtn.disabled = !hasText || this.isTyping;
    }

    /**
     * Auto-resize textarea
     */
    setupAutoResize() {
        this.elements.messageInput.style.height = 'auto';
    }

    /**
     * Auto-resize textarea based on content with dynamic width adjustment
     */
    autoResize() {
        const textarea = this.elements.messageInput;
        const wrapper = textarea.closest('.input-wrapper');
        const container = textarea.closest('.input-container');
        
        // Reset height to auto to get accurate scrollHeight
        textarea.style.height = 'auto';
        
        // Calculate new height (max 200px as set in CSS)
        const newHeight = Math.min(textarea.scrollHeight, 200);
        textarea.style.height = newHeight + 'px';
        
        // Dynamic width adjustment based on content length
        const textLength = textarea.value.length;
        const baseWidth = 100; // Base percentage width
        
        if (textLength > 100) {
            // Expand container width for longer text
            const extraWidth = Math.min((textLength - 100) * 0.2, 20); // Max 20% extra
            container.style.maxWidth = `${900 + (extraWidth * 9)}px`; // Scale from 900px base
            wrapper.style.transform = 'scale(1.02)'; // Subtle scale effect
        } else {
            // Reset to default width for shorter text
            container.style.maxWidth = '900px';
            wrapper.style.transform = 'scale(1)';
        }
        
        // Add smooth transition for width changes
        container.style.transition = 'max-width 0.3s ease';
        wrapper.style.transition = 'transform 0.3s ease';
    }

    /**
     * Update visual state of input wrapper based on content
     */
    updateInputVisualState() {
        const textarea = this.elements.messageInput;
        const wrapper = textarea.closest('.input-wrapper');
        const textLength = textarea.value.length;
        
        // Add typing class for visual feedback
        if (textLength > 0) {
            wrapper.classList.add('typing');
        } else {
            wrapper.classList.remove('typing');
        }
        
        // Add expanded class for longer content
        if (textLength > 100) {
            wrapper.classList.add('expanded');
        } else {
            wrapper.classList.remove('expanded');
        }
    }

    /**
     * Send message to the API
     */
    async sendMessage() {
        const message = this.elements.messageInput.value.trim();
        if (!message || this.isTyping) return;

        // Add user message to chat
        this.addMessage(message, 'user');
        
        // Clear input and update UI
        this.elements.messageInput.value = '';
        this.updateCharCount();
        this.updateSendButton();
        this.autoResize();
        
        // Show typing indicator
        this.showTyping();
        
        try {
            const response = await this.sendToAPI(message);
            this.hideTyping();
            
            if (response && response.response) {
                this.addMessage(response.response, 'bot');
            } else {
                throw new Error('Invalid response format');
            }
        } catch (error) {
            this.hideTyping();
            this.showError(`Failed to send message: ${error.message}`);
            console.error('Send message error:', error);
        }
    }

    /**
     * Send message to API with retry logic
     */
    async sendToAPI(message, retryCount = 0) {
        try {
            const response = await fetch(this.apiUrl, {
                method: 'POST',
                headers: {
                    'Content-Type': 'application/json',
                },
                body: JSON.stringify({
                    message: message,
                    session_id: this.sessionId,
                    mode: currentMode || 'general'
                })
            });

            if (!response.ok) {
                throw new Error(`HTTP ${response.status}: ${response.statusText}`);
            }

            return await response.json();
        } catch (error) {
            if (retryCount < this.maxRetries) {
                console.log(`Retry attempt ${retryCount + 1}/${this.maxRetries}`);
                await this.delay(this.retryDelay * (retryCount + 1));
                return this.sendToAPI(message, retryCount + 1);
            }
            throw error;
        }
    }

    /**
     * Add message to chat display
     * @param {string} content - Message content
     * @param {string} type - Message type ('user' or 'bot')
     * @param {boolean} animate - Whether to animate the message (default: true)
     */
    addMessage(content, type, animate = true) {
        const messageDiv = document.createElement('div');
        messageDiv.className = `message ${type}`;
        
        const timestamp = new Date().toLocaleTimeString([], { 
            hour: '2-digit', 
            minute: '2-digit' 
        });
        
        messageDiv.innerHTML = `
             <div class="message-avatar">
                 <i class="fas ${type === 'user' ? 'fa-user' : 'fa-robot'}"></i>
             </div>
             <div class="message-content">
                 <div class="formatted-content">${this.formatMessage(content)}</div>
                 <div class="message-actions">
                     <button class="action-btn copy-btn" onclick="copyMessage(this)" title="Copy message">
                         <i class="fas fa-copy"></i>
                     </button>
                     ${type === 'bot' ? `
                     <button class="action-btn reaction-btn" onclick="reactToMessage(this, 'like')" title="Like">
                         <i class="fas fa-thumbs-up"></i>
                     </button>
                     <button class="action-btn reaction-btn" onclick="reactToMessage(this, 'dislike')" title="Dislike">
                         <i class="fas fa-thumbs-down"></i>
                     </button>
                     ` : ''}
                 </div>
                 <div class="message-time">${timestamp}</div>
             </div>
         `;
        
        // Remove welcome message if it exists
        const welcomeMessage = this.elements.chatMessages.querySelector('.welcome-message');
        if (welcomeMessage) {
            welcomeMessage.style.opacity = '0';
            welcomeMessage.style.transform = 'translateY(-20px)';
            setTimeout(() => {
                welcomeMessage.remove();
            }, 300);
        }
        
        this.elements.chatMessages.appendChild(messageDiv);
        
        if (animate) {
            // Add message with animation
            messageDiv.style.opacity = '0';
            messageDiv.style.transform = 'translateY(20px)';
            
            // Trigger animation
            requestAnimationFrame(() => {
                messageDiv.style.transition = 'all 0.3s ease';
                messageDiv.style.opacity = '1';
                messageDiv.style.transform = 'translateY(0)';
            });
            
            // Scroll to bottom smoothly
            this.scrollToBottom();
        }
    }

    /**
     * Format message content (basic markdown support)
     */
    /**
     * Format message content with proper structure and readability
     * @param {string} content - The raw message content
     * @returns {string} - Formatted HTML content
     */
    formatMessage(content) {
        // First, handle basic markdown formatting
        let formatted = content
            .replace(/\*\*(.*?)\*\*/g, '<strong>$1</strong>')
            .replace(/\*(.*?)\*/g, '<em>$1</em>')
            .replace(/`(.*?)`/g, '<code>$1</code>');

        // Handle structured content patterns
        formatted = this.formatStructuredContent(formatted);
        
        // Convert line breaks to HTML
        formatted = formatted.replace(/\n/g, '<br>');
        
        return formatted;
    }

    /**
     * Format structured content like lists, headers, and code blocks
     * @param {string} content - The content to format
     * @returns {string} - Formatted content with proper structure
     */
    formatStructuredContent(content) {
        // Handle headers (lines that end with a colon or question mark)
        content = content.replace(/^([A-Z][^.!?]*[?:])$/gm, '<h4 class="message-header">$1</h4>');
        
        // Handle numbered lists
        content = content.replace(/^(\d+\.\s+)(.+)$/gm, '<div class="numbered-item"><span class="number">$1</span>$2</div>');
        
        // Handle bullet points (lines starting with * or -)
        content = content.replace(/^[\*\-]\s+(.+)$/gm, '<div class="bullet-item"><span class="bullet">•</span> $1</div>');
        
        // Handle code blocks or formulas (lines with = signs)
        content = content.replace(/^(=.+)$/gm, '<div class="formula-block"><code>$1</code></div>');
        
        // Handle markdown tables
        content = this.formatTables(content);
        
        // Handle sections that look like examples or tips
        content = content.replace(/^(Example|Tip|Note|Important):\s*(.+)$/gm, '<div class="info-block $1"><strong>$1:</strong> $2</div>');
        
        // Add spacing between different sections
        content = content.replace(/(<\/h4>)/g, '$1<br>');
        content = content.replace(/(<\/div>)(?=<h4)/g, '$1<br>');
        
        return content;
    }

    /**
     * Format tables in content - handles both pipe-separated and space-separated tables
     * @param {string} content - Content to format
     * @returns {string} - Formatted content with HTML tables
     */
    formatTables(content) {
        // Split content into lines for processing
        const lines = content.split('\n');
        const result = [];
        let i = 0;

        while (i < lines.length) {
            const line = lines[i].trim();
            
            // Check for pipe-separated tables
            if (line.includes('|') && line.split('|').length > 2) {
                const tableLines = [];
                let j = i;
                
                // Collect all consecutive table lines
                while (j < lines.length && lines[j].trim().includes('|')) {
                    const tableLine = lines[j].trim();
                    // Skip separator lines (lines with only |, -, and spaces)
                    if (!/^[\|\-\s]+$/.test(tableLine)) {
                        tableLines.push(tableLine);
                    }
                    j++;
                }
                
                if (tableLines.length > 0) {
                    // Convert to HTML table
                    const htmlTable = this.convertToHTMLTable(tableLines, 'pipe');
                    result.push(htmlTable);
                    i = j;
                } else {
                    result.push(lines[i]);
                    i++;
                }
            }
            // Check for space-separated tabular data
            else if (this.isTabularData(lines, i)) {
                const tableData = this.extractTabularData(lines, i);
                if (tableData.lines.length > 0) {
                    const htmlTable = this.convertToHTMLTable(tableData.lines, 'space');
                    result.push(htmlTable);
                    i = tableData.endIndex;
                } else {
                    result.push(lines[i]);
                    i++;
                }
            } else {
                result.push(lines[i]);
                i++;
            }
        }
        
        return result.join('\n');
    }

    /**
     * Check if the current position contains tabular data (space-separated columns)
     * @param {Array} lines - All lines
     * @param {number} startIndex - Starting index to check
     * @returns {boolean} - True if tabular data is detected
     */
    isTabularData(lines, startIndex) {
        // Look for patterns like headers followed by data rows
        if (startIndex >= lines.length) return false;
        
        const line = lines[startIndex].trim();
        if (!line) return false;
        
        // Check if we have a potential header row followed by data
        const words = line.split(/\s+/).filter(word => word.length > 0);
        if (words.length < 2) return false;
        
        // Look ahead to see if we have numeric data in columns
        let dataRowCount = 0;
        for (let i = startIndex + 1; i < Math.min(startIndex + 10, lines.length); i++) {
            const nextLine = lines[i].trim();
            if (!nextLine) break;
            
            const nextWords = nextLine.split(/\s+/).filter(word => word.length > 0);
            if (nextWords.length >= 2) {
                // Check if at least some words are numbers
                const numericCount = nextWords.filter(word => !isNaN(word) && word !== '').length;
                if (numericCount > 0) {
                    dataRowCount++;
                }
            } else {
                break;
            }
        }
        
        return dataRowCount >= 2; // Need at least 2 data rows to consider it a table
    }

    /**
     * Extract tabular data from space-separated format with improved parsing
     * @param {Array} lines - All lines
     * @param {number} startIndex - Starting index
     * @returns {Object} - Object with lines array and endIndex
     */
    extractTabularData(lines, startIndex) {
        const tableLines = [];
        let i = startIndex;
        
        // Collect all consecutive non-empty lines that could be part of the table
        while (i < lines.length) {
            const line = lines[i].trim();
            if (!line) {
                // Stop at empty line, but include it in the end index
                break;
            }
            tableLines.push(line);
            i++;
        }
        
        return {
            lines: tableLines,
            endIndex: i
        };
    }

    /**
     * Convert table lines to HTML table - supports both pipe and space separated formats
     * @param {Array} tableLines - Array of table lines
     * @param {string} format - 'pipe' or 'space' format
     * @returns {string} - HTML table string
     */
    convertToHTMLTable(tableLines, format = 'pipe') {
        if (tableLines.length === 0) return '';
        
        let html = '<table class="data-table">';
        let headers = [];
        let rows = [];
        
        if (format === 'pipe') {
            // Process pipe-separated format
            headers = tableLines[0].split('|').map(cell => cell.trim()).filter(cell => cell !== '');
            
            for (let i = 1; i < tableLines.length; i++) {
                const rowCells = tableLines[i].split('|').map(cell => cell.trim()).filter(cell => cell !== '');
                if (rowCells.length > 0) {
                    rows.push(rowCells);
                }
            }
        } else {
            // Process space-separated format with intelligent parsing
            const allWords = tableLines.map(line => line.split(/\s+/).filter(word => word.length > 0));
            
            if (allWords.length === 0) return '';
            
            // Analyze the structure to identify headers and data
            let monthHeaders = [];
            let dataRows = [];
            
            // Look for month names in the first few lines
            const monthPattern = /^(jan|feb|mar|apr|may|jun|jul|aug|sep|oct|nov|dec)/i;
            let monthLineIndex = -1;
            
            for (let i = 0; i < Math.min(3, allWords.length); i++) {
                const line = tableLines[i];
                if (monthPattern.test(line)) {
                    monthLineIndex = i;
                    monthHeaders = allWords[i];
                    break;
                }
            }
            
            // If we found month headers, use them
            if (monthLineIndex >= 0) {
                headers = ['Category', ...monthHeaders];
                
                // Process remaining lines as data rows
                for (let i = monthLineIndex + 1; i < allWords.length; i++) {
                    const words = allWords[i];
                    if (words.length > 0) {
                        dataRows.push(words);
                    }
                }
            } else {
                // Fallback: assume first line with text is category labels, rest are data
                let categoryIndex = -1;
                let numericStartIndex = -1;
                
                // Find where numeric data starts
                for (let i = 0; i < allWords.length; i++) {
                    const words = allWords[i];
                    const hasNumbers = words.some(word => !isNaN(word) && word !== '');
                    const hasText = words.some(word => isNaN(word) && word !== '');
                    
                    if (hasText && !hasNumbers && categoryIndex === -1) {
                        categoryIndex = i;
                    } else if (hasNumbers && numericStartIndex === -1) {
                        numericStartIndex = i;
                        break;
                    }
                }
                
                // Build headers and data based on structure
                if (numericStartIndex > 0) {
                    // Determine number of columns from first numeric row
                    const firstDataRow = allWords[numericStartIndex];
                    const numCols = firstDataRow.length;
                    
                    // Create headers
                    headers = ['Category'];
                    for (let i = 1; i < numCols + 1; i++) {
                        headers.push(`Column ${i}`);
                    }
                    
                    // Process all lines as potential data rows
                    for (let i = 0; i < allWords.length; i++) {
                        const words = allWords[i];
                        if (words.length > 0) {
                            dataRows.push(words);
                        }
                    }
                } else {
                    // Simple fallback
                    headers = ['Category', 'Value1', 'Value2', 'Value3'];
                    dataRows = allWords.filter(words => words.length > 0);
                }
            }
            
            rows = dataRows;
        }
        
        // Build HTML table
        if (headers.length > 0) {
            html += '<thead><tr>';
            headers.forEach(header => {
                html += `<th>${header}</th>`;
            });
            html += '</tr></thead>';
        }
        
        if (rows.length > 0) {
            html += '<tbody>';
            rows.forEach(row => {
                html += '<tr>';
                // Ensure we have enough cells to match headers
                for (let i = 0; i < Math.max(headers.length, row.length); i++) {
                    const cellValue = row[i] || '';
                    html += `<td>${cellValue}</td>`;
                }
                html += '</tr>';
            });
            html += '</tbody>';
        }
        
        html += '</table>';
        return html;
    }

    /**
     * Show typing indicator
     */
    showTyping() {
        this.isTyping = true;
        this.elements.typingIndicator.style.display = 'flex';
        this.elements.typingIndicator.style.opacity = '0';
        this.elements.typingIndicator.style.transform = 'translateY(20px)';
        
        requestAnimationFrame(() => {
            this.elements.typingIndicator.style.transition = 'all 0.3s ease';
            this.elements.typingIndicator.style.opacity = '1';
            this.elements.typingIndicator.style.transform = 'translateY(0)';
        });
        
        this.updateSendButton();
        this.scrollToBottom();
    }

    /**
     * Hide typing indicator
     */
    hideTyping() {
        this.isTyping = false;
        
        this.elements.typingIndicator.style.opacity = '0';
        this.elements.typingIndicator.style.transform = 'translateY(-20px)';
        
        setTimeout(() => {
            this.elements.typingIndicator.style.display = 'none';
        }, 300);
        
        this.updateSendButton();
    }

    /**
     * Clear chat messages
     */
    /**
     * Clear chat messages and show appropriate welcome message based on current mode
     */
    clearChat() {
        // Show confirmation
        if (!confirm('Are you sure you want to clear the chat history?')) {
            return;
        }
        
        const messages = this.elements.chatMessages.querySelectorAll('.message');
        
        // Animate messages out
        messages.forEach((message, index) => {
            setTimeout(() => {
                message.style.transition = 'all 0.3s ease';
                message.style.opacity = '0';
                message.style.transform = 'translateX(-100%)';
            }, index * 50);
        });
        
        // Clear after animation and show appropriate welcome message
        setTimeout(() => {
            this.showWelcomeMessage(currentMode);
        }, messages.length * 50 + 300);
        
        this.showNotification('Chat cleared successfully', 'success');
    }

    /**
     * Show welcome message based on the current mode
     * @param {string} mode - The current mode ('learning' or 'interview')
     */
    showWelcomeMessage(mode) {
        let welcomeHTML = '';
        
        if (mode === 'learning') {
            welcomeHTML = `
                <div class="welcome-message">
                    <div class="welcome-content">
                        <div class="welcome-icon">
                            <i class="fas fa-graduation-cap"></i>
                        </div>
                        <h2>Welcome to Excel Learning!</h2>
                        <p>I'm your AI Excel Professor, ready to guide you through mastering spreadsheet skills step by step. Let's explore formulas, functions, data analysis, and more together!</p>
                        <div class="welcome-features">
                            <div class="feature">
                                <i class="fas fa-book-open"></i>
                                <span>Interactive Lessons</span>
                            </div>
                            <div class="feature">
                                <i class="fas fa-hands-helping"></i>
                                <span>Guided Practice</span>
                            </div>
                            <div class="feature">
                                <i class="fas fa-lightbulb"></i>
                                <span>Socratic Teaching</span>
                            </div>
                        </div>
                    </div>
                </div>
            `;
        } else if (mode === 'interview') {
            welcomeHTML = `
                <div class="welcome-message">
                    <div class="welcome-content">
                        <div class="welcome-icon">
                            <i class="fas fa-user-tie"></i>
                        </div>
                        <h2>Welcome to Excel Mock Interviewer!</h2>
                        <p>I'm your AI-powered Excel expert, ready to help you master spreadsheet skills and ace your interviews. Let's dive into formulas, functions, data analysis, and more!</p>
                        <div class="welcome-features">
                            <div class="feature">
                                <i class="fas fa-lightbulb"></i>
                                <span>Smart Learning</span>
                            </div>
                            <div class="feature">
                                <i class="fas fa-target"></i>
                                <span>Interview Prep</span>
                            </div>
                            <div class="feature">
                                <i class="fas fa-chart-line"></i>
                                <span>Real Examples</span>
                            </div>
                        </div>
                    </div>
                </div>
            `;
        } else {
            // Default welcome message for mode selection
            welcomeHTML = `
                <div class="welcome-message">
                    <div class="welcome-content">
                        <div class="welcome-icon">
                            <i class="fas fa-sparkles"></i>
                        </div>
                        <h2>Welcome to Excel AI Assistant!</h2>
                        <p>Choose your learning path to get started with Excel mastery</p>
                    </div>
                </div>
            `;
        }
        
        this.elements.chatMessages.innerHTML = welcomeHTML;
        
        // Animate welcome message in
        const welcomeMessage = this.elements.chatMessages.querySelector('.welcome-message');
        if (welcomeMessage) {
            welcomeMessage.style.opacity = '0';
            welcomeMessage.style.transform = 'translateY(20px)';
            
            requestAnimationFrame(() => {
                welcomeMessage.style.transition = 'all 0.5s ease';
                welcomeMessage.style.opacity = '1';
                welcomeMessage.style.transform = 'translateY(0)';
            });
        }
    }

    /**
     * Scroll chat to bottom smoothly
     */
    scrollToBottom() {
        setTimeout(() => {
            this.elements.chatMessages.scrollTo({
                top: this.elements.chatMessages.scrollHeight,
                behavior: 'smooth'
            });
        }, 100);
    }

    /**
     * Show error message
     */
    showError(message) {
        const toastMessage = this.elements.errorToast.querySelector('.toast-message');
        toastMessage.textContent = message;
        
        this.elements.errorToast.style.display = 'block';
        this.elements.errorToast.style.opacity = '0';
        this.elements.errorToast.style.transform = 'translateY(100%)';
        
        requestAnimationFrame(() => {
            this.elements.errorToast.style.transition = 'all 0.3s ease';
            this.elements.errorToast.style.opacity = '1';
            this.elements.errorToast.style.transform = 'translateY(0)';
        });
        
        // Auto-hide after 5 seconds
        setTimeout(() => this.hideError(), 5000);
    }

    /**
     * Hide error message
     */
    hideError() {
        this.elements.errorToast.style.opacity = '0';
        this.elements.errorToast.style.transform = 'translateY(100%)';
        
        setTimeout(() => {
            this.elements.errorToast.style.display = 'none';
        }, 300);
    }

    /**
     * Clear any error states and hide error messages
     */
    clearErrors() {
        this.hideError();
    }

    /**
     * Show notification
     */
    showNotification(message, type = 'info') {
        const notification = document.createElement('div');
        notification.className = `notification ${type}`;
        notification.innerHTML = `
            <div class="notification-content">
                <i class="fas ${type === 'success' ? 'fa-check-circle' : 'fa-info-circle'}"></i>
                <span>${message}</span>
            </div>
        `;
        
        this.elements.notificationContainer.appendChild(notification);
        
        // Animate in
        notification.style.opacity = '0';
        notification.style.transform = 'translateX(100%)';
        
        requestAnimationFrame(() => {
            notification.style.transition = 'all 0.3s ease';
            notification.style.opacity = '1';
            notification.style.transform = 'translateX(0)';
        });
        
        // Auto-remove after 3 seconds
        setTimeout(() => {
            notification.style.opacity = '0';
            notification.style.transform = 'translateX(100%)';
            
            setTimeout(() => {
                notification.remove();
            }, 300);
        }, 3000);
    }

    /**
     * Check API health
     */
    async checkHealth() {
        try {
            const response = await fetch(this.healthUrl);
            if (response.ok) {
                console.log('API health check passed');
            } else {
                throw new Error('Health check failed');
            }
        } catch (error) {
            console.warn('API health check failed:', error);
            this.showError('Connection to server may be unstable');
        }
    }

    /**
     * Save application state
     */
    saveState() {
        const state = {
            theme: this.currentTheme,
            sessionId: this.sessionId
        };
        localStorage.setItem('chatBotState', JSON.stringify(state));
    }

    /**
     * Load application state
     */
    loadState() {
        try {
            const savedState = localStorage.getItem('chatBotState');
            if (savedState) {
                const state = JSON.parse(savedState);
                this.currentTheme = state.theme || 'light';
                this.sessionId = state.sessionId || 'html_frontend_session';
            }
        } catch (error) {
            console.warn('Failed to load saved state:', error);
        }
    }

    /**
     * Utility function for delays
     */
    delay(ms) {
        return new Promise(resolve => setTimeout(resolve, ms));
    }
}

// Global variables
let currentMode = null;
let currentSessionId = 'default';
let isStreaming = false;

// DOM element references
const welcomeMessage = document.getElementById('welcomeMessage');
const chatContainer = document.querySelector('.chat-container');
const modeHeader = document.getElementById('mode-header');
const modeTitle = document.getElementById('mode-title');
const backButton = document.getElementById('back-button');
const messagesContainer = document.getElementById('chatMessages');
const messageInput = document.getElementById('messageInput');
const sendButton = document.getElementById('sendBtn');
const themeToggle = document.getElementById('themeToggle');
const sidebar = document.querySelector('.sidebar');
const sidebarToggle = document.getElementById('sidebar-toggle');
const newChatButton = document.getElementById('new-chat');
const clearChatButton = document.getElementById('clearChat');

// Mode selection handlers
/**
 * Select a conversation mode and initialize the chat interface
 * @param {string} mode - The selected mode ('learning' or 'interview')
 */
/**
 * Select and initialize a specific mode (learning or interview)
 * Updates the interface to show the chat container and mode-specific elements
 */
function selectMode(mode) {
    currentMode = mode;
    
    // Hide welcome message and show chat interface
    if (welcomeMessage) {
        welcomeMessage.style.display = 'none';
    }
    
    // Show mode header
    if (modeHeader) {
        modeHeader.style.display = 'block';
    }
    
    // Show the input area and make sure chat container is visible
    const inputArea = document.querySelector('.input-area');
    if (inputArea) {
        inputArea.style.display = 'flex';
    }
    
    // Update mode header with clear indication of selected mode
    if (mode === 'learning') {
        if (modeTitle) {
            modeTitle.innerHTML = '<i class="fas fa-graduation-cap"></i> Learning Excel Mode';
            modeTitle.style.color = '#4CAF50'; // Green for learning
        }
    } else if (mode === 'interview') {
        if (modeTitle) {
            modeTitle.innerHTML = '<i class="fas fa-user-tie"></i> Mock Interview Mode';
            modeTitle.style.color = '#2196F3'; // Blue for interview
        }
    }
    
    // Clear existing chat messages and show mode-specific welcome message
    if (window.chatBot) {
        // Clear all messages first
        const messages = window.chatBot.elements.chatMessages.querySelectorAll('.message');
        messages.forEach(message => message.remove());
        
        // Show the appropriate welcome message for the selected mode
        window.chatBot.showWelcomeMessage(mode);
    }
    
    // Focus on input
    if (messageInput) {
        messageInput.focus();
    }
}

/**
 * Add a welcome message to the chat based on the selected mode
 * Uses the ChatBot instance's addMessage method for consistent formatting
 */
function addWelcomeMessage(mode) {
    let welcomeText = '';
    
    if (mode === 'learning') {
        welcomeText = `Welcome to Excel Learning! 📚
        
I'm your Excel Professor - patient, pedagogical, and here to help you master Excel step by step. 

I'll guide you through concepts with:
• Clear explanations and examples
• Practice challenges to test your understanding  
• Helpful tips and best practices
• Socratic questioning to deepen your learning

What Excel topic would you like to explore today? (Functions, Formulas, Pivot Tables, Data Analysis, etc.)`;
    } else if (mode === 'interview') {
        welcomeText = `Welcome to Excel Mock Interview! 🎯

I'm your AI Excel Mock Interviewer. I'll conduct a structured interview to assess your Excel skills with:

• 6 dynamically generated questions
• Real-time evaluation and scoring
• Immediate feedback on your answers
• Final report with strengths and recommendations

Ready to begin your Excel skills assessment? Type "start" to begin the interview, or ask me any questions about the process.`;
    }
    
    // Use the ChatBot instance to add the message for consistent formatting
    if (window.chatBot) {
        window.chatBot.addMessage(welcomeText, 'assistant');
    }
}

/**
 * Navigate back to mode selection screen
 * Resets the interface to show the welcome message and mode selection
 */
function goBack() {
    currentMode = null;
    
    // Hide the input area and typing indicator
    const inputArea = document.querySelector('.input-area');
    const typingIndicator = document.getElementById('typingIndicator');
    
    if (inputArea) {
        inputArea.style.display = 'none';
    }
    if (typingIndicator) {
        typingIndicator.style.display = 'none';
    }
    
    // Hide mode header
    if (modeHeader) {
        modeHeader.style.display = 'none';
    }
    
    // Reset header title and color
    if (modeTitle) {
        modeTitle.innerHTML = '<i class="fas fa-robot"></i> Excel AI Assistant';
        modeTitle.style.color = ''; // Reset to default color
    }
    
    // Hide all quick actions
    const learningActions = document.getElementById('learning-quick-actions');
    const interviewActions = document.getElementById('interview-quick-actions');
    if (learningActions) learningActions.style.display = 'none';
    if (interviewActions) interviewActions.style.display = 'none';
    
    // Clear all chat messages but keep the welcome message visible
    if (messagesContainer) {
        // Remove all message elements except the welcome message
        const allMessages = messagesContainer.querySelectorAll('.message');
        allMessages.forEach(message => {
            message.remove();
        });
    }
    
    // Show welcome message - ensure it's visible and not hidden by any parent
    if (welcomeMessage) {
        // Force show the welcome message and its parent container
        welcomeMessage.style.display = 'block';
        welcomeMessage.style.visibility = 'visible';
        welcomeMessage.style.opacity = '1';
        
        // Ensure the chat messages container is visible
        if (messagesContainer) {
            messagesContainer.style.display = 'block';
            messagesContainer.style.visibility = 'visible';
        }
    }
    
    // Reset any session state
    if (window.chatBot) {
        window.chatBot.sessionId = 'html_frontend_session';
    }
}

// Initialize mode selection
document.addEventListener('DOMContentLoaded', function() {
    // Add event listeners for mode selection buttons (original cards)
    const modeBtns = document.querySelectorAll('.mode-btn');
    
    modeBtns.forEach(btn => {
        btn.addEventListener('click', function() {
            const mode = this.getAttribute('data-mode');
            if (mode) {
                selectMode(mode);
            }
        });
    });
    
    // Add event listeners for sidebar mode selection buttons
    const sidebarModeBtns = document.querySelectorAll('.sidebar-mode-btn');
    
    sidebarModeBtns.forEach(btn => {
        btn.addEventListener('click', function() {
            const mode = this.getAttribute('data-mode');
            if (mode) {
                // Remove active class from all sidebar mode buttons
                sidebarModeBtns.forEach(b => b.classList.remove('active'));
                // Add active class to clicked button
                this.classList.add('active');
                // Select the mode
                selectMode(mode);
            }
        });
    });
    
    // Initialize the chatbot
    window.chatBot = new ChatBot();
});

// Add some global utility functions for enhanced UX
window.addEventListener('load', () => {
    // Add smooth scrolling to all internal links
    document.querySelectorAll('a[href^="#"]').forEach(anchor => {
        anchor.addEventListener('click', function (e) {
            e.preventDefault();
            const target = document.querySelector(this.getAttribute('href'));
            if (target) {
                target.scrollIntoView({
                    behavior: 'smooth',
                    block: 'start'
                });
            }
        });
    });
    
    // Add keyboard shortcuts
    document.addEventListener('keydown', (e) => {
        // Ctrl/Cmd + K to focus input
        if ((e.ctrlKey || e.metaKey) && e.key === 'k') {
            e.preventDefault();
            document.getElementById('messageInput').focus();
        }
        
        // Ctrl/Cmd + L to clear chat
        if ((e.ctrlKey || e.metaKey) && e.key === 'l') {
            e.preventDefault();
            if (window.chatBot) {
                window.chatBot.clearChat();
            }
        }
        
        // Ctrl/Cmd + D to toggle theme
        if ((e.ctrlKey || e.metaKey) && e.key === 'd') {
            e.preventDefault();
            if (window.chatBot) {
                window.chatBot.toggleTheme();
            }
        }
    });
    
    // Add visual feedback for button interactions
    document.querySelectorAll('button').forEach(button => {
        button.addEventListener('mousedown', function() {
            this.style.transform = 'scale(0.98)';
        });
        
        button.addEventListener('mouseup', function() {
            this.style.transform = '';
        });
        
        button.addEventListener('mouseleave', function() {
            this.style.transform = '';
        });
    });
});

// Add performance monitoring
if ('performance' in window) {
    window.addEventListener('load', () => {
        setTimeout(() => {
            const perfData = performance.getEntriesByType('navigation')[0];
            console.log(`Page loaded in ${Math.round(perfData.loadEventEnd - perfData.loadEventStart)}ms`);
        }, 0);
    });
}

// Global functions for SessionManager integration
window.clearChatMessages = function() {
    if (window.chatBot) {
        window.chatBot.clearChatMessages();
    }
};

window.updateCurrentSession = function(sessionId) {
    if (window.chatBot) {
        window.chatBot.setSessionId(sessionId);
        console.log('Updated current session to:', sessionId);
    }
};

window.displayConversationHistory = function(messages) {
    if (window.chatBot) {
        window.chatBot.loadConversationHistory(messages);
        console.log('Loaded conversation history with', messages.length, 'messages');
    }
};

// Integration with SessionManager
window.addEventListener('DOMContentLoaded', () => {
    // Wait for both ChatBot and SessionManager to be initialized
    setTimeout(() => {
        if (window.chatBot && window.sessionManager) {
            // Connect session switching to chat bot
            window.sessionManager.onSessionSwitch = (sessionId, conversationHistory) => {
                console.log('Switching to session:', sessionId);
                window.chatBot.setSessionId(sessionId);
                window.chatBot.loadConversationHistory(conversationHistory);
            };
            
            // Connect session creation to chat bot
            window.sessionManager.onSessionCreate = (sessionId) => {
                console.log('Created new session:', sessionId);
                window.chatBot.setSessionId(sessionId);
                window.chatBot.clearChatMessages();
            };
            
            console.log('ChatBot and SessionManager integration complete');
        }
    }, 100);
});