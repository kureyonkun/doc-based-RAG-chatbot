$(function () {

  // ── API endpoint ──────────────────────────────────────────────────–––––––
  const API_ENDPOINT = (typeof window.API_ENDPOINT !== 'undefined' && window.API_ENDPOINT)
    ? window.API_ENDPOINT
    : '';

  const $chatWindow = $('#chatWindow');
  const $form       = $('#chatForm');
  const $input      = $('#messageInput');
  const $sendBtn    = $('#sendBtn');

  // ── Auto-resize textarea ──────────────────────────────────────────────────
  $input.on('input', function () {
    this.style.height = 'auto';
    this.style.height = Math.min(this.scrollHeight, 120) + 'px';
  });

  // Submit on Enter (Shift+Enter = newline)
  $input.on('keydown', function (e) {
    if (e.key === 'Enter' && !e.shiftKey) {
      e.preventDefault();
      $form.trigger('submit');
    }
  });

  // ── DOM helpers ────────────────────────────────────────────────────────────
  function escapeHtml(str) {
    return $('<div>').text(str).html();
  }

  // Convert plain text into <p> tags (double newline = paragraph break)
  function textToBubbleHtml(text) {
    return text.trim()
      .split(/\n{2,}/)
      .map(para => `<p>${escapeHtml(para).replace(/\n/g, '<br>')}</p>`)
      .join('');
  }

  function buildMessage(role, htmlContent) {
    const avatarLabel = role === 'user' ? 'You' : 'AI';
    const avatarClass = role === 'user' ? 'user-avatar' : 'bot-avatar';
    return $(`
      <div class="message ${role}">
        <div class="avatar ${avatarClass}" aria-hidden="true">${avatarLabel}</div>
        <div class="bubble">${htmlContent}</div>
      </div>
    `);
  }

  function buildTypingIndicator() {
    return $(`
      <div class="message bot" id="typingMsg">
        <div class="avatar bot-avatar" aria-hidden="true">AI</div>
        <div class="bubble typing-indicator">
          <span></span><span></span><span></span>
        </div>
      </div>
    `);
  }

  function scrollToBottom() {
    $chatWindow.scrollTop($chatWindow[0].scrollHeight);
  }

  function setLoading(isLoading) {
    $sendBtn.prop('disabled', isLoading);
    $input.prop('disabled', isLoading);
  }

  // ── Session Storage History ───────────────────────────────────────────────
  let chatHistories = JSON.parse(sessionStorage.getItem('chatHistories')) || [];
  let currentChatId = sessionStorage.getItem('currentChatId') || null;
  const WELCOME_HTML = $('#welcomeMessage').prop('outerHTML');

  function saveState() {
    sessionStorage.setItem('chatHistories', JSON.stringify(chatHistories));
    if (currentChatId) {
      sessionStorage.setItem('currentChatId', currentChatId);
    } else {
      sessionStorage.removeItem('currentChatId');
    }
  }

  function renderSidebar() {
    const $list = $('.history-list');
    $list.empty();
    $('.history-count').text(`(${chatHistories.length.toString().padStart(2, '0')})`);

    // ── Chat History Items ─────────────────────────────────────────────────────────
    [...chatHistories].reverse().forEach(chat => {
      const activeClass = chat.id === currentChatId ? 'active' : '';
      const chatTitle = chat.title || 'New Chat';
      const chatDesc = chat.desc || 'No messages yet';
      const $item = $(`
        <div class="history-item ${activeClass}" data-id="${chat.id}">
          <div class="item-head">
            <span class="item-title" title="${escapeHtml(chatTitle)}">${escapeHtml(chatTitle)}</span>
            <span class="item-time">${escapeHtml(chat.time || '')}</span>
          </div>
          <div class="item-content-wrapper">
            <p class="item-desc" title="${escapeHtml(chatDesc)}">${escapeHtml(chatDesc)}</p>
            <button class="delete-chat-btn" aria-label="Delete chat" title="Delete chat" data-id="${chat.id}">
              <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round">
                <path d="M3 6h18"></path>
                <path d="M19 6v14c0 1-1 2-2 2H7c-1 0-2-1-2-2V6"></path>
                <path d="M8 6V4c0-1 1-2 2-2h4c1 0 2 1 2 2v2"></path>
              </svg>
            </button>
          </div>
        </div>
      `);
      
      $item.on('click', function(e) {
        // Prevent loading chat if the user clicked the delete button
        if (!$(e.target).closest('.delete-chat-btn').length) {
          loadChat(chat.id);
        }
      });
      
      $list.append($item);
    });

    // ── Delete Individual Chat Bindings ─────────────────────────────────────
    $('.delete-chat-btn').on('click', function(e) {
      e.stopPropagation();
      const idToDelete = $(this).attr('data-id');
      
      // If we are deleting the active chat, clear the window
      if (idToDelete === currentChatId) {
        $chatWindow.empty();
        $chatWindow.append(WELCOME_HTML);
      }
      
      // Filter out the deleted chat
      chatHistories = chatHistories.filter(chat => chat.id !== idToDelete);
      
      // If no chats left, create a new one, else get the last active
      if (chatHistories.length === 0) {
        sessionStorage.removeItem('currentChatId');
        createNewChat();
        return;
      } else if (idToDelete === currentChatId) {
        currentChatId = chatHistories[chatHistories.length - 1].id;
        loadChat(currentChatId);
      }
      
      saveState();
      renderSidebar();
    });
  }

  function loadChat(chatId) {
    currentChatId = chatId;
    saveState();
    
    // Highlight sidebar item
    $('.history-item').removeClass('active');
    $(`.history-item[data-id="${chatId}"]`).addClass('active');

    // Reload messages
    $chatWindow.empty();
    
    const chat = chatHistories.find(c => c.id === chatId);
    if (!chat || !chat.messages || chat.messages.length === 0) {
      $chatWindow.append(WELCOME_HTML);
    } else {
      chat.messages.forEach(msg => {
        // Error message handling
        const role = msg.role === 'error' ? 'error bot' : msg.role;
        $chatWindow.append(buildMessage(role, msg.html));
      });
    }
    scrollToBottom();
    
    // –– Close sidebar when a chat is selected in mobile view ––
    if (window.innerWidth <= 800) {
      $('.chat-sidebar').removeClass('open');
      $('#sidebarBackdrop').removeClass('show');
    }
  }

  function createNewChat() {
    const id = Date.now().toString();
    const now = new Date();
    const time = now.getHours().toString().padStart(2, '0') + ':' + now.getMinutes().toString().padStart(2, '0');
    
    const newChat = {
      id: id,
      title: 'New Chat',
      desc: 'No messages yet',
      time: time,
      messages: []
    };
    
    chatHistories.push(newChat);
    loadChat(id);
    renderSidebar();
  }

  // Sidebar button actions
  $('.sidebar-actions button:first-child').on('click', createNewChat);

  $('.sidebar-actions button:last-child').on('click', function() {
    if (confirm('Are you sure you want to clear all chat history?')) {
      chatHistories = [];
      sessionStorage.removeItem('chatHistories');
      sessionStorage.removeItem('currentChatId');
      createNewChat();
    }
  });

  // Initialize History Map
  if (chatHistories.length === 0) {
    createNewChat();
  } else {
    if (!currentChatId || !chatHistories.find(c => c.id === currentChatId)) {
      currentChatId = chatHistories[chatHistories.length - 1].id;
    }
    renderSidebar();
    loadChat(currentChatId);
  }

  // ── API call ──────────────────────────────────────────────────────────────
  function sendMessage(message) {
    if (!API_ENDPOINT) {
      return $.Deferred().reject(
        new Error('API endpoint is not configured. Please set the API_ENDPOINT in config.js.')
      ).promise();
    }

    return $.ajax({
      url: API_ENDPOINT,
      method: 'POST',
      contentType: 'application/json',
      dataType: 'json',
      data: JSON.stringify({ message }),
    }).then(function (data) {
      // Handle both response shapes from Lambda
      if (typeof data.response === 'string') return data.response;
      if (typeof data.body === 'string') {
        try {
          const parsed = JSON.parse(data.body);
          return parsed.response || data.body;
        } catch (_) {
          return data.body;
        }
      }
      return JSON.stringify(data);
    });
  }

  // ── Form submit ───────────────────────────────────────────────────────────
  $form.on('submit', function (e) {
    e.preventDefault();

    const text = $input.val().trim();
    if (!text) return;

    // Reset input
    $input.val('').css('height', 'auto');
    setLoading(true);

    // Make sure we have a current chat
    let chat = chatHistories.find(c => c.id === currentChatId);
    if (!chat) {
      createNewChat();
      chat = chatHistories.find(c => c.id === currentChatId);
    }

    // Set title and time if it's the first message
    if (!chat.messages || chat.messages.length === 0) {
      chat.title = text.substring(0, 22) + (text.length > 22 ? '...' : '');
      
      // Determine context for description based on keywords from the user's first prompt
      const lowerText = text.toLowerCase();
      let contextDesc = text.substring(0, 35) + (text.length > 35 ? '...' : ''); // Default fallback
      
      if (lowerText.includes('apply') || lowerText.includes('admission') || lowerText.includes('requirement')) {
        contextDesc = 'Admission requirements & deadlines';
      } else if (lowerText.includes('enroll') || lowerText.includes('register') || lowerText.includes('process')) {
        contextDesc = 'Assistance with enrollment steps';
      } else if (lowerText.includes('program') || lowerText.includes('degree') || lowerText.includes('course')) {
        contextDesc = 'Academic programs & degrees';
      } else if (lowerText.includes('library') || lowerText.includes('counseling') || lowerText.includes('support')) {
        contextDesc = 'Guidance on student support services';
      } else if (lowerText.includes('fee') || lowerText.includes('pay') || lowerText.includes('tuition')) {
        contextDesc = 'Tuition fees and payments';
      } else if (lowerText.includes('org') || lowerText.includes('council') || lowerText.includes('conduct')) {
        contextDesc = 'Student organizations & conduct';
      }
      
      chat.desc = contextDesc;
      const now = new Date();
      chat.time = now.getHours().toString().padStart(2, '0') + ':' + now.getMinutes().toString().padStart(2, '0');
    }

    // Append user message data
    const userHtml = textToBubbleHtml(text);
    if (!chat.messages) chat.messages = [];
    chat.messages.push({ role: 'user', html: userHtml });
    
    saveState();
    renderSidebar();

    // Remove welcome message from UI when chatting starts
    if ($chatWindow.find('#welcomeMessage').length > 0) {
      $chatWindow.empty();
    }

    // Append user message UI
    $chatWindow.append(buildMessage('user', userHtml));

    // Show typing indicator
    const $typing = buildTypingIndicator();
    $chatWindow.append($typing);
    scrollToBottom();

    sendMessage(text)
      .done(function (reply) {
        $typing.remove();
        const botHtml = textToBubbleHtml(reply);
        chat.messages.push({ role: 'bot', html: botHtml });
        saveState();
        $chatWindow.append(buildMessage('bot', botHtml));
      })
      .fail(function (err) {
        $typing.remove();
        const errText = err.message || 'Sorry, something went wrong. Please try again.';
        const errHtml = `<p>${escapeHtml(errText)}</p>`;
        chat.messages.push({ role: 'error', html: errHtml });
        saveState();
        $chatWindow.append(buildMessage('error bot', errHtml));
        console.error('Chat API error:', err);
      })
      .always(function () {
        setLoading(false);
        $input.trigger('focus');
        scrollToBottom();
      });
  });

  // Focus input on load
  $input.trigger('focus');

  // ── Sidebar Toggle ────────────────────────────────────────────────────────
  const $sidebar = $('.chat-sidebar');
  const $backdrop = $('#sidebarBackdrop');
  const $sidebarToggle = $('#sidebarToggle');

  $sidebarToggle.on('click', function() {
    if (window.innerWidth <= 800) {
      // Toggle off-canvas for mobile
      $sidebar.toggleClass('open');
      $backdrop.toggleClass('show');
    } else {
      // Toggle visibility for desktop
      $sidebar.toggleClass('collapsed');
    }
  });

  $backdrop.on('click', function() {
    $sidebar.removeClass('open');
    $backdrop.removeClass('show');
  });

});
