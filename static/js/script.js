document.addEventListener('DOMContentLoaded', () => {
    const dropZone = document.getElementById('dropZone');
    const fileInput = document.getElementById('fileInput');
    const uploadedFiles = document.getElementById('uploadedFiles');
    const questionInput = document.getElementById('questionInput');
    const sendBtn = document.getElementById('sendBtn');
    const chatMessages = document.getElementById('chatMessages');
    const newChatBtn = document.getElementById('newChatBtn');
    const clearChatBtn = document.getElementById('clearChatBtn');
    const chatHistory = document.getElementById('chatHistory');
    const chatSearch = document.getElementById('chatSearch');
    const profileBtn = document.getElementById('profileBtn');
    const profileMenu = document.getElementById('profileMenu');

    let selectedFiles = [];
    let chatHistoryList = [];
    let currentChatId = null;
    let usedFilesInChat = false;
    let allChats = [];

    // Load chats from server
    loadChats();

    async function loadChats() {
        try {
            const response = await fetch('/chats/');
            const data = await response.json();
            allChats = data.chats || [];
            renderChatHistory(allChats);
        } catch (error) {
            console.error('Failed to load chats:', error);
        }
    }

    // Auto-resize textarea
    questionInput.addEventListener('input', function () {
        this.style.height = 'auto';
        this.style.height = Math.min(this.scrollHeight, 180) + 'px';
    });

    // Send message on Enter
    questionInput.addEventListener('keydown', (e) => {
        if (e.key === 'Enter' && !e.shiftKey) {
            e.preventDefault();
            sendMessage();
        }
    });

    sendBtn.addEventListener('click', sendMessage);

    // New Chat
    newChatBtn.addEventListener('click', () => {
        resetChat();
    });

    // Clear Chat
    clearChatBtn.addEventListener('click', () => {
        chatMessages.innerHTML = `
            <div class="welcome-message">
                <div class="welcome-icon">🎯</div>
                <h2>Welcome to SnapLearnAI</h2>
                <p>Upload images, PDFs, DOCX, or TXT files and ask anything about them.</p>
            </div>
        `;
    });

    // Drag & Drop
    dropZone.addEventListener('dragover', (e) => {
        e.preventDefault();
        dropZone.classList.add('dragover');
    });

    dropZone.addEventListener('dragleave', () => {
        dropZone.classList.remove('dragover');
    });

    dropZone.addEventListener('drop', (e) => {
        e.preventDefault();
        dropZone.classList.remove('dragover');
        handleFiles(e.dataTransfer.files);
    });

    // Click to browse
    dropZone.addEventListener('click', (e) => {
        if (e.target.classList.contains('remove-file')) return;
        fileInput.click();
    });

    fileInput.addEventListener('change', () => {
        handleFiles(fileInput.files);
    });

    // Search functionality
    chatSearch.addEventListener('input', (e) => {
        const searchTerm = e.target.value.toLowerCase();
        const filtered = allChats.filter(chat =>
            chat.title.toLowerCase().includes(searchTerm)
        );
        renderChatHistory(filtered);
    });

    // Profile dropdown
    profileBtn.addEventListener('click', () => {
        profileMenu.classList.toggle('open');
    });

    // Close profile dropdown when clicking outside
    document.addEventListener('click', (e) => {
        if (!profileMenu.contains(e.target)) {
            profileMenu.classList.remove('open');
        }
    });

    function handleFiles(files) {
        const dropContent = document.querySelector('.drop-content');
        
        Array.from(files).forEach(file => {
            const extension = file.name.split('.').pop().toLowerCase();
            const allowedExtensions = ['jpg', 'jpeg', 'png', 'pdf', 'docx', 'txt'];
            
            if (!allowedExtensions.includes(extension)) {
                alert('Unsupported file type: ' + file.name);
                return;
            }
            
            selectedFiles.push(file);
            addFilePreview(file);
        });
        
        if (selectedFiles.length > 0) {
            questionInput.placeholder = "Ask anything about your uploaded files...";
            dropZone.classList.add('has-files');
            if (dropContent) dropContent.style.display = 'none';
        }
    }

    function addFilePreview(file) {
        const preview = document.createElement('div');
        preview.className = 'file-preview';
        
        if (file.type.startsWith('image/')) {
            const reader = new FileReader();
            reader.onload = (e) => {
                preview.innerHTML = `
                    <img src="${e.target.result}" alt="${file.name}" class="file-thumb">
                    <div class="file-info">
                        <span class="file-name">${file.name}</span>
                        <span class="file-size">${formatFileSize(file.size)}</span>
                    </div>
                    <button class="remove-file" data-filename="${file.name}">&times;</button>
                `;
            };
            reader.readAsDataURL(file);
        } else {
            preview.innerHTML = `
                <div class="file-card">
                    <i class="fas ${getFileIcon(file)}"></i>
                    <div class="file-info">
                        <span class="file-name">${file.name}</span>
                        <span class="file-size">${formatFileSize(file.size)}</span>
                    </div>
                </div>
                <button class="remove-file" data-filename="${file.name}">&times;</button>
            `;
        }

        preview.querySelector('.remove-file').addEventListener('click', (e) => {
            e.stopPropagation();
            selectedFiles = selectedFiles.filter(f => f.name !== file.name);
            preview.remove();
            
            if (selectedFiles.length === 0) {
                const dropContent = document.querySelector('.drop-content');
                questionInput.placeholder = "Ask anything about your files...";
                dropZone.classList.remove('has-files');
                if (dropContent) dropContent.style.display = 'block';
            }
        });

        uploadedFiles.appendChild(preview);
    }

    function formatFileSize(bytes) {
        if (bytes === 0) return '0 Bytes';
        const k = 1024;
        const sizes = ['Bytes', 'KB', 'MB', 'GB'];
        const i = Math.floor(Math.log(bytes) / Math.log(k));
        return parseFloat((bytes / Math.pow(k, i)).toFixed(1)) + ' ' + sizes[i];
    }

    function getFileIcon(file) {
        const type = file.type;
        if (type.startsWith('image/')) return 'fa-image';
        if (type.includes('pdf')) return 'fa-file-pdf';
        if (type.includes('word') || file.name.endsWith('.docx')) return 'fa-file-word';
        if (file.name.endsWith('.txt')) return 'fa-file-alt';
        return 'fa-file';
    }

    function renderChatHistory(history) {
        chatHistory.innerHTML = '';
        history.forEach(chat => {
            const item = document.createElement('div');
            item.className = 'chat-history-item';
            item.innerHTML = `
                <span class="chat-title">${escapeHtml(chat.title)}</span>
                <button class="delete-chat" data-id="${chat.id}">&times;</button>
            `;
            
            item.querySelector('.chat-title').addEventListener('click', () => {
                loadChat(chat);
            });
            
            item.querySelector('.delete-chat').addEventListener('click', async (e) => {
                e.stopPropagation();
                await deleteChat(chat.id);
            });
            
            chatHistory.appendChild(item);
        });
    }

    async function loadChat(chat) {
        currentChatId = chat.id;
        chatHistoryList = chat.messages || [];
        
        chatMessages.innerHTML = '';
        chatHistoryList.forEach(msg => {
            addMessage(msg.content, msg.role);
        });
        
        document.querySelectorAll('.chat-history-item').forEach(i => i.classList.remove('active'));
    }

    async function saveCurrentChat() {
        if (chatHistoryList.length === 0) return;
        
        const title = chatHistoryList[0]?.content?.substring(0, 40) || "New Chat";
        
        try {
            await fetch('/save-chat/', {
                method: 'POST',
                headers: {
                    'Content-Type': 'application/json',
                    'X-Requested-With': 'XMLHttpRequest'
                },
                body: JSON.stringify({
                    id: currentChatId,
                    title: title,
                    messages: chatHistoryList
                })
            });
            await loadChats();
        } catch (error) {
            console.error('Failed to save chat:', error);
        }
    }

    async function deleteChat(chatId) {
        try {
            await fetch('/delete-chat/', {
                method: 'POST',
                headers: {
                    'Content-Type': 'application/json',
                    'X-Requested-With': 'XMLHttpRequest'
                },
                body: JSON.stringify({ id: chatId })
            });
            
            if (currentChatId === chatId) {
                resetChat();
            }
            
            await loadChats();
        } catch (error) {
            console.error('Failed to delete chat:', error);
        }
    }

    async function sendMessage() {
        const text = questionInput.value.trim();
        
        if (!text && selectedFiles.length === 0) return;

        if (text) {
            addMessage(text, 'user');
        }

        questionInput.value = '';
        questionInput.style.height = 'auto';
        
        showLoading();

        const formData = new FormData();
        
        if (selectedFiles.length > 0) {
            selectedFiles.forEach(file => {
                formData.append('files', file);
            });
            selectedFiles = [];
            uploadedFiles.innerHTML = '';
            questionInput.placeholder = "Ask anything about your files...";
            usedFilesInChat = true;
        }
        
        formData.append('question', text || 'Please analyze these files');
        
        if (usedFilesInChat) {
            chatHistoryList = [];
        }
        formData.append('chat_history', JSON.stringify(chatHistoryList));

        try {
            const response = await fetch('/upload/', {
                method: 'POST',
                body: formData,
                headers: {
                    'X-Requested-With': 'XMLHttpRequest'
                }
            });
            
            const data = await response.json();
            
            hideLoading();
            
            if (data.success) {
                chatHistoryList.push({ role: 'user', content: text });
                chatHistoryList.push({ role: 'assistant', content: data.response });
                addMessage(data.response, 'ai');
                
                await saveCurrentChat();
            } else {
                addMessage('Error: ' + (data.error || 'Something went wrong'), 'ai');
            }
            
        } catch (error) {
            hideLoading();
            addMessage('Error: Network issue. Please try again.', 'ai');
        }
    }

    function addMessage(text, sender) {
        const welcomeMsg = chatMessages.querySelector('.welcome-message');
        if (welcomeMsg) {
            welcomeMsg.remove();
        }
        
        const msgDiv = document.createElement('div');
        msgDiv.className = `message ${sender}`;
        msgDiv.innerHTML = `<p>${escapeHtml(text)}</p>`;
        chatMessages.appendChild(msgDiv);
        chatMessages.scrollTop = chatMessages.scrollHeight;
    }

    function showLoading() {
        const loadingDiv = document.createElement('div');
        loadingDiv.className = 'message ai loading-message';
        loadingDiv.innerHTML = `
            <p>Thinking<span class="loading-spinner"></span></p>
        `;
        chatMessages.appendChild(loadingDiv);
        chatMessages.scrollTop = chatMessages.scrollHeight;
    }

    function hideLoading() {
        const loadingMsg = chatMessages.querySelector('.loading-message');
        if (loadingMsg) {
            loadingMsg.remove();
        }
    }

    function resetChat() {
        chatHistoryList = [];
        selectedFiles = [];
        currentChatId = null;
        usedFilesInChat = false;
        uploadedFiles.innerHTML = '';
        const dropContent = document.querySelector('.drop-content');
        dropZone.classList.remove('has-files');
        if (dropContent) dropContent.style.display = 'block';
        chatMessages.innerHTML = `
            <div class="welcome-message">
                <div class="welcome-icon">🎯</div>
                <h2>Welcome to SnapLearnAI</h2>
                <p>Upload images, PDFs, DOCX, or TXT files and ask anything about them.</p>
            </div>
        `;
        questionInput.placeholder = "Ask anything about your files...";
    }

    function escapeHtml(text) {
        const div = document.createElement('div');
        div.textContent = text;
        return div.innerHTML;
    }
});